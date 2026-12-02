# -*- coding: utf-8 -*-
"""E61: pure-retraction trajectory with NO scripted lateral slip.

psi sweeps 0 -> 150 deg at fixed rho.  The ROI follows only through the
fascia spring (kappa=1) or stays on the deep bed (kappa=0).  There is no dx.
We record the complete occlusion-to-exposure process, the target motion and
normal, and the best admissible fixed/active scope at each state.

The fixed-scope baseline is frozen at the first state where the FULL ROI patch
is clear (per rho, not a single hard-coded psi).  The active-scope result is
the best 4-DoF pose at each state.
"""
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RES = os.path.join(HERE, "results")
import scene_v6 as s6

PORT_NAME = "U_mid"
DELTA = 30.0
PSIS = np.arange(0.0, 150.0 + 0.1, 5.0)
RHOS = [12.0, 16.0, 20.0, 24.0, 30.0]
KAPPAS = [0.0, 1.0]


def _eval_at(port, delta, roll, C, psi, rho, kappa):
    pos, nrm, t, n = s6.target_patch(psi, rho, lam=kappa)
    u = s6.s5.unit(np.asarray(C, float) - port)
    if not s6.s5.is_downward_bevel(u, delta, roll):
        return None
    if s6.clearance_along_shaft(C, port, psi, rho) <= 0.0:
        return None
    if s6.sight_rod_clearance(C, t, psi, rho) <= 0.0:
        return None
    return s6.evaluate(C, port, delta, roll, pos, nrm, psi, rho, kappa=kappa)


def one(args):
    kappa, rho, psi = args
    port = np.asarray(s6.PORTS[PORT_NAME][0], float)
    pos, nrm, t, n = s6.target_patch(psi, rho, lam=kappa)
    exposed = float(s6.separation(pos, psi, rho)[0].mean())
    e_active = (s6.search_pose(port, DELTA, psi, rho, kappa=kappa,
                               require_hard=False, refine=1)
                if exposed >= 0.90 else None)
    return dict(
        kappa=float(kappa), rho=float(rho), psi=float(psi),
        exposed=exposed, covered=float(s6.sheet_gaps(pos, psi, rho)[1].mean()),
        target=np.asarray(t, float).tolist(),
        normal=np.asarray(n, float).tolist(),
        target_shift=float(np.linalg.norm(np.asarray(t) - s6.ROI0)),
        normal_tilt=float(np.degrees(np.arccos(
            np.clip(np.asarray(n, float) @ np.array([0.0, 0.0, 1.0]), -1, 1)))),
        rod_clearance=float(s6.rod_clearance(psi, rho)),
        active=None if e_active is None else dict(
            V=float(e_active["V"]),
            theta=None if e_active["theta"] is None else float(e_active["theta"]),
            visible=float(e_active["visible"]), ctr=float(e_active["ctr"]),
            depth=float(e_active["depth"]),
            beta=float(e_active["beta"]), roll=float(e_active["roll"]),
            tip=np.asarray(e_active["tip"], float).tolist(),
            usable_hard=bool(e_active["usable_hard"])))


def main():
    t0 = time.time()
    port = np.asarray(s6.PORTS[PORT_NAME][0], float)
    jobs = [(k, rho, float(psi)) for k in KAPPAS for rho in RHOS for psi in PSIS]
    with Pool(processes=min(12, os.cpu_count() or 1)) as pool:
        rows = list(pool.imap_unordered(one, jobs, chunksize=2))
    rows.sort(key=lambda r: (r["kappa"], r["rho"], r["psi"]))
    # Freeze the fixed-scope baseline at the first fully exposed state for
    # each (kappa, rho), then evaluate that one pose over the whole sweep.
    for kappa in KAPPAS:
        for rho in RHOS:
            group = [r for r in rows if r["kappa"] == kappa and r["rho"] == rho]
            first = next((r for r in group if r["exposed"] >= 0.90), None)
            psi_ref = 150.0 if first is None else first["psi"]
            ref = s6.search_pose(port, DELTA, psi_ref, rho, kappa=kappa,
                                 require_hard=False, refine=1)
            if ref is None:
                for r in group:
                    r["fixed"] = None
                    r["psi_ref"] = psi_ref
                continue
            C_ref = np.asarray(ref["tip"], float)
            roll_ref = float(ref["roll"])
            for r in group:
                r["psi_ref"] = psi_ref
                pos, nrm, t, n = s6.target_patch(r["psi"], rho, lam=kappa)
                e = _eval_at(port, DELTA, roll_ref, C_ref, r["psi"], rho, kappa)
                r["fixed"] = None if e is None else dict(
                    V=float(e["V"]),
                    theta=None if e["theta"] is None else float(e["theta"]),
                    visible=float(e["visible"]), ctr=float(e["ctr"]),
                    depth=float(e["depth"]),
                    usable_hard=bool(e["usable_hard"]))
            print("fixed baseline k=%.0f rho=%.0f psi_ref=%.0f" %
                  (kappa, rho, psi_ref), flush=True)
    out = dict(version="v6.0", port=PORT_NAME, delta=DELTA,
               port_xyz=port.tolist(), psi=PSIS.tolist(), rho=RHOS,
               kappas=KAPPAS, rows=rows, wall_sec=float(time.time() - t0))
    json.dump(out, open(os.path.join(RES, "e61_v6_pure_retraction.json"), "w",
                        encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote e61_v6_pure_retraction.json rows=%d in %.1fs" %
          (len(rows), time.time() - t0))


if __name__ == "__main__":
    main()
