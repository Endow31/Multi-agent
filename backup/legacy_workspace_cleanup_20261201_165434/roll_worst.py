import json,numpy as np
d=json.load(open('sim/results/e53_v5_roll.json',encoding='utf-8'))
rows=d['rows']
# find rows near inplane 180 for delta 70 and 30, print pose
for delta in [30,70]:
 xs=sorted([r for r in rows if r['delta']==delta],key=lambda r:-abs(r['inplane_deg']))[:5]
 print('delta',delta)
 for r in xs: print(r['port'],r['kappa'],r['L'],'roll',round(r['roll'],1),'inplane',round(r['inplane_deg'],1),'V',round(r['V_no_derot'],3))
