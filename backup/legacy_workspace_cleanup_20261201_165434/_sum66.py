import json
from collections import Counter,defaultdict
d=json.load(open('sim/results/e66_v6_nopose_diag.json',encoding='utf-8'))
rows=d['rows']
print('first failure counts')
for k in (0.0,1.0):
 print(' kappa',k)
 for de in (0.0,30.0,70.0):
  sel=[r for r in rows if r['kappa']==k and r['delta']==de]
  c=Counter(r['first_failure'] for r in sel)
  print('  delta',de,dict(c))
print('by port kappa1 delta30')
for pn in d['ports']:
 sel=[r for r in rows if r['port']==pn and r['kappa']==1.0 and r['delta']==30.0]
 print(pn,Counter(r['first_failure'] for r in sel))
 print('  exposed',sum(r['exposed']>=0.9 for r in sel),'hard',sum((r['best'] or {}).get('hard',False) for r in sel))
 for r in sel:
  if r['exposed']>=0.9:
   b=r['best'] or {}
   print('   psi %.0f rho %.0f V %.2f th %.1f cov %.2f beta %.1f ff %s hard %s' % (r['psi'],r['rho'],b.get('V',-1),b.get('theta') or -1,b.get('cover',-1),b.get('beta',-1),r['first_failure'],b.get('hard')))
