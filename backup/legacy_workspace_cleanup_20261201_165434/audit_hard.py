import json
for fn in ['e50_v5_grid.json','e51_v5_dx.json']:
 d=json.load(open('sim/results/'+fn,encoding='utf-8'))
 bad=[]
 for i,r in enumerate(d['rows']):
  for tag in (['fixed','reaim'] if fn.startswith('e51') else ['']):
   q=r if tag=='' else r[tag]
   V=q.get('V'); h=q.get('usable_hard')
   if h and (V is None or V<d.get('Vstar',0.9)-1e-12): bad.append((i,r['port'],r['delta'],r.get('kappa'),r.get('L'),r.get('dx'),tag,V,h))
 print(fn,'bad hard',len(bad),bad[:20])
# detail
d=json.load(open('sim/results/e51_v5_dx.json',encoding='utf-8'))
for r in d['rows']:
 if r['port']=='U_mid' and r['delta']==0 and r['kappa']==0 and r['dx']==-12 and r['L'] in [24,28]:
  print(json.dumps(r,ensure_ascii=False,indent=1)[:3000])
