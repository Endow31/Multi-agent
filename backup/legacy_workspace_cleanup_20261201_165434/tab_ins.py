import json, numpy as np
d=json.load(open('sim/results/e52_v5_insertion.json',encoding='utf-8'))
for k in [0.0,1.0]:
 print('\nK',k)
 for p in d['ports']:
  for de in d['deltas']:
   for L in [20,28,36,44]:
    s=[r for r in d['rows'] if r['port']==p and r['delta']==de and r['kappa']==k and r['L']==L and r['plausible']]
    if not s: continue
    best=max(s,key=lambda r:r['V'])
    b0=[r for r in s if r['ds']==0]
    print('%-7s d%02d L%2d baseV %.2f best ds %+d V %.2f theta %.1f->%.1f depth %.0f->%.0f'%(p,de,L,b0[0]['V'] if b0 else -1,best['ds'],best['V'],b0[0]['theta'] if b0 else -1,best['theta'],b0[0]['depth'] if b0 else -1,best['depth']))
