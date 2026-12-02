import json, statistics
r=json.load(open('sim/results/e55_v5_closed_loop.json',encoding='utf-8'))['results']
for m,v in r.items():
    t=v['timing']; n=t['n']
    print(m,'grad %.3f qp %.3f verify %.3f n %.0f'%(1000*t['grad']/n,1000*t['qp']/n,1000*t['verify']/n,n),'iters',v['qp_iters'])
print('B2o wall reported?')
print(json.load(open('sim/results/e55_v5_closed_loop.json',encoding='utf-8'))['wall_sec'])