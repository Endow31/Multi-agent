# -*- coding: utf-8 -*-
from pathlib import Path
import re
t = Path("report/TRO_report.md").read_text(encoding="utf-8")
for m in re.finditer(r"图\s*([0-9]+)", t):
    n = int(m.group(1))
    if n > 7:
        line = t[:m.start()].count("\n") + 1
        print("SUSPECT", line, t[m.start()-40:m.start()+40].replace("\n"," "))
print("done")
