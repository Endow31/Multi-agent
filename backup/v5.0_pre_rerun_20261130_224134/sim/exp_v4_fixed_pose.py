# -*- coding: utf-8 -*-
"""E43: fixed-scope baselines on scene_v4.

B0  nominal fixed pose (chosen without looking at the state grid)
B1  offline-best single fixed pose (tip + roll frozen for every state)
B2  per-state re-aimed rigid scope (port and bevel fixed, RCM swing allowed)
B3  per-state re-port upper bound (port + bevel + swing chosen per state)
"""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_v4 as sv
import rigid_scope as rs
import feasibility_sim as fs

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
LS = [0, 8, 16, 24, 32, 40, 44]
DXS = [0, -8, -16, -24]
NEED = 4.0; VSTAR = sv.VSTAR

def state(L, dx, kappa=1.0):
    P = sv.mesh(L)
    pos, nrm, t, n = sv.target_patch(dx, kappa, P)
    ex, clr = sv.separation_mask(P, pos, NEED)
    return P, pos, nrm, t, n, ex, clr

def eval_pose(P, port, delta, C, roll, pos, nrm, ex):
    if not sv.valid_tip(port, C, P[fs.TRIS], flap=P):
        return dict(usable=0.0, fov=0.0, theta=float("nan"), alpha=float("nan"),
                    occluded=1.0, inc_pass=0.0)
    v = rs.RigidScope(port, delta, roll, fov_half=sv.FOV_HALF).evaluate(
        C, pos, nrm, occluder=P[fs.TRIS], point_mask=ex)
    return dict(usable=v["usable"], fov=v["fov"], theta=v["theta"],
                alpha=v["alpha"], occluded=v["occluded"], inc_pass=v["inc_pass"])

def nominal_pose(port, delta, t_ref):
    port = np.asarray(port, float)
    d = rs.unit(t_ref - port)
    if delta <= 1e-9:
        C = np.asarray(t_ref, float) - 50.0 * d
    else:
        C = sv.tip_for_dir(port, t_ref, d, delta)
    if C is None:
        return None, None
    roll = sv.roll_for_axis(rs.unit(C - np.asarray(port, float)), delta, d)
    return C, roll

def candidates(port, delta, t_ref, e40_rows):
    port = np.asarray(port, float)
    out = []
    # nominal: look along the port-target line
    C, roll = nominal_pose(port, delta, t_ref)
    if C is not None:
        out.append(("nominal", C, roll))
    # structured spherical cap around the nominal target
    for r in (52.0, 62.0, 72.0, 84.0):
        for el in (18.0, 28.0, 38.0, 48.0, 58.0):
            for az in (-40.0, -20.0, 0.0, 20.0, 40.0):
                v = np.array([np.cos(np.deg2rad(el))*np.cos(np.deg2rad(az)),
                              np.cos(np.deg2rad(el))*np.sin(np.deg2rad(az)),
                              np.sin(np.deg2rad(el))])
                C = t_ref + r*v
                if not (sv.TIP_Z_MIN <= C[2] <= sv.TIP_Z_MAX):
                    continue
                if not (sv.SHAFT_MIN <= np.linalg.norm(C-port) <= sv.SHAFT_MAX):
                    continue
                axis = rs.unit(t_ref - C)
                for off in (-50.0, -25.0, 0.0, 25.0, 50.0):
                    roll = sv.roll_for_axis(rs.unit(C-port), delta, axis) + off
                    out.append(("cap", C, roll))
    # tips that were optimal for some state in e40
    for row in e40_rows:
        if row.get("tip") is None:
            continue
        C = np.asarray(row["tip"], float)
        # aim at that row's target; use the row's L/dx target centre
        pos, nrm, t, n = sv.target_patch(row["dx"], 1.0, sv.mesh(row["L"]))
        if not (sv.TIP_Z_MIN <= C[2] <= sv.TIP_Z_MAX):
            continue
        axis = rs.unit(t - C)
        for off in (-20.0, 0.0, 20.0):
            roll = sv.roll_for_axis(rs.unit(C-port), delta, axis) + off
            out.append(("e40", C, roll))
    # dedupe by rounded pose
    seen = set(); uniq = []
    for C, roll in [(c, r) for _, c, r in out]:
        key = (round(float(C[0]),2), round(float(C[1]),2), round(float(C[2]),2), round(float(roll)%360.0,2))
        if key in seen:
            continue
        seen.add(key); uniq.append((C, roll))
    return uniq

def run():
    t0 = time.time()
    g = json.load(open(os.path.join(RES, "e40_grid.json"), encoding="utf-8"))
    states = []
    for L in LS:
        for dx in DXS:
            P, pos, nrm, t, n, ex, clr = state(L, dx)
            states.append(dict(L=L, dx=dx, P=P, pos=pos, nrm=nrm, t=t, n=n, ex=ex, clr=clr))
    t_ref = next(s["t"] for s in states if s["L"] == 24 and s["dx"] == 0)
    out = {}
    for pname, pxyz in sv.PORTS.items():
        for delta in sv.DELTAS:
            key = "%s_d%02d" % (pname, int(delta))
            e40_rows = [r for r in g["results"][key]["rows"]
                        if r["L"] in LS and r["dx"] in DXS]
            cds = candidates(pxyz, delta, t_ref, e40_rows)
            nomC, nomR = nominal_pose(pxyz, delta, t_ref)
            best = None
            nom_scores = None
            for C, roll in cds:
                vs = []
                for s in states:
                    v = eval_pose(s["P"], pxyz, delta, C, roll, s["pos"], s["nrm"], s["ex"])
                    vs.append(v["usable"])
                vs = np.array(vs)
                sc = (int((vs >= VSTAR).sum()), float(vs.mean()))
                if nomC is not None and np.allclose(C, nomC) and abs(roll-nomR) < 1e-6:
                    nom_scores = (vs.copy(), C, roll)
                if best is None or sc > best[0]:
                    best = (sc, vs.copy(), C, roll)
            # per-state re-aim from e40
            reaim = []
            for s in states:
                row = next(r for r in g["results"][key]["rows"] if r["L"] == s["L"] and r["dx"] == s["dx"])
                reaim.append(row["usable"])
            reaim = np.array(reaim)
            b2sc = (int((reaim >= VSTAR).sum()), float(reaim.mean()))
            out[key] = dict(port=pname, port_xyz=pxyz, delta=delta,
                            n_candidates=len(cds),
                            nominal=(dict(C=nom_scores[1].tolist(), roll=float(nom_scores[2]),
                                         n_ok=int((nom_scores[0] >= VSTAR).sum()),
                                         meanV=float(nom_scores[0].mean()),
                                         V=nom_scores[0].tolist()) if nom_scores else None),
                            best_fixed=dict(C=best[2].tolist(), roll=float(best[3]),
                                            n_ok=best[0][0], meanV=best[0][1], V=best[1].tolist()),
                            reaim=dict(n_ok=b2sc[0], meanV=b2sc[1], V=reaim.tolist()))
            nk = "-" if out[key]["nominal"] is None else "%d" % out[key]["nominal"]["n_ok"]
            nv = "  n/a" if out[key]["nominal"] is None else "%5.3f" % out[key]["nominal"]["meanV"]
            print("%-14s cands=%3d  nominal %s/%2d %s  fixed %2d/%2d %5.3f  reaim %2d/%2d %5.3f  (%.0fs)"
                  % (key, len(cds), nk, len(states),
                     nv, best[0][0], len(states), best[0][1],
                     b2sc[0], len(states), b2sc[1], time.time()-t0), flush=True)
    # B3: per-state max over all rigs
    b3 = []
    for i, s in enumerate(states):
        b3.append(max(out[k]["reaim"]["V"][i] for k in out))
    b3 = np.array(b3)
    summary = {}
    for k in out:
        summary[k] = dict(nominal=(None if out[k]["nominal"] is None else
                                   dict(n_ok=out[k]["nominal"]["n_ok"], meanV=out[k]["nominal"]["meanV"])),
                          best_fixed=dict(n_ok=out[k]["best_fixed"]["n_ok"], meanV=out[k]["best_fixed"]["meanV"]),
                          reaim=dict(n_ok=out[k]["reaim"]["n_ok"], meanV=out[k]["reaim"]["meanV"]))
    summary["B3_repo"] = dict(n_ok=int((b3 >= VSTAR).sum()), meanV=float(b3.mean()))
    json.dump(dict(Vstar=VSTAR, need=NEED, L=LS, dx=DXS,
                   states=[dict(L=s["L"], dx=s["dx"]) for s in states],
                   summary=summary, results=out,
                   B3_repo=dict(n_ok=int((b3 >= VSTAR).sum()), meanV=float(b3.mean()), V=b3.tolist())),
              open(os.path.join(RES, "e43_fixed_pose.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("wrote e43_fixed_pose.json")
    print("B3", summary["B3_repo"])

if __name__ == "__main__":
    run()
