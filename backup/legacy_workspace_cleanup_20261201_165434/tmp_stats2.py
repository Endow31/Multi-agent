import json
from pathlib import Path
R=Path('sim/results')
g50=json.loads((R/'e50_v5_grid.json').read_text(encoding='utf-8'))
g51=json.loads((R/'e51_v5_dx.json').read_text(encoding='utf-8'))
g52=json.loads((R/'e52_v5_insertion.json').read_text(encoding='utf-8'))
g54=json.loads((R/'e54_v5_bottleneck.json').read_text(encoding='utf-8'))
for k in [0.0,1.0]:
 for de in [0.0,30.0,70.0]:
  s=[r for r in g50['rows'] if r['kappa']==k and r['delta']==de]
  hard=[r for r in s if r['usable_hard']]
  ok=[r for r in s if r['V'] is not None]
  print('k=%.0f de=%.0f hard %d/%d pose %d Vmed %.3f theta %.1f..%.1f depth %.0f..%.0f' % (k,de,len(hard),len(s),len(ok),
    sorted([r['V'] for r in ok])[len(ok)//2] if ok else -1,
    min([r['theta'] for r in ok]) if ok else -1,
    max([r['theta'] for r in ok]) if ok else -1,
    min([r['depth'] for r in ok]) if ok else -1,
    max([r['depth'] for r in ok]) if ok else -1))
print('--- per port ---')
for k in [0.0,1.0]:
 for de in [0.0,30.0,70.0]:
  for p in g50['ports']:
   s=[r for r in g50['rows'] if r['kappa']==k and r['delta']==de and r['port']==p]
   print('PORT k=%.0f de=%.0f %s %d/%d firstL %s' % (k,de,p,sum(r['usable_hard'] for r in s),len(s),min([r['L'] for r in s if r['usable_hard']],default=None)))
print('--- dx ---')
for k in [0.0,1.0]:
 for de in [0.0,30.0,70.0]:
  for dx in [0,-12,-24,-36]:
   s=[r for r in g51['rows'] if r['kappa']==k and r['delta']==de and r['dx']==dx]
   print('DX k=%.0f de=%.0f dx=%d fixed %d/%d reaim %d/%d' % (k,de,dx,sum(r['fixed']['usable_hard'] for r in s),len(s),sum(r['reaim']['usable_hard'] for r in s),len(s)))
print('--- e54 classes ---')
from collections import Counter
for k in [0.0,1.0]:
 print('K',k,Counter(r['cls'] for r in g54['rows'] if r['kappa']==k))
 print('by port')
 for p in g50['ports']:
  print(p,Counter(r['cls'] for r in g54['rows'] if r['kappa']==k and r['port']==p))
print('--- e52 group ranges plausible ---')
for p in g52['ports']:
 for de in [0.0,30.0,70.0]:
  for k in [0.0,1.0]:
   s=[r for r in g52['rows'] if r['port']==p and r['delta']==de and r['kappa']==k and r['plausible']]
   if s:
    print(p,de,k,'n',len(s),'ds',sorted(set(r['ds'] for r in s)),'dtheta',round(max(r['theta'] for r in s)-min(r['theta'] for r in s),2),'depth',round(min(r['depth'] for r in s),1),round(max(r['depth'] for r in s),1),'V',round(max(r['V'] for r in s),3))