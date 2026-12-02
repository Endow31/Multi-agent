import sys,numpy as np
sys.path.insert(0,"sim")
import scene_v6 as s6
p=np.asarray(s6.PORTS["U_mid"][0],float)
for rho in (12,16,20):
  for psi in (20,28,36,40,48,56,64,72,80,100):
    pos,nrm,t,n=s6.target_patch(psi,rho,lam=1.0)
    sep=s6.separation(pos,psi,rho)[0].mean()
    rc=s6.rod_clearance(psi,rho)
    e=s6.search_pose(p,30,psi,rho,kappa=1.0,require_hard=False,n_polar=4,n_az=12,n_s=12,refine=0)
    if e is None:
      print(rho,psi,"sep%.2f rc%.1f"%(sep,rc),"no pose")
    else:
      print(rho,psi,"sep%.2f rc%.1f V%.2f hard%s beta%.1f roll%.1f sight%.1f"%(sep,rc,e["V"],e["usable_hard"],e["beta"],e["roll"],e["sight_rod_clearance"]))
