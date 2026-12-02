import numpy as np
P=np.array([135.,0,51]); T=np.array([38.,0,-.6]); L=np.linalg.norm(T-P)
for delta in (30,70):
  R=L/(2*np.sin(np.deg2rad(delta))); h=R*np.cos(np.deg2rad(delta))
  u=(T-P)/L; n=np.array([-u[2],0,u[0]]); M=(P+T)/2
  print('\ndelta',delta,'L',L,'R',R,'h',h)
  for sgn in (1,-1):
    Cc=M+sgn*h*n
    for th in np.linspace(0,2*np.pi,721):
      C=Cc+R*(np.cos(th)*u+np.sin(th)*n)
      a=(P-C)/np.linalg.norm(P-C); b=(T-C)/np.linalg.norm(T-C)
      ang=np.degrees(np.arccos(np.clip(a@b,-1,1)))
      sh=(C-P)/np.linalg.norm(C-P); beta=np.degrees(np.arcsin(-sh[2]))
      if abs(ang-delta)<0.2 and 0<=C[2]<=80 and 15<=beta<=40:
        print('  C%s beta%.1f sl%.0f dep%.0f'%(np.round(C,1),beta,np.linalg.norm(C-P),np.linalg.norm(C-T)))
