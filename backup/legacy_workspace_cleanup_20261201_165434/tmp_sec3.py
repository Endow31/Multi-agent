from pathlib import Path
import re
t=Path('report/_v4sections/sec3.md').read_text(encoding='utf-8')
for i,l in enumerate(t.splitlines(),1):
 if l.startswith('##') or l.startswith('|') or l.startswith('> '): print(f'{i}: {l[:250]}')