# -*- coding: utf-8 -*-
"""Record full per-step closed-loop trajectories for the v6.2 animations.

The e62 result files store only the final row of each trial.  The PPT
animations need every intermediate control state so the 3-D scene and the
endoscopic view can be re-evaluated frame by frame at the true geometry.

All runs start from the SAME state (ROI framed, flap still covering it) and,
unless stated, from the same nominal free-edge grasp.

Run:  python -X utf8 sim/exp_v62_trajectory.py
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

N_STEPS = 14
PSI_STEP = 6.0
RHO = 16.0


def snap(port, gidx, x):
    x = ctrl.project(np.asarray(x, float))
    e = ctrl.evaluate(port, gidx, x)
    return dict(x=[float(v) for v in x],
                V=float(e["V"]), cover=float(e["cover"]), ctr=float(e["ctr"]),
                depth=float(e["depth"]),
                theta=(None if e["theta"] is None else float(e["theta"])),
                F=float(e["F_r"]), eps=float(e["eps_max"]),
                drag=float(e["disp"]), tilt=float(e["tilt"]),
                roll=float(e["roll"]), roll_res=float(e["roll_res"]),
                mech_roll=float(e["mech_roll"]),
                L=float(e["L_trocar"]), hard=bool(e["usable_hard"]),
                tip=[float(v) for v in e["tip"]],
                axis=[float(v) for v in e["axis"]],
                shaft=[float(v) for v in e["shaft"]],
                target=[float(v) for v in e["target"]],
                normal=[float(v) for v in e["normal"]],
                beta=float(e["beta"]), s=float(e["s"]))


def rec_fixed(port, gidx, x0):
    x = ctrl.project(np.asarray(x0, float))
    rows = [snap(port, gidx, x)]
    for _ in range(N_STEPS):
        if x[0] >= 150.0:
            break
        xn = x.copy()
        xn[0] = xn[0] + PSI_STEP
        e = ctrl.evaluate(port, gidx, xn)
        x = xn
        rows.append(snap(port, gidx, x))
        if e["usable_hard"] or e["F_r"] >= ctrl.F_MAX * 0.98:
            break
    return rows


def rec_serial(port, gidx, x0, psi_target=75.0):
    x = ctrl.project(np.asarray(x0, float))
    rows = [snap(port, gidx, x)]
    while x[0] < psi_target - 1e-9:
        x[0] = min(psi_target, x[0] + PSI_STEP)
        rows.append(snap(port, gidx, x))
    for _ in range(N_STEPS):
        xn, en, tm = ctrl.qp_step(port, gidx, x, trust=P._cam_trust())
        if np.allclose(xn, x):
            break
        x = xn
        rows.append(snap(port, gidx, x))
        if en["usable_hard"]:
            break
    return rows


def rec_joint(port, gidx, x0, mask=None, steps=N_STEPS):
    x = ctrl.project(np.asarray(x0, float))
    trust = None if mask is None else ctrl._mask_trust(None, mask)
    rows = [snap(port, gidx, x)]
    for _ in range(steps):
        xn, en, tm = ctrl.qp_step(port, gidx, x, trust=trust)
        if np.allclose(xn, x):
            break
        x = xn
        rows.append(snap(port, gidx, x))
        if en["usable_hard"]:
            break
    return rows


def main():
    t0 = time.perf_counter()
    s62.set_kappa(1.0)
    s62.DELTA = 30.0
    P.set_lesion([0.0, 0.0])
    # U_mid is an easy port: the parked scope already reaches V=0.97 at
    # psi=24 deg, so a fixed-vs-active animation there would show no visible
    # difference.  L_low is the clinically constrained low port where the
    # parked scope genuinely fails (V=0.168) and joint control is needed.
    port_name = "L_low"
    port = P.trial_port(port_name)
    out = dict(version="v6.2", experiment="e62_v62_trajectory",
               port=port_name, delta=30.0, kappa=1.0,
               lesion=[0.0, 0.0], rho=RHO, psi_step=PSI_STEP,
               n_steps=N_STEPS, runs={}, wall_sec=0.0)

    g_nom = tis.model().node_at(72.0, 0.0)
    x0, e0 = ctrl.initial_scope(port, g_nom)
    out["x0"] = [float(v) for v in x0]
    out["g_nom"] = int(g_nom)
    out["initial"] = snap(port, g_nom, x0)
    print("initial V %.3f cover %.3f" % (out["initial"]["V"],
                                         out["initial"]["cover"]), flush=True)

    out["runs"]["B_fixed"] = rec_fixed(port, g_nom, x0)
    print("B_fixed steps", len(out["runs"]["B_fixed"]) - 1, flush=True)
    out["runs"]["B_serial"] = rec_serial(port, g_nom, x0)
    print("B_serial steps", len(out["runs"]["B_serial"]) - 1, flush=True)
    out["runs"]["C_pareto"] = rec_joint(port, g_nom, x0)
    print("C_pareto steps", len(out["runs"]["C_pareto"]) - 1, flush=True)

    rows, slow_sec = ctrl.slow_grasp(port, topk=3)
    g_slow = int(rows[0]["g"])
    out["g_slow"] = g_slow
    out["slow_sec"] = float(slow_sec)
    out["slow_rows"] = rows
    xs, es = ctrl.initial_scope(port, g_slow)
    out["grasp_ablation"] = dict(
        slow=rec_joint(port, g_slow, xs),
        near=rec_joint(port, g_nom, x0),
        near_frozen_roll=rec_joint(port, g_nom, x0,
                                   mask=[1, 1, 1, 1, 1, 1, 1, 0]))
    print("grasp: slow g=%d  slow_sec %.3f" % (g_slow, slow_sec), flush=True)

    out["wall_sec"] = time.perf_counter() - t0
    P.save("e62_v62_trajectory.json", out)


if __name__ == "__main__":
    main()
