#!/usr/bin/env python3
"""本番に紙で持っていくもの (contest.md, judge.md, run.py, run_p2.py, run.sh) を 1 冊にまとめるスクリプト。

contest.md と judge.md は Markdown を組版し、ソースはシンタックスハイライト付きで載せる。
ソースは `# ---- P<n>:` マーカーごとに区切り、1 セクションの途中では改ページしない。
PDF 変換ツール (weasyprint / wkhtmltopdf / chrome) が入っていれば PDF まで出力する。
無ければ HTML をブラウザで開き「PDF に印刷」すればよい。

日本語 (CJK) は使用文字だけにサブセット化したフォントを HTML に埋め込むので、
どの変換ツール・ブラウザでも文字化けせず表示される (fonttools が必要)。

依存は uv の一時環境で解決する。先頭に付けて実行:
    uv run --with pygments --with markdown --with fonttools --with weasyprint python tools/build_pdf.py
目次のページ番号と各ページ上端のファイル名まで印刷するには weasyprint を使う。

Usage:
    ... build_pdf.py                # runner.html を生成 (+ 可能なら runner.pdf)
    ... build_pdf.py -o out.html    # 出力先を指定
    ... build_pdf.py --linenos      # 行番号を付ける
    ... build_pdf.py --no-pdf       # HTML のみ生成
    ... build_pdf.py --font PATH    # 埋め込む CJK フォントを指定
"""
import argparse
import base64
import datetime
from html import escape
import io
import os
import re
import shutil
import subprocess
import sys

import markdown
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import BashLexer, PythonLexer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 載せるファイルと順番
FILES = ["contest.md", "judge.md", "run.py", "run_p2.py", "run.sh"]

# 日本語 (CJK) フォント候補 (標準, 太字)。上から順に最初に見つかったものを使う
CJK_FONT_CANDIDATES = [
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
     "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
    ("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
     "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc"),
    ("/mnt/c/Windows/Fonts/YuGothR.ttc", "/mnt/c/Windows/Fonts/YuGothB.ttc"),
    ("/mnt/c/Windows/Fonts/meiryo.ttc", "/mnt/c/Windows/Fonts/meiryob.ttc"),
    ("/mnt/c/Windows/Fonts/msgothic.ttc", None),
]

# ソースを区切るマーカー行 (run.sh / run.py 共通)
MARKER = re.compile(r"[ \t]*# ---- P\d")


def subset_face(path, cps, weight):
    """path のフォントを cps だけにサブセット化して @font-face を返す。失敗したら例外。"""
    from fontTools import subset
    from fontTools.ttLib import TTFont

    kw = {"fontNumber": 0} if path.lower().endswith((".ttc", ".otc")) else {}
    font = TTFont(path, lazy=True, **kw)
    opt = subset.Options()
    # CID フォントの字形番号を詰めると、PDF で日本語が空白になる。
    opt.retain_gids = "CFF " in font and hasattr(font["CFF "].cff.topDictIndex[0], "ROS")
    opt.drop_tables += ["GSUB", "GPOS", "GDEF", "vmtx", "vhea", "meta"]
    opt.recalc_timestamp = False
    sub = subset.Subsetter(options=opt)
    # 日本語の直後の空白は CJK フォントで組まれる。空白の字形が無いと太字で幅 0 になって
    # 詰まり、元の字形はプロポーショナルで狭いので、半角 (0.5em) にして入れておく
    sub.populate(unicodes=[0x20, *cps])
    sub.subset(font)
    cmap = font.getBestCmap()
    if 0x20 in cmap:
        hmtx = font["hmtx"]
        hmtx[cmap[0x20]] = (font["head"].unitsPerEm // 2, hmtx[cmap[0x20]][1])
    # 埋め込み後に不足するコードポイントを確認
    missing = [c for c in cps if c not in cmap]
    buf = io.BytesIO()
    font.flavor = None  # 素の TTF/OTF (どの変換器でも読める)
    font.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    mime, fmt = ("otf", "opentype") if font.sfntVersion == "OTTO" else ("ttf", "truetype")
    if missing:
        sys.stderr.write(
            "警告: %d 文字が %s に無く表示されない可能性があります: %s\n"
            % (len(missing), os.path.basename(path), "".join(map(chr, missing)))
        )
    sys.stderr.write(
        "埋め込みフォント: %s (%d 文字, %d KB)\n"
        % (os.path.basename(path), len(cps), len(b64) * 3 // 4 // 1024)
    )
    return (
        f'@font-face{{font-family:"cjk";font-weight:{weight};'
        f'src:url(data:font/{mime};base64,{b64}) format("{fmt}");}}'
    )


def build_cjk_face(text, font_path=None):
    """text 中の非 ASCII 文字だけにサブセット化した CJK フォントを @font-face として返す。
    太字の書体があれば太字用も埋め込む。見つからない/失敗したら ""。"""
    cps = sorted({ord(c) for c in text if ord(c) > 0x7E})
    if not cps:
        return ""
    cands = [(font_path, None)] if font_path else CJK_FONT_CANDIDATES
    for regular, bold in cands:
        if not (regular and os.path.exists(regular)):
            continue
        try:
            css = subset_face(regular, cps, "normal")
        except Exception as e:  # noqa: 次の候補へ
            sys.stderr.write("フォント埋め込み失敗 (%s): %s\n" % (regular, e))
            continue
        if bold and os.path.exists(bold):
            try:
                css += subset_face(bold, cps, "bold")
            except Exception as e:  # noqa: 太字が無くても標準で代用される
                sys.stderr.write("フォント埋め込み失敗 (%s): %s\n" % (bold, e))
        return css
    return ""


def read_descriptions():
    """README の「## ファイル」の表の説明 (最初の 1 文) を目次に使う。"""
    descriptions = {}
    section = ""
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as fp:
        for line in fp:
            if line.startswith("## "):
                section = line[3:].strip()
            m = re.match(r"\|\s*`([^`]+)`\s*\|(.*)\|", line)
            if m and section == "ファイル":
                desc = m.group(2).strip()
                descriptions[m.group(1)] = desc.split("。")[0]
    return descriptions


def inline_code(text):
    """`...` を <code> にした HTML を返す (目次の説明用)。"""
    parts = escape(text).split("`")
    return "".join(f"<code>{p}</code>" if i % 2 else p for i, p in enumerate(parts))


def code_blocks(code, lexer, linenos):
    """`# ---- P<n>:` マーカーごとに区切ってハイライトする。ファイル冒頭は最初のブロック。"""
    lines = code.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if MARKER.match(line)]
    bounds = sorted({0, *starts, len(lines)})
    for start, end in zip(bounds, bounds[1:]):
        formatter = HtmlFormatter(
            style="friendly", cssclass="hl",
            linenos="inline" if linenos else False, linenostart=start + 1,
        )
        html = highlight("".join(lines[start:end]), lexer, formatter)
        # マーカー行のコメントを目立たせる
        yield html.replace('<span class="c1"># ---- P', '<span class="c1 mk"># ---- P')


def render_markdown(text):
    md = markdown.Markdown(
        extensions=["tables", "fenced_code", "codehilite"],
        extension_configs={"codehilite": {"css_class": "hl", "guess_lang": False}},
    )
    return md.convert(text)


def file_id(name):
    return "f-" + name.replace(".", "-")


def build_html(linenos, embed_font=True, font_path=None):
    hl_css = HtmlFormatter(style="friendly").get_style_defs(".hl")
    descriptions = read_descriptions()
    date = datetime.date.today().isoformat()

    toc, body = [], []
    for name in FILES:
        fid = file_id(name)
        with open(os.path.join(ROOT, name), encoding="utf-8") as fp:
            text = fp.read()
        n_lines = len(text.splitlines())
        desc = inline_code(descriptions.get(name, ""))
        toc.append(
            f'<li><a class="entry" href="#{fid}"><span class="name">{escape(name)}</span>'
            f' {desc} <small>({n_lines} 行)</small></a></li>'
        )
        body.append(f'<section class="file" id="{fid}">')
        body.append(f'<h2 class="path">{escape(name)}</h2>')
        if name.endswith(".md"):
            body.append(f'<div class="md">{render_markdown(text)}</div>')
        else:
            lexer = (BashLexer if name.endswith(".sh") else PythonLexer)(stripnl=False)
            body.extend(code_blocks(text, lexer, linenos))
        body.append("</section>")

    # コード + 見出し等に現れる全文字から CJK フォントをサブセット化して埋め込む
    font_css = ""
    if embed_font:
        font_css = build_cjk_face("".join(body + toc) + TEMPLATE, font_path)

    return TEMPLATE.format(
        hl_css=hl_css,
        font_css=font_css,
        date=date,
        toc="\n".join(toc),
        body="\n".join(body),
    )


def to_pdf(html_path, pdf_path):
    """使えるツールで HTML -> PDF 変換。成功したら True。"""
    # 1) weasyprint (Python)
    try:
        from weasyprint import HTML  # noqa: import 可能なら使う

        HTML(filename=html_path).write_pdf(pdf_path)
        return True
    except Exception:
        pass
    # 2) wkhtmltopdf
    if shutil.which("wkhtmltopdf"):
        r = subprocess.run(
            ["wkhtmltopdf", "--enable-local-file-access", html_path, pdf_path]
        )
        if r.returncode == 0:
            return True
    # 3) Chrome / Chromium headless
    for exe in ("google-chrome", "chromium", "chromium-browser"):
        if shutil.which(exe):
            r = subprocess.run(
                [
                    exe,
                    "--headless",
                    "--no-sandbox",
                    "--disable-gpu",
                    f"--print-to-pdf={pdf_path}",
                    "--no-pdf-header-footer",
                    "file://" + os.path.abspath(html_path),
                ]
            )
            if r.returncode == 0 and os.path.exists(pdf_path):
                return True
    return False


TEMPLATE = """<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<title>ICPC Runner</title>
<style>
{font_css}
@page {{
  size: A4; margin: 12mm 10mm;
  @top-right {{ content: string(file); font: 8pt "DejaVu Sans Mono", monospace; color: #555; }}
  @bottom-center {{ content: counter(page) " / " counter(pages); font: 9pt "DejaVu Sans", sans-serif; }}
}}
body {{
  font-family: "DejaVu Sans", "cjk", "Noto Sans CJK JP", sans-serif;
  font-size: 9pt; line-height: 1.4; color: #111; margin: 0;
}}
code, pre {{ font-family: "DejaVu Sans Mono", "cjk", monospace; }}

/* 1 ページ目上端の目次 */
.toc {{ margin-bottom: 8pt; }}
.toc h1 {{ font-size: 15pt; margin: 0; border-bottom: 2px solid #333; }}
.toc p {{ margin: 2pt 0; color: #444; }}
.toc ul {{ list-style: none; padding: 0; margin: 2pt 0 0; }}
.toc li {{ break-inside: avoid; }}
.toc a {{ text-decoration: none; color: #111; }}
.entry .name {{ display: inline-block; width: 6em; font: bold 9pt "DejaVu Sans Mono", monospace; }}
.entry small {{ color: #555; }}
@media print {{
  .entry::after {{ content: leader(dotted) target-counter(attr(href), page); }}
}}

/* ファイルの見出し。2 つ目以降は改ページしてから始める */
.file + .file {{ break-before: page; }}
h2.path {{
  string-set: file content(text);
  font: bold 11pt "DejaVu Sans Mono", "cjk", monospace;
  margin: 0 0 4pt; padding: 3px 6px;
  background: #222; color: #fff; break-after: avoid;
}}

/* contest.md / judge.md (Markdown) */
.md h1 {{ font-size: 13pt; margin: 6pt 0 4pt; border-bottom: 1px solid #666; }}
.md h2 {{ font-size: 11pt; margin: 9pt 0 3pt; border-left: 4px solid #666; padding-left: 5px; break-after: avoid; }}
.md h3 {{ font-size: 10pt; margin: 6pt 0 2pt; break-after: avoid; }}
.md p, .md ul {{ margin: 3pt 0; }}
.md ul {{ padding-left: 14pt; }}
.md li {{ margin: 1pt 0; }}
.md code {{ font-size: 8pt; background: #f0f0f0; padding: 0 2px; }}
.md .hl code {{ background: none; padding: 0; }}
.md .hl {{ border: 1px solid #ccc; margin: 3pt 0; padding: 2pt 0; }}
.md table {{ border-collapse: collapse; margin: 3pt 0; break-inside: avoid; }}
.md th, .md td {{ border: 1px solid #999; padding: 1pt 4pt; vertical-align: top; text-align: left; }}
.md th {{ background: #eee; }}
.md a {{ color: #111; }}
@media print {{
  .md a[href^="http"]::after {{ content: " <" attr(href) ">"; font-size: 7pt; color: #555; word-break: break-all; }}
}}

/* ソース。P セクションの途中では改ページしない */
pre {{
  margin: 0; padding: 0 6px; font-size: 8pt; line-height: 1.35;
  white-space: pre-wrap; word-break: break-word;
}}
{hl_css}
.hl {{ break-inside: avoid; }}
.file > .hl + .hl {{ border-top: 1px dashed #aaa; padding-top: 1pt; }}
.hl .mk {{ color: #000; font-weight: bold; }}
.hl .linenos {{ color: #999; }}
@media print {{
  .hl {{ background: white; }}
  .hl .c1, .hl .ch {{ color: #555; font-style: normal; }}
  .hl .c1.mk {{ color: #000; }}
}}
</style>
</head>
<body>
<nav class="toc">
  <h1>ICPC ランナー</h1>
  <p>{date} · ソースは <b># ---- P&lt;n&gt;:</b> の区切りごとに、P1 → P5 の順で打つ (コメント行は打たない)。</p>
  <ul>
  {toc}
  </ul>
</nav>
{body}
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-o", "--output", default=os.path.join(ROOT, "runner.html"))
    ap.add_argument("--linenos", action="store_true", help="行番号を付ける")
    ap.add_argument("--no-pdf", action="store_true", help="PDF 変換を試みない")
    ap.add_argument("--font", help="埋め込む CJK フォント(.ttf/.otf/.ttc)のパス")
    ap.add_argument(
        "--no-embed-font", action="store_true", help="CJK フォントを埋め込まない"
    )
    args = ap.parse_args()

    html = build_html(
        args.linenos, embed_font=not args.no_embed_font, font_path=args.font
    )
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(html)
    print(f"wrote {args.output}")

    if args.no_pdf:
        return
    pdf_path = os.path.splitext(args.output)[0] + ".pdf"
    if to_pdf(args.output, pdf_path):
        print(f"wrote {pdf_path}")
    else:
        print(
            "PDF 変換ツールが見つかりませんでした。\n"
            f"  {args.output} をブラウザで開き「PDF に印刷」してください。",
            file=sys.stderr,
        )


if __name__ == "__main__":
    main()
