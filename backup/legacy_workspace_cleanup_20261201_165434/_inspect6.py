import json, numpy as np
d=json.load(open("sim/results/e61_v6_pure_retraction.json",encoding="utf-8"))
rows=d["rows"]
for k in (0.0,1.0):
    for rho in d["rho"]:
        s=[r for r in rows if r["kappa"]==k and r["rho"]==rho]
        fe=[r["psi"] for r in s if r["exposed"]>=0.999999]
        fixed=sum(1 for r in s if r["fixed"] and r["fixed"]["usable_hard"])
        active=sum(1 for r in s if r["active"] and r["active"]["usable_hard"])
        print("PURE",k,rho,"first_exp",min(fe) if fe else None,"maxexp",round(max(r["exposed"] for r in s),3),"fixed_hard",fixed,"active_hard",active)
print("--- insertion ranges")
e=json.load(open("sim/results/e63_v6_insertion_roll.json",encoding="utf-8"))
for de in (0.0,30.0,70.0):
    for ds in (-20.0,0.0,20.0,40.0):
        s=[r for r in e["insertion"] if r["delta"]==de and r["ds"]==ds and r["plausible"]]
        if s:
            V=[r["V"] for r in s]; th=[r["theta"] for r in s]; dep=[r["depth"] for r in s]
            print("INS",de,ds,"n",len(s),"Vmed",round(float(np.median(V)),3),"Vrange",round(min(V),3),round(max(V),3),"th",round(min(th),2),round(max(th),2),"dep",round(min(dep),1),round(max(dep),1))
        else:
            print("INS",de,ds,"no plausible")
print("--- roll summary")
for de in (0.0,30.0,70.0):
    s=[r for r in e["roll"] if r["delta"]==de]
    for tag in ("aim_der","aim_raw","up_der","up_raw"):
        vv=[r[tag] for r in s if r[tag] is not None]
        print("ROLL",de,tag,"n",len(vv),"hard",sum(1 for q in vv if q["hard"]))
    print("ROLL",de,"resid_raw_med",round(float(np.median([abs(r["aim_raw"]["inplane"]) for r in s])),2),"resid_der_med",round(float(np.median([abs(r["aim_der"]["inplane"]) for r in s])),2),"droll_med",round(float(np.median([r["droll"] for r in s])),2))
