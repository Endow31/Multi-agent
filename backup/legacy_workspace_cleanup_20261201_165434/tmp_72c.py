import json,numpy as np
g=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
for k in [0.0,1.0]:
 for L in [0,8,16,20]:
  s=[r for r in g['rows'] if r['kappa']==k and r['delta']==0.0 and r['L']==L]
  print('k',k,'L',L,'sep',sorted(set(round(r['sep_frac'],3) for r in s)),'expo',sorted(set(round(r['exposed'],3) for r in s)))