import json
d=json.load(open('sim/results/e64_v6_closed_loop.json',encoding='utf-8'))
for k in ('kappa1','kappa0'):
 print('===',k)
 for m,v in d['results'][k].items():
  t=v['timing']; ot=v.get('online_timing',{})
  print('%-8s succ %5.1f V %.3f plan_once %.2fs online %.1fms/step grad %.1f qp %.1f verify %.1f' % (m,100*v['succ'],v['meanV'],v.get('plan_sec_once',0),1000*ot.get('step',t['step']),1000*t['grad'],1000*t['qp'],1000*t['verify']))
 print('B0 offline',d['results'][k]['B0'].get('offline'))
