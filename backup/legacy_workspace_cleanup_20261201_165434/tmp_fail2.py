import json
from pathlib import Path
g=json.loads(Path('sim/results/e51_v5_dx.json').read_text(encoding='utf-8'))
for k in [0.0,1.0]:
 for de in [0.0,30.0,70.0]:
  for dx in [0,-12,-24,-36]:
   s=[r for r in g['rows'] if r['port']=='U_mid' and r['delta']==de and r['kappa']==k and r['dx']==dx]
   nn=sum(r['fixed']['V'] is None for r in s); z=sum((r['fixed']['V'] is not None and r['fixed']['V']<1e-9) for r in s)
   h=sum(r['fixed']['usable_hard'] for r in s); exp=sum(r['exposed']>=0.99 for r in s)
   print('k',k,'de',de,'dx',dx,'none',nn,'V0',z,'hard',h,'exposed>=.99',exp)