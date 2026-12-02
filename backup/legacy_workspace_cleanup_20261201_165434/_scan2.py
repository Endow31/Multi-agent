from pathlib import Path
for p in Path("report/_v6sections").glob("*.md"):
    t=p.read_text(encoding="utf-8")
    for i,l in enumerate(t.splitlines(),1):
        if "\\\\" in l:
            print(p.name,i,repr(l))
