import json, numpy as np
p='sim/results/e57_v5_nopose_diag.json'
d=json.load(open(p,encoding='utf-8'))
for r in d['rows']:
    if r['first_missing']=='none':
        print(r['port'],r['delta'],r['kappa'],r['L'],'V',round(r['V'],3),'Cz',round(r['tip'][2],1),'depth',round(r['depth'],1),'theta',round(r['theta'],1),'inc',round(r['inc_ok_frac'],2),'cover',round(r['cover'],2),'vis',round(r['vis_frac'],2),'ctr',round(r['ctr'],2))