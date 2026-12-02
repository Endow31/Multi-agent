from pathlib import Path
p=Path('report/_v4sections')/'sec1.md'
if not p.exists(): p=next(Path('report/_v4sections').glob('*1.md'))
print(p)
print(p.read_text(encoding='utf-8'))