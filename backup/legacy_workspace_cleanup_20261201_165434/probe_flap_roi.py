import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
for L in (0,16,28,44):
    P=s5.mesh(L); Q=P.reshape(s5.NX,s5.NY,3)
    i,j=11,7
    print('L',L,'Q[11,7]',np.round(Q[i,j],2),'grid x',Q[0,7,1],Q[-1,7,1])
    # nearest to ROI0
    d2=(Q[:,:,0]-38)**2+(Q[:,:,1]-0)**2
    ii,jj=np.unravel_index(np.argmin(d2),(s5.NX,s5.NY))
    print('  nearest ROI',ii,jj,np.round(Q[ii,jj],2),'d2',d2[ii,jj])
    z,inside=s5.flap_height(P,38,0)
    print('  heightfield at ROI',z,inside)
