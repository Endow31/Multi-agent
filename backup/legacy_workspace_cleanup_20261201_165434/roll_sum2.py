import json,numpy as np
d=json.load(open('sim/results/e53_v5_roll.json',encoding='utf-8'))
rows=d['rows']
for delta in [0,30,70]:
 xs=[r for r in rows if r['delta']==delta]
 h=[abs(r['inplane_deg']) for r in xs]
 print('d',delta,'n',len(xs),'abs inplane pct',np.round(np.percentile(h,[0,50,90,100]),1),'<=30 frac',round(np.mean(np.array(h)<=30),3))
