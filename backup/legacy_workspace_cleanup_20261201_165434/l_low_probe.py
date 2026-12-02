import numpy as np,sys
sys.path.insert(0,'sim')
import scene_v5 as s5, metrics_v5 as m
# inspect L_low k0: enumerate candidate poles / insertion and see best gate status
port=np.array(s5.PORTS['L_low'][0]); u0=s5.access_dir('L_low'); P=s5.mesh(24); pos,nrm,t,n=s5.target_patch(0,0,P,lam=0)
for pol in [0,5,10,15,20,25,30]:
 for s in [80,100,120,140,160,180,200]:
  for roll in ([0] if True else [0]):
   # align access at polar pol
   a=np.array([0,0,1.0]); e1=s5.unit(np.cross(u0,a)); e2=np.cross(u0,e1)
   u=s5.unit(np.cos(np.deg2rad(pol))*u0+np.sin(np.deg2rad(pol))*e1)
   C=port+s*u
   if C[2]<0 or C[2]>85: continue
   r=s5.best_roll(u,0,C,t); ax=s5.roll_axis(u,0,r)
   if ax[2]>=-1e-6: continue
   if np.linalg.norm(C-t)<35: continue
   cl=m.clearance_along_shaft(P,C,port)
   if cl<=0: continue
   e=m.evaluate(P,C,port,0,r,pos,nrm)
   if e['depth']<35 or e['depth']>130: continue
   if e['inc_ok_frac']<.6: continue
   print('pol',pol,'s',s,'beta %.1f'%e['beta'],'V %.3f'%e['V'],'cov %.2f'%e['cover'],'vis %.2f'%e['vis_frac'],'ctr %.2f'%e['ctr'],'th %.1f'%(e['theta'] or -1),'depth %.0f'%e['depth'],'cl %.1f'%cl)
