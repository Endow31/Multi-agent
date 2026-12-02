import json, numpy as np
for f in ['e55_v5_closed_loop.json','e55_v5_closed_loop_k0.json']:
 d=json.load(open('sim/results/'+f,encoding='utf-8'))
 print('\n',f,'kappa',d['kappa'],'wall',round(d['wall_sec'],1))
 for m,r in d['results'].items():
  t=r['timing']; n=max(t['n'],1)
  print('%-8s succ %.2f V %.3f Lend %.1f churn %.1f iters %d | grad %.1f ms qp %.1f ms verify %.1f ms per step'%(m,r['succ'],r['meanV'],r['Lend'],r['churn'],r['qp_iters'],1000*t['grad']/n,1000*t['qp']/n,1000*t['verify']/n))
