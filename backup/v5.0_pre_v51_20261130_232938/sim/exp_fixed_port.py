# -*- coding: utf-8 -*-
"""E34: fixed port + fixed bevel vs active port under kappa=1.

E33 allowed the port to be chosen per state.  That answers "what geometry is
possible", not "does the mounted scope suffice".  Here the port and bevel are
fixed for the whole trajectory; the only freedom is shaft swing + roll about
the RCM.  The fair question is then: which states can a *fixed rig* reach,
and what does re-porting buy?
"""
import importlib.util, numpy as np, json, os, time

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")

def load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

e33 = load("e33", os.path.join(HERE, "exp_rigid_feasibility.py"))
rs = e33.rs; fs = e33.fs; mesh = e33.mesh
VSTAR = e33.VSTAR; DELTAS = e33.DELTAS
PORT_LIST = {
    "P_inplane": [70.0, 0.0, 65.0],
    "P_off30":   [80.0, -30.0, 70.0],
    "P_off58":   [92.0, -58.0, 70.0],
    "P_high":    [85.0, -20.0, 90.0],
}


def best_fixed(P, delta, dx, L, kappa=1.0):
    Pms = mesh(L)
    pos, nrm, t, n = e33.state_geometry(Pms, dx, kappa)
    p = np.asarray(P, float)
    # the ROI is a separate surface under the flap; the flap must occlude it
    target_radius = 0.0
    vhat = rs.unit(t - p)
    best = None
    for d in e33.dirs_within(vhat, half_deg=max(delta, 1.0)):
        C = e33.tip_for_dir(p, t, d, delta)
        if not e33.valid_tip(p, C, Pms[fs.TRIS]):
            continue
        u = rs.unit(C - p)
        roll = e33.roll_for_axis(u, delta, rs.unit(t - C))
        sc = rs.RigidScope(p, delta, roll)
        v = sc.evaluate(C, pos, nrm, occluder=Pms[fs.TRIS],
                        target_radius=target_radius)
        key = (v["usable"], v["fov"], -abs(v["theta"] - 45))
        if best is None or key > best[0]:
            best = (key, C, roll, v)
    if best is None:
        return dict(L=L, dx=dx, delta=delta, usable=0.0, theta=float("nan"),
                    alpha=float("nan"), shaft=float("nan"), tip=None, fov=0.0,
                    occluded=float("nan"))
    _, C, roll, v = best
    return dict(L=L, dx=dx, delta=delta, usable=v["usable"], theta=v["theta"],
                alpha=v["alpha"], shaft=v["shaft_len"], tip=[float(x) for x in C],
                fov=v["fov"], occluded=v["occluded"])


def phase(v):
    if v >= VSTAR: return "A_all"
    if v >= 0.5: return "B_partial"
    return "C_blocked"


if __name__ == "__main__":
    t0 = time.time()
    out = {}
    for pname, p in PORT_LIST.items():
        print("PORT", pname, flush=True)
        for delta in DELTAS:
            key = "%s_d%02d" % (pname, int(delta))
            rows = []
            for L in [0, 4, 8, 16, 20, 24, 28, 32, 36, 40, 44]:
                for dx in [0, -8, -16, -24]:
                    r = best_fixed(p, delta, dx, L)
                    r["phase"] = phase(r["usable"])
                    rows.append(r)
            out[key] = dict(port=pname, port_xyz=p, delta=delta, rows=rows,
                            n_ok=sum(r["usable"] >= VSTAR for r in rows),
                            meanV=float(np.mean([r["usable"] for r in rows])))
            print("  delta %2.0f  n>=.9 %2d/%2d  meanV %.2f"
                  % (delta, out[key]["n_ok"], len(rows), out[key]["meanV"]), flush=True)
    json.dump(dict(Vstar=VSTAR, deltas=DELTAS, ports=PORT_LIST, results=out),
              open(os.path.join(RES, "e34_fixed_port.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("wrote e34_fixed_port.json %.1fs" % (time.time() - t0))
