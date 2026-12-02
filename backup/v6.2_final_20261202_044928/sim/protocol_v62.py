# -*- coding: utf-8 -*-
"""Shared trial protocol for the v6.2 experiments.

Every closed-loop trial starts from the SAME state, whatever the method:

  * the flap lies flat over the ROI (psi = 0) and the ROI is fully hidden;
  * the laparoscope is placed by `scene_v62.framing_pose`, whose criterion
    deliberately excludes exposure, so the ROI is centred at clinical standoff
    in the picture while still covered;
  * the retraction arm starts at the grasp point the method is entitled to use
    and at psi = 0.

A method is then stepped one control period at a time until it either meets
the target (V >= 0.90 with every hard constraint satisfied), exhausts its step
budget, or stops improving.  All numbers are read from `scene_v62.evaluate`,
i.e. the exact ray/triangle occlusion test and the exact 3D fold.
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RES = os.path.join(HERE, "results")
import scene_v62 as s62
import tissue_3d_v62 as tis
import controller_v62 as ctrl

V_SUCCESS = 0.90
N_STEPS = 14
PSI_STEP = 6.0
RHO_DEFAULT = 16.0


def lesion_shift(rng, scale=6.0):
    """Random ROI offset inside the flap footprint (the 'random placement')."""
    return [float(rng.uniform(-scale, scale)), float(rng.uniform(-scale, scale))]


def set_lesion(dxy):
    tis.LESION[:] = [float(dxy[0]), float(dxy[1])]
    tis._CACHE.clear()
    s62._STATE_CACHE.clear()
    if hasattr(s62.bed_state, "_beds"):
        s62.bed_state._beds = {}


def trial_port(name):
    return np.asarray(s62.PORTS[name][0], float)


def metrics_row(e, steps, wall, extra=None, x=None):
    row = dict(
        steps=int(steps), wall=float(wall),
        V=float(e["V"]), hard=bool(e["usable_hard"]),
        cover=float(e["cover"]), ctr=float(e["ctr"]),
        depth=float(e["depth"]),
        theta=(None if e["theta"] is None else float(e["theta"])),
        F_peak=float(e["F_r"]), eps=float(e["eps_max"]),
        drag=float(e["disp"]), tilt=float(e["tilt"]),
        roll=float(e["roll"]), roll_res=float(e["roll_res"]),
        L_trocar=float(e["L_trocar"]), psi=float(e["psi"]),
        clear_rod=float(e["clearance"]["rod_tissue"]),
        clear_scope=float(e["clearance"]["scope_tissue"]),
        clear_sight=float(e["clearance"]["sight_rod"]),
        beta=float(e["beta"]), s=float(e["s"]),
        scope_travel=0.0,
        x_final=([float(v) for v in x] if x is not None else None),
    )
    if extra:
        row.update(extra)
    return row


def _travel(C0, e):
    return float(np.linalg.norm(np.asarray(e["tip"], float)
                                - np.asarray(C0, float)))


def run_fixed(port, gidx, x0, e0, budget=N_STEPS, rho=RHO_DEFAULT):
    """B_fixed: fixed scope, retraction only, pulled as hard as allowed.

    The camera does not move at all.  The retraction arm raises psi at a fixed
    rate until the target is exposed or the grasp force reaches its cap; this
    is the "aggressive retraction with a parked camera" clinical baseline.
    """
    x = ctrl.project(x0)
    C0 = ctrl.tip_from_state(port, x)
    e = ctrl.evaluate(port, gidx, x)
    Fpeak = e["F_r"]
    steps = 0
    for _ in range(int(budget)):
        if x[0] >= 150.0:
            break
        xn = ctrl.project(x.copy())
        xn[0] = xn[0] + PSI_STEP
        ct, en = ctrl.cost_terms(port, gidx, xn)
        if en is None:
            break
        x, e = xn, en
        Fpeak = max(Fpeak, e["F_r"])
        steps += 1
        if e["usable_hard"] or e["F_r"] >= ctrl.F_MAX * 0.98:
            break
    row = metrics_row(e, steps, 0.0, x=x)
    row["F_peak"] = float(Fpeak)
    row["scope_travel"] = _travel(C0, e)
    return x, e, row


def run_cam_only(port, gidx, x0, e0, budget=N_STEPS, force_cap=0.55):
    """B_cam_only: low fixed retraction budget, camera only."""
    x = ctrl.project(x0)
    x[0] = 30.0                      # fixed, low retraction
    e = ctrl.evaluate(port, gidx, x)
    C0 = ctrl.tip_from_state(port, x)
    steps = 0
    for _ in range(int(budget)):
        xn, en, tm = ctrl.qp_step(port, gidx, x, trust=_cam_trust())
        if np.allclose(xn, x):
            break
        x, e = xn, en
        steps += 1
        if e["usable_hard"]:
            break
    row = metrics_row(e, steps, 0.0, x=x)
    row["scope_travel"] = _travel(C0, e)
    row["F_peak"] = float(e["F_r"])
    return x, e, row


def _cam_trust():
    return np.array([0.0, 0.0, 0.0, 0.0, 1.2, 6.0, 10.0, 4.0])


def run_serial(port, gidx, x0, e0, budget=N_STEPS, rho=RHO_DEFAULT,
               psi_target=75.0):
    """B_serial: retract fully FIRST, then chase the target with the camera.

    This is the causal "pull-then-aim" clinical workflow.  The camera is frozen
    while psi climbs to the chosen full-exposure value; only after the
    retraction is finished does the scope start correcting, so the peak drag
    and the scope swing are both paid in full.
    """
    x = ctrl.project(x0)
    C0 = ctrl.tip_from_state(port, x)
    steps = 0
    e = ctrl.evaluate(port, gidx, x)
    while x[0] < psi_target - 1e-9 and steps < budget:
        x[0] = min(psi_target, x[0] + PSI_STEP)
        e = ctrl.evaluate(port, gidx, x)
        steps += 1
    Fpeak = e["F_r"]
    while steps < budget:
        xn, en, _ = ctrl.qp_step(port, gidx, x, trust=_cam_trust())
        if np.allclose(xn, x):
            break
        x, e = xn, en
        steps += 1
        Fpeak = max(Fpeak, e["F_r"])
        if e["usable_hard"]:
            break
    row = metrics_row(e, steps, 0.0, x=x)
    row["F_peak"] = float(Fpeak)
    row["scope_travel"] = _travel(C0, e)
    return x, e, row


def run_joint(port, gidx, x0, e0, budget=N_STEPS, w=None, trust=None,
              slow_psi=None, freeze_roll=False, g_slow=None):
    """C_pareto / C_no_roll / C_local: 8-DoF joint constrained QP."""
    if g_slow is not None:
        xs, es = ctrl.initial_scope(port, g_slow)
        if xs is not None:
            x0, e0, gidx = xs, es, int(g_slow)
    x = ctrl.project(x0)
    if slow_psi is not None:
        x[0] = float(slow_psi)
    C0 = ctrl.tip_from_state(port, x)
    e = ctrl.evaluate(port, gidx, x)
    Fpeak = e["F_r"]
    steps, tj, tq, tv = 0, 0.0, 0.0, 0.0
    tr = None if trust is None else np.asarray(trust, float)
    from controller_v62 import _mask_trust
    if freeze_roll:
        tr = _mask_trust(tr, [1, 1, 1, 1, 1, 1, 1, 0])
    for _ in range(int(budget)):
        xn, en, tm = ctrl.qp_step(port, gidx, x, w=w, trust=tr)
        tj += tm["jac"]; tq += tm["qp"]; tv += tm["verify"]
        if np.allclose(xn, x):
            break
        x, e = xn, en
        Fpeak = max(Fpeak, e["F_r"])
        steps += 1
        if e["usable_hard"]:
            break
    row = metrics_row(e, steps, 0.0, x=x)
    row["x_pose"] = [float(v) for v in ctrl.pack(
        e["beta"], ctrl._az_rel(port, e["shaft"]), e["s"],
        e["mech_roll"], e["psi"], e["rho"], e["lateral"], e["yaw"])]
    row["F_peak"] = float(Fpeak)
    row["scope_travel"] = _travel(C0, e)
    row["t_jac"] = tj / max(steps, 1)
    row["t_qp"] = tq / max(steps, 1)
    row["t_ver"] = tv / max(steps, 1)
    return x, e, row


def run_scope_oracle(port, gidx, x0, e0, psi):
    """B_fixed_offline: the BEST fixed scope at the final fold (upper bound).

    For a given retraction state, search the whole 4-DoF scope space.  This is
    the offline-fixed-scope oracle: it may not touch the retraction, so it is
    a fair upper bound for "one good static camera" but not for joint control.
    """
    e = s62.fast_pose(port, gidx, psi, RHO_DEFAULT, delta=s62.DELTA)
    if e is None:
        return None
    row = metrics_row(e, 0, 0.0)
    row["F_peak"] = float(e["F_r"])
    row["x_pose"] = [float(v) for v in ctrl.pack(
        e["beta"], ctrl._az_rel(port, e["shaft"]), e["s"],
        e["mech_roll"], e["psi"], e["rho"], e["lateral"], e["yaw"])]
    return row

def aggregate(rows):
    """Mean +/- sd and success rate over a list of per-trial rows."""
    if not rows:
        return {}
    out = {}
    keys = [k for k in rows[0] if isinstance(rows[0][k], (int, float, bool))]
    # A metric that is undefined in some trial (e.g. incidence when nothing is
    # visible) must be skipped for the whole method, not silently crash.
    keys = [k for k in keys
            if all(isinstance(r.get(k), (int, float, bool)) for r in rows)]
    for k in keys:
        v = np.array([float(r[k]) for r in rows], float)
        out[k] = dict(mean=float(v.mean()), sd=float(v.std(ddof=1))
                      if len(v) > 1 else 0.0, n=len(v))
    out["success"] = dict(mean=float(np.mean([bool(r["hard"]) for r in rows])),
                          n=len(rows))
    return out


def save(name, payload):
    os.makedirs(RES, exist_ok=True)
    path = os.path.join(RES, name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    print("wrote", path, os.path.getsize(path), "bytes")
    return path
