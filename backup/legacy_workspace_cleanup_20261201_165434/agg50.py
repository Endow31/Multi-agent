import json,numpy as np
g=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
rows=g['rows']
# aggregate: for each kappa x delta, n hard across 4 ports and 10 L
print('kappa delta  hard/40  ports_with_any')
for k in [0,1]:
 for de in [0,30,70]:
  xs=[r for r in rows if r['kappa']==k and r['delta']==de]
  hard=sum(1 for r in xs if r['usable_hard'])
  ports=sorted({r['port'] for r in xs if r['usable_hard']})
  print(k,de,hard,'/',len(xs),ports)
print()
# first-L per port for each delta at kappa 0 and 1
for k in [0,1]:
 for port in g['ports']:
  print('k',k,port,end=' ')
  for de in [0,30,70]:
   xs=[r for r in rows if r['port']==port and r['kappa']==k and r['delta']==de and r['usable_hard']]
   print('d%d:%s'%(de,min([r['L'] for r in xs]) if xs else '-'),end=' ')
  print()
