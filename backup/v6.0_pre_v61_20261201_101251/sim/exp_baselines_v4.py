# -*- coding: utf-8 -*-
"""E37: fair baselines from the final fixed-port rigid-scope grid.

B1w  worst realistic rig: P_high + 30 deg
B1b  same port, 70 deg
B2   offline-best single port + bevel over the whole state grid
B3   per-state re-port upper bound (trocar moved for every state)
"""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
e34 = json.load(open(os.path.join(RES, "e34_fixed_port.json"), encoding="utf-8"))
VSTAR = e34["Vstar"]
combos = e34["results"]
keys = sorted(combos)
states = [(r["L"], r["dx"]) for r in combos["P_high_d30"]["rows"]]

def fmt(pname, delta):
    return "%s_d%02d" % (pname, int(delta))

def value(key, L, dx):
    rows = combos[key]["rows"]
    return next(r["usable"] for r in rows if r["L"] == L and r["dx"] == dx)

rows = []
for L, dx in states:
    r = dict(L=L, dx=dx,
             B1w_30=value(fmt("P_high", 30), L, dx),
             B1b_70=value(fmt("P_high", 70), L, dx))
    r["B3_repo"] = max(value(k, L, dx) for k in keys)
    rows.append(r)

means = {k: float(np.mean([value(k, L, dx) for L, dx in states])) for k in keys}
b2key = max(keys, key=lambda k: (means[k], combos[k]["n_ok"]))
for r in rows:
    r["B2_best_fixed"] = value(b2key, r["L"], r["dx"])

def summ(field):
    v = np.array([r[field] for r in rows])
    return dict(success=float((v >= VSTAR).mean()), meanV=float(v.mean()))

out = dict(Vstar=VSTAR, states=len(rows),
           best_offline=dict(key=b2key, port=combos[b2key]["port"],
                             delta=combos[b2key]["delta"], meanV=means[b2key]),
           summary={k: summ(k) for k in
                    ("B1w_30", "B1b_70", "B2_best_fixed", "B3_repo")},
           rows=rows)
json.dump(out, open(os.path.join(RES, "e37_baselines.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("states", len(rows), "offline-best", out["best_offline"])
for k, v in out["summary"].items():
    print("%-14s success %5.1f%%  meanV %.3f" % (k, 100*v["success"], v["meanV"]))
