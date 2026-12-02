import json
r=json.load(open('sim/results/e53_v5_roll.json',encoding='utf-8'))['rows']
for q in r:
 if q['delta']==0 and q['port']=='U_mid' and q['kappa']==0 and q['L']==24:
  print(json.dumps(q,indent=1)[:1500])
