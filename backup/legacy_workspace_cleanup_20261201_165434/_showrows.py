import json
d=json.load(open('sim/results/e64_v6_closed_loop.json',encoding='utf-8'))
for k in ('kappa1','kappa0'):
    print('===',k)
    for mode in ('B0','B2o','B3','C','C-local'):
        rows=d['results'][k][mode]['rows']
        print(mode)
        for r in rows:
            print('  k%02d psi%6.1f rho%5.1f V=%s hard=%s geo=%s th=%s dep=%s roll=%s' % (r['k'],r['psi'],r['rho'],None if r['V'] is None else round(r['V'],3),r['hard'],None if r['geom_exposed'] is None else round(r['geom_exposed'],2),None if r['theta'] is None else round(r['theta'],1),None if r['depth'] is None else round(r['depth'],1),None if r['roll'] is None else round(r['roll'],1)))
