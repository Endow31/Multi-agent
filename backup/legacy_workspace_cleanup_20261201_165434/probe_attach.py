import json, numpy as np, sys
sys.path.insert(0,'sim')
import scene_v5 as s5, metrics_v5 as m
for L in [0,16,24,32,40,44]:
 P=s5.mesh(L)
 for k in [0.0,1.0]:
  pos,nrm,t,n=s5.target_patch(0,0,P,lam=k)
  sep,clr=s5.separation_mask(P,pos,4.0)
  print('L',L,'k',k,'t',np.round(t,2),'n',np.round(n,3),'sepmean',sep.mean(),'clr min/max',np.round([clr.min(),clr.max()],2))
  if L in [24,40]:
   port=np.array(s5.PORTS['U_mid'][0]); u=s5.access_dir('U_mid')
   b=s5.search_pose(P,port,30,pos,nrm,t,u,s_range=(60,240),polar_max=30,n_polar=6,n_az=16,n_s=22,require_hard=False)
   if b: print('  best V',round(b['V'],3),'vis',round(b['visible'],3),'cover',round(b['cover'],3),'inc',round(b['inc_ok_frac'],3),'hard',b['usable_hard'],'roll',round(b['roll'],1),'theta',round(b['theta'],1),'axis',np.round(b['axis'],2))
