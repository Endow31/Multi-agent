# -*- coding: utf-8 -*-
"""E44: material-coupling (kappa) sweep on scene_v4, fixed port P_high."""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_v4 as sv
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
LS = [0,8,16,24,32,40,44]
DXS = [0,-8,-16,-24]
KAPPAS = [0.0,0.25,0.5,1.0]
def run():
    t0=time.time(); out={}
    for kappa in KAPPAS:
        rows=[]
        for L in LS:
            P=sv.mesh(L)
            for dx in DXS:
                r=sv.best_view(P,30.0,dx,L,kappa=kappa,port=sv.PORTS["P_high"])
                pos,nrm,t,n=sv.target_patch(dx,kappa,P)
                ex,clr=sv.separation_mask(P,pos,4.0)
                if r is None:
                    rows.append(dict(L=L,dx=dx,usable=0.0,theta=None,alpha=None,
                                     exposed=float(ex.mean()),clear_max=float(clr.max()),
                                     tip=None,roll=None))
                else:
                    v=r["v"]
                    rows.append(dict(L=L,dx=dx,usable=v["usable"],theta=v["theta"],
                                     alpha=v["alpha"],exposed=float(ex.mean()),
                                     clear_max=float(clr.max()),tip=r["tip"].tolist(),
                                     roll=float(r["roll"])))
        out[str(kappa)]=dict(rows=rows,
                             n_ok=sum(1 for r in rows if r["usable"]>=sv.VSTAR),
                             meanV=float(np.mean([r["usable"] for r in rows])))
        print("kappa %.2f  %2d/%2d  meanV %.3f  (%.0fs)"%(kappa,out[str(kappa)]["n_ok"],len(rows),out[str(kappa)]["meanV"],time.time()-t0),flush=True)
    json.dump(dict(Vstar=sv.VSTAR,port=sv.PORTS["P_high"],delta=30.0,
                   L=LS,dx=DXS,kappas=KAPPAS,results=out),
              open(os.path.join(RES,"e44_kappa.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    print("wrote e44_kappa.json")
if __name__=="__main__": run()
