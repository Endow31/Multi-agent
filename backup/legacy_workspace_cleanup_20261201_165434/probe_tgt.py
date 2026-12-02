import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
for L in (0,16,28,44):
    P=s5.mesh(L)
    for lam in (0,1):
        pos,nrm,t,n=s5.target_patch(0,0,P,lam=lam)
        zf,inside=s5.flap_height(P,pos[:,0],pos[:,1])
        print('L',L,'lam',lam,'t',np.round(t,2),'n',np.round(n,2),'clr mean/min',round(float((zf-pos[:,2]).mean()),2),round(float((zf-pos[:,2]).min()),2),'inside',inside.mean())
