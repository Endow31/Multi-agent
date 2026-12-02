import json
from pathlib import Path
g=json.loads(Path('sim/results/e51_v5_dx.json').read_text(encoding='utf-8'))
for k,de,dx in [(1.0,30.0,-24),(1.0,0.0,-24),(1.0,70.0,-24)]:
 print('\n',k,de,dx)
 for r in [r for r in g['rows'] if r['port']=='U_mid' and r['delta']==de and r['kappa']==k and r['dx']==dx]:
  f=r['fixed']; print('L',r['L'],'exp',round(r['exposed'],2),'V',None if f['V'] is None else round(f['V'],3),'theta',None if f['theta'] is None else round(f['theta'],1),'ctr',None if f['ctr'] is None else round(f['ctr'],3),'cover',None if f['cover'] is None else round(f['cover'],2),'hard',f['usable_hard'])