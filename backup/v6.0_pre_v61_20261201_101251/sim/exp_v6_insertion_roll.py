# -*- coding: utf-8 -*-
"""E63: along-shaft insertion and mechanical roll / derotation on v6.

Part A (insertion): one admissible shaft per (psi,delta) from the pose search;
only the insertion distance s changes, so insertion is not confounded with
bevel type.  Reports theta, depth, centering and V.
Part B (roll): for each solved pose compare aim-roll vs upright-roll, with a
scope-mounted camera (no derotation) and with electronic derotation.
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
import scene_v5 as s5

PORT_NAME = "U_mid"
PSIS = [56.0, 64.0, 72.0, 80.0, 100.0, 120.0, 150.0]
RHO = 16.0
KAPPA = 1.0
S_OFF = [-60.0, -40.0, -20.0, 0.0, 20.0, 40.0]


def one(args):
    psi, delta = args
    port = np.asarray(s6.PORTS[PORT_NAME][0], float)
    pos, nrm, t, n = s6.target_patch(psi, RHO, lam=KAPPA)
    b = s6.search_pose(port, delta, psi, RHO, kappa=KAPPA,
                       require_hard=False, refine=1)
    ins = []
    rec = None
    if b is None:
        for off in S_OFF:
            ins.append(dict(psi=psi, delta=delta, ds=off, V=None, theta=None,
                            ctr=None, depth=None, beta=None, plausible=False))
        return ins, rec
    u = np.asarray(b["shaft"], float)
    for off in S_OFF:
        C = port + (float(b["s"]) + off) * u
        if not (0.0 <= C[2] <= 110.0):
            ins.append(dict(psi=psi, delta=delta, ds=off, V=None, theta=None,
                            ctr=None, depth=None, beta=None, plausible=False))
            continue
        r = (s5.best_roll(u, delta, C, t) if delta > 1e-9
             else s5.upright_roll(u, delta))
        if not s5.is_downward_bevel(u, delta, r):
            ins.append(dict(psi=psi, delta=delta, ds=off, V=None, theta=None,
                            ctr=None, depth=None, beta=None, plausible=False))
            continue
        cl = s6.clearance_along_shaft(C, port, psi, RHO)
        si = s6.sight_rod_clearance(C, t, psi, RHO)
        e = s6.evaluate(C, port, delta, r, pos, nrm, psi, RHO, kappa=KAPPA)
        plaus = bool(cl > 0.0 and si > 0.0 and 35.0 <= e["depth"] <= 130.0
                     and e["inc_ok_frac"] >= 0.60)
        ins.append(dict(psi=psi, delta=delta, ds=off, V=float(e["V"]),
                        theta=None if e["theta"] is None else float(e["theta"]),
                        ctr=float(e["ctr"]), depth=float(e["depth"]),
                        beta=float(e["beta"]),
                        s=float(np.linalg.norm(C - port)),
                        clearance=float(cl), sight_clearance=float(si),
                        plausible=plaus))
    r_aim = float(b["roll"])
    r_up = (s5.upright_roll(u, delta) if delta > 1e-9 else 0.0)
    rec = dict(psi=psi, delta=delta, shaft=u.tolist(),
               tip=np.asarray(b["tip"], float).tolist(), s=float(b["s"]))
    for tag, roll in (("aim", r_aim), ("up", r_up)):
        for der in (True, False):
            e = s6.evaluate(np.asarray(b["tip"], float), port, delta,
                            roll, pos, nrm, psi, RHO, kappa=KAPPA,
                            derotate=der)
            rec["%s_%s" % (tag, "der" if der else "raw")] = dict(
                V=float(e["V"]), cover=float(e["cover"]),
                ctr=float(e["ctr"]), inplane=float(e["inplane_roll"]),
                hard=bool(e["usable_hard"]),
                theta=None if e["theta"] is None else float(e["theta"]))
    rec["roll_aim"] = r_aim
    rec["roll_up"] = r_up
    rec["droll"] = float(((r_up - r_aim + 180.0) % 360.0) - 180.0)
    return ins, rec


def main():
    t0 = time.time()
    jobs = [(psi, de) for psi in PSIS for de in s6.DELTAS]
    with Pool(processes=min(12, os.cpu_count() or 1)) as pool:
        out = list(pool.imap_unordered(one, jobs, chunksize=1))
    ins_rows, roll_rows = [], []
    for ins, rec in out:
        ins_rows.extend(ins)
        if rec is not None:
            roll_rows.append(rec)
    ins_rows.sort(key=lambda r: (r["psi"], r["delta"], r["ds"]))
    roll_rows.sort(key=lambda r: (r["psi"], r["delta"]))
    payload = dict(version="v6.0", port=PORT_NAME, psi=PSIS, rho=RHO,
                   kappa=KAPPA, ds=S_OFF, insertion=ins_rows, roll=roll_rows,
                   wall_sec=float(time.time() - t0))
    json.dump(payload, open(os.path.join(RES, "e63_v6_insertion_roll.json"), "w",
                            encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote e63_v6_insertion_roll.json rows=%d/%d in %.1fs" %
          (len(ins_rows), len(roll_rows), time.time() - t0))


if __name__ == "__main__":
    main()
