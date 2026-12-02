import json
d=json.load(open("sim/results/e63_v6_insertion_roll.json",encoding="utf-8"))
for de in (0.0,30.0,70.0):
    s=[r for r in d["roll"] if r["delta"]==de]
    print("DELTA",de,"n",len(s))
    for tag in ("aim_der","aim_raw","up_der","up_raw"):
        vv=[r[tag] for r in s if r[tag] is not None]
        if vv:
            import numpy as np
            print(" ",tag,"Vmean",round(float(np.mean([q["V"] for q in vv])),3),"Vmed",round(float(np.median([q["V"] for q in vv])),3),"hard",sum(1 for q in vv if q["hard"]),"inplane_mean",round(float(np.mean([abs(q["inplane"]) for q in vv])),1))
    print(" droll mean",round(float(np.mean([r["droll"] for r in s])),1))
