import json
g=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
for r in g['rows']:
  if r['port']=='U_mid' and r['delta']==30 and r['kappa']==0 and r['L'] in (0,8,16,24,32,40,44):
    print('L',r['L'],'exposed',round(r['exposed'],2),'gap',round(r['gap_min'],1),'V',r['V'],'theta',r['theta'],'depth',r['depth'])
