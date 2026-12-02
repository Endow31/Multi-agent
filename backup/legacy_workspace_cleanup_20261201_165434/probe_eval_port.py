import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5, metrics_v5 as m
P=s5.mesh(32); pos,nrm,t,n=s5.target_patch(0,0,P,lam=0)
for beta in (22,28,34):
  u=s5.access_dir('U_mid',beta,0); port=np.array([-160.,0,100.])
  for tipd in (40,60,80,100,120,140,160):
    C=port+tipd*u
    if C[2]<5 or C[2]>60: continue
    for d in (0,30,70):
      r=s5.best_roll(u,d,C,t)
      ax=s5.roll_axis(u,d,r)
      e=m.evaluate(P,C,port,d,r,pos,nrm)
      print('beta%d tip%d C%s d%d roll%5.0f ax_z%+.2f V%.2f vis%.2f th%.1f dep%.0f'%(beta,tipd,np.round(C,0),d,r,ax[2],e['V'],e['visible'],e['theta'] or -1,e['depth']))
