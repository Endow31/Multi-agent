# -*- coding: utf-8 -*-
"""E47: usable windows and mechanical budget on scene_v4.

Outputs, for fixed P_high rigs, the visual window [Lmin,Lmax] with V>=V*, the
mechanical window from strain/force caps, and their intersection.  Empty
windows are kept explicitly (they are results, not missing values).
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
VSTAR = 0.90; EPS_CAP = 0.03; F_CAP = 1.5

def runs(ok_L, step=4):
    out=[]; cur=[]
    for L in ok_L:
        if cur and L-cur[-1]==step: cur.append(L)
        else:
            if cur: out.append([cur[0],cur[-1]])
            cur=[L]
    if cur: out.append([cur[0],cur[-1]])
    return out

g=json.load(open(os.path.join(RES,"e40_grid.json"),encoding="utf-8"))
R=g["results"]; LS=g["L"]; DXS=g["dx"]
mech=np.array(json.load(open(os.path.join(RES,"_mech_L.json"),encoding="utf-8")),float)
mech_ok=(mech[:,1]<=EPS_CAP)&(mech[:,2]<=F_CAP)
mech_L=mech[mech_ok,0]
mech_win=[float(mech_L.min()),float(mech_L.max())] if len(mech_L) else None

rows=[]
for key in ("P_high_d30","P_high_d70","P_off58_d70"):
    for dx in DXS:
        V=np.array([next(r["usable"] for r in R[key]["rows"] if r["L"]==L and r["dx"]==dx) for L in LS])
        ok=[int(L) for L,v in zip(LS,V) if v>=VSTAR]
        vis=runs(ok)
        joint=[]
        if mech_win is not None:
            for a,b in vis:
                lo=max(a,mech_win[0]); hi=min(b,mech_win[1])
                if lo<=hi: joint.append([lo,hi])
        rows.append(dict(key=key,port=R[key]["port"],delta=R[key]["delta"],dx=dx,
                         L=[int(x) for x in LS],V=V.tolist(),
                         visual_windows=vis,joint_windows=joint,
                         firstL=(ok[0] if ok else None),
                         Vmax=float(V.max()),V44=float(V[-1])))
        print("%-14s dx=%3d vis=%s joint=%s Vmax=%.2f"%(key,dx,vis,joint,float(V.max())))

out=dict(Vstar=VSTAR,eps_cap=EPS_CAP,force_cap=F_CAP,
         mech_L=mech[:,0].tolist(),mech_strain=mech[:,1].tolist(),mech_force=mech[:,2].tolist(),
         mechanical_window=mech_win,rows=rows)
json.dump(out,open(os.path.join(RES,"e47_window.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("mechanical window",mech_win)
print("wrote e47_window.json")
