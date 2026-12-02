import json, numpy as np
from pathlib import Path
from collections import Counter
R=Path('sim/results')
def L(n): return json.loads((R/n).read_text(encoding='utf-8'))
g50=L('e50_v5_grid.json'); g51=L('e51_v5_dx.json'); g52=L('e52_v5_insertion.json'); g53=L('e53_v5_roll.json'); g54=L('e54_v5_bottleneck.json'); g55=L('e55_v5_closed_loop.json'); g55k0=L('e55_v5_closed_loop_k0.json')
print('PORTS', {k:{'pos':[round(x,1) for x in v['pos']],'beta':v['beta'],'az':v['az']} for k,v in g50['ports'].items()})
print('\nGRID')
for k in [0.0,1.0]:
 for de in [0.0,30.0,70.0]:
  s=[r for r in g50['rows'] if r['kappa']==k and r['delta']==de]
  h=[r for r in s if r['usable_hard']]
  print(k,de,len(h),len(s),{p:min([r['L'] for r in h if r['port']==p],default=None) for p in g50['ports']})
print('\nE54 classes by kappa/port')
for k in [0.0,1.0]:
 for p in g50['ports']:
  s=[r for r in g54['rows'] if r['kappa']==k and r['port']==p]
  print(k,p,dict(Counter(r['cls'] for r in s)))
print('\nDX U_mid fixed/reaim')
for k in [0.0,1.0]:
 for de in [0.0,30.0,70.0]:
  for dx in [0,-12,-24,-36]:
   s=[r for r in g51['rows'] if r['port']=='U_mid' and r['kappa']==k and r['delta']==de and r['dx']==dx]
   fh=sum(r['fixed']['usable_hard'] for r in s); rh=sum(r['reaim']['usable_hard'] for r in s)
   fm=np.mean([r['fixed']['V'] or 0 for r in s]); rm=np.mean([r['reaim']['V'] or 0 for r in s])
   print(k,de,dx,fh,len(s),round(fm,3),rh,round(rm,3))
print('\nINS')
for de in [0.0,30.0,70.0]:
 for k in [0.0,1.0]:
  s=[r for r in g52['rows'] if r['port']=='U_mid' and r['delta']==de and r['kappa']==k and r['plausible']]
  if s:
   print(de,k,len(s),'dtheta %.1f'% (max(r['theta'] for r in s)-min(r['theta'] for r in s)), 'depth',round(min(r['depth'] for r in s),1),round(max(r['depth'] for r in s),1),'V',round(min(r['V'] for r in s),3),round(max(r['V'] for r in s),3))
print('\nROLL')
for de in [0.0,30.0,70.0]:
 for tag in ['aim_der','aim_raw','up_der','up_raw']:
  s=[r[tag] for r in g53['rows'] if r['delta']==de and r[tag]]
  if s:
   print(de,tag,len(s),round(np.mean([q['V'] for q in s]),3),round(np.median([abs(q['inplane']) for q in s]),1),round(np.mean([q['hard'] for q in s]),3))
print('\nCLOSED')
for name,d in [('k1',g55),('k0',g55k0)]:
 for m,q in d['results'].items():
  print(name,m,round(100*q['succ'],1),round(q['meanV'],3),round(q['Lend'],1),round(q['churn'],1),round(1000*q['timing']['grad']/q['timing']['n'],2),round(1000*q['timing']['qp']/q['timing']['n'],2),round(1000*q['timing']['verify']/q['timing']['n'],2),q['qp_iters'])