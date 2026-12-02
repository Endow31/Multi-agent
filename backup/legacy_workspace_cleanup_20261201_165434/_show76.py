from pathlib import Path
p=Path("report/_v6sections/sec7.md")
t=p.read_text(encoding="utf-8")
s=t.index("### 7.6")
e=t.index("### 7.7")
print(t[s:e])
