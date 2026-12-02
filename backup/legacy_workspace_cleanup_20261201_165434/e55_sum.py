import json
d=json.load(open('sim/results/e55_v5_closed_loop.json',encoding='utf-8'))
for m,v in d['results'].items():
 print('%-3s succ %5.1f%% meanV %.3f Lend %.1f churn %.1f qp_iters %d timing %s'%(m,100*v['succ'],v['meanV'],v['Lend'],v['churn'],v['qp_iters'],{k:round(x,4) for k,x in v['timing'].items()}))
print('dx_end',d['dx_end'],'kappa',d['kappa'],'wall',d['wall_sec'])
