import json, collections
b=json.load(open('sim/results/e54_v5_bottleneck.json',encoding='utf-8'))['rows']
for k in [0.0,1.0]:
 print('K',k)
 c=collections.Counter(r['cls'] for r in b if r['kappa']==k)
 print(c)
 for de in [0,30,70]:
  print(' d',de,collections.Counter(r['cls'] for r in b if r['kappa']==k and r['delta']==de))
