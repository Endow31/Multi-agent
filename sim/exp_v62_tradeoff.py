# -*- coding: utf-8 -*-
"""v6.2 Experiment 2: U-shaped total cost and the (F_r, L_trocar) frontier.

(a) Sweep the retraction magnitude psi with a FROZEN, pre-framed camera.  A
    small fold leaves the ROI covered ("too little"); a large fold drags and
    twists the target until it leaves the picture and the scope would have to
    swing hard ("too much"), so the total cost is U-shaped.

(b) Sweep the force/scope weight ratio w_F / w_c for the 8-DoF joint policy.
    Each weighting yields one operating point; the set of non-dominated points
    in the (F_r, L_trocar) plane is the Pareto front, compared with the serial
    retract-then-track policy and with the best fixed scope.

Run:  python -X utf8 sim/exp_v62_tradeoff.py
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

PORT = "U_mid"
DELTA = 30.0


def _sweep_psi(port, gidx):
    rows = []
    x0, e0 = ctrl.initial_scope(port, gidx)
    for psi in np.arange(0.0, 141.0, 5.0):
        x = x0.copy()
        x[0] = float(psi)
        ct, e = ctrl.cost_terms(port, gidx, x)
        if e is None:
            rows.append(dict(psi=float(psi), valid=False))
            continue
        rows.append(dict(psi=float(psi), valid=True, V=float(e["V"]),
                         cover=float(e["cover"]), ctr=float(e["ctr"]),
                         F=float(e["F_r"]), drag=float(e["disp"]),
                         tilt=float(e["tilt"]), roll=float(e["roll"]),
                         L_trocar=float(e["L_trocar"]),
                         cost=float(ctrl.scalar_cost(ct, ctrl.W_DEFAULT)),
                         hard=bool(e["usable_hard"])))
    return rows


def _frontier(port, gidx, ratios):
    """Sweep the force/scope weight ratio over the 8-DoF joint policy.

    Each weighting produces one closed-loop operating point (peak grasp force
    vs Trocar load).  Because the fast layer already minimises force within
    the two constraints that bind, different weightings move the scope budget
    (standoff, incidence, Trocar load) rather than only the grasp: the sweep
    therefore reveals the boundary of what the scope can buy at each force
    level.
    """
    pts = []
    for ratio in ratios:
        w = np.array([1.0, 1.6 * ratio, 0.6 / ratio, 0.5], float)
        x0, e0 = ctrl.initial_scope(port, gidx)
        x, e, row = P.run_joint(port, gidx, x0, e0, w=w)
        pts.append(dict(ratio=float(ratio), feasible=bool(row["hard"]),
                        F=float(row["F_peak"]),
                        L_trocar=float(row["L_trocar"]),
                        V=float(row["V"]), drag=float(row["drag"]),
                        psi=float(row["psi"]), steps=int(row["steps"]),
                        theta=(None if row["theta"] is None
                               else float(row["theta"]))))
    for p in pts:
        p["dominated"] = (True if not p["feasible"]
                          else _dominated(p, [q for q in pts
                                              if q.get("feasible")]))
    return pts


def _dominated(p, pts):
    return any(q["F"] <= p["F"] and q["L_trocar"] <= p["L_trocar"]
               and (q["F"] < p["F"] or q["L_trocar"] < p["L_trocar"])
               for q in pts if q is not p)


def main():
    t0 = time.perf_counter()
    out = dict(version="v6.2", experiment="e62_v62_tradeoff",
               port=PORT, delta=DELTA, kappa=1.0,
               scenes={}, wall_sec=0.0)
    ratios = [0.2, 0.5, 1.0, 2.0, 5.0, 10.0]
    rng = np.random.default_rng(4242)
    for si, lesion in enumerate(([0.0, 0.0], [5.0, -4.0], [-5.0, 4.0])):
        P.set_lesion(lesion)
        s62.set_kappa(1.0)
        s62.DELTA = DELTA
        port = P.trial_port(PORT)
        gidx = tis.model().node_at(72.0, 0.0)
        psi_rows = _sweep_psi(port, gidx)
        front = _frontier(port, gidx, ratios)
        # baselines for context
        x0, e0 = ctrl.initial_scope(port, gidx)
        _, _, serial = P.run_serial(port, gidx, x0, e0)
        _, _, fixed = P.run_fixed(port, gidx, x0, e0)
        x, e, joint = P.run_joint(port, gidx, x0, e0)
        out["scenes"]["s%d" % si] = dict(
            lesion=list(lesion), psi_sweep=psi_rows, frontier=front,
            baselines=dict(serial=serial, fixed=fixed, joint=joint))
        best = min([r for r in psi_rows if r.get("valid")],
                   key=lambda r: r["cost"])
        feas = [p for p in front if p.get("feasible")]
        print("  scene %d: U-min at psi %.0f (cost %.2f) | %d feasible pts, %d "
              "non-dominated | joint F %.3f Ltr %.1f | serial F %.3f Ltr %.1f"
              % (si, best["psi"], best["cost"], len(feas),
                 sum(1 for p in feas if not p["dominated"]),
                 joint["F_peak"], joint["L_trocar"],
                 serial["F_peak"], serial["L_trocar"]), flush=True)
    out["wall_sec"] = time.perf_counter() - t0
    P.save("e62_v62_tradeoff.json", out)


if __name__ == "__main__":
    main()
