import json, numpy as np, sys
sys.path.insert(0,"sim")
import scene_v6 as s6
g=json.load(open("sim/results/e60_v6_grid.json",encoding="utf-8"))
r=[q for q in g["rows"] if q["port"]=="U_mid" and q["delta"]==30 and q["kappa"]==1 and q["psi"]==80 and q["rho"]==16][0]
print({k:r[k] for k in ("V","cover","exposed","theta","alpha","beta","roll","depth","tip","axis","shaft","s","clearance","sight_rod_clearance","rod_clearance")})
print("port",s6.PORTS["U_mid"],"PR",s6.P_R)
pos,nrm,t,n=s6.target_patch(80,16,lam=1)
print("t",t,"n",n,"gp",s6.grasp_point(80,16))
print("curve max",max(s6.curve(80,16,481)[0]))
