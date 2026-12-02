import sys,json,numpy as np
sys.path.insert(0,'sim')
import scene_v5 as s5, metrics_v5 as m
print('VSTAR',s5.VSTAR, 'MIN',m.MIN_VIS_FRAC,m.MIN_INC_FRAC)
d=json.load(open('sim/results/e51_v5_dx.json',encoding='utf-8'))
r=[q for q in d['rows'] if q['port']=='U_mid' and q['delta']==0 and q['kappa']==1 and q['dx']==0 and q['L']==24][0]
print('row',json.dumps(r,ensure_ascii=False)[:1500])
# reproduce reaim with stored tip if any
P=s5.mesh(24); pos,nrm,t,n=s5.target_patch(0,0,P,lam=1.0)
print('target',t,n,'exposed',s5.separation_mask(P,pos,4.0)[0].mean())
port=np.array(s5.PORTS['U_mid'][0]); u=s5.access_dir('U_mid')
b=s5.search_pose(P,port,0.0,pos,nrm,t,u,s_range=(60,240),polar_max=30,n_polar=5,n_az=14,n_s=18,require_hard=True)
print('search none?',b is None)
if b: print({k:b[k] for k in ['V','cover','ctr','usable_hard','vis_frac','inc_ok_frac','theta','depth','beta','roll','exposed']})
# direct eval at stored reaim tip
if r['reaim']['tip']:
 e=m.evaluate(P,np.array(r['reaim']['tip']),port,0.0,r['reaim']['roll'],pos,nrm)
 print('direct',{k:e[k] for k in ['V','cover','ctr','usable_hard','vis_frac','inc_ok_frac','theta','depth','beta','roll','exposed']})
