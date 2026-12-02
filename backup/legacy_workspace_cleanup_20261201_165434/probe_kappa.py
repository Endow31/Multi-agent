import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5, metrics_v5 as m
for L in (24,28,32,36,40,44):
    P=s5.mesh(L)
    for lam in (0,1):
        pos,nrm,t,n=s5.target_patch(0,0,P,lam=lam)
        zf,ins=s5.flap_height(P,38,0)
        print('L%d lam%d t%s n%s flapz%.1f sep%.1f'%(L,lam,np.round(t,1),np.round(n,2),float(zf),float(zf-t[2])))
    print()
