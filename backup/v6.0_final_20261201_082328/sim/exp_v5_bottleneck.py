# -*- coding: utf-8 -*-
"""E54: bottleneck decomposition from e50.  For each (port,delta,kappa,L) record
which gate binds: exposure, incidence, coverage, centering, standoff, clearance.
This is descriptive -- it reads e50, it does not re-optimise."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
g = json.load(open(os.path.join(RES, "e50_v5_grid.json"), encoding="utf-8"))
rows = []
for r in g["rows"]:
    if r["V"] is None:
        cls = "no_pose"
        why = "no admissible 4-DoF pose"
    elif r["usable_hard"]:
        cls = "usable"
        why = ""
    else:
        cand = []
        if r["exposed"] < 0.90: cand.append("exposure")
        if r["inc_ok_frac"] is not None and r["inc_ok_frac"] < 0.60: cand.append("incidence")
        if r["vis_frac"] is not None and r["vis_frac"] < 0.90: cand.append("occlusion")
        if r["cover"] is not None and r["cover"] < 0.90: cand.append("coverage")
        if r["ctr"] is not None and r["ctr"] < 0.60: cand.append("centering")
        if r["depth"] is not None and not (55.0 <= r["depth"] <= 130.0): cand.append("standoff")
        if r["clearance"] is not None and r["clearance"] <= 0: cand.append("clearance")
        cls = "+".join(cand) if cand else "subthreshold"
        why = "theta=%.1f" % r["theta"] if r["theta"] is not None else ""
    rows.append(dict(port=r["port"], delta=r["delta"], kappa=r["kappa"], L=r["L"],
                     V=r["V"], exposed=r["exposed"], theta=r["theta"],
                     inc_ok_frac=r["inc_ok_frac"], cover=r["cover"], ctr=r["ctr"],
                     depth=r["depth"], clearance=r["clearance"], cls=cls, why=why))
json.dump(dict(version="v5.1", rows=rows), open(os.path.join(RES, "e54_v5_bottleneck.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("wrote e54_v5_bottleneck.json", len(rows))
