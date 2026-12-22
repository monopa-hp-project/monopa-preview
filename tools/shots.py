#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全ページを3つの幅で開き、画面の絵を撮り、はみ出し・文字の切れ・動かない部品を調べる（標準の部品とChromeだけで動く）

使い方: bash 道具/py shots.py <サイトのフォルダ> <絵の置き場所> [--幅 1440x900,768x1024,375x812]
出るもの: <ページ>_<幅>.jpg（上から下までを並べた1枚）、<ページ>_<幅>_最初の画面.jpg（原寸）、結果.json。エラーがあれば終了コード 1
"""
import base64, functools, http.server, json, os, shutil, socket, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor

CHROMES = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
           "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
           *(os.path.join(os.environ.get(k, ""), p) for p in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe")
             for k in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA") if os.environ.get(k)),
           shutil.which("google-chrome") or "", shutil.which("chromium") or ""]
PROBE = r"""(()=>{const W=innerWidth,out=[],q=e=>e.tagName.toLowerCase()+(typeof e.className==='string'&&e.className?'.'+e.className.trim().split(/\s+/)[0]:'');
if(document.documentElement.scrollWidth>W+1)out.push('E横にはみ出している '+document.documentElement.scrollWidth+'px');
document.querySelectorAll('img').forEach(i=>{const r=i.getBoundingClientRect();if(!i.naturalWidth&&r.width>1&&r.bottom>0&&r.top<innerHeight&&r.right>0&&r.left<W&&i.checkVisibility({visibilityProperty:true}))out.push('E写真が出ていない '+i.getAttribute('src'))});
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


# 遅いパソコンでも同じ絵になるように、時間ではなく「終わったか」で待つ
OPENED = """new Promise(k=>{const t=performance.now(),f=()=>document.querySelector('[data-loader]')?performance.now()-t>90000?k(false):setTimeout(f,100):k(true);f()})"""
SETTLED = """new Promise(k=>{const t=performance.now();let n=0;const f=()=>{n++;const p=performance.now()-t,w=[...document.images].some(i=>{const r=i.getBoundingClientRect();return r.width>1&&r.bottom>0&&r.top<innerHeight&&r.right>0&&r.left<innerWidth&&!i.complete});
(p>1300&&n>15&&!w)||p>7000?k(n):requestAnimationFrame(f)};requestAnimationFrame(f)})"""


class Socket:
    """Windowsではパイプが使えないので、同じパソコンの中だけの通信（WebSocket）で話す"""

    def __init__(self, port, path):
        self.s = socket.create_connection(("127.0.0.1", port), 30)
        self.s.settimeout(None)
        self.s.sendall((f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                        f"Sec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        self.f = self.s.makefile("rb")
        if b" 101 " not in self.f.readline():
            raise RuntimeError("Chromeにつながらない")
        while self.f.readline().strip():
            pass

    def _frame(self, op, d):
        n, k = len(d), os.urandom(4)
        h = bytes([0x80 | op]) + (bytes([0x80 | n]) if n < 126 else b"\xfe" + n.to_bytes(2, "big") if n < 65536 else b"\xff" + n.to_bytes(8, "big"))
        m = (int.from_bytes(d, "big") ^ int.from_bytes((k * (n // 4 + 1))[:n], "big")).to_bytes(n, "big") if n else b""
        self.s.sendall(h + k + m)

    def send(self, d):
        self._frame(1, d)

    def messages(self):
        buf = b""
        while True:
            h = self.f.read(2)
            if len(h) < 2:
                return
            op, n = h[0] & 15, h[1] & 127
            if n > 125:
                n = int.from_bytes(self.f.read(2 if n == 126 else 8), "big")
            d = self.f.read(n)
            if op == 8:
                return
            if op == 9:
                self._frame(10, d)
            elif op < 3:
                buf += d
                if h[0] & 128:
                    yield buf
                    buf = b""


class Pipe:
    def __init__(self, w, r):
        self.w, self.r = w, os.fdopen(r, "rb", 0)

    def send(self, d):
        d += b"\0"
        while d:
            d = d[os.write(self.w, d):]

    def messages(self):
        buf = b""
        while True:
            d = self.r.read(1 << 16)
            if not d:
                return
            buf += d
            while b"\0" in buf:
                m, buf = buf.split(b"\0", 1)
                yield m


class Chrome:
    """Chromeを動かす（追加の部品を入れなくて済む）"""

    def __init__(self):
        exe = next((c for c in CHROMES if c and os.path.exists(c)), None)
        if not exe:
            sys.exit("Chromeが見つかりません。Google Chromeを入れてください")
        self.dir = tempfile.mkdtemp(prefix="shots-")
        win = os.name == "nt"
        cmd = [exe, "--headless=new", "--remote-debugging-port=0" if win else "--remote-debugging-pipe", "--hide-scrollbars", "--no-first-run",
               "--no-sandbox" if sys.platform == "linux" else "--no-default-browser-check",
               *([] if win else ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]), "--disable-background-timer-throttling", "--disable-renderer-backgrounding",
               "--disable-backgrounding-occluded-windows", f"--user-data-dir={self.dir}", "about:blank"]
        null = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if win:
            self.p = subprocess.Popen(cmd, **null)
            memo = os.path.join(self.dir, "DevToolsActivePort")
            for _ in range(300):
                try:
                    port, path = open(memo).read().split("\n")[:2]
                    break
                except (OSError, ValueError):
                    time.sleep(.1)
            else:
                self.p.kill()
                sys.exit("Chromeを始められませんでした。もう一度試してください")
            self.io = Socket(int(port), path.strip())
        else:
            import fcntl
            hi = lambda fd: fcntl.fcntl(fd, fcntl.F_DUPFD_CLOEXEC, 20)
            r1, w1 = map(hi, os.pipe())
            r2, w2 = map(hi, os.pipe())

            def pre():
                os.dup2(r1, 3)
                os.dup2(w2, 4)
            self.p = subprocess.Popen(cmd, preexec_fn=pre, close_fds=False, **null)
            os.close(r1), os.close(w2)
            self.io = Pipe(w1, r2)
        self.n, self.wait, self.events, self.lock = 0, {}, {}, threading.Lock()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for m in self.io.messages():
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
            self.io.send(json.dumps(m).encode())
        if not e[0].wait(120):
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
        # パソコンの「アニメーション効果」が切れていても、動く状態で見る
        self.call("Emulation.setEmulatedMedia", s, features=[{"name": "prefers-reduced-motion", "value": "no-preference"}])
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
    """重くて止まったときは、1回だけやり直す"""
    for again in (True, False):
        try:
            return look(c, base, out, name, w, h)
        except RuntimeError:
            if not again or c.p.poll() is not None:
                raise SystemExit(f"{name}（{w}px）の絵が撮れませんでした。ほかの重いアプリを閉じて、もう一度試してください")


def look(c, base, out, name, w, h):
    t, s = c.open(w, h, w < 1100)
    found = []
    try:
        c.call("Page.navigate", s, url=f"{base}/{name}")
        for _ in range(100):
            if any(m["method"] == "Page.loadEventFired" for m in c.events.get(s, [])):
                break
            time.sleep(.1)
        time.sleep(1)
        if not c.ev(s, OPENED):
            found.append("E始まりの演出が終わらない")
        time.sleep(1.5)
        H = c.ev(s, "document.documentElement.scrollHeight") or h
        n = min(24, -(-H // h))
        shots = []
        for i in range(n):
            y = round((H - h) * i / max(1, n - 1))
            c.ev(s, f"window.__lenis?__lenis.scrollTo({y},{{immediate:true,force:true}}):scrollTo({{top:{y},behavior:'instant'}})")
            c.ev(s, SETTLED)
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
        with ThreadPoolExecutor(4 if os.name != "nt" else max(1, min(3, (os.cpu_count() or 2) // 4))) as ex:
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
