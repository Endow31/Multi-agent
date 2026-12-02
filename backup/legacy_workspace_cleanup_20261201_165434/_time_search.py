import sys,time,numpy as np
sys.path.insert(0,"sim")
import scene_v6 as s6
p=np.asarray(s6.PORTS["U_mid"][0],float)
t=time.time(); e=s6.search_pose(p,30,80,16,kappa=1.0,require_hard=False,refine=1); print("sec",time.time()-t)
print(None if e is None else {k:(round(v,3) if isinstance(v,float) else v) for k,v in e.items() if k in ("V","cover","theta","beta","depth","roll","usable_hard","s")})
