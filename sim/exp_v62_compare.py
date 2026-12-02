# -*- coding: utf-8 -*-
"""v6.2 Experiment 1: five-method comparison over 12 randomised scenes.

Each scene is a randomised ROI placement inside the flap footprint, paired
with one of the three upper-abdomen ports.  Every method starts from the SAME
state (ROI centred at clinical standoff, flap still fully covering it; see
protocol_v62).  Methods:

  B_fixed      fixed scope + aggressive retraction to the force cap
  B_serial     retract to full exposure, THEN chase with the camera
  B_cam_only   low fixed retraction budget, camera only
  C_no_roll    8-DoF joint QP without the roll term (roll DOF frozen)
  C_pareto     slow grasp selection + 8-DoF joint QP (proposed)

Run:  python -X utf8 sim/exp_v62_compare.py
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

N_SCENES = 10
PORTS = ("U_mid", "U_right", "U_left", "L_low")
DELTA = 30.0
SEED = 20261201
METHODS = ("B_fixed", "B_fixed_off", "B_serial", "B_cam_only", "C_no_roll",
           "C_pareto")


def _setup(port_name, lesion):
    s62.set_kappa(1.0)
    P.set_lesion(lesion)
    s62.DELTA = DELTA
    return P.trial_port(port_name), tis.model().node_at(72.0, 0.0)


def run_method(name, port, gidx, x0, e0, g_alt):
    t0 = time.perf_counter()
    if name == "B_fixed":
        x, e, row = P.run_fixed(port, gidx, x0, e0)
    elif name == "B_serial":
        x, e, row = P.run_serial(port, gidx, x0, e0)
    elif name == "B_cam_only":
        x, e, row = P.run_cam_only(port, gidx, x0, e0)
    elif name == "C_no_roll":
        w = np.array([1.0, 1.6, 0.6, 0.0])
        x, e, row = P.run_joint(port, gidx, x0, e0, w=w, freeze_roll=True)
    elif name == "B_fixed_off":
        # offline oracle: the best static 4-DoF scope for the FINAL fold.  It
        # may not touch the retraction, so it is an upper bound for "one good
        # parked camera", not for joint control.
        _, _, fb = P.run_fixed(port, gidx, x0, e0)
        row = P.run_scope_oracle(port, gidx, x0, e0, fb["psi"])
        if row is None:
            row = dict(fb)
            row.update(V=0.0, hard=False, ctr=0.0, theta=None)
        row["method"] = name
        row["wall"] = time.perf_counter() - t0
        return row
    elif name == "C_pareto":
        # The slow layer's actual job: pick the grasp.  The other methods keep
        # the nominal free-edge grasp, so this isolates what the discrete
        # grasp choice (not the fast QP) contributes.
        rows, slow_sec = ctrl.slow_grasp(port, topk=1)
        g_slow = int(rows[0]["g"]) if rows else int(gidx)
        xs, es = ctrl.initial_scope(port, g_slow)
        if xs is None:
            x, e, row = ctrl.run_joint_events(port, gidx, x0, budget=14)
        else:
            x, e, row = ctrl.run_joint_events(port, g_slow, xs)
        row["slow_sec"] = float(slow_sec)
        row["wall"] = float(time.perf_counter() - t0)
        row["g_slow"] = int(g_slow)
        row["g_final"] = int(row.get("g_final", g_slow))
    else:
        raise ValueError(name)
    row["wall"] = time.perf_counter() - t0
    row["method"] = name
    return row


def main():
    rng = np.random.default_rng(SEED)
    scenes = [P.lesion_shift(rng) for _ in range(N_SCENES)]
    out = dict(version="v6.2", experiment="e62_v62_compare",
               seed=SEED, n_scenes=N_SCENES, ports=list(PORTS), delta=DELTA,
               kappa=1.0, v_success=P.V_SUCCESS, f_max=ctrl.F_MAX,
               scenes=[list(s) for s in scenes],
               methods={m: [] for m in METHODS}, wall_sec=0.0)
    t_all = time.perf_counter()
    skipped = 0
    for si, lesion in enumerate(scenes):
      for port_name in PORTS:
        port, g0 = _setup(port_name, lesion)
        x0, e0 = ctrl.initial_scope(port, g0)
        if x0 is None:
            skipped += 1
            continue
        for name in METHODS:
            row = run_method(name, port, g0, x0, e0, None)
            row.update(scene=si, port=port_name, lesion=list(lesion))
            out["methods"][name].append(row)
            print("  s%02d %-8s %-11s V %.3f hard %d F %.3f drag %4.1f "
                  "roll %6.1f Ltr %4.1f psi %5.1f  %.2fs"
                  % (si, port_name, name, row["V"], row["hard"],
                     row["F_peak"], row["drag"], row["roll"],
                     row["L_trocar"], row["psi"], row["wall"]), flush=True)
    out["skipped_no_framing"] = skipped
    out["wall_sec"] = time.perf_counter() - t_all
    out["summary"] = {m: P.aggregate(out["methods"][m]) for m in METHODS}
    P.save("e62_v62_compare.json", out)


if __name__ == "__main__":
    main()
