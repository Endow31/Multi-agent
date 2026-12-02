# -*- coding: utf-8 -*-
"""E45: one fixed scope pose per target shift dx (pose frozen across L).

This isolates the question the user asked: for a given target location, can a
single fixed camera pose plus retraction alone reach V>=0.9, and at what L?

For each dx we choose the best single pose over the whole L sweep (offline
upper bound for a fixed camera aimed at that target), then report the V(L)
curve and the first L that reaches V*.
"""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_v4 as sv
import rigid_scope as rs
import feasibility_sim as fs

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
LS = [0,8,12,16,20,24,28,32,36,40,44]
DXS = [0,-8,-16,-24]
PORT = np.array(sv.PORTS["P_high"], float)
DELTA = 30.0

def states_for(dx):
    out=[]
    for L in LS:
        P=sv.mesh(L); pos,nrm,t,n=sv.target_patch(dx,1.0,P)
        ex,clr=sv.separation_mask(P,pos,4.0)
        out.append(dict(L=L,P=P,pos=pos,nrm=nrm,t=t,n=n,ex=ex,clr=clr))
    return out

def eval_pose(st, C, roll):
    if not sv.valid_tip(PORT, C, st["P"][fs.TRIS], flap=st["P"]):
        return None
    v=rs.RigidScope(PORT, DELTA, roll, fov_half=sv.FOV_HALF).evaluate(
        C, st["pos"], st["nrm"], occluder=st["P"][fs.TRIS], point_mask=st["ex"])
    return v

def candidates(dx):
    ref=sv.target_patch(dx,1.0,sv.mesh(32))[2]
    out=[]
    for r in (40.0,50.0,60.0,70.0,80.0):
        for el in (15.0,22.0,29.0,36.0,43.0,50.0):
            for az in (-60.0,-40.0,-20.0,0.0,20.0,40.0,60.0):
                v=np.array([np.cos(np.deg2rad(el))*np.cos(np.deg2rad(az)),
                            np.cos(np.deg2rad(el))*np.sin(np.deg2rad(az)),
                            np.sin(np.deg2rad(el))])
                C=ref+r*v
                if not (sv.TIP_Z_MIN<=C[2]<=sv.TIP_Z_MAX): continue
                if not (sv.SHAFT_MIN<=np.linalg.norm(C-PORT)<=sv.SHAFT_MAX): continue
                axis=rs.unit(ref-C)
                for off in (-60.0,-30.0,0.0,30.0,60.0):
                    roll=sv.roll_for_axis(rs.unit(C-PORT),DELTA,axis)+off
                    out.append((C,roll))
    # dedupe
    seen=set(); uniq=[]
    for C,roll in out:
        key=tuple(np.round(C,2).tolist())+ (round(float(roll)%360.0,2),)
        if key in seen: continue
        seen.add(key); uniq.append((np.asarray(C,float),float(roll)))
    return uniq

def run():
    t0=time.time(); out={}
    for dx in DXS:
        sts=states_for(dx); cds=candidates(dx); best=None
        for C,roll in cds:
            vs=[]; ok=True
            for st in sts:
                v=eval_pose(st,C,roll)
                if v is None: vs.append(0.0)
                else: vs.append(v["usable"])
            vs=np.array(vs)
            sc=(int((vs>=sv.VSTAR).sum()),float(vs.mean()))
            if best is None or sc>best[0]:
                best=(sc,vs,C,roll)
        sc,vs,C,roll=best
        # first L with V>=V*; also compute theta/alpha at that state
        okL=[L for L,v in zip(LS,vs) if v>=sv.VSTAR]
        first=okL[0] if okL else None
        detail=[]
        for st,v in zip(sts,vs):
            vv=eval_pose(st,C,roll)
            detail.append(dict(L=st["L"],V=float(v),
                               theta=(None if vv is None else float(vv["theta"])),
                               alpha=(None if vv is None else float(vv["alpha"])),
                               exposed=float(st["ex"].mean()),
                               clear_max=float(st["clr"].max())))
        out[str(dx)]=dict(dx=dx,n_ok=int(sc[0]),meanV=float(sc[1]),firstL=first,
                          C=np.round(C,2).tolist(),roll=float(roll),
                          shaft=float(np.linalg.norm(C-PORT)),
                          rows=detail)
        print("dx=%3d  n %d/%d  mean %.3f firstL %s  C %s roll %.1f (%.0fs)"
              %(dx,sc[0],len(LS),sc[1],first,np.round(C,1),roll,time.time()-t0),flush=True)
    json.dump(dict(Vstar=sv.VSTAR,port=PORT.tolist(),port_name="P_high",delta=DELTA,
                   L=LS,results=out),open(os.path.join(RES,"e45_fixed_per_dx.json"),"w",encoding="utf-8"),
              ensure_ascii=False,indent=1)
    print("wrote e45_fixed_per_dx.json")
if __name__=="__main__": run()
