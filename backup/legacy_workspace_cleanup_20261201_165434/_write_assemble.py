from pathlib import Path

assemble = r'''# -*- coding: utf-8 -*-
"""Build the v6 report from clean per-section sources."""
import io, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = os.path.join(ROOT, "report")
V6 = os.path.join(REP, "_v6sections")
V4 = os.path.join(REP, "_v4sections")
OUT = os.path.join(REP, "TRO_report.md")

ORDER = [
    (V6, "header.md"),
    (V6, "sec0.md"),
    (V6, "sec1.md"),
    (V6, "sec2.md"),
    (V4, "sec3.md"),
    (V6, "sec4.md"),
    (V6, "sec5.md"),
    (V6, "sec6.md"),
    (V6, "sec7.md"),
    (V6, "sec8.md"),
    (V6, "sec9.md"),
    (V6, "sec10.md"),
    (V6, "sec11.md"),
    (V6, "sec12.md"),
    (V6, "sec13.md"),
    (V4, "refs.md"),
    (V6, "appA.md"),
    (V4, "appB.md"),
    (V6, "appC.md"),
]


def main():
    parts = []
    for d, name in ORDER:
        p = os.path.join(d, name)
        if not os.path.exists(p):
            raise SystemExit("missing section: " + p)
        parts.append(io.open(p, encoding="utf-8").read().strip())
    md = "\n\n---\n\n".join(parts) + "\n"
    io.open(OUT, "w", encoding="utf-8", newline="\n").write(md)
    print("wrote", OUT, len(md), "chars")


if __name__ == "__main__":
    main()
'''
Path("tools/assemble_v6.py").write_text(assemble, encoding="utf-8", newline="\n")
print("wrote tools/assemble_v6.py")
