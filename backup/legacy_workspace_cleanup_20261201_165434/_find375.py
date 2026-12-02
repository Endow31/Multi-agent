from pathlib import Path
for p in Path("sim").glob("*.py"):
    t=p.read_text(encoding="utf-8")
    if "37.5" in t:
        for i,l in enumerate(t.splitlines(),1):
            if "37.5" in l: print(p.name,i,l)
