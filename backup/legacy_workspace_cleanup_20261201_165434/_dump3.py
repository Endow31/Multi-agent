from pathlib import Path
t=Path("report/_v6sections/sec7.md").read_text(encoding="utf-8")
start=t.index("### 7.6")
end=t.index("### 7.8")
Path("_sec7mid.txt").write_text(t[start:end],encoding="utf-8")
print(t[start:end])
