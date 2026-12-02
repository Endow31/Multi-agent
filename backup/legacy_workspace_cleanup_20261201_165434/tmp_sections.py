from pathlib import Path
import re
d=Path('report/_v4sections')
for p in sorted(d.glob('*.md')):
 t=p.read_text(encoding='utf-8')
 print(p.name, 'lines',len(t.splitlines()),'chars',len(t),'imgs',re.findall(r'!\[[^\]]*\]\(([^)]+)\)',t),'heads',re.findall(r'^## .*',t,re.M))