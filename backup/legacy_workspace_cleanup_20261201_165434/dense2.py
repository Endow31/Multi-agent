import sys,numpy as np
sys.path.insert(0,'sim')
import scene_v5 as s5,metrics_v5 as m
port=np.array(s5.PORTS['U_left'][0]);P=s5.mesh(20);pos,nrm,tgt,n=s5.target_patch(0,0,P,lam=0)
u0=s5.access_dir('U_left')
best=None
for pol in np.arange(0,30.01,0.5):
 for az in np.arange(0,360,5):
  a=np.array([0.,0.,1.]);e1=s5.unit(np.cross(u0,a));e2=np.cross(u0,e1)
  u=s5.unit(np.cos(np.deg2rad(pol))*u0+np.sin(np.deg2rad(pol))*(np.cos(np.deg2rad(az))*e1+np.sin(np.deg2rad(az))*e2))
  b=float(np.degrees(np.arcsin(abs(u[2]))))
  if not 20<=b<=35: continue
  for s in np.arange(60,241,4):
   C=port+s*u
   if C[2]<0 or C[2]>85: continue
   ax=s5.roll_axis(u,0,0)
   if ax[2]>=-1e-6: continue
   cl=m.clearance_along_shaft(P,C,port)
   if cl<=0: continue
   e=m.evaluate(P,C,port,0,0,pos,nrm)
   if e['depth']<35 or e['depth']>130 or e['inc_ok_frac']<.6: continue
   key=(e['V'],e['ctr'])
   if best is None or key>best[0]: best=(key,pol,az,s,C,e,b,cl)
print('best',None if best is None else ('V %.3f th %.1f depth %.0f beta %.1f cl %.1f pol %.1f az %.0f s %.0f'%(best[0][0],best[5]['theta'],best[5]['depth'],best[6],best[7],best[1],best[2],best[3])))
