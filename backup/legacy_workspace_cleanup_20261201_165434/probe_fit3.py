import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
T=np.array([38.,0.,-0.6]); P=np.array([135.,0,51])
v=T-P; L=np.linalg.norm(v); u=v/L
a=np.array([0,1.,0]); e1=a-(a@u)*u; e1/=np.linalg.norm(e1); e2=np.cross(u,e1)
cnt=0
for r in np.linspace(30,180,16):
  for sph in np.linspace(0,2*np.pi,24,endpoint=False):
    d=np.cos(np.deg2rad(30))*u+np.sin(np.deg2rad(30))*(np.cos(sph)*e1+np.sin(sph)*e2)
    C=s5.tip_for_dir(P,T,d,30)
    if C is None: continue
    cnt+=1
    if cnt<10:
      sh=(C-P)/np.linalg.norm(C-P); beta=np.degrees(np.arcsin(-sh[2]))
      print('r%.0f sph%.0f C%s beta%.1f dep%.0f'%(r,sph,np.round(C,1),beta,np.linalg.norm(T-C)))
print('solutions',cnt)
