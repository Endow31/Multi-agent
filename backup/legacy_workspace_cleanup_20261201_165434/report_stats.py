import json, numpy as np, collections
G=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
D=json.load(open('sim/results/e51_v5_dx.json',encoding='utf-8'))
I=json.load(open('sim/results/e52_v5_insertion.json',encoding='utf-8'))
R=json.load(open('sim/results/e53_v5_roll.json',encoding='utf-8'))
B=json.load(open('sim/results/e54_v5_bottleneck.json',encoding='utf-8'))
C1=json.load(open('sim/results/e55_v5_closed_loop.json',encoding='utf-8'))
C0=json.load(open('sim/results/e55_v5_closed_loop_k0.json',encoding='utf-8'))
print('=== GRID hard counts ===')
for k in [0.0,1.0]:
 for de in [0,30,70]:
  rows=[r for r in G['rows'] if r['kappa']==k and r['delta']==de]
  print('k',k,'d',de,'hard',sum(r['usable_hard'] for r in rows),'/',len(rows))
print('=== PORTS x DELTA firstL (k=1) ===')
for p in G['ports']:
 for de in [0,30,70]:
  rs=[r for r in G['rows'] if r['port']==p and r['delta']==de and r['kappa']==1.0]
  h=[r['L'] for r in rs if r['usable_hard']]
  print(p,de,'hard',len(h),'first',min(h) if h else None)
print('=== DX U_mid ===')
for k in [0.0,1.0]:
 for de in [0,30,70]:
  print('k',k,'delta',de)
  for dx in [0,-12,-24,-36]:
   q=[r for r in D['rows'] if r['port']=='U_mid' and r['delta']==de and r['kappa']==k and r['dx']==dx]
   print(' dx',dx,'n',len(q),'fixed',sum(r['fixed']['usable_hard'] for r in q),'reaim',sum(r['reaim']['usable_hard'] for r in q),'meanV_f',round(np.mean([r['fixed']['V'] or 0 for r in q]),2),'meanV_r',round(np.mean([r['reaim']['V'] or 0 for r in q]),2))
print('=== BOTTLENECK ===')
for k in [0.0,1.0]:
 print('k',k,collections.Counter(r['cls'] for r in B['rows'] if r['kappa']==k))
 for de in [0,30,70]: print(' d',de,collections.Counter(r['cls'] for r in B['rows'] if r['kappa']==k and r['delta']==de))
print('=== LOOP ===')
for name,c in [('k1',C1),('k0',C0)]:
 print(name,'wall',round(c['wall_sec'],1))
 for m,r in c['results'].items():
  t=r['timing'];n=max(t['n'],1)
  print(' ',m,round(r['succ'],2),round(r['meanV'],3),round(r['Lend'],1),round(r['churn'],1),r['qp_iters'],round(1000*t['grad']/n,1),round(1000*t['qp']/n,1),round(1000*t['verify']/n,1))
print('=== INS U_mid k1 ===')
for de in [0,30,70]:
 q=sorted([r for r in I['rows'] if r['port']=='U_mid' and r['delta']==de and r['kappa']==1.0 and r['plausible']],key=lambda r:r['ds'])
 print('delta',de,[(r['ds'],round(r['theta'],1),round(r['depth'],0),round(r['V'],2)) for r in q])
print('=== ROLL ===')
for de in [0,30,70]:
 q=[r for r in R['rows'] if r['delta']==de]
 for tag in ['aim_der','aim_raw','up_der','up_raw']:
  v=[x[tag] for x in q if x[tag]]
  if v: print('d',de,tag,'n',len(v),'meanV',round(np.mean([z['V'] for z in v]),3),'hard',sum(z['hard'] for z in v),'p50',round(np.median([abs(z['inplane']) for z in v]),1))
