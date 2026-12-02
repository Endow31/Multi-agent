import json
g=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
r=next(x for x in g['rows'] if x['port']=='U_left' and x['delta']==30.0 and x['kappa']==1.0 and x['L']==24.0)
print('U_left L24:',{k:r[k] for k in ['theta','alpha','beta','V','depth','tip']})