# -*- coding: utf-8 -*-
"""E62: intraoperative attention switch (dx migration), separated from E61.

E61 is the pure natural-following trajectory (no dx).  This experiment adds
an explicit surgeon-initiated dx shift of the bed landmark, while the flap
folds under (psi, rho).  The two are never mixed: every row states dx.
"""
import json
import os
import sys
import time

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


def main():
    t0 = time.time()
    port = np.asarray(s6.PORTS[PORT_NAME][0], float)
    rows = []
    for dx in DXS:
        for psi in PSIS:
            pos, nrm, t, n = s6.target_patch(psi, RHO, dx=dx, lam=KAPPA)
            exposed = float(s6.separation(t, psi, RHO)[0].mean())
            e = s6.search_pose(port, DELTA, psi, RHO, kappa=KAPPA,
                               require_hard=False, refine=1) if exposed >= 0.90 else None
            # The search uses the centered ROI; re-evaluate the found pose on
            # the shifted patch so dx is not silently ignored.
            if e is not None:
                e2 = s6.evaluate(np.asarray(e["tip"], float), port, DELTA,
                                 float(e["roll"]), pos, nrm, psi, RHO, kappa=KAPPA)
            else:
                e2 = None
            rows.append(dict(
                dx=float(dx), psi=float(psi), rho=RHO, kappa=KAPPA,
                exposed=exposed, target=np.asarray(t, float).tolist(),
                normal=np.asarray(n, float).tolist(),
                rod_clearance=float(s6.rod_clearance(psi, RHO)),
                V=None if e2 is None else float(e2["V"]),
                theta=None if e2 is None or e2["theta"] is None else float(e2["theta"]),
                visible=None if e2 is None else float(e2["visible"]),
                ctr=None if e2 is None else float(e2["ctr"]),
                depth=None if e2 is None else float(e2["depth"]),
                usable_hard=False if e2 is None else bool(e2["usable_hard"]),
                tip=None if e is None else np.asarray(e["tip"], float).tolist(),
                roll=None if e is None else float(e["roll"])))
        print("dx=%+.0f done %.1fs" % (dx, time.time() - t0), flush=True)
    out = dict(version="v6.0", port=PORT_NAME, delta=DELTA, rho=RHO,
               psi=PSIS, dx=DXS, kappa=KAPPA, rows=rows,
               wall_sec=float(time.time() - t0))
    json.dump(out, open(os.path.join(RES, "e62_v6_active_switch.json"), "w",
                        encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote e62_v6_active_switch.json rows=%d" % len(rows))


if __name__ == "__main__":
    main()
