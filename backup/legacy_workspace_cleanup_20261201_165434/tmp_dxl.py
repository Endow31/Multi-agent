import json
from pathlib import Path
g=json.loads(Path('sim/results/e51_v5_dx.json').read_text(encoding='utf-8'))
for de in [0.0,30.0,70.0]:
 print('\nDELTA',de)
 for k in [0.0,1.0]:
  for dx in [0,-12,-24,-36]:
   s=[r for r in g['rows'] if r['port']=='U_mid' and r['delta']==de and r['kappa']==k and r['dx']==dx]
   fr=[r['fixed'] for r in s if r['fixed']['usable_hard']]
   print('k',k,'dx',dx,'fixed hard L', [r['L'] for r in s if r['fixed']['usable_hard']], 'reaim hard L',[r['L'] for r in s if r['reaim']['usable_hard']])