import json
d=json.load(open('sim/results/e52_v5_insertion.json',encoding='utf-8'))
s=[r for r in d['rows'] if r['port']=='U_mid' and r['delta']==30 and r['kappa']==0 and r['L']==28]
for r in s: print(r['ds'],r['V'],r['theta'],r['depth'],r['beta'],r['tip'])
