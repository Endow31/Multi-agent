import sys, numpy as np
sys.path.insert(0,"sim")
import scene_v6 as s6, scene_v5 as s5
for psi,rho in [(20,16),(28,12),(22.4,14.8)]:
    gp=s6.grasp_point(psi,rho)
    pr,_=s6.rod(psi,rho)
    pos,nrm,t,n=s6.target_patch(psi,rho,lam=1.0)
    print("psi",psi,"rho",rho,"gp",np.round(gp,2),"t",np.round(t,2),"n",np.round(n,2),"sep",s6.separation(pos,psi,rho)[0].mean())
    C=np.array([61.24,0,38.96])
    print("  rod dist raw",s5.rs.segment_segment_distance(pr,gp,C,t))
    print("  clear",s6.sight_rod_clearance(C,t,psi,rho))
