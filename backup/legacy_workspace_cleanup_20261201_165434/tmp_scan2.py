from pathlib import Path
import re
D=Path('report/_v4sections')
pat=re.compile(r'(18/48|10/28|12/28|13/28|11/28|e4[0-9]|v4|v3\.1|100% vs 20%|25 步|横移|45%|锁死|κ=0\.25|κ=0\.5|69–74|52\.4|61\.9|88\.9|437|42 状态|16 mm|dx=-16|dx=-24|图 [5-9]|图 10|P_high|P_inplane|P_off58)')
for p in sorted(D.glob('*.md')):
 t=p.read_text(encoding='utf-8'); hits=[]
 for i,l in enumerate(t.splitlines(),1):
  if pat.search(l): hits.append((i,l))
 if hits:
  print('\n===',p.name,len(hits),'===')
  for i,l in hits: print(f'{i}: {l[:300]}')