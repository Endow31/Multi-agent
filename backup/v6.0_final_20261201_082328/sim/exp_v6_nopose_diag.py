# -*- coding: utf-8 -*-
"""E66: first-failure diagnosis for v6 port/scope/fold states without a pose.

For each (port, delta, kappa, rho, psi) we report the first gate that prevents
a usable pose, instead of collapsing every negative result into "no pose".
The gates are ordered by physical causality:

  exposure     -- the folded sheet still covers part of the ROI;
  cover        -- a pose exists, but the full ROI patch is not visible;
  beta         -- no admissible shaft direction inside the 20-35 deg port cone;
  downward     -- the bevel cannot look down relative to its own shaft;
  shaft        -- scope shaft intersects the folded sheet;
  sight        -- retraction rod crosses camera-to-ROI sight line;
  depth        -- standoff outside [35,130] mm;
  incidence    -- <60% of ROI passes the 65 deg incidence gate;
  centring     -- hard V/centring/standoff gate fails.

This is a diagnostic table only; it never supplies a hidden camera pose.
"""
import json
import os
import sys
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RES = os.path.join(HERE, "results")
import scene_v6 as s6
import scene_v5 as s5
import metrics_v5 as m

PSIS = [56.0, 64.0, 72.0, 80.0, 100.0, 120.0, 150.0]
RHOS = [12.0, 16.0, 20.0, 24.0, 30.0]
KAPPAS = [0.0, 1.0]
PORT_NAMES = list(s6.PORTS.keys())


def one(job):
    port_name, delta, kappa, rho, psi = job
    port = np.asarray(s6.PORTS[port_name][0], float)
    pos, nrm, target, tn = s6.target_patch(psi, rho, lam=kappa)
    sep = s6.separation(pos, psi, rho)[0]
    exposed = float(sep.mean())
    rec = dict(port=port_name, delta=float(delta), kappa=float(kappa),
               rho=float(rho), psi=float(psi), exposed=exposed,
               first_failure="exposure" if exposed < 0.90 else None,
               n_shaft=0, n_beta=0, n_down=0, n_clear=0, n_sight=0,
               n_depth=0, n_inc=0, n_hard=0, best=None)
    if exposed < 0.90:
        return rec
    nominal = s5.unit(target - port)
    best = None
    for u in s6._search_dirs(nominal, 32.0, 6, 16):
        for s_ins in np.linspace(60.0, 240.0, 22):
            C = port + s_ins * u
            if not (0.0 <= C[2] <= 110.0):
                continue
            rec["n_shaft"] += 1
            beta = float(np.degrees(np.arcsin(abs(u[2]))))
            if not (20.0 - 1e-9 <= beta <= 35.0 + 1e-9):
                continue
            rec["n_beta"] += 1
            r = s5.upright_roll(u, delta) if delta <= 1e-9 else s5.best_roll(u, delta, C, target)
            if not s5.is_downward_bevel(u, delta, r):
                continue
            rec["n_down"] += 1
            if s6.clearance_along_shaft(C, port, psi, rho) <= 0.0:
                continue
            rec["n_clear"] += 1
            if s6.sight_rod_clearance(C, target, psi, rho) <= 0.0:
                continue
            rec["n_sight"] += 1
            e = s6.evaluate(C, port, delta, r, pos, nrm, psi, rho, kappa=kappa)
            if not np.isfinite(e["depth"]) or not (35.0 <= e["depth"] <= 130.0):
                continue
            rec["n_depth"] += 1
            if e["inc_ok_frac"] < m.MIN_INC_FRAC:
                continue
            rec["n_inc"] += 1
            if e["usable_hard"]:
                rec["n_hard"] += 1
            key = (e["V"], e["ctr"], -abs(e["res_center"]))
            if best is None or key > best[0]:
                best = (key, dict(V=float(e["V"]), theta=None if e["theta"] is None else float(e["theta"]),
                                  cover=float(e["cover"]), visible=float(e["visible"]),
                                  ctr=float(e["ctr"]), depth=float(e["depth"]),
                                  beta=float(e["beta"]), roll=float(r),
                                  tip=[float(v) for v in C], hard=bool(e["usable_hard"])))
    rec["best"] = None if best is None else best[1]
    for gate in ("n_shaft", "n_beta", "n_down", "n_clear", "n_sight", "n_depth", "n_inc", "n_hard"):
        if rec[gate] == 0:
            rec["first_failure"] = {
                "n_shaft": "beta", "n_beta": "downward", "n_down": "shaft",
                "n_clear": "sight", "n_sight": "depth", "n_depth": "incidence",
                "n_inc": "centring", "n_hard": "hard_V"}[gate]
            break
    return rec


def main():
    t0 = __import__("time").time()
    jobs = [(pn, de, k, rho, psi) for pn in PORT_NAMES for de in s6.DELTAS
            for k in KAPPAS for rho in RHOS for psi in PSIS]
    with Pool(processes=min(12, os.cpu_count() or 1)) as pool:
        rows = list(pool.imap_unordered(one, jobs, chunksize=2))
    rows.sort(key=lambda r: (r["port"], r["delta"], r["kappa"], r["rho"], r["psi"]))
    out = dict(version="v6.0", psi=PSIS, rho=RHOS, kappas=KAPPAS,
               deltas=s6.DELTAS, ports=PORT_NAMES, rows=rows,
               wall_sec=float(__import__("time").time() - t0))
    json.dump(out, open(os.path.join(RES, "e66_v6_nopose_diag.json"), "w",
                        encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote e66_v6_nopose_diag.json rows=%d in %.1fs" % (len(rows), out["wall_sec"]))


if __name__ == "__main__":
    main()
