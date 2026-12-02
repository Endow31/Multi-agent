import json
c=json.load(open('sim/results/e62_v62_compare.json',encoding='utf-8'))
rolls=[r['roll'] for m in c['methods'] for r in c['methods'][m] if r.get('roll') is not None]
print('compare roll min/max',min(rolls),max(rolls))
g=json.load(open('sim/results/e62_v62_grasp.json',encoding='utf-8'))
rs=[]
for s in g['scenes'].values():
    for t,r in s['rows'].items():
        if 'roll_fold' in r: rs.append((t,r['roll_fold']))
print('grasp roll min/max',min(v for _,v in rs),max(v for _,v in rs))
t=json.load(open('sim/results/e62_v62_tradeoff.json',encoding='utf-8'))
for sid,s in t['scenes'].items():
    valid=[r for r in s['psi_sweep'] if r.get('valid')]
    print(sid,'psi range',valid[0]['psi'],valid[-1]['psi'],'drag max',max(r['drag'] for r in valid),'tilt max',max(r['tilt'] for r in valid),'roll min/max',min(r['roll'] for r in valid),max(r['roll'] for r in valid),'V at 20',[r['V'] for r in valid if r['psi']==20.0][:1])
# figdata
import glob
for p in sorted(glob.glob('figures/*figdata.json')):
    print(p, open(p,encoding='utf-8').read())
