"""Markdown -> DOCX（带图片与表格）。"""
import re, os, sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)

from docx_writer import convert
from math_to_text import md_preprocess


def main():
    md = open(os.path.join(ROOT, "report/TRO_report.md"), encoding="utf-8").read()
    blocks = []

    def stash(m):
        blocks.append(m.group(0))
        return "\x00C%d\x00" % (len(blocks) - 1)

    md = re.sub(r"```.*?```", stash, md, flags=re.S)
    md = re.sub(r"`[^`\n]+`", stash, md)
    md = md_preprocess(md)
    for i, b in enumerate(blocks):
        md = md.replace("\x00C%d\x00" % i, b)

    tmp_md = os.path.join(ROOT, "report/_docx_input.md")
    open(tmp_md, "w", encoding="utf-8").write(md)
    out = os.path.join(ROOT, "report/TRO_report.docx")
    doc = convert(tmp_md, out, width_px=620)
    print("docx images", doc.nimg)


if __name__ == "__main__":
    main()
