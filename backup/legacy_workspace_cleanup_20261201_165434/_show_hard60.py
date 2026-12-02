import json
d=json.load(open('sim/results/e60_v6_grid.json',encoding='utf-8'))
for r in d['rows']:
    if r['port']=='U_mid' and r['delta']==30.0 and r['kappa']==1.0 and r['usable_hard']:
        print('psi %.1f rho %.1f V %.3f th %.1f beta %.1f roll %.1f s %.1f ctr %.3f cover %.2f' % (r['psi'],r['rho'],r['V'],r['theta'],r['beta'],r['roll'],r.get('s',-1),r['ctr'],r['cover']))
