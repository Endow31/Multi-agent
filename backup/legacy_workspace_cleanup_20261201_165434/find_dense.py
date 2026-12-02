import sys,numpy as np
sys.path.insert(0,'sim')
import scene_v5 as s5,metrics_v5 as m
port=np.array(s5.PORTS['U_left'][0]);u0=s5.access_dir('U_left')
P=s5.mesh(20);pos,nrm,tgt,n=s5.target_patch(0,0,P,lam=0)
# dense from earlier: beta 22.7 depth 127 V .932; find that pose
for pol in np.linspace(0,10,11):
 a=np.array([0.,0.,1.]);e1=s5.unit(np.cross(u0,a));e2=np.cross(u0,e1)
 for az in np.linspace(0,360,72,endpoint=False):
  u=s5.unit(np.cos(np.deg2rad(pol))*u0+np.sin(np.deg2rad(pol))*(np.cos(np.deg2rad(az))*e1+np.sin(np.deg2rad(az))*e2))
  b=float(np.degrees(np.arcsin(abs(u[2]))))
  if abs(b-22.7)>1e-3: continue
  for s in np.linspace(60,240,61):
   C=port+s*u
   ax=s5.roll_axis(u,0,0)
   if ax[2]>=-1e-6: continue
   e=m.evaluate(P,C,port,0,0,pos,nrm)
   if e['V']>.9:
    print('FOUND pol',round(pol,2),'az',round(az,1),'s',round(s,1),'C',np.round(C,1),'beta',round(b,2),'V',round(e['V'],3),'th',round(e['theta'],1),'depth',round(e['depth'],1),'cl',round(m.clearance_along_shaft(P,C,port),2));raise SystemExit
print('none')
