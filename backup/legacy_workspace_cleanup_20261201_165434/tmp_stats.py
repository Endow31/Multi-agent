import json
from pathlib import Path
R=Path('sim/results')
g50=json.loads((R/'e50_v5_grid.json').read_text(encoding='utf-8'))
g51=json.loads((R/'e51_v5_dx.json').read_text(encoding='utf-8'))
g52=json.loads((R/'e52_v5_insertion.json').read_text(encoding='utf-8'))
g53=json.loads((R/'e53_v5_roll.json').read_text(encoding='utf-8'))
g54=json.loads((R/'e54_v5_bottleneck.json').read_text(encoding='utf-8'))
print('G50 L',g50['L'],'ports',list(g50['ports'].keys()),'kappa',g50['kappas'],'deltas',g50['deltas'])
print('G51 dx',g51['dx'],'L',g51['L'])
print('G52 ports',g52['ports'],'ds',g52['ds'],'L',g52['L'])
print('G53 rows',len(g53['rows']))
print('G54 rows',len(g54['rows']))
# classify e54
from collections import Counter
for k in [0.0,1.0]:
 print('K',k,Counter(r['cls'] for r in g54['rows'] if r['kappa']==k))
for k in [0.0,1.0]:
 for de in [0.0,30.0,70.0]:
  s=[r for r in g50['rows'] if r['kappa']==k and r['delta']==de]
  hard=[r for r in s if r['usable_hard']]
  ok=[r for r in s if r['V'] is not None]
  print('k%,.0f d%02.0f hard %d/%d pose %d Vmed %.3f theta %.1f-%s depth %.0f-%s'% (k,de,len(hard),len(s),len(ok),
    sorted([r['V'] for r in ok])[len(ok)//2] if ok else -1,
    min([r['theta'] for r in ok]) if ok else -1,
    max([r['theta'] for r in ok]) if ok else None,
    min([r['depth'] for r in ok]) if ok else -1,
    max([r['depth'] for r in ok]) if ok else None))
# per port hard
for k in [0.0,1.0]:
 for de in [0.0,30.0,70.0]:
  for p in g50['ports']:
   s=[r for r in g50['rows'] if r['kappa']==k and r['delta']==de and r['port']==p]
   print('PORT',k,de,p,sum(r['usable_hard'] for r in s),'/',len(s),'firstL',min([r['L'] for r in s if r['usable_hard']],default=None))
# e51 dx hard
for k in [0.0,1.0]:
 for de in [0.0,30.0,70.0]:
  for dx in [0,-12,-24,-36]:
   s=[r for r in g51['rows'] if r['kappa']==k and r['delta']==de and r['dx']==dx]
   print('DX',k,de,dx,sum(r['fixed']['usable_hard'] for r in s),'/',len(s),sum(r['reaim']['usable_hard'] for r in s),'/',len(s))