import json
d=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
for r in d['rows']:
 if r['port']=='U_mid' and r['delta']==0 and r['kappa']==1 and r['L'] in [24,32,40]:
  print({k:r[k] for k in ['L','V','cover','ctr','theta','depth','roll','beta','clearance','usable_hard','tip','axis','exposed']})
