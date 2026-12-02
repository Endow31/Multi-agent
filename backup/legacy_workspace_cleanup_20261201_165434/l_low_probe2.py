import numpy as np,sys
sys.path.insert(0,'sim')
import scene_v5 as s5, metrics_v5 as m
port=np.array(s5.PORTS['L_low'][0]); u0=s5.access_dir('L_low'); P=s5.mesh(24); pos,nrm,t,n=s5.target_patch(0,0,P,lam=0)
print('port',port,'u0',u0,'t',t)
for pol in range(0,36,5):
 a=np.array([0,0,1.0]); e1=s5.unit(np.cross(u0,a)); e2=np.cross(u0,e1)
 for az in range(0,360,60):
  u=s5.unit(np.cos(np.deg2rad(pol))*u0+np.sin(np.deg2rad(pol))*(np.cos(np.deg2rad(az))*e1+np.sin(np.deg2rad(az))*e2))
  for s in [80,120,160,200,240]:
   C=port+s*u
   if not(0<=C[2]<=85): continue
   r=s5.best_roll(u,0,C,t); ax=s5.roll_axis(u,0,r)
   if ax[2]>=-1e-6: continue
   e=m.evaluate(P,C,port,0,r,pos,nrm)
   cl=m.clearance_along_shaft(P,C,port)
   print('pol%d az%d s%d C%s beta%.0f V%.2f cov%.2f vis%.2f ctr%.2f th%s depth%.0f cl%.1f'%(pol,az,s,np.round(C,0),e['beta'],e['V'],e['cover'],e['vis_frac'],e['ctr'],('%.0f'%e['theta']) if e['theta'] else 'NA',e['depth'],cl))
