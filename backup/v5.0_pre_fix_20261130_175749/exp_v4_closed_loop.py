# -*- coding: utf-8 -*-
"""E48: closed-loop retraction control on scene_v4.

Modes
  B1  freeze L at 16 mm (fixed scope, fixed pull)
  B2  open-loop ramp to 44 mm ("just pull more")
  C   closed loop on usable visibility V
  C-o closed loop on uncovered fraction O only (negative control)
  C-r closed loop on V with re-aiming allowed (scope may re-aim each step)

The target slides from dx=0 to dx=-24 while the surgeon keeps asking for
more exposure.  The controller sees the true model but a finite-difference
slope, and every candidate is verified with the true model and backtracked.
"""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_v4 as sv
import rigid_scope as rs
import feasibility_sim as fs

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
PORT = np.array(sv.PORTS["P_high"], float); DELTA = 30.0
VSTAR = sv.VSTAR; L_MIN, L_MAX = 0.0, 44.0; DL = 3.0
KAPPA = 1.0

def eval_state(L, dx, occ_only=False, reaim=False, fixed=None):
    P = sv.mesh(L)
    pos, nrm, t, n = sv.target_patch(dx, KAPPA, P)
    ex, clr = sv.separation_mask(P, pos, 4.0)
    if reaim:
        r = sv.best_view(P, DELTA, dx, L, kappa=KAPPA, port=PORT)
        if r is None:
            return 0.0, 0.0, None, float(ex.mean())
        v = r["v"]
        obj = (1.0 - v["occluded"]) if occ_only else v["usable"]
        return obj, v["usable"], v, float(ex.mean())
    C, roll = fixed
    if not sv.valid_tip(PORT, C, P[fs.TRIS], flap=P):
        return 0.0, 0.0, None, float(ex.mean())
    v = rs.RigidScope(PORT, DELTA, roll, fov_half=sv.FOV_HALF).evaluate(
        C, pos, nrm, occluder=P[fs.TRIS], point_mask=ex)
    occ_exposed = float(1.0 - v["occluded"])
    obj = occ_exposed if occ_only else v["usable"]
    return obj, v["usable"], v, float(ex.mean())

# the fixed pose used by B1/B2/C/C-o: best single pose for dx=0 over L
FIXED = (np.array([68.1, -24.8, 45.4]), -142.8)

def run(mode, nsteps=25, L0=16.0, dx_end=-24.0):
    rows=[]; L=L0
    for k in range(nsteps):
        dx = dx_end * k / (nsteps - 1)
        reaim = (mode == "C-r")
        v, vt, vv, exf = eval_state(L, dx, occ_only=(mode == "C-o"), reaim=reaim, fixed=FIXED)
        if mode in ("B1", "B2"):
            dL = 0.0 if mode == "B1" else DL
        else:
            occ = (mode == "C-o")
            vp, _, _, ep = eval_state(min(L+2, L_MAX), dx, occ_only=occ, reaim=reaim, fixed=FIXED)
            vm, _, _, em = eval_state(max(L-2, L_MIN), dx, occ_only=occ, reaim=reaim, fixed=FIXED)
            if occ:
                # occlusion-only surrogate: maximise uncovered *and* exposure
                vp = float(ep) * vp
                vm = float(em) * vm
            g = (vp - vm) / 4.0
            if mode != "C-o" and v >= VSTAR:
                g = 0.0
            dL = DL * np.sign(g) if abs(g) > 1e-6 else 0.0
            dL = float(np.clip(dL, -DL, DL))
            for scale in (1.0, 0.5, 0.25):
                Lc = float(np.clip(L + scale * dL, L_MIN, L_MAX))
                vc, _, _, ec = eval_state(Lc, dx, occ_only=occ, reaim=reaim, fixed=FIXED)
                if occ:
                    vc = float(ec) * vc
                if vc >= v - 0.02:
                    L = Lc
                    break
        L = float(np.clip(L + dL, L_MIN, L_MAX))
        v, vt, vv, exf = eval_state(L, dx, occ_only=(mode == "C-o"), reaim=reaim, fixed=FIXED)
        rows.append(dict(k=k, dx=float(dx), L=float(L), V=float(vt), objective=float(v),
                         exposed=float(exf),
                         theta=(None if vv is None else float(vv["theta"])),
                         alpha=(None if vv is None else float(vv["alpha"]))))
    return rows

def main():
    t0=time.time(); out={}
    for mode in ("B1","B2","C","C-o","C-r"):
        rows=run(mode)
        vs=np.array([r["V"] for r in rows])
        out[mode]=dict(rows=rows,succ=float((vs>=VSTAR).mean()),meanV=float(vs.mean()),
                       Lend=float(rows[-1]["L"]),
                       churn=float(sum(abs(rows[i]["L"]-rows[i-1]["L"]) for i in range(1,len(rows)))),
                       sec=float(time.time()-t0))
        print("%-4s succ %5.1f%%  meanV %.3f  L_end %5.1f  churn %5.1f  (%.1fs)"
              %(mode,100*out[mode]["succ"],out[mode]["meanV"],out[mode]["Lend"],out[mode]["churn"],out[mode]["sec"]),flush=True)
    json.dump(dict(Vstar=VSTAR,port=PORT.tolist(),port_name="P_high",delta=DELTA,
                   kappa=KAPPA,fixed_pose=dict(C=FIXED[0].tolist(),roll=FIXED[1]),
                   L0=16.0,dx_end=-24.0,nsteps=25,results=out),
              open(os.path.join(RES,"e48_closed_loop.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    print("wrote e48_closed_loop.json")
if __name__=="__main__": main()
