# -*- coding: utf-8 -*-
"""v6.2 scope-type and shaft-insertion study (SPEC section 1.3 / 7.11).

For 0/30/70 deg rigid scopes, on four ports and three lesions, find the best
feasible 4-DoF pose at a fixed grasp/fold and report success, V, incidence,
standoff and clearances.  Then scan +/-12 mm insertion around each 30-deg
optimum to quantify whether moving along the shaft changes incidence or only
standoff.

Run:  python -X utf8 sim/exp_v62_scope.py
"""
from __future__ import annotations

import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import protocol_v62 as P
import scene_v62 as s62
import tissue_3d_v62 as tis
import controller_v62 as ctrl


PORTS = ("U_mid", "U_right", "U_left", "L_low")
DELTAS = (0.0, 30.0, 70.0)
LESIONS = ([0.0, 0.0], [4.0, 5.0], [-5.0, -4.0])
GX = 72.0
PSI = 24.0
RHO = 16.0


def _row(e, extra):
    if e is None:
        return dict(valid=False, **extra)
    row = dict(valid=True, V=float(e["V"]), cover=float(e["cover"]),
               ctr=float(e["ctr"]), depth=float(e["depth"]),
               theta=(None if e["theta"] is None else float(e["theta"])),
               F=float(e["F_r"]), eps=float(e["eps_max"]),
               roll=float(e["roll"]), roll_res=float(e["roll_res"]),
               L_trocar=float(e["L_trocar"]), s=float(e["s"]),
               beta=float(e["beta"]),
               clear_rod=float(e["clearance"]["rod_tissue"]),
               clear_scope=float(e["clearance"]["scope_tissue"]),
               clear_sight=float(e["clearance"]["sight_rod"]),
               hard=bool(e["usable_hard"]), **extra)
    return row


def _best_pose(port, gidx, delta):
    e = s62.fast_pose(port, gidx, PSI, RHO, delta=delta)
    if e is None:
        return None
    return e


def _insertion_scan(port, gidx, e30, span=12.0, n=9):
    """Move the tip along its shaft by ds and re-evaluate the TRUE model."""
    if e30 is None:
        return []
    u = np.asarray(e30["shaft"], float)
    C0 = np.asarray(e30["tip"], float)
    roll = float(e30["mech_roll"])
    out = []
    for ds in np.linspace(-span, span, n):
        C = C0 + float(ds) * u
        e = s62.evaluate(C, port, 30.0, roll, gidx, PSI, RHO,
                         float(e30["lateral"]), float(e30["yaw"]))
        out.append(_row(e, dict(ds=float(ds))))
    return out


def main():
    t0 = time.perf_counter()
    out = dict(version="v6.2", experiment="e62_v62_scope",
               ports=list(PORTS), deltas=list(DELTAS), lesions=[list(v) for v in LESIONS],
               psi=PSI, rho=RHO, grasp_x=GX, scenes=[], wall_sec=0.0)
    for si, lesion in enumerate(LESIONS):
        s62.set_kappa(1.0)
        P.set_lesion(lesion)
        port = P.trial_port("U_mid")
        gidx = tis.model().node_at(GX, 0.0)
        rec = dict(scene=si, lesion=list(lesion), ports={})
        for pname in PORTS:
            port = P.trial_port(pname)
            pr = {}
            best30 = None
            for delta in DELTAS:
                e = _best_pose(port, gidx, delta)
                pr["d%.0f" % delta] = _row(e, dict(delta=delta))
                if delta == 30.0:
                    best30 = e
            pr["insertion_30"] = _insertion_scan(port, gidx, best30)
            rec["ports"][pname] = pr
            prints = []
            for delta in DELTAS:
                q = pr["d%.0f" % delta]
                prints.append("d%.0f %s V %.3f th %s clr %.1f/%.1f" %
                              (delta, "OK" if q.get("hard") else "--",
                               q.get("V", 0.0),
                               ("n/a" if q.get("theta") is None
                                else "%.1f" % q["theta"]),
                               q.get("clear_rod", 0.0),
                               q.get("clear_scope", 0.0)))
            print("  s%d %-8s %s" % (si, pname, " | ".join(prints)), flush=True)
        out["scenes"].append(rec)
    out["wall_sec"] = time.perf_counter() - t0
    P.save("e62_v62_scope.json", out)


if __name__ == "__main__":
    main()