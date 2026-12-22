#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全ページを3つの幅で開き、画面の絵を撮り、はみ出し・文字の切れ・動かない部品を調べる（標準の部品とChromeだけで動く）

使い方: python3 道具/shots.py <サイトのフォルダ> <絵の置き場所> [--幅 1440x900,768x1024,375x812]
出るもの: <ページ>_<幅>.jpg（上から下までを並べた1枚）、<ページ>_<幅>_最初の画面.jpg（原寸）、結果.json。エラーがあれば終了コード 1
"""
import base64, functools, http.server, json, os, shutil, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor

CHROMES = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
           "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
           shutil.which("google-chrome") or "", shutil.which("chromium") or ""]
PROBE = r"""(()=>{const W=innerWidth,out=[],q=e=>e.tagName.toLowerCase()+(typeof e.className==='string'&&e.className?'.'+e.className.trim().split(/\s+/)[0]:'');
if(document.documentElement.scrollWidth>W+1)out.push('E横にはみ出している '+document.documentElement.scrollWidth+'px');
document.querySelectorAll('img').forEach(i=>{const r=i.getBoundingClientRect();if(i.complete&&!i.naturalWidth&&r.bottom>0&&r.top<innerHeight)out.push('E写真が出ていない '+i.getAttribute('src'))});
const t=document.createTreeWalker(document.body,4);let n;while(n=t.nextNode()){const s=n.data.trim(),e=n.parentElement;if(s.length<2||/SCRIPT|STYLE|NOSCRIPT|OPTION/.test(e.tagName)||e.closest('[aria-hidden=true],.drawer,.marquee,.loader')||!e.checkVisibility({opacityProperty:true,visibilityProperty:true}))continue;
const r=document.createRange();r.selectNodeContents(n);const b=r.getBoundingClientRect();if(b.width<2||b.bottom<0||b.top>innerHeight)continue;
if((b.right>W+1||b.left<-1)&&!e.closest('[data-horizontal],[style*="--n"],.rail,.day,.stack,table'))out.push('E画面の端で切れている「'+s.slice(0,16)+'」'+q(e));
if(/^H[1-3]$|^A$|^BUTTON$|^SUMMARY$/.test(e.tagName)&&!e.querySelector('br')){const rs=[...r.getClientRects()].filter(x=>x.width>0),fs=parseFloat(getComputedStyle(e).fontSize);if(rs.length>1&&rs[rs.length-1].width<fs*1.3)out.push('W1文字だけの行「'+s.slice(0,20)+'」')}}
const T=[];document.querySelectorAll('h1,h2,h3,p,dt,dd,th,td,li,time,b,a.btn,button').forEach(e=>{if(e.children.length&&[...e.children].some(x=>/^(P|H\d|UL|DL|TABLE|DIV|FIGURE)$/.test(x.tagName)))return;if(!e.innerText?.trim()||e.closest('[aria-hidden=true],.drawer,.loader,.marquee,header,.fixed-cta,.stick')||!e.checkVisibility({opacityProperty:true,visibilityProperty:true}))return;for(let p=e,o=1;p&&p!==document.body;p=p.parentElement){o*=+getComputedStyle(p).opacity;if(o<.5)return}
const g=document.createRange();g.selectNodeContents(e);[...g.getClientRects()].forEach(b=>{if(b.width>8&&b.height>6&&b.bottom>0&&b.top<innerHeight){const k=b.height*.18;T.push([e,b.left,b.top+k,b.right,b.bottom-k])}})});
const seen=new Set();for(let i=0;i<T.length;i++)for(let j=i+1;j<T.length;j++){const[a,l,t,r,b]=T[i],[c,L,Q,R,B]=T[j];if(a===c||a.contains(c)||c.contains(a))continue;const x=Math.min(r,R)-Math.max(l,L),y=Math.min(b,B)-Math.max(t,Q);if(x<6||y<4)continue;
const at=document.elementsFromPoint(Math.max(l,L)+x/2,Math.max(t,Q)+y/2),ia=at.findIndex(e=>a.contains(e)||e===a),ic=at.findIndex(e=>c.contains(e)||e===c);if(ia<0||ic<0)continue;const lo=Math.min(ia,ic),hi=Math.max(ia,ic);if(at.slice(lo,hi).some(e=>{const s=getComputedStyle(e);return e.tagName==='IMG'||/^rgb\(/.test(s.backgroundColor)}))continue;
const m='W文字が重なっているかもしれない「'+a.innerText.trim().slice(0,12)+'」と「'+c.innerText.trim().slice(0,12)+'」';if(!seen.has(m)){seen.add(m);out.push(m)}}
return out.join('\n')})()"""


class Chrome:
    """パイプでChromeと話す（追加の部品を入れなくて済む）"""

    def __init__(self):
        exe = next((c for c in CHROMES if c and os.path.exists(c)), None)
        if not exe:
            sys.exit("Chromeが見つかりません。Google Chromeを入れてください")
        self.dir = tempfile.mkdtemp(prefix="shots-")
        import fcntl
        hi = lambda fd: fcntl.fcntl(fd, fcntl.F_DUPFD_CLOEXEC, 20)
        r1, w1 = map(hi, os.pipe())
        r2, w2 = map(hi, os.pipe())

        def pre():
            os.dup2(r1, 3)
            os.dup2(w2, 4)
        self.p = subprocess.Popen([exe, "--headless=new", "--remote-debugging-pipe", "--hide-scrollbars", "--no-first-run", "--no-sandbox" if sys.platform == "linux" else "--no-default-browser-check",
                                   "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--disable-background-timer-throttling", "--disable-renderer-backgrounding",
                                   "--disable-backgrounding-occluded-windows", f"--user-data-dir={self.dir}", "about:blank"],
                                  preexec_fn=pre, close_fds=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.close(r1), os.close(w2)
        self.w, self.r = w1, os.fdopen(r2, "rb", 0)
        self.n, self.wait, self.events, self.lock = 0, {}, {}, threading.Lock()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        buf = b""
        while True:
            d = self.r.read(1 << 16)
            if not d:
                return
            buf += d
            while b"\0" in buf:
                m, buf = buf.split(b"\0", 1)
                m = json.loads(m)
                if "id" in m:
                    e = self.wait.get(m["id"])
                    if e:
                        e[1] = m
                        e[0].set()
                elif m.get("method") in ("Runtime.exceptionThrown", "Page.loadEventFired"):
                    self.events.setdefault(m.get("sessionId"), []).append(m)

    def call(self, method, session=None, **params):
        with self.lock:
            self.n += 1
            i, e = self.n, [threading.Event(), None]
            self.wait[i] = e
            m = {"id": i, "method": method, "params": params}
            if session:
                m["sessionId"] = session
            d = json.dumps(m).encode() + b"\0"
            while d:
                d = d[os.write(self.w, d):]
        if not e[0].wait(60):
            raise RuntimeError("Chromeが答えない: " + method)
        self.wait.pop(i)
        if "error" in e[1]:
            raise RuntimeError(f"{method}: {e[1]['error'].get('message')}")
        return e[1]["result"]

    def open(self, w, h, touch=False):
        t = self.call("Target.createTarget", url="about:blank", newWindow=True)["targetId"]
        s = self.call("Target.attachToTarget", targetId=t, flatten=True)["sessionId"]
        self.call("Page.enable", s)
        self.call("Runtime.enable", s)
        self.call("Emulation.setDeviceMetricsOverride", s, width=w, height=h, deviceScaleFactor=1, mobile=touch)
        return t, s

    def ev(self, s, x):
        return self.call("Runtime.evaluate", s, expression=x, returnByValue=True, awaitPromise=True).get("result", {}).get("value")

    def shot(self, s, **k):
        return base64.b64decode(self.call("Page.captureScreenshot", s, format="jpeg", quality=80, **k)["data"])

    def close(self):
        try:
            self.call("Browser.close")
        except Exception:
            pass
        try:
            self.p.wait(8)
        except subprocess.TimeoutExpired:
            self.p.kill()
        shutil.rmtree(self.dir, ignore_errors=True)


def page(c, base, out, name, w, h):
    t, s = c.open(w, h, w < 1100)
    found = []
    try:
        c.call("Page.navigate", s, url=f"{base}/{name}")
        for _ in range(100):
            if any(m["method"] == "Page.loadEventFired" for m in c.events.get(s, [])):
                break
            time.sleep(.1)
        time.sleep(3)
        H = c.ev(s, "document.documentElement.scrollHeight") or h
        n = min(24, -(-H // h))
        shots = []
        for i in range(n):
            y = round((H - h) * i / max(1, n - 1))
            c.ev(s, f"window.__lenis?__lenis.scrollTo({y},{{immediate:true,force:true}}):scrollTo({{top:{y},behavior:'instant'}})")
            time.sleep(1.3)
            found += [x for x in (c.ev(s, PROBE) or "").split("\n") if x]
            img = c.shot(s)
            if i == 0 and w != 768:
                with open(os.path.join(out, f"{os.path.splitext(name)[0]}_{w}_最初の画面.jpg"), "wb") as f:
                    f.write(img)
            shots.append(base64.b64encode(img).decode())
        for m in c.events.get(s, []):
            if m["method"] == "Runtime.exceptionThrown":
                d = m["params"]["exceptionDetails"]
                found.append("E動きのしくみが止まっている " + (d.get("exception", {}).get("description") or d.get("text", ""))[:120])
    finally:
        c.call("Target.closeTarget", targetId=t)
    # 上から下までを1枚に並べる（左から右、上から下の順）
    cols = min(n, 4 if w > 1000 else 6 if w > 600 else 8)
    tw = 1800 // cols
    th = round(tw * h / w)
    rows = -(-n // cols)
    t, s = c.open(cols * (tw + 6), rows * (th + 6))
    try:
        c.ev(s, "document.body.style.cssText='margin:0;background:#c00;display:flex;flex-wrap:wrap;gap:6px';Promise.all(" + json.dumps(shots) +
             f".map(b=>{{const i=new Image();i.width={tw};i.height={th};i.src='data:image/jpeg;base64,'+b;document.body.append(i);return i.decode()}}))")
        with open(os.path.join(out, f"{os.path.splitext(name)[0]}_{w}.jpg"), "wb") as f:
            f.write(c.shot(s))
    finally:
        c.call("Target.closeTarget", targetId=t)
    return name, w, sorted(set(found))


def run(site, out, sizes="1440x900,768x1024,375x812"):
    site = os.path.abspath(site)
    os.makedirs(out, exist_ok=True)
    pages = sorted(f for f in os.listdir(site) if f.endswith(".html"))

    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=site))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    c = Chrome()
    try:
        jobs = [(p, *map(int, z.split("x"))) for p in pages for z in sizes.split(",")]
        with ThreadPoolExecutor(4) as ex:
            res = list(ex.map(lambda j: page(c, f"http://127.0.0.1:{srv.server_port}", out, *j), jobs))
    finally:
        c.close()
        srv.shutdown()
    err = [f"{p}（{w}px）: {x[1:]}" for p, w, fs in res for x in fs if x[0] == "E"]
    warn = [f"{p}（{w}px）: {x[1:]}" for p, w, fs in res for x in fs if x[0] == "W"]
    json.dump({"エラー": err, "注意": warn}, open(os.path.join(out, "結果.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return err, warn


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) < 2:
        sys.exit(__doc__)
    e, w = run(a[0], a[1], a[2] if len(a) > 2 else "1440x900,768x1024,375x812")
    print(f"画面のエラー {len(e)}件", *("  ✗ " + x for x in e), f"注意 {len(w)}件", *("  ! " + x for x in w), sep="\n")
    sys.exit(1 if e else 0)
