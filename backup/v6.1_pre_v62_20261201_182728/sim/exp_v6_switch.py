# -*- coding: utf-8 -*-
"""E62: intraoperative attention switch (dx migration), separated from E61.

E61 is the pure natural-following trajectory (no dx).  This experiment adds
an explicit surgeon-initiated dx shift of the bed landmark, while the flap
folds under (psi, rho).  The two are never mixed: every row states dx.
The pose is searched ON the shifted patch; dx is not applied post hoc.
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
PSIS = [40.0, 48.0, 56.0, 64.0, 72.0, 80.0, 100.0, 120.0, 150.0]
RHO = 16.0
DXS = [0.0, -12.0, -24.0, -36.0]
KAPPA = 1.0


def one(args):
    dx, psi = args
    port = np.asarray(s6.PORTS[PORT_NAME][0], float)
    pos, nrm, t, n = s6.target_patch(psi, RHO, dx=dx, lam=KAPPA)
    exposed = float(s6.separation(pos, psi, RHO)[0].mean())
    e = None
    if exposed >= 0.90:
        e = s6.search_pose(port, DELTA, psi, RHO, kappa=KAPPA, dx=dx,
                           require_hard=False, refine=1)
    return dict(
        dx=float(dx), psi=float(psi), rho=RHO, kappa=KAPPA,
        exposed=exposed, target=np.asarray(t, float).tolist(),
        normal=np.asarray(n, float).tolist(),
        rod_clearance=float(s6.rod_clearance(psi, RHO)),
        V=None if e is None else float(e["V"]),
        theta=None if e is None or e["theta"] is None else float(e["theta"]),
        visible=None if e is None else float(e["visible"]),
        ctr=None if e is None else float(e["ctr"]),
        depth=None if e is None else float(e["depth"]),
        usable_hard=False if e is None else bool(e["usable_hard"]),
        tip=None if e is None else np.asarray(e["tip"], float).tolist(),
        roll=None if e is None else float(e["roll"]))


def main():
    t0 = time.time()
    jobs = [(dx, psi) for dx in DXS for psi in PSIS]
    with Pool(processes=min(12, os.cpu_count() or 1)) as pool:
        rows = list(pool.imap_unordered(one, jobs, chunksize=1))
    rows.sort(key=lambda r: (r["dx"], r["psi"]))
    out = dict(version="v6.0", port=PORT_NAME, delta=DELTA, rho=RHO,
               psi=PSIS, dx=DXS, kappa=KAPPA, rows=rows,
               wall_sec=float(time.time() - t0))
    json.dump(out, open(os.path.join(RES, "e62_v6_active_switch.json"), "w",
                        encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote e62_v6_active_switch.json rows=%d in %.1fs" %
          (len(rows), time.time() - t0))


if __name__ == "__main__":
    main()
