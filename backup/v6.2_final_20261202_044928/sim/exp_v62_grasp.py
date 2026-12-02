# -*- coding: utf-8 -*-
"""v6.2 Experiment 3: grasp-point and 3D retraction-direction ablation.

Two independent contributions are isolated:

  (a) GRASP POINT.  A near-ROI grasp (lever close to the target), a random
      mid-sheet grasp, and the slow-layer's chosen grasp are compared with the
      same controller and the same camera seed.  The grasp changes the force
      needed for the same exposure, and how much the target is dragged.

  (b) RETRACTION DIRECTION.  2D-only pull (lateral sweep and yaw pinned to 0,
      the flap can only fold straight back) vs. full 3D "open a window"
      retraction (sideways sweep and yaw free).  The 3D freedom trades strain
      and target drag for a flank approach that can clear an occluder the
      straight fold cannot.

Run:  python -X utf8 sim/exp_v62_grasp.py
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
NEAR_X = 72.0        # close to the ROI (lever close to the target)
MID_X = 58.0         # mid sheet
FAR_X = 40.0         # far lever
FREE_LAT = np.array([1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
LOCK_LAT = np.array([1.0, 1.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0])


def _run(port, gidx, mask, psi_eval=75.0):
    """Run the joint QP, then compare the same effort at a common fold.

    The fast layer legitimately stops as soon as the ROI is usable, which on
    this easy port happens at psi~20 deg.  Comparing grasp points there would
    only compare how quickly the first fold clears the hinge, not the lever
    and drag coupling the experiment is about.  We therefore keep the QP's
    lateral/yaw and camera choices, and evaluate the SAME policy at a common
    full-exposure fold psi_eval.  Force and drag then reflect the grasp lever.
    """
    x0, e0 = ctrl.initial_scope(port, gidx)
    if x0 is None:
        return None
    x = ctrl.project(x0)
    e = ctrl.evaluate(port, gidx, x)
    trust = ctrl._mask_trust(None, mask)
    steps, Fpeak = 0, e["F_r"]
    for _ in range(P.N_STEPS):
        xn, en, tm = ctrl.qp_step(port, gidx, x, trust=trust)
        if np.allclose(xn, x):
            break
        x, e = xn, en
        Fpeak = max(Fpeak, e["F_r"])
        steps += 1
        if e["usable_hard"]:
            break
    # fixed_fold comparison, with the same lateral/yaw and re-framed camera
    xe = x.copy(); xe[0] = float(psi_eval)
    ee = ctrl.evaluate(port, gidx, xe)
    row = P.metrics_row(ee, steps, 0.0)
    row["F_peak"] = float(Fpeak)
    row["F_fold"] = float(ee["F_r"])
    row["eps_fold"] = float(ee["eps_max"])
    row["drag_fold"] = float(ee["disp"])
    row["roll_fold"] = float(ee["roll"])
    row["lateral"] = float(x[2])
    row["yaw"] = float(x[3])
    row["psi_eval"] = float(psi_eval)
    return row

def main():
    t0 = time.perf_counter()
    out = dict(version="v6.2", experiment="e62_v62_grasp", port=PORT,
               delta=DELTA, kappa=1.0, near_x=NEAR_X, mid_x=MID_X,
               far_x=FAR_X, scenes={}, wall_sec=0.0)
    rng = np.random.default_rng(777)
    f = tis.model()
    for si, lesion in enumerate(([0.0, 0.0], [4.0, 5.0], [-5.0, -4.0],
                                 [6.0, -3.0], [-3.0, 6.0])):
        P.set_lesion(lesion)
        s62.set_kappa(1.0)
        s62.DELTA = DELTA
        port = P.trial_port(PORT)
        rows = {}
        for tag, gx in (("near", NEAR_X), ("mid", MID_X), ("far", FAR_X)):
            g = f.node_at(gx, 0.0)
            rows[tag] = _run(port, g, FREE_LAT)
        # random mid-sheet grasps
        rand = []
        for _ in range(4):
            gx = float(rng.uniform(38.0, 76.0))
            gy = float(rng.uniform(-18.0, 18.0))
            g = f.node_at(gx, gy)
            r = _run(port, g, FREE_LAT)
            if r is not None:
                r["gx"] = gx
                r["gy"] = gy
                rand.append(r)
        rows["random"] = dict(
            F_mean=float(np.mean([r["F_peak"] for r in rand])),
            F_sd=float(np.std([r["F_peak"] for r in rand])),
            succ=float(np.mean([r["hard"] for r in rand])),
            drag_mean=float(np.mean([r["drag"] for r in rand])),
            trials=rand)
        # slow layer choice
        slow_rows, slow_sec = ctrl.slow_grasp(port, topk=3)
        if slow_rows:
            g = int(slow_rows[0]["g"])
            rows["slow"] = _run(port, g, FREE_LAT)
            rows["slow"]["slow_sec"] = slow_sec
            rows["slow"]["slow_psi"] = slow_rows[0]["psi"]
        # 2D-only retraction on the near grasp
        rows["near_2d"] = _run(port, f.node_at(NEAR_X, 0.0), LOCK_LAT)
        out["scenes"]["s%d" % si] = dict(lesion=list(lesion), rows=rows)
        print("  scene %d  F@psi75: near %.3f mid %.3f far %.3f slow %.3f 2D %.3f | drag %.1f/%.1f/%.1f/%.1f"
              % (si, rows["near"]["F_fold"], rows["mid"]["F_fold"],
                 rows["far"]["F_fold"], rows.get("slow", {}).get("F_fold", float("nan")),
                 rows["near_2d"]["F_fold"], rows["near"]["drag_fold"],
                 rows["mid"]["drag_fold"], rows["far"]["drag_fold"],
                 rows.get("slow", {}).get("drag_fold", float("nan"))), flush=True)
    out["wall_sec"] = time.perf_counter() - t0
    P.save("e62_v62_grasp.json", out)


if __name__ == "__main__":
    main()
