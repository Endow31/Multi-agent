import json
d=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
for k in [0,1]:
 print('kappa',k)
 for r in d['rows']:
  if r['kappa']==k and r['L'] in [8,16,24,32,44]:
   print(r['port'],r['delta'],'L',r['L'],'exp',round(r['exposed'],2),'V',None if r['V'] is None else round(r['V'],2),'hard',r['usable_hard'])
