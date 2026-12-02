# -*- coding: utf-8 -*-
"""E46: fixed-pose retraction sweep, one 2D trajectory per dx.

A single scope pose is fixed for the whole sweep (chosen at the best L for the
nominal target), then L is ramped 0..48 mm.  Nothing about the scope changes.
This is the direct evidence for "fixed camera + fixed pull direction cannot
expose a lateral target".
"""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_v4 as sv
import rigid_scope as rs
import feasibility_sim as fs

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
LS = [0,4,8,12,16,20,24,28,32,36,40,44]
DXS = [0,-8,-16,-24]
PORT = np.array(sv.PORTS["P_high"], float)
DELTA = 30.0
# fixed pose = best pose for dx=0 over the whole L sweep (see e45)
FIXED = dict(C=np.array([68.1,-24.8,45.4]), roll=-142.8)

def run():
    t0=time.time(); out={}
    for dx in DXS:
        rows=[]
        for L in LS:
            P=sv.mesh(L); pos,nrm,t,n=sv.target_patch(dx,1.0,P)
            ex,clr=sv.separation_mask(P,pos,4.0)
            C=FIXED["C"]; roll=FIXED["roll"]
            if not sv.valid_tip(PORT,C,P[fs.TRIS],flap=P):
                rows.append(dict(L=L,V=0.0,theta=None,alpha=None,exposed=float(ex.mean()),
                                 clear_max=float(clr.max()),fov=0.0,inc_pass=0.0,valid=False))
                continue
            v=rs.RigidScope(PORT,DELTA,roll,fov_half=sv.FOV_HALF).evaluate(
                C,pos,nrm,occluder=P[fs.TRIS],point_mask=ex)
            rows.append(dict(L=L,V=v["usable"],theta=v["theta"],alpha=v["alpha"],
                             exposed=float(ex.mean()),clear_max=float(clr.max()),
                             fov=v["fov"],inc_pass=v["inc_pass"],valid=True))
        out[str(dx)]=dict(dx=dx,rows=rows,
                          Vmax=max(r["V"] for r in rows),
                          firstL=next((r["L"] for r in rows if r["V"]>=sv.VSTAR),None))
        print("dx=%3d Vmax=%.2f firstL=%s (%.1fs)"%(dx,out[str(dx)]["Vmax"],out[str(dx)]["firstL"],time.time()-t0),flush=True)
    json.dump(dict(Vstar=sv.VSTAR,port=PORT.tolist(),port_name="P_high",delta=DELTA,
                   pose=dict(C=FIXED["C"].tolist(),roll=FIXED["roll"]),L=LS,results=out),
              open(os.path.join(RES,"e46_fixed_sweep.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    print("wrote e46_fixed_sweep.json")
if __name__=="__main__": run()
