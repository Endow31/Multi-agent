import json
g=json.load(open('sim/results/e60_v6_grid.json',encoding='utf-8'))
r=[x for x in g['rows'] if x['port']=='U_mid' and x['delta']==30 and x['kappa']==1 and x['psi']==80 and x['rho']==16][0]
for k,v in r.items():
    print(k,v)
