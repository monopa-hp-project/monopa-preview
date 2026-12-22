#!/usr/bin/env python3
"""誤字脱字の監査。サイトの日本語を全部抜き出し、機械で分かる誤りを出し、監査が済んだ文章を記録する。

使い方:
  bash 道具/py proof.py <site> --out <全文.txt>   全文を書き出し、機械で見つけた疑いを表示
  bash 道具/py proof.py <site> --done             いまの文章を「監査ずみ」として docs/校正記録.json に残す
check_site.py は、記録のあとで文章が変わったページをエラーにする。--done は、作った本人とは別の
校正の担当（kousei）が全文を読み、指摘を直したあとにだけ付ける。
"""
import hashlib, html, json, os, re, sys

JA = re.compile(r"[ぁ-んァ-ヶ一-龠]")
INLINE = r"</?(?:span|b|strong|small|a|em|i|time|mark|u|sup|sub|output|label)\b[^>]*>"
ATTR = re.compile(r"""\b(alt|placeholder|aria-label|content|title|value|data-[\w-]+)=("[^"]*"|'[^']*')""")
VENDOR = re.compile(r"gsap|scrolltrigger|lenis|\.min\.js", re.I)
CHECKS = [
    (r"[ぁ-んァ-ヶ一-龠](をを|がが|にに|(?<!ま)でで(?![きす])|とと|へへ|もも(?!の)|はは(?![はぁ]))", "助詞が重なっている"),
    (r"(、、|。。|、。|。、|？？|・・)", "句読点が重なっている"),
    (r"[ｦ-ﾟ]", "半角カナ"),
    (r"[ぁ-んァ-ヶ一-龠][,.](?!\w)", "半角の句読点"),
    (r"(ですです|ますます(?!の)|しまします|するする|こととと|ことこと)", "語尾が重なっている"),
    (r"(てにを|をに|をが|がを|にを(?!い)|はを|のを(?=を))", "助詞の並びがおかしい"),
    (r"(見れる|来れる|食べれ|出れる)", "ら抜き言葉"),
    (r"�", "文字化け"),
]
PAIRS = [("か月", "ヶ月"), ("か所", "ヶ所"), ("お問い合わせ", "お問合せ"), ("ください", "下さい"), ("子ども", "子供"),
         ("お申し込み", "お申込み"), ("ホームページ", "ホームぺージ"), ("百分の一", "100分の1"), ("サーバー", "サーバ(?!ー)")]


def html_lines(s):
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    attrs = []
    for k, v in ATTR.findall(s):
        v = html.unescape(v[1:-1])
        if JA.search(v):
            attrs.append(f"[{k}] {v}")
    js = []
    for sc in re.findall(r"<script\b[^>]*>(.*?)</script>", s, flags=re.S):
        js += js_lines(sc)
    b = re.sub(r"<(script|style|svg)\b.*?</\1>", "", s, flags=re.S)
    b = re.sub(r"<(?:br|wbr)[^>]*>", "", b)
    b = re.sub(INLINE, "", b)
    body = [re.sub(r"\s+", " ", html.unescape(x)).strip() for x in re.sub(r"<[^>]+>", "\n", b).split("\n")]
    return [x for x in body if re.search(r"\w", x)], list(dict.fromkeys(attrs)), js


def js_lines(s):
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    s = re.sub(r"(?m)(^|[\s;{}])//.*$", r"\1", s)
    return ["[js] " + x[1:-1] for x in re.findall(r"'[^'\n]*'|\"[^\"\n]*\"|`[^`]*`", s) if JA.search(x)]


def collect(root):
    out = {}
    for d, _, fs in os.walk(root):
        for f in sorted(fs):
            p = os.path.join(d, f)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            if f.endswith(".html"):
                a, b, c = html_lines(open(p, encoding="utf-8").read())
                out[rel] = a + b + c
            elif f.endswith(".js") and not VENDOR.search(f):
                c = js_lines(open(p, encoding="utf-8").read())
                if c:
                    out[rel] = c
    return dict(sorted(out.items()))


def digest(lines):
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()[:16]


def record_path(root):
    return os.path.join(os.path.abspath(root), "..", "docs", "校正記録.json")


def stale(root):
    """監査が済んでいない、または済んだあとに文章が変わったファイル"""
    try:
        done = json.load(open(record_path(root), encoding="utf-8"))["files"]
    except (OSError, ValueError, KeyError):
        done = {}
    return [k for k, v in collect(root).items() if done.get(k) != digest(v)]


def flags(pages):
    hit = []
    groups = {}
    for rel, lines in pages.items():
        for l in lines:
            for rx, why in CHECKS:
                m = re.search(rx, l)
                if m:
                    hit.append(f"{rel}: {why}「{m.group(0)}」 … {l[:60]}")
            for a, b in ("「」", "（）", "『』", "【】", "〔〕"):
                if l.count(a) != l.count(b):
                    hit.append(f"{rel}: かっこが閉じていない {a}{b} … {l[:60]}")
        groups.setdefault(os.path.dirname(rel), []).extend(lines)
    for g, lines in groups.items():
        t = "\n".join(lines)
        for a, b in PAIRS:
            if re.search(a, t) and re.search(b, t):
                hit.append(f"{g or '.'}/: 表記が混ざっている「{a}」と「{b}」")
    return hit


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    root = sys.argv[1]
    pages = collect(root)
    if "--done" in sys.argv:
        import datetime
        p = record_path(root)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        json.dump({"監査した日時": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "files": {k: digest(v) for k, v in pages.items()}},
                  open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"監査ずみとして記録: {len(pages)}ファイル")
        sys.exit(0)
    if "--out" in sys.argv:
        os.makedirs(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("--out") + 1])), exist_ok=True)
        with open(sys.argv[sys.argv.index("--out") + 1], "w", encoding="utf-8") as f:
            for k, v in pages.items():
                f.write(f"\n##### {k}\n" + "\n".join(v) + "\n")
    print(f"{len(pages)}ファイル、{sum(len(''.join(v)) for v in pages.values()):,}字")
    h = flags(pages)
    print(f"機械で見つけた疑い {len(h)}件")
    for x in h:
        print("  ?", x)
    s = stale(root)
    print(f"監査が必要なファイル {len(s)}件", *s, sep="\n  - ")
