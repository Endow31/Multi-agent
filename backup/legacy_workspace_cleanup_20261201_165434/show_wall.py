import json
for fn in ['e50_v5_grid.json','e53_v5_roll.json']:
 d=json.load(open('sim/results/'+fn,encoding='utf-8'))
 print(fn,'wall',round(d.get('wall_sec',0),1),'rows',len(d.get('rows',[])))
