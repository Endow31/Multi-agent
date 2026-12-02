import json
g=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
for k in [0.0,1.0]:
 for de in [0.0,30.0,70.0]:
  for L in [8,16,20,24,28,32]:
   s=[r for r in g['rows'] if r['kappa']==k and r['delta']==de and r['L']==L and r['port']=='U_mid'][0]
   if s['V'] is not None or L in [8,16,20]:
    print('k',k,'d',de,'L',L,'V',None if s['V'] is None else round(s['V'],3),'hard',s['usable_hard'],'theta',None if s['theta'] is None else round(s['theta'],1),'depth',None if s['depth'] is None else round(s['depth'],1),'ctr',None if s['ctr'] is None else round(s['ctr'],3))