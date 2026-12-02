import json,numpy as np
d=json.load(open('sim/results/e53_v5_roll.json',encoding='utf-8'))
rows=d['rows']
print('n',len(rows))
for delta in [0,30,70]:
 xs=[r for r in rows if r['delta']==delta]
 if not xs: continue
 print('\nd',delta,'n',len(xs),'horizon',np.round([np.percentile([abs(r['horizon_deg']) for r in xs],p) for p in [0,50,90,100]],1),'no_d hard',sum(r['hard_no_derot'] for r in xs),'V',round(np.mean([r['V_no_derot'] for r in xs]),3),'derot hard',sum(r['hard_derot'] for r in xs))
