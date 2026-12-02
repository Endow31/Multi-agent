# -*- coding: utf-8 -*-
from pathlib import Path
for name in ["report/_v6sections/sec6.md", "README.md"]:
    p = Path(name)
    t = p.read_text(encoding="utf-8")
    n = t.count("19.03")
    t = t.replace("19.03", "19.04")
    p.write_text(t, encoding="utf-8", newline="\n")
    print(name, "replaced", n)
