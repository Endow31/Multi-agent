import json,numpy as np
r=json.load(open('sim/results/e53_v5_roll.json',encoding='utf-8'))['rows']
for de in [0,30,70]:
 s=[q for q in r if q['delta']==de]
 print('DELTA',de,'n',len(s))
 for tag in ['aim_der','aim_raw','up_der','up_raw']:
  q=[x[tag] for x in s if x[tag]]
  if not q: print(' ',tag,'none'); continue
  print(' ',tag,'n',len(q),'meanV',round(np.mean([z['V'] for z in q]),3),'hard',sum(z['hard'] for z in q),'|inplane| med',round(np.median([abs(z['inplane']) for z in q]),1),'max',round(max(abs(z['inplane']) for z in q),1))
