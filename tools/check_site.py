#!/usr/bin/env python3
"""静的サイトの機械チェック（標準ライブラリのみ）。

使い方:
  bash 道具/py check_site.py <siteフォルダ>          作っている間
  bash 道具/py check_site.py <siteフォルダ> --公開前   公開する直前（仮の写真、【要確認】、noindex もエラーにする）

見るもの: title / description / canonical / OGP / viewport / lang、title・descriptionの重複、
h1の数と見出しの段飛ばし、img の alt と width/height、サイト内リンク切れ、href="#"、
JSON-LD の構文、【要確認】やダミー文字の残り、画像ファイルの重さ、
誤字脱字の監査が済んでいるか（proof.py の記録と照らす）。
終了コード: エラーがあれば 1。
"""
import json
import os
import re
import sys
from collections import defaultdict
from html.parser import HTMLParser
from urllib.parse import urlparse, unquote

DUMMY = re.compile(r"【要確認|lorem|ipsum|XXX(?!XXXX)|◯◯|○○|ダミー|キャッチコピー|セクション見出し", re.I)
HEAVY_KB = 200
LEFT = re.compile(r"見本ばね|見本工業|サンプル精工|Sample Seiko|試し鋳造|試し市|見本県|見本市ばね町|サンプル市|制作見本|images\.unsplash|送信はされません|example\.com")
KATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "型")
UI = ("変更の範囲", "会社の定める", "屋内禁煙", "屋内は禁煙", "保険", "試用期間", "期間の定め", "固定残業", "通勤手当", "年間休日", "メール", "お名前", "電話番号", "お問い合わせ", "必須", "お急ぎ")


def kata_photos():
    """型に入っている写真の名前。中身で付けた名前なので、同じ名前なら同じ写真"""
    k = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "型")
    return {f for d, _, fs in os.walk(k) for f in fs if f.lower().endswith((".webp", ".jpg", ".png"))}


def kata_text():
    """型に入っている文章。会社のサイトに残っていたら、書きかえ忘れ"""
    s = set()
    for d, _, fs in os.walk(KATA):
        for f in fs:
            if f.endswith(".html"):
                p = Page()
                p.feed(open(os.path.join(d, f), encoding="utf-8").read())
                s |= {x.strip() for x in p.text if len(x.strip()) >= 14 and not any(u in x for u in UI)}
    return s


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.title = ""
        self._in = []
        self.meta = {}
        self.links = []
        self.canonical = None
        self.imgs = []
        self.heads = []
        self.ids = set()
        self.jsonld = []
        self._buf = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "meta":
            key = a.get("name") or a.get("property")
            if key:
                self.meta[key] = a.get("content", "")
        elif tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href")
        elif tag == "a":
            self.links.append(a.get("href"))
        elif tag == "img":
            self.imgs.append(a)
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.heads.append(int(tag[1]))
        if tag == "script" and a.get("type") == "application/ld+json":
            self._buf = []
        self._in.append(tag)

    def handle_endtag(self, tag):
        if tag == "script" and self._buf is not None:
            self.jsonld.append("".join(self._buf))
            self._buf = None
        if self._in and self._in[-1] == tag:
            self._in.pop()

    def handle_data(self, data):
        cur = self._in[-1] if self._in else ""
        if cur == "title":
            self.title += data
        if self._buf is not None:
            self._buf.append(data)
        elif cur not in ("script", "style"):
            self.text.append(data)


def main(root, final=False):
    errors, warns = [], []
    pages = {}
    for d, _, files in os.walk(root):
        if any(p in d for p in ("node_modules", ".git")):
            continue
        for f in files:
            if f.endswith(".html"):
                p = os.path.join(d, f)
                pg = Page()
                with open(p, encoding="utf-8") as fh:
                    src = fh.read()
                pg.feed(src)
                pg.src = src
                pages[os.path.relpath(p, root).replace(os.sep, "/")] = pg

    if not pages:
        print("HTMLが見つかりません:", root)
        return 1

    titles, descs = defaultdict(list), defaultdict(list)
    old = kata_text()
    for rel, pg in sorted(pages.items()):
        E = lambda m: errors.append(f"{rel}: {m}")
        W = lambda m: warns.append(f"{rel}: {m}")
        if pg.lang != "ja":
            E('<html lang="ja"> がない')
        t = pg.title.strip()
        if not t:
            E("title がない")
        else:
            titles[t].append(rel)
            if len(t) > 40:
                W(f"title が長い（{len(t)}字）")
        desc = pg.meta.get("description", "").strip()
        if not desc:
            E("meta description がない")
        else:
            descs[desc].append(rel)
            if not 50 <= len(desc) <= 140:
                W(f"description の長さ {len(desc)}字（目安80〜120）")
        if "viewport" not in pg.meta:
            E("viewport がない")
        if final and rel not in ("404.html",) and not pg.canonical:
            W("canonical がない")
        for k in ("og:title", "og:description") + (("og:image", "og:url") if final else ()):
            if k not in pg.meta:
                W(f"{k} がない")
        h1 = pg.heads.count(1)
        if h1 != 1:
            E(f"h1 が {h1} 個")
        for a, b in zip(pg.heads, pg.heads[1:]):
            if b > a + 1:
                W(f"見出しの段飛ばし h{a}→h{b}")
                break
        for img in pg.imgs:
            s = img.get("src", "?")
            if "alt" not in img:
                E(f"alt なし: {s}")
            if not (img.get("width") and img.get("height")):
                W(f"width/height なし: {s}")
        for href in pg.links:
            if href is None:
                continue
            if href == "#":
                E('href="#" が残っている')
                continue
            u = urlparse(href)
            if u.scheme or href.startswith(("mailto:", "tel:", "//")):
                continue
            path, frag = unquote(u.path), u.fragment
            if path:
                target = os.path.normpath(os.path.join(os.path.dirname(rel), path))
                if path.endswith("/"):
                    target = os.path.join(target, "index.html")
                full = os.path.join(root, target)
                if not os.path.exists(full):
                    E(f"リンク切れ: {href}")
                    continue
                tp = pages.get(target)
            else:
                tp = pg
            if frag and tp is not None and frag not in tp.ids:
                E(f"ページ内リンク先 #{frag} がない（{href}）")
        for i, js in enumerate(pg.jsonld):
            try:
                data = json.loads(js)
                types = [x.get("@type") for x in (data if isinstance(data, list) else data.get("@graph", [data]))]
                if "JobPosting" in types:
                    jp = next(x for x in (data if isinstance(data, list) else data.get("@graph", [data])) if x.get("@type") == "JobPosting")
                    for k in ("title", "description", "datePosted", "hiringOrganization", "jobLocation", "employmentType"):
                        if k not in jp:
                            E(f"JobPosting に {k} がない")
            except Exception as ex:
                E(f"JSON-LD #{i + 1} が壊れている: {ex}")
        body_text = " ".join(pg.text)
        left = sorted(set(LEFT.findall(pg.src)))
        if left:
            E("型の見本が残っている: " + "、".join(left))
        same = [x.strip() for x in pg.text if x.strip() in old]
        if same:
            E(f"型の文章がそのまま残っている（{len(same)}か所）: " + "／".join(x[:22] for x in same[:6]))
        if final and "noindex" in pg.meta.get("robots", ""):
            E("検索に出ない設定が残っている")
        if final:
            for n in sorted(kata_photos() & {os.path.basename(x) for x in re.findall(r"[\w./-]+\.(?:webp|jpe?g|png)", pg.src)}):
                errors.append(f"{rel}: 型の仮の写真が残っている: {n}")
        if final and "写真は仮" in pg.src:
            E("仮の写真が残っている")
        if not final and "noindex" not in pg.meta.get("robots", ""):
            E("検索に出ない設定（noindex）がない")
        hits = sorted(set(m.group(0) for m in DUMMY.finditer(body_text)))
        if hits:
            (E if final else W)("仮置き・ダミーが残っている: " + "、".join(hits))
        if "GTM-XXXXXXX" in pg.src:
            W("GTM の ID がプレースホルダーのまま（依頼者が入れる）")

    for t, rels in titles.items():
        if len(rels) > 1:
            errors.append(f"title が重複: 「{t}」 {rels}")
    for d, rels in descs.items():
        if len(rels) > 1:
            errors.append(f"description が重複: {rels}")

    ok = (".html", ".css", ".js", ".webp", ".jpg", ".jpeg", ".png", ".avif", ".gif", ".svg", ".ico", ".woff2", ".xml", ".txt", ".mp4", ".webmanifest")
    for d, _, files in os.walk(root):
        for f in files:
            if f != ".DS_Store" and not f.lower().endswith(ok):
                errors.append(f"サイトに要らないファイルが入っている: {os.path.relpath(os.path.join(d, f), root)}")

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.dont_write_bytecode = True
    import proof
    for k in ([] if os.environ.get("GITHUB_ACTIONS") else proof.stale(root)):
        errors.append(f"{k}: 誤字脱字の監査が済んでいない（proof.py と校正担当）")

    for name in ("sitemap.xml",) if final else ():
        if not os.path.exists(os.path.join(root, name)):
            warns.append(f"(サイト全体) {name} がない")

    src = "".join(open(os.path.join(d, f), encoding="utf-8", errors="ignore").read() for d, _, fs in os.walk(root) for f in fs if f.endswith((".html", ".css", ".js")))
    un = [f for d, _, fs in os.walk(root) for f in fs if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif")) and f not in src]
    if un:
        errors.append(f"どこにも使っていない写真が残っている（{len(un)}枚。消す）: " + "、".join(un[:20]))

    for d, _, files in os.walk(root):
        for f in files:
            if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif")):
                p = os.path.join(d, f)
                kb = os.path.getsize(p) / 1024
                if kb > HEAVY_KB:
                    warns.append(f"(画像) {os.path.relpath(p, root)} が {kb:.0f}KB")

    print(f"ページ数: {len(pages)}")
    print(f"\n■ エラー {len(errors)}件")
    for e in errors:
        print("  ✗", e)
    print(f"\n■ 注意 {len(warns)}件")
    for w in warns:
        print("  !", w)
    if not errors:
        print("\nエラーなし ✓")
    return 1 if errors else 0


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1], "--公開前" in sys.argv))
