import json
g=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
for k in [0.0,1.0]:
 for de in [0.0,30.0,70.0]:
  vals=[]
  for L in g['L']:
   s=[r for r in g['rows'] if r['kappa']==k and r['delta']==de and r['L']==L and r['port']=='U_mid']
   if s and s[0]['V'] is not None: vals.append((L,round(s[0]['V'],2),s[0]['usable_hard'],round(s[0]['depth'],0) if s[0]['depth'] else None))
  print(k,de,vals)