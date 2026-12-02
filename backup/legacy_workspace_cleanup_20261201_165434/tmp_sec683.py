from pathlib import Path
t=Path('report/_v4sections/sec6.md').read_text(encoding='utf-8')
for h in ['### 6.8.2','### 6.8.3']:
 i=t.find(h); print(t[i:i+3000])