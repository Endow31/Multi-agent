import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
for L in (0,8,16,24,32,40,44):
    P=s5.mesh(L); Q=P.reshape(s5.NX,s5.NY,3)
    j=7
    x=Q[:,j,0]; z=Q[:,j,2]
    print('L%2d z@x=38=%.2f z@x=45=%.2f z@x=30=%.2f zmax=%.1f'%(L,np.interp(38,x,z),np.interp(45,x,z),np.interp(30,x,z),z.max()))
