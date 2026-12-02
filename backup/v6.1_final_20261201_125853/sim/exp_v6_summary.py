# -*- coding: utf-8 -*-
"""E67: machine-readable v6 summary used by the report, figures and QA.

Every number here is computed from e60--e68; nothing is typed by hand.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")


def L(name):
    return json.load(open(os.path.join(RES, name), encoding="utf-8"))


g60 = L("e60_v6_grid.json")
g61 = L("e61_v6_pure_retraction.json")
g62 = L("e62_v6_active_switch.json")
g63 = L("e63_v6_insertion_roll.json")
g64 = L("e64_v6_closed_loop.json")
g65 = L("e65_v6_timing.json")
g66 = L("e66_v6_nopose_diag.json")
g68 = L("e68_v6_nonconvex.json")

ports = list(g60["ports"].keys())
deltas = [int(d) for d in g60["deltas"]]
kappas = [int(k) for k in g60["kappas"]]

grid_counts = {}
grid_total = {}
for k in kappas:
    grid_counts[str(k)] = {}
    grid_total[str(k)] = {}
    for p in ports:
        grid_counts[str(k)][p] = {}
        grid_total[str(k)][p] = {}
        for d in deltas:
            rows = [r for r in g60["rows"] if r["port"] == p and int(r["delta"]) == d
                    and int(r["kappa"]) == k]
            grid_counts[str(k)][p][str(d)] = int(sum(bool(r["usable_hard"]) for r in rows))
            grid_total[str(k)][p][str(d)] = len(rows)

def exposed_first(rows, key):
    out = {}
    for k in g61["kappas"]:
        out[str(int(k))] = {}
        for rho in g61["rho"]:
            grp = sorted([r for r in rows if r["kappa"] == k and r["rho"] == rho],
                         key=lambda r: r["psi"])
            first = next((r for r in grp if r["exposed"] >= 0.90), None)
            out[str(int(k))][str(int(rho))] = None if first is None else float(first["psi"])
    return out

first_exp = exposed_first(g61["rows"], "psi")

# Delta-specific first fully exposed psi, aggregated directly from the grid.
grid_first_exposed = {}
for k in kappas:
    grid_first_exposed[str(k)] = {}
    for p in ports:
        grid_first_exposed[str(k)][p] = {}
        for d in deltas:
            grid_first_exposed[str(k)][p][str(d)] = {}
            for rho in g60["rho"]:
                grp = sorted([r for r in g60["rows"] if r["port"] == p
                              and int(r["delta"]) == d and int(r["kappa"]) == k
                              and float(r["rho"]) == float(rho)],
                             key=lambda r: r["psi"])
                first = next((r for r in grp if r["exposed"] >= 0.90), None)
                grid_first_exposed[str(k)][p][str(d)][str(int(rho))] = (
                    None if first is None else float(first["psi"]))

pure = {}
for k in g61["kappas"]:
    pure[str(int(k))] = {}
    for rho in g61["rho"]:
        grp = [r for r in g61["rows"] if r["kappa"] == k and r["rho"] == rho]
        pure[str(int(k))][str(int(rho))] = dict(
            active_hard=int(sum(bool((r["active"] or {}).get("usable_hard")) for r in grp)),
            fixed_hard=int(sum(bool((r["fixed"] or {}).get("usable_hard")) for r in grp)),
            n=len(grp),
            max_exposed=float(max(r["exposed"] for r in grp)),
            first_exposed=first_exp[str(int(k))][str(int(rho))],
            psi150_shift=float(next(r["target_shift"] for r in grp if r["psi"] == 150.0)),
            psi150_tilt=float(next(r["normal_tilt"] for r in grp if r["psi"] == 150.0)),
            psi150_z=float(next(r["target"][2] for r in grp if r["psi"] == 150.0)),
            psi150_nz=float(next(r["normal"][2] for r in grp if r["psi"] == 150.0)))

switch = {}
for dx in g62["dx"]:
    rows = [r for r in g62["rows"] if r["dx"] == dx]
    switch[str(int(dx))] = dict(
        n=len(rows), exposed=int(sum(r["exposed"] >= 0.90 for r in rows)),
        hard=int(sum(bool(r.get("usable_hard")) for r in rows)),
        meanV=float(np.mean([r.get("V") if r.get("V") is not None else 0.0 for r in rows])))

ins = {}
for d in (0, 30, 70):
    for ds in g63["ds"]:
        rows = [r for r in g63["insertion"] if r["delta"] == d and r["ds"] == ds]
        ins["%d/%d" % (d, int(ds))] = None if not rows else dict(
            n=len(rows),
            V=[float(r["V"]) if r["V"] is not None else 0.0 for r in rows],
            theta=[r["theta"] for r in rows if r["theta"] is not None],
            depth=[r["depth"] for r in rows if r["depth"] is not None])
roll = {}
for d in (0, 30, 70):
    rows = [r for r in g63["roll"] if r["delta"] == d]
    roll[str(d)] = dict(
        n=len(rows),
        aim_der=dict(hard=int(sum(r["aim_der"]["hard"] for r in rows)),
                     V=float(np.mean([r["aim_der"]["V"] for r in rows])),
                     abs_roll=float(np.mean([abs(r["aim_der"]["inplane"]) for r in rows]))),
        aim_raw=dict(hard=int(sum(r["aim_raw"]["hard"] for r in rows)),
                     V=float(np.mean([r["aim_raw"]["V"] for r in rows])),
                     abs_roll=float(np.mean([abs(r["aim_raw"]["inplane"]) for r in rows]))),
        up_der=dict(hard=int(sum(r["up_der"]["hard"] for r in rows)),
                    V=float(np.mean([r["up_der"]["V"] for r in rows])),
                    abs_roll=float(np.mean([abs(r["up_der"]["inplane"]) for r in rows]))))

closed = {}
for k in ("kappa0", "kappa1"):
    closed[k] = {}
    for m, v in g64["results"][k].items():
        closed[k][m] = dict(
            succ=float(v["succ"]), meanV=float(v["meanV"]),
            first_success=v.get("first_success"),
            timing=v["timing"], online=v.get("online_timing", {}),
            plan_once=float(v.get("plan_sec_once", 0.0)),
            definition=v.get("definition", ""),
            offline=v.get("offline", {}),
            psi_end=float(v["psi_end"]))
timing = dict(p50=float(g65["p50_end_to_end_ms"]), p99=float(g65["p99_end_to_end_ms"]),
              states=g65["states"])

diag = {}
for k in kappas:
    for d in deltas:
        key = "k%d/d%d" % (k, d)
        rows = [r for r in g66["rows"] if int(r["kappa"]) == k and int(r["delta"]) == d]
        counts = {}
        for r in rows:
            ff = r["first_failure"] or "none"
            counts[ff] = counts.get(ff, 0) + 1
        diag[key] = counts

nonconvex = dict(
    version=g68["version"], port=g68["port"], delta=float(g68["delta"]),
    kappa=float(g68["kappa"]), psi=float(g68["psi"]), rho=float(g68["rho"]),
    initial_eval=g68["initial_eval"], rescued=bool(g68["rescued"]),
    slow_plan=g68["slow_plan"],
    arms={m: {q: v[q] for q in v if q != "rows"}
          for m, v in g68["arms"].items()})

out = dict(version="v6.1", grid_counts=grid_counts, grid_total=grid_total,
           first_exposed=first_exp, grid_first_exposed=grid_first_exposed,
           pure=pure, switch=switch,
           insertion=ins, roll=roll, closed=closed, timing=timing,
           diag=diag, nonconvex=nonconvex,
           timing_summary=dict(p50_ms=float(g65["p50_end_to_end_ms"]),
                               p99_ms=float(g65["p99_end_to_end_ms"]),
                               per_state=g65["states"]),
           sources=["e60_v6_grid.json", "e61_v6_pure_retraction.json",
                    "e62_v6_active_switch.json", "e63_v6_insertion_roll.json",
                    "e64_v6_closed_loop.json", "e65_v6_timing.json",
                    "e66_v6_nopose_diag.json", "e68_v6_nonconvex.json"])
json.dump(out, open(os.path.join(RES, "e67_v6_summary.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("wrote e67_v6_summary.json")
