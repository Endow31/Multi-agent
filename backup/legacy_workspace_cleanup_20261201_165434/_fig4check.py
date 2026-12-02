# -*- coding: utf-8 -*-
import json
from pathlib import Path
d=json.loads(Path("sim/results/e60_v6_grid.json").read_text(encoding="utf-8"))
for pn in ("U_mid","U_right","U_left","L_low"):
    r=[x for x in d["rows"] if x["port"]==pn and x["delta"]==30.0 and x["kappa"]==1.0 and x["psi"]==80.0 and x["rho"]==16.0][0]
    print(pn, "V", round(r["V"],4) if r["V"] is not None else None, "theta", round(r["theta"],2) if r["theta"] else None, "beta", round(r["beta"],2) if r["beta"] else None, "hard", r["usable_hard"])
print()
for pn in ("U_mid","U_right","U_left","L_low"):
    r=[x for x in d["rows"] if x["port"]==pn and x["delta"]==30.0 and x["kappa"]==1.0][0]
    print(pn, "tip", [round(v,2) for v in r["tip"]] if r["tip"] else None, "port", [round(v,2) for v in d["ports"][pn]["pos"]], "beta_nom", round(r["beta_nom"],2))
