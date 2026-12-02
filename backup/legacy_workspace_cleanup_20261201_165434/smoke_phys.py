import sys, numpy as np
sys.path.insert(0,'sim')
import scene_v5 as s5, metrics_v5 as m
for k in [0.0,1.0]:
 L=24; P=s5.mesh(L); pos,nrm,t,n=s5.target_patch(0,0,P,lam=k)
 port=np.array(s5.PORTS['U_mid'][0]); u=s5.access_dir('U_mid')
 b=s5.search_pose(P,port,30,pos,nrm,t,u,s_range=(60,240),polar_max=30,n_polar=6,n_az=16,n_s=22,require_hard=True,kappa=k)
 print('k',k,'found',b is not None)
 if b: print({x:round(b[x],3) if isinstance(b[x],float) else b[x] for x in ['V','cover','ctr','theta','usable_hard','exposed','roll','inplane_roll','beta']},'now roll penalty',round(b['roll_pen'],3))
# roll canonical
u=s5.unit(np.array([1,0,-.5]))
print('up roll delta0',s5.upright_roll(u,0),'best_roll none',s5.best_roll(u,0,np.array([0,0,0])+np.array([5,0,0])))
print('hard consistency scan')
bad=0;n=0
for k in [0.0,1.0]:
 for de in [0,30,70]:
  for L in [20,24,32,40,44]:
   P=s5.mesh(L); pos,nrm,t,n=s5.target_patch(0,0,P,lam=k)
   port=np.array(s5.PORTS['U_right'][0]); u=s5.access_dir('U_right')
   b=s5.search_pose(P,port,de,pos,nrm,t,u,s_range=(60,240),polar_max=24,n_polar=4,n_az=12,n_s=16,require_hard=False,kappa=k)
   if b:
    n+=1
    if b['usable_hard'] and b['V']<0.9-1e-12: bad+=1; print('BAD',k,de,L,b['V'])
print('scan',n,'bad',bad)
