import json, numpy as np
d=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
for port in d['ports']:
 for k in [0,1]:
  print('\n',port,k)
  for de in [0,30,70]:
   xs=[r for r in d['rows'] if r['port']==port and r['kappa']==k and r['delta']==de]
   vs=[r['V'] if r['V'] is not None else 0 for r in xs]
   ok=[r['L'] for r in xs if r['V'] is not None and r['V']>=0.9]
   bs=[r['beta'] for r in xs if r['beta'] is not None]
   print(' d',de,'n',sum(1 for v in vs if v>=.9),'first',ok[0] if ok else None,'Vmax',round(max(vs),3),'beta',None if not bs else (round(min(bs),1),round(max(bs),1)))
