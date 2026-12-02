# -*- coding: utf-8 -*-
"""E56: assemble the v5 headline summary from e50-e55."""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
def L(n): return json.load(open(os.path.join(RES, n), encoding="utf-8"))

g50 = L("e50_v5_grid.json"); g51 = L("e51_v5_dx.json"); g52 = L("e52_v5_insertion.json")
g53 = L("e53_v5_roll.json"); g54 = L("e54_v5_bottleneck.json")
g55 = L("e55_v5_closed_loop.json"); g55k0 = L("e55_v5_closed_loop_k0.json")
VSTAR = g50["Vstar"]

def grid_stats(rows):
    out = {}
    for k in g50["kappas"]:
        out[str(k)] = {}
        for de in g50["deltas"]:
            s = [r for r in rows if r["kappa"] == k and r["delta"] == de]
            out[str(k)][str(int(de))] = dict(
                n_hard=int(sum(1 for r in s if r["usable_hard"])),
                n=int(len(s)),
                firstL={p: (min([r["L"] for r in s if r["port"] == p and r["usable_hard"]])
                            if any(r["port"] == p and r["usable_hard"] for r in s) else None)
                        for p in g50["ports"]},
                Vmax=float(max([r["V"] for r in s if r["V"] is not None] or [0.0])))
    return out

def dx_stats(rows):
    out = {}
    for p in sorted({r["port"] for r in rows}):
        for de in sorted({r["delta"] for r in rows}):
            for k in sorted({r["kappa"] for r in rows}):
                s = [r for r in rows if r["port"] == p and r["delta"] == de and r["kappa"] == k and r["L"] >= 16]
                if not s: continue
                key = "%s_d%02d_k%d" % (p, int(de), int(k))
                out[key] = dict(
                    fixed_hard=int(sum(1 for r in s if r["fixed"]["usable_hard"])),
                    reaim_hard=int(sum(1 for r in s if r["reaim"]["usable_hard"])),
                    n=int(len(s)),
                    fixed_meanV=float(np.mean([r["fixed"]["V"] or 0.0 for r in s])),
                    reaim_meanV=float(np.mean([r["reaim"]["V"] or 0.0 for r in s])))
    return out

def ins_stats(rows):
    out = {}
    for p in g52["ports"]:
        for de in g52["deltas"]:
            for k in g52["kappas"]:
                s = [r for r in rows if r["port"] == p and r["delta"] == de
                     and r["kappa"] == k and r["plausible"]]
                if not s: continue
                base = [r for r in s if r["ds"] == 0]
                best = max(s, key=lambda r: r["V"])
                out["%s_d%02d_k%d" % (p, int(de), int(k))] = dict(
                    n=len(s),
                    best_ds=float(best["ds"]), best_V=float(best["V"]),
                    V_ds0=float(base[0]["V"]) if base else None,
                    theta_ds0=float(base[0]["theta"]) if base and base[0]["theta"] is not None else None,
                    theta_best=float(best["theta"]) if best["theta"] is not None else None,
                    depth_ds0=float(base[0]["depth"]) if base else None,
                    depth_best=float(best["depth"]))
    return out

def roll_stats(rows):
    out = {}
    for de in [0, 30, 70]:
        s = [r for r in rows if r["delta"] == de]
        if not s: continue
        for tag in ["aim_der", "aim_raw", "up_der", "up_raw"]:
            vv = [r[tag] for r in s if r[tag] is not None]
            if not vv: continue
            out["d%02d_%s" % (int(de), tag)] = dict(
                n=len(vv), hard=int(sum(1 for q in vv if q["hard"])),
                meanV=float(np.mean([q["V"] for q in vv])),
                abs_roll_p50=float(np.median([abs(q["inplane"]) for q in vv])),
                abs_roll_max=float(np.max([abs(q["inplane"]) for q in vv])))
    return out

def loop_stats(g):
    return {m: dict(succ=v["succ"], meanV=v["meanV"], Lend=v["Lend"],
                    churn=v["churn"], qp_iters=v["qp_iters"],
                    timing=v["timing"])
            for m, v in g["results"].items()}

out = dict(version="v5.1", generated="2026-11-30", Vstar=VSTAR,
           theta_max=g50["theta_max"], fov_half=g50["fov_half"],
           ports=g50["ports"], L=g50["L"], kappas=g50["kappas"], deltas=g50["deltas"],
           grid=dict(rows=[dict(port=r["port"], delta=r["delta"], kappa=r["kappa"], L=r["L"],
                                V=r["V"], beta=r["beta"], theta=r["theta"], alpha=r["alpha"],
                                cover=r["cover"], ctr=r["ctr"], depth=r["depth"],
                                roll=r["roll"], roll_eff=r.get("roll_eff"),
                                clearance=r["clearance"], exposed=r["exposed"],
                                sep_frac=r.get("sep_frac"), usable_hard=r["usable_hard"])
                           for r in g50["rows"]],
                     stats=grid_stats(g50["rows"])),
           dx=dict(rows=[dict(port=r["port"], delta=r["delta"], kappa=r["kappa"], dx=r["dx"], L=r["L"],
                              exposed=r["exposed"], fixed=r["fixed"], reaim=r["reaim"])
                         for r in g51["rows"]],
                   stats=dx_stats(g51["rows"])),
           insertion=dict(rows=[dict(port=r["port"], delta=r["delta"], kappa=r["kappa"], L=r["L"],
                                     ds=r["ds"], V=r["V"], theta=r["theta"], alpha=r["alpha"],
                                     ctr=r["ctr"], depth=r["depth"], plausible=r["plausible"])
                                for r in g52["rows"]],
                          stats=ins_stats(g52["rows"])),
           roll=dict(rows=[dict(port=r["port"], delta=r["delta"], kappa=r["kappa"], L=r["L"],
                                roll_aim=r["roll_aim"], roll_up=r["roll_up"], droll=r["droll"],
                                aim_der=r["aim_der"], aim_raw=r["aim_raw"],
                                up_der=r["up_der"], up_raw=r["up_raw"])
                           for r in g53["rows"]],
                     stats=roll_stats(g53["rows"])),
           bottleneck=g54["rows"],
           closed_loop=dict(kappa1=dict(params=dict(dx_end=g55["dx_end"], nsteps=g55["nsteps"],
                                                    port=g55["port"], delta=g55["delta"]),
                                        modes=loop_stats(g55)),
                            kappa0=dict(params=dict(dx_end=g55k0["dx_end"], nsteps=g55k0["nsteps"],
                                                    port=g55k0["port"], delta=g55k0["delta"]),
                                        modes=loop_stats(g55k0)),
                            rows_k1={m: v["rows"] for m, v in g55["results"].items()},
                            rows_k0={m: v["rows"] for m, v in g55k0["results"].items()}))
json.dump(out, open(os.path.join(RES, "e56_v5_summary.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("wrote e56_v5_summary.json")
for k in ["0.0", "1.0"]:
    print("kappa", k)
    for de in ["0", "30", "70"]:
        st = out["grid"]["stats"][k][de]
        print("  d%02d %2d/%d" % (int(de), st["n_hard"], st["n"]), st["firstL"])
print("closed loop k1", {m: (round(v["succ"], 2), round(v["meanV"], 3)) for m, v in out["closed_loop"]["kappa1"]["modes"].items()})
print("closed loop k0", {m: (round(v["succ"], 2), round(v["meanV"], 3)) for m, v in out["closed_loop"]["kappa0"]["modes"].items()})
print("roll", out["roll"]["stats"])
