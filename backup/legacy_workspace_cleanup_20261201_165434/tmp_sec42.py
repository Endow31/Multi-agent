from pathlib import Path
t=Path('report/_v4sections/sec4.md').read_text(encoding='utf-8')
i=t.find('### 4.2'); j=t.find('### 4.3')
print(t[i:j])