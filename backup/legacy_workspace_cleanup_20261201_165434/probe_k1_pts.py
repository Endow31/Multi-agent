import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
port=np.array(s5.PORTS['U_mid'][0]); u0=s5.access_dir('U_mid')
P=s5.mesh(32); pos,nrm,t,n=s5.target_patch(0,0,P,lam=1)
print('target',t,'normal',n)
for s_ in (100,140,170,200):
  for pol in (0,10,20):
    b=s5.search_pose(P,port,30,pos,nrm,t,u0,polar_max=pol,n_polar=1,n_az=1,n_s=1,s_range=(s_,s_))
    if b: print('s',s_,'pol',pol,'beta',round(b['beta'],1),'dep',round(b['depth'],0),'V',round(b['V'],2),'u',np.round(b['u'],2))
