import json, collections, math
p='sim/results/e50_v5_grid.json'
d=json.load(open(p,encoding='utf-8'))
rows=d['rows']
print('rows',len(rows),'wall',d['wall_sec'])
print('ports',d['ports'])
for port in d['ports']:
  for k in [0,0.5,1.0]:
    sub=[r for r in rows if r['port']==port and r['kappa']==k]
    betas=[r['beta'] for r in sub if r['beta'] is not None]
    print(port,k,'n',len(sub),'betas',([round(min(betas),1),round(max(betas),1)] if betas else None))
print('\ninvalid beta or range issues:')
for r in rows:
  if r['beta'] is not None and not (20-1e-6 <= r['beta'] <= 35+1e-6):
    print(r['port'],r['delta'],r['kappa'],r['L'],round(r['beta'],2),round(r['V'] or -1,3),round(r['ctr'] or -1,3))
print('\nL=8 rows:')
for r in rows:
  if r['L']==8:
    print(r['port'],r['delta'],r['kappa'],'exp',round(r['exposed'],3),'gap',round(r['gap_min'],2),'V',None if r['V'] is None else round(r['V'],3),'vis',None if r['visible'] is None else round(r['visible'],3),'th',None if r['theta'] is None else round(r['theta'],1),'beta',None if r['beta'] is None else round(r['beta'],1),'clear',None if r['clearance'] is None else round(r['clearance'],2))
