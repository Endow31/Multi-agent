import json
for fn in ['e50_v5_grid.json','e51_v5_dx.json','e52_v5_insertion.json','e53_v5_roll.json']:
 d=json.load(open('sim/results/'+fn,encoding='utf-8'))
 bad=[]
 for i,r in enumerate(d['rows']):
  tags=['']
  if fn.startswith('e51'): tags=['fixed','reaim']
  if fn.startswith('e53'): tags=['aim_der','aim_raw','up_der','up_raw']
  for tag in tags:
   q=r if tag=='' else r.get(tag)
   if not q: continue
   if q.get('usable_hard') or q.get('hard'):
    if q.get('V') is None or q['V']<0.9-1e-12: bad.append((i,tag,q.get('V')))
 print(fn,'rows',len(d['rows']),'bad hard',len(bad),bad[:5])
