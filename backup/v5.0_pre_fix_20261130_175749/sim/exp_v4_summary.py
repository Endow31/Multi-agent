# -*- coding: utf-8 -*-
"""E41: v4 summaries derived only from e40_grid.json (no recomputation)."""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
g = json.load(open(os.path.join(RES, "e40_grid.json"), encoding="utf-8"))
R = g["results"]; LS = g["L"]; DXS = g["dx"]; VSTAR = g["Vstar"]
keys = sorted(R)
states = [(r["L"], r["dx"]) for r in R[keys[0]]["rows"]]

def val(k, L, dx):
    return next(r["usable"] for r in R[k]["rows"] if r["L"] == L and r["dx"] == dx)

def row(k, L, dx):
    return next(r for r in R[k]["rows"] if r["L"] == L and r["dx"] == dx)

means = {k: float(np.mean([val(k, L, dx) for L, dx in states])) for k in keys}
b2 = max(keys, key=lambda k: (means[k], R[k]["n_ok"]))
rows = []
for L, dx in states:
    r = dict(L=L, dx=dx,
             B1w_30=val("P_high_d30", L, dx),
             B1b_70=val("P_high_d70", L, dx),
             B2=val(b2, L, dx),
             B3=max(val(k, L, dx) for k in keys))
    rows.append(r)

def summ(f):
    v = np.array([r[f] for r in rows])
    return dict(success=float((v >= VSTAR).mean()), meanV=float(v.mean()),
                n_ok=int((v >= VSTAR).sum()), n=len(v))

# incidence statistics: is theta the binding constraint?
th = [row("P_high_d30", L, dx)["theta"] for L, dx in states
      if row("P_high_d30", L, dx)["theta"] is not None and row("P_high_d30", L, dx)["usable"] > 0]
occ = [row("P_high_d30", L, dx)["occluded"] for L, dx in states if row("P_high_d30", L, dx)["usable"] > 0]

# fragmented windows for the two nominal rigs
win = {}
for k in ("P_high_d30", "P_high_d70", "P_off58_d70"):
    for dx in DXS:
        ok = [L for L in LS if val(k, L, dx) >= VSTAR]
        runs = []
        for L in ok:
            if runs and L - runs[-1][-1] == 4:
                runs[-1].append(L)
            else:
                runs.append([L])
        win["%s|%d" % (k, dx)] = [[int(a[0]), int(a[-1])] for a in runs]

# failure gallery: cells that are usable at some L but blocked at a mid L
gaps = []
for k in ("P_high_d30", "P_high_d70"):
    for dx in DXS:
        for i, L in enumerate(LS):
            v = val(k, L, dx)
            if 0 < v < VSTAR and any(val(k, L2, dx) >= VSTAR for L2 in LS if L2 != L):
                gaps.append(dict(rig=k, dx=dx, L=L, V=round(v, 3)))

out = dict(Vstar=VSTAR, states=len(states), L=LS, dx=DXS,
           best_offline=dict(key=b2, port=R[b2]["port"], delta=R[b2]["delta"],
                             meanV=means[b2], n_ok=R[b2]["n_ok"]),
           per_rig={k: dict(port=R[k]["port"], delta=R[k]["delta"],
                            n_ok=R[k]["n_ok"], meanV=R[k]["meanV"]) for k in keys},
           summary={f: summ(f) for f in ("B1w_30", "B1b_70", "B2", "B3")},
           rows=rows, windows=win, gaps=gaps,
           theta_stats=dict(n=len(th), min=float(np.min(th)), median=float(np.median(th)),
                            p90=float(np.percentile(th, 90)), max=float(np.max(th))),
           occluded_stats=dict(median=float(np.median(occ)), mean=float(np.mean(occ))))
json.dump(out, open(os.path.join(RES, "e41_v4_summary.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("best offline", out["best_offline"])
for f, s in out["summary"].items():
    print("%-8s %2d/%2d  %5.1f%%  meanV %.3f" % (f, s["n_ok"], s["n"], 100*s["success"], s["meanV"]))
print("theta", out["theta_stats"])
print("gaps", len(gaps))
for k, v in win.items():
    print(k, v)
