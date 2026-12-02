from pathlib import Path
t=Path('report/_v4sections/sec4.md').read_text(encoding='utf-8')
print(t[t.find('### 4.3'):])