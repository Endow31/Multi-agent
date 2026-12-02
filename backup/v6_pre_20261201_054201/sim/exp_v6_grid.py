# -*- coding: utf-8 -*-
"""E60: v6 main grid -- arc-fold retraction x clinical flat-entry ports.

State is (port, bevel delta, coupling kappa, fold psi, fold radius rho).
For every state we run the 4-DoF RCM scope search on the true v6 geometry
(shaft direction + insertion + roll), gate the downward bevel n_z < u_z,
the shaft-sheet clearance and the sight-line/rod clearance, and write the
best admissible pose verbatim.  Exposure is the exact vertical-coverage test
from scene_v6 (a sheet hanging above the ROI is NOT exposure).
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

PSIS = [0.0, 8.0, 16.0, 24.0, 32.0, 40.0, 48.0, 52.0, 56.0, 60.0,
        64.0, 72.0, 80.0, 100.0, 120.0, 150.0]
RHOS = [12.0, 16.0, 20.0, 24.0, 30.0]
KAPPAS = [0.0, 1.0]


def _pack(e):
    if e is None:
        return dict(V=None, visible=None, cover=None, ctr=None, depth=None,
                    standoff=None, theta=None, theta_max=None, inc_ok_frac=None,
                    usable_hard=False, roll=None, inplane_roll=None,
                    camera_roll=None, roll_pen=None, alpha=None, beta=None,
                    tip=None, axis=None, shaft=None, s=None, clearance=None,
                    rod_clearance=None, sight_rod_clearance=None,
                    bevel_down_gap=None, bevel_down=False)
    return dict(
        V=float(e["V"]), visible=float(e["visible"]), cover=float(e["cover"]),
        ctr=float(e["ctr"]), depth=float(e["depth"]),
        standoff=float(e["standoff"]),
        theta=None if e["theta"] is None else float(e["theta"]),
        theta_max=None if e["theta_max"] is None else float(e["theta_max"]),
        inc_ok_frac=float(e["inc_ok_frac"]),
        usable_hard=bool(e["usable_hard"]),
        roll=float(e["roll"]), inplane_roll=float(e["inplane_roll"]),
        camera_roll=float(e["camera_roll"]), roll_pen=float(e["roll_pen"]),
        alpha=float(e["alpha"]), beta=float(e["beta"]),
        tip=np.asarray(e["tip"], float).tolist(),
        axis=np.asarray(e["axis"], float).tolist(),
        shaft=np.asarray(e["shaft"], float).tolist(),
        s=float(e.get("s", float("nan"))),
        clearance=float(e.get("clearance", float("nan"))),
        rod_clearance=float(e.get("rod_clearance", float("nan"))),
        sight_rod_clearance=float(e.get("sight_rod_clearance", float("nan"))),
        bevel_down_gap=float(e.get("bevel_down_gap", float("nan"))),
        bevel_down=bool(e.get("bevel_down", False)))


def main():
    t0 = time.time()
    rows = []
    for port_name in s6.PORTS:
        port = np.asarray(s6.PORTS[port_name][0], float)
        for delta in s6.DELTAS:
            for kappa in KAPPAS:
                for rho in RHOS:
                    for psi in PSIS:
                        pos, nrm, t, n = s6.target_patch(psi, rho, lam=kappa)
                        exposed = float(s6.separation(t, psi, rho)[0].mean())
                        gaps, cov = s6.sheet_gaps(t, psi, rho)
                        row = dict(port=port_name, delta=float(delta),
                                   kappa=float(kappa), psi=float(psi),
                                   rho=float(rho),
                                   beta_nom=float(s6.PORTS[port_name][1]),
                                   target=np.asarray(t, float).tolist(),
                                   normal=np.asarray(n, float).tolist(),
                                   exposed=exposed,
                                   covered=float(cov.mean()),
                                   gap_min=float(np.min(gaps)),
                                   rod_clearance=float(s6.rod_clearance(psi, rho)))
                        if exposed < 0.90:
                            row.update(_pack(None))
                        else:
                            e = s6.search_pose(port, delta, psi, rho, kappa=kappa,
                                               s_range=(60.0, 240.0),
                                               polar_max=32.0, n_polar=6,
                                               n_az=16, n_s=22,
                                               require_hard=False,
                                               refine=1)
                            row.update(_pack(e))
                        rows.append(row)
                print("%-8s delta=%2.0f k=%.0f  %.1fs" %
                      (port_name, delta, kappa, time.time() - t0), flush=True)
    out = dict(version="v6.0", Vstar=s6.VSTAR, theta_max=s6.THETA_MAX,
               fov_half=s6.FOV_HALF, psi=PSIS, rho=RHOS, kappas=KAPPAS,
               deltas=s6.DELTAS, P_R=np.asarray(s6.P_R, float).tolist(),
               ports={k: dict(pos=v[0], beta=v[1], az=v[2])
                      for k, v in s6.PORTS.items()},
               rows=rows, wall_sec=float(time.time() - t0))
    path = os.path.join(RES, "e60_v6_grid.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote e60_v6_grid.json rows=%d in %.1f s" % (len(rows), time.time() - t0))


if __name__ == "__main__":
    main()
