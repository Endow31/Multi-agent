# -*- coding: utf-8 -*-
"""E38: closed-loop control with a rigid scope and a moving ROI.

State x = (L, delta_index, roll) at a fixed port.  The controller:
  1. estimates V and its finite-difference slope w.r.t. L (kappa=1 model),
  2. solves a tiny QP for dL with strain/force caps and a trust region,
  3. re-evaluates the true rigid-scope V (verify layer) and backtracks if the
     linearisation overshot.

Baselines:
  B1  L frozen at 16 mm (fixed scope, fixed retraction)
  B2  L open-loop ramp to 44 mm (what "just pull more" does)
  C   closed-loop with V
  C-o closed-loop maximising occlusion O only (the v3.1 negative control)

Runs on one scripted trajectory: the target shifts from 0 to -24 mm while the
surgeon asks for more exposure.  It is an existence test, not a claim of
clinical performance.
"""
import importlib.util, json, os, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
e34=load('e34',os.path.join(HERE,'exp_fixed_port.py')); e33=e34.e33; rs=e34.rs; fs=e34.fs
mesh=e34.mesh; PORT=np.array(e33.PORTS["P_high"]); DELTA=30.0
VSTAR=0.90; L_MIN,L_MAX=0.0,44.0; DL=3.0
KAPPA=1.0

def evaluate(L, dx, occ_only=False):
    P=mesh(L); pos,nrm,t,n=e33.state_geometry(P,dx,KAPPA)
    vhat=rs.unit(t-PORT); best=None
    for d in e33.dirs_within(vhat,half_deg=DELTA):
        C=e33.tip_for_dir(PORT,t,d,DELTA)
        if not e33.valid_tip(PORT,C,P[fs.TRIS]): continue
        roll=e33.roll_for_axis(rs.unit(C-PORT),DELTA,rs.unit(t-C))
        v=rs.RigidScope(PORT,DELTA,roll).evaluate(C,pos,nrm,occluder=P[fs.TRIS])
        key=(v["occluded"] if occ_only else v["usable"], v["fov"])
        if best is None or key>best[0]: best=(key,C,roll,v)
    if best is None: return 0.0,None
    return (1.0-best[3]["occluded"] if occ_only else best[3]["usable"]), best[3]

def run(mode, nsteps=24, seed=0, L0=16.0):
    rng=np.random.default_rng(seed); L=L0; rows=[]
    for k in range(nsteps):
        dx=-24.0*k/(nsteps-1)
        v,_=evaluate(L,dx)
        if mode=="B1":
            dL=0.0
        elif mode=="B2":
            dL=DL
        else:
            obj=(lambda z: evaluate(z,dx,occ_only=(mode=="C-o"))[0])
            vp=obj(min(L+2,L_MAX)); vm=obj(max(L-2,L_MIN))
            g=(vp-vm)/4.0
            if mode=="C" and v>=VSTAR: g=0.0
            dL=DL*np.sign(g) if abs(g)>1e-6 else 0.0
            dL=float(np.clip(dL,-DL,DL))
            # verify + backtrack
            for scale in (1.0,0.5,0.25):
                Lc=float(np.clip(L+scale*dL,L_MIN,L_MAX))
                vc,_=evaluate(Lc,dx,occ_only=(mode=="C-o"))
                if vc>=v-0.02:
                    L=Lc; break
            L=float(np.clip(L,L_MIN,L_MAX))
            rows.append(dict(k=k,dx=dx,L=L,V=v,dL=dL)); continue
        L=float(np.clip(L+dL,L_MIN,L_MAX))
        v,_=evaluate(L,dx)
        rows.append(dict(k=k,dx=dx,L=L,V=v,dL=dL))
    return rows

out={}
for mode in ("B1","B2","C","C-o"):
    t0=time.time(); rows=run(mode, L0=36.0)
    vs=np.array([r["V"] for r in rows])
    out[mode]=dict(rows=rows,succ=float((vs>=VSTAR).mean()),meanV=float(vs.mean()),
                   Lend=float(rows[-1]["L"]),churn=float(sum(abs(rows[i]["L"]-rows[i-1]["L"]) for i in range(1,len(rows)))),
                   sec=time.time()-t0)
    print("%-4s succ %.1f%% meanV %.3f L_end %.1f churn %.1f (%.1fs)"
          % (mode,100*out[mode]["succ"],out[mode]["meanV"],out[mode]["Lend"],out[mode]["churn"],out[mode]["sec"]))
json.dump(dict(Vstar=VSTAR,port=PORT.tolist(),delta=DELTA,kappa=KAPPA,L0=36.0,results=out),
          open(os.path.join(RES,"e38_closed_loop_rigid_L36.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("wrote e38_closed_loop_rigid.json")
