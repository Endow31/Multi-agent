import json
for f in ['e50_v5_grid.json','e51_v5_dx.json','e52_v5_insertion.json','e53_v5_roll.json','e55_v5_closed_loop.json','e55_v5_closed_loop_k0.json','e56_v5_summary.json']:
 d=json.load(open('sim/results/'+f,encoding='utf-8'))
 print('\n',f, list(d.keys()))
 for k,v in d.items():
  if k in ('rows','results'): print(' ',k, type(v).__name__, len(v))
 print(' wall',d.get('wall_sec'))
 if f.startswith('e55'):
  print(' params', {k:d.get(k) for k in ['port','delta','kappa','dx_end','nsteps','Vstar']})
  for m,r in d['results'].items(): print('  ',m, 'succ',round(r['succ'],3),'V',round(r['meanV'],3),'L',r['Lend'],'churn',round(r['churn'],1),'iters',r['qp_iters'],'timing',{k:round(x,3) for k,x in r['timing'].items()})
