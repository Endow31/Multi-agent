"""Markdown -> 自包含 HTML（图片 base64、公式转 HTML/CSS）。"""
import base64, os, re, sys, html as H
import markdown_it

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from math_to_html import mathjaxify

md_text = open(os.path.join(ROOT, "report/TRO_report.md"), encoding="utf-8").read()

def img_to_b64(m):
    alt, path = m.group(1), m.group(2)
    full = os.path.normpath(os.path.join(ROOT, "report", path))
    if not os.path.exists(full):
        return f'<p><em>[missing figure: {path}]</em></p>'
    b = base64.b64encode(open(full, "rb").read()).decode()
    ext = os.path.splitext(full)[1].lstrip(".").lower()
    mime = "image/jpeg" if ext in ("jpg","jpeg") else "image/png"
    return (f'<figure><img alt="{alt}" src="data:{mime};base64,{b}"/>'
            f'<figcaption>{alt}</figcaption></figure>')

# 1) protect code blocks/fences from math substitution
blocks = []
def stash(m):
    blocks.append(m.group(0))
    return f"\x00BLOCK{len(blocks)-1}\x00"
md_text = re.sub(r"```.*?```", stash, md_text, flags=re.S)
md_text = re.sub(r"`[^`\n]+`", stash, md_text)

md_text = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', img_to_b64, md_text)
md_text = mathjaxify(md_text)

for i, b in enumerate(blocks):
    md_text = md_text.replace(f"\x00BLOCK{i}\x00", b)

mdi = markdown_it.MarkdownIt("commonmark", {"html": True}).enable("table").enable("strikethrough")
body = mdi.render(md_text)

CSS = """
:root{--ink:#1a202c;--sub:#4a5568;--line:#e2e8f0;--accent:#2e5c8a;--bg:#fbfaf7;}
*{box-sizing:border-box;}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:"Microsoft YaHei","Noto Sans SC","Segoe UI",system-ui,sans-serif;
  line-height:1.85;font-size:16px;}
.wrap{max-width:1000px;margin:0 auto;padding:56px 46px 96px;background:#fff;
  box-shadow:0 0 0 1px var(--line);}
h1{font-size:1.92em;line-height:1.35;margin:0 0 .5em;letter-spacing:-.01em;
  border-bottom:3px solid var(--accent);padding-bottom:.45em;}
h2{font-size:1.40em;margin:2.6em 0 .8em;padding-left:.55em;border-left:5px solid var(--accent);
  line-height:1.4;}
h3{font-size:1.12em;margin:1.9em 0 .6em;color:#243b53;}
h4{font-size:1.0em;margin:1.5em 0 .5em;color:#334e68;}
p{margin:.78em 0;}
ul,ol{margin:.7em 0;padding-left:1.7em;}
li{margin:.3em 0;}
blockquote{margin:1.3em 0;padding:.75em 1.1em;background:#f0f6fb;
  border-left:4px solid #7aa8cc;color:#243b53;}
blockquote p{margin:.35em 0;}
table{border-collapse:collapse;width:100%;margin:1.3em 0;font-size:.9em;
  display:block;overflow-x:auto;}
th,td{border:1px solid var(--line);padding:.5em .7em;text-align:left;vertical-align:top;}
th{background:#eef3f8;font-weight:600;}
tr:nth-child(even) td{background:#fafbfc;}
code{background:#eef1f4;padding:.12em .38em;border-radius:4px;font-size:.88em;
  font-family:"Cascadia Code",Consolas,monospace;}
pre{background:#1f2933;color:#e6edf3;padding:1.05em 1.2em;border-radius:8px;
  overflow-x:auto;line-height:1.55;font-size:.84em;}
pre code{background:none;color:inherit;padding:0;}
figure{margin:1.7em 0;text-align:center;}
figure img{max-width:100%;height:auto;border:1px solid var(--line);border-radius:6px;background:#fff;}
figcaption{margin-top:.55em;font-size:.86em;color:var(--sub);}
hr{border:none;border-top:1px solid var(--line);margin:2.4em 0;}
a{color:#2b6cb0;}
strong{color:#1a202c;}
/* math */
.math-inline{white-space:nowrap;font-family:"Cambria Math","Times New Roman",serif;font-size:1.04em;}
.math-display{margin:1.1em 0;padding:.85em 1em;text-align:center;overflow-x:auto;
  background:#fcfcfd;border-left:3px solid #c9d6e3;
  font-family:"Cambria Math","Times New Roman",serif;font-size:1.06em;line-height:1.95;}
.frac{display:inline-flex;flex-direction:column;vertical-align:middle;margin:0 .18em;
  text-align:center;font-size:.94em;line-height:1.18;}
.frac>.num{border-bottom:1px solid currentColor;padding:0 .3em;}
.frac>.den{padding:0 .3em;}
.mfn{font-style:normal;}
.mtxt{font-family:"Microsoft YaHei",sans-serif;font-size:.95em;}
.mrm{font-style:normal;}
.mbf{font-weight:700;}
.mcal{font-family:"Cambria Math",serif;font-style:italic;}
.mbb{font-family:"Cambria Math",serif;font-weight:600;}
.macc{position:relative;}
.malign{display:inline-block;text-align:left;line-height:2.0;}
.mamp{display:inline-block;width:1.6em;}
@media print{body{background:#fff;font-size:11pt;}
  .wrap{box-shadow:none;max-width:none;padding:0;}
  h2{page-break-after:avoid;} figure{page-break-inside:avoid;}
  table{font-size:9pt;} .math-display{page-break-inside:avoid;}}
@media (max-width:700px){.wrap{padding:28px 18px;}}
"""

html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>面向 T-RO 的软组织牵拉 + 持镜双臂协同暴露研究报告</title>
<style>{CSS}</style></head>
<body><div class="wrap">{body}</div></body></html>"""

open(os.path.join(ROOT, "report/TRO_report.html"),"w",encoding="utf-8").write(html)
print("html bytes", len(html.encode()))
print("figures embedded", html.count("data:image/png;base64"))
print("display math", html.count('class="math-display"'), "inline", html.count('class="math-inline"'))
print("leftover $$", html.count("$$"), "leftover \\\\frac", html.count("\\\\frac"))
