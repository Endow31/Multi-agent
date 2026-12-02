import json, numpy as np
R='sim/results/'
s=json.load(open(R+'e56_v5_summary.json',encoding='utf-8'))
print('GRID')
for k in ['0.0','1.0']:
    for d in ['0','30','70']:
        st=s['grid']['stats'][k][d]
        print(k,d,st['n_hard'],'/',st['n'],'firstL',st['firstL'],'Vmax',round(st['Vmax'],3))
print('\nDX U_mid')
for k in ['0','1']:
    for d in ['0','30','70']:
        key='U_mid_d%02d_k%d'%(int(d),int(k))
        if key in s['dx']['stats']:
            st=s['dx']['stats'][key]
            print(key,st['fixed_hard'],'/',st['n'],'reaim',st['reaim_hard'],'/',st['n'],'Vfix',round(st['fixed_meanV'],3),'Vre',round(st['reaim_meanV'],3))
print('\nINSERTION selected')
for k in ['0','1']:
    for d in ['0','30','70']:
        for p in ['U_mid','U_left']:
            key='%s_d%02d_k%d'%(p,int(d),int(k))
            if key in s['insertion']['stats']:
                st=s['insertion']['stats'][key]
                print(key,'n',st['n'],'bestds',st['best_ds'],'Vbest',round(st['best_V'],3),'V0',None if st['V_ds0'] is None else round(st['V_ds0'],3),'th0',st['theta_ds0'],'thb',st['theta_best'],'dep0',st['depth_ds0'],'depb',st['depth_best'])
print('\nROLL')
for key,st in s['roll']['stats'].items():
    print(key,st['n'],st['hard'],round(st['meanV'],3),round(st['abs_roll_p50'],1),round(st['abs_roll_max'],1))
print('\nBOTTLENECK')
from collections import Counter
for k in [0.0,1.0]:
    rows=[r for r in s['bottleneck'] if r['kappa']==k]
    print(k,Counter(r['cls'] for r in rows))
print('\nCLOSED')
for kk in ['kappa1','kappa0']:
    print(kk,s['closed_loop'][kk]['params'])
    for m,v in s['closed_loop'][kk]['modes'].items():
        print(' ',m,v['succ'],round(v['meanV'],3),v['Lend'],round(v['churn'],1),{t:round(x,2) for t,x in v['timing'].items()},v['qp_iters'])