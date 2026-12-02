import json, numpy as np
from pathlib import Path
d=json.loads(Path('sim/results/e53_v5_roll.json').read_text(encoding='utf-8'))
for de in [0.0,30.0,70.0]:
 for tag in ['aim_der','aim_raw','up_der','up_raw']:
  s=[r[tag] for r in d['rows'] if r['delta']==de and r[tag]]
  if s:
   print(de,tag,'n',len(s),'hard',sum(q['hard'] for q in s),'meanV',round(np.mean([q['V'] for q in s]),3),'phi',round(np.median([abs(q['inplane']) for q in s]),1),'roll_up',round(np.median([r['roll_up'] for r in d['rows'] if r['delta']==de]),1))