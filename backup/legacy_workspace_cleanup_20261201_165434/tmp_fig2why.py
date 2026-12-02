import json
from pathlib import Path
g=json.loads(Path('sim/results/e50_v5_grid.json').read_text(encoding='utf-8'))
for L in [32,40,44]:
 r=next(q for q in g['rows'] if q['port']=='U_mid' and q['delta']==0.0 and q['kappa']==1.0 and q['L']==L)
 print('\nL',L)
 for k in ['V','cover','vis_frac','inc_ok_frac','theta','theta_max','ctr','res_center','depth','standoff','roll','roll_eff','tip','beta']: print(k,r.get(k))