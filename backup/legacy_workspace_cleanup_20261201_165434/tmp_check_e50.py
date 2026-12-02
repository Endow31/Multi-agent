import json, numpy as np, sys
sys.path.insert(0,'sim')
import scene_v5 as s5
g=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
for r in g['rows']:
    if r['port']=='U_left' and r['delta']==70.0 and r['kappa']==0.0 and r['L'] in (16,20,24):
        print(r['L'],'V',r['V'],'hard',r['usable_hard'],'beta',r['beta'],'tipz',None if r['tip'] is None else r['tip'][2],'depth',r['depth'],'theta',r['theta'])