from pathlib import Path
import re
D=Path('report/_v4sections')
pats=['18/48','10/28','12/28','e4[0-9]','v4','v3.1','100% vs 20%','25 步','横移','45%','锁死','κ','kappa','κ=0.25','κ=0.5','69–74','52.4','61.9','88.9','437','42 状态','16 mm','dx=-16','dx=-24','图 5','图 6','图 7','图 8','图 9','图 10']
for p in sorted(D.glob('*.md')):
 t=p.read_text(encoding='utf-8'); lines=t.splitlines(); hits=[]
 for i,l in enumerate(lines,1):
  if any(x in l for x in pats): hits.append((i,l))
 if hits:
  print('\n===',p.name,'hits',len(hits),'===')
  for i,l in hits[:80]: print(f'{i}: {l[:240]}')