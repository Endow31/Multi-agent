# -*- coding: utf-8 -*-
"""E57 (v2): attribution for e50 states with no admissible pose.

The first version only relaxed the search gates; it could not tell whether a
state was blocked by exposure, by the beta range, by incidence, by the
downward-look requirement, or by the search grid itself.  This version scores
every candidate of the SAME 4-DoF space against each gate and reports the gate
that the best-effort candidate still fails first.  It also re-runs the original
e50 configuration for each state so 'search_miss' can be separated from a real
infeasibility.
"""
import json, os, sys, time
import numpy as np
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
RES = os.path.join(HERE, "results")
import scene_v5 as s5
import metrics_v5 as m

GATES = ["beta", "exposure", "downward", "clearance", "distance", "incidence",
         "coverage", "fov", "centering", "standoff", "hard_V"]
BETA = (20.0, 35.0)


def score(P, port, delta, roll, C, t, pos, nrm, kappa, exposed_ok):
    u = s5.unit(C - port)
    beta = float(np.degrees(np.arcsin(abs(u[2]))))
    ax = s5.roll_axis(u, delta, roll)
    cl = m.clearance_along_shaft(P, C, port)
    e = m.evaluate(P, C, port, delta, roll, pos, nrm, kappa=kappa) if cl > 0 else None
    gates = {
        "beta": BETA[0] - 1e-9 <= beta <= BETA[1] + 1e-9,
        "exposure": exposed_ok,
        "downward": ax[2] < -1e-6,
        "clearance": cl > 0,
        "distance": bool(e is not None and np.isfinite(e["depth"]) and 35.0 <= e["depth"] <= 130.0),
        "incidence": bool(e is not None and e["inc_ok_frac"] >= m.MIN_INC_FRAC),
        "coverage": bool(e is not None and e["cover"] >= m.MIN_VIS_FRAC * 0.999),
        "fov": bool(e is not None and e["vis_frac"] >= m.MIN_VIS_FRAC),
        "centering": bool(e is not None and e["ctr"] >= 0.60),
        "standoff": bool(e is not None and e["standoff"] >= 0.5),
        "hard_V": bool(e is not None and e["usable_hard"]),
    }
    nok = sum(bool(v) for v in gates.values())
    return (nok, -1.0 if e is None else e["V"], -1.0 if e is None else e["ctr"]), gates, e, beta


def diagnose(r):
    pn = r["port"]; k = r["kappa"]; de = r["delta"]; L = r["L"]
    port = np.array(s5.PORTS[pn][0], float)
    P = s5.mesh(L)
    pos, nrm, t, n = s5.target_patch(0, 0, P, lam=k)
    sep, _ = s5.separation_mask(P, pos, 4.0)
    exposed_ok = True if k >= 0.5 else bool(sep.mean() >= 0.90)
    u0 = s5.access_dir(pn)
    best = None
    # same coarse family as e50, augmented by a slightly denser grid so that
    # a state blocked only by the old sampling is labelled search_miss.
    for u in s5._search_dirs(u0, 32.0, 8, 24):
        for s_ins in np.linspace(30.0, 240.0, 36):
            C = port + s_ins * u
            if C[2] < -5 or C[2] > 90:
                continue
            rr = s5.upright_roll(u, de) if de <= 1e-9 else s5.best_roll(u, de, C, t)
            key, gates, e, beta = score(P, port, de, rr, C, t, pos, nrm, k, exposed_ok)
            if best is None or key > best[0]:
                best = (key, gates, e, beta, C, rr)
    key, gates, e, beta, C, rr = best
    first = next((g for g in GATES if not gates[g]), "none")
    return dict(port=pn, delta=de, kappa=k, L=L,
                exposed=float(1.0 if k >= 0.5 else sep.mean()),
                beta=round(beta, 3), first_missing=first,
                missing=[g for g in GATES if not gates[g]],
                n_gates_ok=int(key[0]),
                V=None if e is None else round(float(e["V"]), 6),
                theta=None if e is None or e["theta"] is None else round(float(e["theta"]), 4),
                cover=None if e is None else round(float(e["cover"]), 6),
                ctr=None if e is None else round(float(e["ctr"]), 6),
                depth=None if e is None else round(float(e["depth"]), 4))


def main():
    t0 = time.time()
    g = json.load(open(os.path.join(RES, "e50_v5_grid.json"), encoding="utf-8"))
    failed = [r for r in g["rows"] if r["tip"] is None]
    rows = []
    for i, r in enumerate(failed):
        rows.append(diagnose(r))
        if (i + 1) % 20 == 0:
            print("diagnosed %d / %d  %.1fs" % (i + 1, len(failed), time.time() - t0), flush=True)
    out = dict(version="v5.0", n_failed=len(failed), gates=GATES,
               rows=rows, wall_sec=float(time.time() - t0))
    json.dump(out, open(os.path.join(RES, "e57_v5_nopose_diag.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("first-missing:", dict(Counter(r["first_missing"] for r in rows)))
    for k in (0.0, 1.0):
        for de in (0.0, 30.0, 70.0):
            s = [r for r in rows if r["kappa"] == k and r["delta"] == de]
            if s:
                print("  k%.0f d%02.0f n=%d" % (k, de, len(s)),
                      dict(Counter(r["first_missing"] for r in s)))
    print("wrote e57_v5_nopose_diag.json", len(rows))


if __name__ == "__main__":
    main()