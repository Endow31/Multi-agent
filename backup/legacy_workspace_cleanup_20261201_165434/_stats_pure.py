import json, numpy as np
p = json.load(open("sim/results/e61_v6_pure_retraction.json", encoding="utf-8"))
for k in (0.,1.):
  for rho in p["rho"]:
    rows=[r for r in p["rows"] if r["kappa"]==k and r["rho"]==rho]
    print(k,rho,"activeHard",sum(bool(r["active"] and r["active"]["usable_hard"]) for r in rows),"fixedHard",sum(bool(r["fixed"] and r["fixed"]["usable_hard"]) for r in rows),"firstExp",next((r["psi"] for r in rows if r["exposed"]>=.9),None),"maxExp",round(max(r["exposed"] for r in rows),3))
