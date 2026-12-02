import json,numpy as np
g=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
for k in [0.0,1.0]:
 for de in [0.0,30.0,70.0]:
  for L in [0,8,16,20]:
   s=[r for r in g['rows'] if r['kappa']==k and r['delta']==de and r['L']==L and r['port']=='U_mid'][0]
   print(k,de,L,'V',s['V'],'hard',s['usable_hard'],'exposed',round(s['exposed'],3),'sep',round(s['sep_frac'],3),'depth',s['depth'])