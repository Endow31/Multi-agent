import re
from pathlib import Path
for name in ["sec0.md","sec1.md","sec2.md","sec4.md","sec5.md","sec6.md","sec7.md","sec8.md","sec10.md","header.md"]:
    t=Path("report/_v6sections",name).read_text(encoding="utf-8")
    if t.startswith("\ufeff"):
        print("BOM",name)
        t=t.lstrip("\ufeff")
    print("==",name)
    for m in re.finditer(r"(?m)^(#{1,4}) (.+)$",t):
        print(" ",m.group(1),m.group(2))
