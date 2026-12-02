from pathlib import Path
p=Path('report/_v4sections/sec7.md'); t=p.read_text(encoding='utf-8')
print(t[t.find('### 7.4'):t.find('### 7.8')])