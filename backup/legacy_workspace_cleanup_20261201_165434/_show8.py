from pathlib import Path
t=Path("report/_v6sections/sec8.md").read_text(encoding="utf-8")
for i,l in enumerate(t.splitlines(),1):
    if i>=20 and i<=36:
        print(i,l)
