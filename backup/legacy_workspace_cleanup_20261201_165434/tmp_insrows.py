import json
from pathlib import Path
g=json.loads(Path('sim/results/e52_v5_insertion.json').read_text(encoding='utf-8'))
for p in ['U_mid','U_left']:
 print('\nPORT',p)
 for de in [0.0,30.0,70.0]:
  for k in [0.0,1.0]:
   s=sorted([r for r in g['rows'] if r['port']==p and r['delta']==de and r['kappa']==k and r['plausible']],key=lambda r:r['ds'])
   if not s: continue
   print('d',de,'k',k)
   for r in s: print(' ',r['ds'],'theta %.1f V %.3f depth %.1f L %d'%(r['theta'],r['V'],r['depth'],r['L']))