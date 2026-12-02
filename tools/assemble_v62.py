"""Assemble the v6.2 report from clean per-section sources.

The existing v6.1 report is copied to report/_v61_frozen/ once, so the
new build never overwrites it without a way back.
"""
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = os.path.join(ROOT, "report")
V62 = os.path.join(REP, "_v62sections")
V6 = os.path.join(REP, "_v6sections")
V4 = os.path.join(REP, "_v4sections")
OUT = os.path.join(REP, "TRO_report.md")
FROZEN = os.path.join(REP, "_v61_frozen")

ORDER = [
    (V62, "header.md"),
    (V62, "sec0.md"),
    (V62, "sec1.md"),
    (V62, "sec2.md"),
    (V4, "sec3.md"),
    (V62, "sec4.md"),
    (V62, "sec5.md"),
    (V62, "sec6.md"),
    (V62, "sec7.md"),
    (V62, "sec8.md"),
    (V62, "sec9.md"),
    (V62, "sec10.md"),
    (V62, "sec11.md"),
    (V62, "sec12.md"),
    (V62, "sec13.md"),
    (V4, "refs.md"),
    (V62, "appA.md"),
    (V4, "appB.md"),
    (V62, "appC.md"),
]


def freeze_v61():
    os.makedirs(FROZEN, exist_ok=True)
    for name in ("TRO_report.md", "TRO_report.html", "TRO_report.docx"):
        src = os.path.join(REP, name)
        dst = os.path.join(FROZEN, name)
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.copy2(src, dst)


def main():
    freeze_v61()
    parts = []
    for d, name in ORDER:
        p = os.path.join(d, name)
        if not os.path.exists(p):
            raise SystemExit("missing section: " + p)
        parts.append(open(p, encoding="utf-8").read().strip())
    md = "\n\n---\n\n".join(parts) + "\n"
    open(OUT, "w", encoding="utf-8", newline="\n").write(md)
    print("wrote", OUT, len(md), "chars")


if __name__ == "__main__":
    main()
