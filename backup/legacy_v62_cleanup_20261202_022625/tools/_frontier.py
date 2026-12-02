import json
d=json.load(open('sim/results/e62_v62_tradeoff.json',encoding='utf-8'))
for sid,s in d['scenes'].items():
    print(sid,'frontier')
    for p in s['frontier']:
        print('  ratio',p['ratio'],'F',round(p['F'],4),'L',round(p['L_trocar'],3),'V',round(p['V'],4),'psi',p['psi'],'theta',p['theta'],'feas',p['feasible'],'dom',p['dominated'])
    print('  baselines joint', {k:round(v,4) for k,v in s['baselines']['joint'].items() if isinstance(v,float)})
    print('  baselines fixed', {k:round(v,4) for k,v in s['baselines']['fixed'].items() if isinstance(v,float)})
    print('  serial', {k:round(v,4) for k,v in s['baselines']['serial'].items() if isinstance(v,float)})
