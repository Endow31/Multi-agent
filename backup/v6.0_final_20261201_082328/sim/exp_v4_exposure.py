# -*- coding: utf-8 -*-
"""E42: v4 exposure/clearance map and fine dx grid (scene_v4 only)."""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_v4 as sv
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
LS = [0,4,8,12,16,20,24,28,32,36,40,44]
DXS = [0,-4,-8,-12,-16,-20,-24]
NEED = 4.0
def run():
    t0=time.time(); rows=[]
    for L in LS:
        P=sv.mesh(L)
        for dx in DXS:
            pos,nrm,t,n=sv.target_patch(dx,1.0,P)
            ex,clr=sv.separation_mask(P,pos,NEED)
            rows.append(dict(L=L,dx=dx,target=t.tolist(),normal=n.tolist(),
                             exposed=float(ex.mean()),clear_min=float(clr.min()),
                             clear_med=float(np.median(clr)),clear_max=float(clr.max()),
                             flap_center=sv.flap_point(P,[sv.ROI0[0],sv.ROI0[1]]).tolist()))
        print("L=%2d done %.1fs"%(L,time.time()-t0),flush=True)
    json.dump(dict(need=NEED,L=LS,dx=DXS,rows=rows),open(os.path.join(RES,"e42_exposure.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    print("wrote e42_exposure.json")
if __name__=="__main__": run()
