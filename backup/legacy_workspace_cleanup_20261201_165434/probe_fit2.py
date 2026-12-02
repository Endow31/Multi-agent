import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
T=np.array([38.,0.,-0.6])
for P0 in [(135,0,51),(130,0,55),(140,0,60),(135,-35,50),(135,35,50)]:
  P=np.array(P0,float)
  print('\nP',P)
  v=T-P; L=np.linalg.norm(v); u=v/L
  a=np.array([0,1.,0]); e1=a-(a@u)*u; e1/=np.linalg.norm(e1); e2=np.cross(u,e1)
  best=[]
  for r_tip in np.linspace(40,160,25):
    for sph in np.linspace(0,2*np.pi,48,endpoint=False):
      dirv=np.cos(np.deg2rad(30))*u+np.sin(np.deg2rad(30))*(np.cos(sph)*e1+np.sin(sph)*e2)
      C=P+r_tip*dirv
      if not (0<C[2]<80): continue
      sh=(C-P)/np.linalg.norm(C-P); beta=np.degrees(np.arcsin(-sh[2]))
      ax=(T-C)/np.linalg.norm(T-C)
      ang=np.degrees(np.arccos(np.clip(ax@sh,-1,1)))
      if abs(ang-30)>2: continue
      if not (15<=beta<=40 and np.linalg.norm(T-C)>=30): continue
      best.append((np.linalg.norm(T-C),C,beta,ang,np.linalg.norm(C-P)))
  best.sort(reverse=True)
  for dep,C,beta,ang,sl in best[:5]:
    print('  C%s dep%.0f sl%.0f beta%.1f ang%.1f'%(np.round(C,1),dep,sl,beta,ang))
