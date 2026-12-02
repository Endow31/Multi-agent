import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
T=np.array([38.,0.,-0.6])
print('Cx   Cz   dep  theta  alpha')
for Cx in (60,80,100,120,140):
  for Cz in (5,15,25,35,45,55,65):
    C=np.array([Cx,0,Cz]); d=T-C; dep=np.linalg.norm(d)
    th=np.degrees(np.arccos(np.clip(-d[2]/dep,-1,1)))
    print('%4d %4d %5.0f %6.1f'%(Cx,Cz,dep,th))
