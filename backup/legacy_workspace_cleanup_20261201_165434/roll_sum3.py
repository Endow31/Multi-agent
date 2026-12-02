import json,numpy as np
d=json.load(open('sim/results/e53_v5_roll.json',encoding='utf-8'))
rows=d['rows']; print('n',len(rows))
for delta in [0,30,70]:
 xs=[r for r in rows if r['delta']==delta]
 print('\ndelta',delta,'n',len(xs))
 for tag in ['aim_der','aim_raw','up_der','up_raw']:
  vs=[r[tag] for r in xs if r[tag] is not None]
  if not vs: continue
  hard=sum(q['hard'] for q in vs)
  h=np.array([abs(q['inplane']) for q in vs])
  print(' ',tag,'V mean %.3f'%np.mean([q['V'] for q in vs]),'hard',hard,'/',len(vs),'|inplane| p50 %.0f max %.0f'%(np.median(h),h.max()))
