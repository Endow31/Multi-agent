# -*- coding: utf-8 -*-
"""Build the v5 report from clean per-section sources.

This is intentionally a small assembler, not a narrative generator: every
section is a UTF-8 Markdown file that can be reviewed on its own.  The only
ordering rule is the reading order of the paper.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = os.path.join(ROOT, "report")
V5 = os.path.join(REP, "_v5sections")
V4 = os.path.join(REP, "_v4sections")
OUT = os.path.join(REP, "TRO_report.md")

ORDER = [
    (V5, "header.md"),
    (V5, "sec0.md"),
    (V4, "sec1.md"),
    (V5, "sec2.md"),
    (V4, "sec3.md"),
    (V5, "sec4.md"),
    (V5, "sec5.md"),
    (V5, "sec6.md"),
    (V5, "sec7.md"),
    (V5, "sec8.md"),
    (V5, "sec9.md"),
    (V5, "sec10.md"),
    (V4, "sec11.md"),
    (V5, "sec12.md"),
    (V5, "sec13.md"),
    (V4, "refs.md"),
    (V5, "appA.md"),
    (V4, "appB.md"),
    (V5, "appC.md"),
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