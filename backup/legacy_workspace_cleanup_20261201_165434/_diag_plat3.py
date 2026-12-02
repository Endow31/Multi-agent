import sys,numpy as np
sys.path.insert(0,"sim")
import exp_v6_closed_loop as cl
p=np.asarray(cl.s6.PORTS["U_mid"][0],float)
for psi,rho in [(52,10),(56,10),(60,10),(64,10),(68,10),(72,10),(80,10),(52,16),(72,16)]:
 x=np.array([22.,180.,190.,0.,psi,rho]);g=cl.geometry(x,p,1.0)
 print(psi,rho,"prog%.3f exp%.2f theta%.1f sight%.1f shaft%.1f"% (g["progress"],g["exposed"],g["theta"],g["sight_clear"],g["shaft_clear"]))
 e=cl.true_eval(x,p,1.0); print("  true V",None if e is None else round(e["V"],3),"geom",None if e is None else round(e["geom_exposed"],2),"hard",None if e is None else e["usable_hard"])
