import json,numpy as np
d=json.load(open('sim/results/e52_v5_insertion.json',encoding='utf-8'))
print('groups plausible theta ranges')
for p in d['ports']:
 for k in d['kappas']:
  for de in d['deltas']:
   s=[r for r in d['rows'] if r['port']==p and r['kappa']==k and r['delta']==de and r['plausible']]
   if not s: print(p,k,de,'none'); continue
   th=[r['theta'] for r in s]; dep=[r['depth'] for r in s]; V=[r['V'] for r in s]
   print('%s k%d d%02d n=%d theta %.1f..%.1f (range %.1f) depth %.0f..%.0f V %.2f..%.2f'%(p,k,de,len(s),min(th),max(th),max(th)-min(th),min(dep),max(dep),min(V),max(V)))