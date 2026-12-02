import json, statistics as st
from pathlib import Path
root=Path('.')
D=lambda n: json.loads((root/'sim/results'/n).read_text(encoding='utf-8'))
c=D('e62_v62_compare.json'); t=D('e62_v62_tradeoff.json'); g=D('e62_v62_grasp.json'); tm=D('e62_v62_timing.json'); sc=D('e62_v62_scope.json'); ev=D('e62_v62_events.json'); tr=D('e62_v62_trajectory.json')
print('=== compare ===')
for m in c['methods']:
 rows=c['methods'][m]
 print(m, 'succ', round(100*sum(bool(r['hard']) for r in rows)/len(rows),1), 'V', round(st.mean(r['V'] for r in rows),4), 'F', round(st.mean(r['F_peak'] for r in rows),4), 'L', round(st.mean(r['L_trocar'] for r in rows),4), 'drag', round(st.mean(r['drag'] for r in rows),2), 'theta', round(st.mean((r['theta'] or 0) for r in rows),2), 'depth', round(st.mean(r['depth'] for r in rows),2))
print('fails by method')
for m in c['methods']:
 print(m, [(r['scene'],r['port'],round(r['V'],3),r['cover'],r['theta'],round(r['clear_rod'],2),round(r['clear_scope'],2)) for r in c['methods'][m] if not r['hard']])
print('C pareto details')
for r in c['methods']['C_pareto']:
 print(r['scene'],r['port'],'V',round(r['V'],3),'hard',r['hard'],'psi',round(r['psi'],1),'g_slow',r.get('g_slow'),'g_final',r.get('g_final'),'events',r.get('events'),'slow_sec',round(r.get('slow_sec',0),3),'xlen',len(r.get('x_final') or []))
print('=== tradeoff ===')
for k,s in t['scenes'].items():
 sw=[r for r in s['psi_sweep'] if r.get('valid')]
 b=min(sw,key=lambda r:r['cost'])
 print(k,'best',b['psi'],round(b['cost'],3),'V',round(b['V'],4),'F',round(b['F'],4),'drag',round(b['drag'],2),'front',len(s['frontier']),'feas',sum(1 for p in s['frontier'] if p['feasible']))
 print('  sweep selected',[(r['psi'],round(r['V'],4),round(r['cost'],3),round(r['cover'],3),round(r['drag'],2),round(r['roll'],2)) for r in sw if r['psi'] in (0,20,55,75,100,115,120,140)])
print('=== grasp ===')
for tagname in ['near','mid','far','slow','near_2d']:
 print(tagname, 'F',round(st.mean(s['rows'][tagname]['F_fold'] for s in g['scenes'].values()),4),'drag',round(st.mean(s['rows'][tagname]['drag_fold'] for s in g['scenes'].values()),3),'eps',round(st.mean(s['rows'][tagname]['eps_fold'] for s in g['scenes'].values()),6),'succ',round(st.mean(bool(s['rows'][tagname]['hard']) for s in g['scenes'].values()),3))
print('=== timing ===')
print('slow',tm['slow_summary'])
print('fast', {k:round(1000*v['mean'],3) for k,v in tm['fast'].items() if isinstance(v,dict)})
print('=== scope ===')
for p in sc['ports']:
 for d in [0,30,70]:
  rows=[s['ports'][p]['d%d'%d] for s in sc['scenes']]
  print(p,'d',d,'succ',round(100*sum(bool(r.get('hard')) for r in rows)/len(rows),1),'V',round(st.mean(r.get('V',0) for r in rows),3),'theta',round(st.mean((r.get('theta') or 0) for r in rows),2))
print('insertion U_mid d30 scene0',[(r['ds'],round(r.get('theta') or 0,2),round(r.get('V',0),3),round(r.get('depth',0),1),r.get('hard')) for r in sc['scenes'][0]['ports']['U_mid']['insertion_30']])
print('=== events ===')
for case in ev['cases']:
 print(case['name'], 'local',round(case['local']['V'],4),case['local']['hard'],'events',round(case['events']['V'],4),case['events']['hard'],'repl',case['events'].get('replans'),'gain',round(case['gain_V'],4))
print('=== trajectory ===')
print({k:len(v) for k,v in tr['runs'].items()})
for k,v in tr['runs'].items(): print(k,'end',round(v[-1]['V'],4),v[-1]['hard'],'F',round(v[-1]['F'],4),'psi',round(v[-1]['x'][0],2),'cover',round(v[-1]['cover'],3),'theta',v[-1]['theta'])
print('grasp_ablation')
for k,v in tr['grasp_ablation'].items(): print(k,'endV',round(v[-1]['V'],4),'F',round(v[-1]['F'],4),'steps',len(v)-1)
