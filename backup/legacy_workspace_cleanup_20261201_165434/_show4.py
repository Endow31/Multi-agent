from pathlib import Path
t=Path("report/_v6sections/sec4.md").read_text(encoding="utf-8")
for i,l in enumerate(t.splitlines(),1):
    if i>=34:
        print(i,l)
