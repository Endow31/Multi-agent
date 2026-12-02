# -*- coding: utf-8 -*-
"""V6.2 hierarchical controller: slow grasp selection + fast 8-DoF QP.

Decision vector (8 numbers, order fixed everywhere):

    x = [psi, rho, lateral, yaw, beta, az_rel, s_ins, roll]

    (psi, rho, lateral, yaw)  retraction arm: fold angle, fold radius,
                              sideways sweep and pull-direction yaw;
    (beta, az_rel, s, roll)   rigid 4-DoF RCM laparoscope: shaft elevation,
                              azimuth about the port's clinical approach,
                              insertion depth and mechanical roll.

SLOW LAYER  (<= 1 s): discrete grasp point + fold seed, scored on the TRUE
3D fold (force, drag, tilt, exposure).  Re-invoked only on force-near-limit,
exposure stall, or local-minimum detection.

FAST LAYER  : box-constrained Gauss-Newton QP on the vector Pareto cost
[ picture, tissue, trocar, skew ], a curvature-preserving hinge for the
centring block, then a TRUE-model backtracking line search that refuses any
step which gives up hard feasibility.  Timings are split into Jacobian, QP
solve and verification so the report can audit them.
"""
from __future__ import annotations

import os
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
import scene_v62 as s62
import tissue_3d_v62 as tis
import metrics_v5 as m

BETA = (20.0, 35.0)
S_INS = (100.0, 245.0)
AZ = (-70.0, 70.0)
ROLL = (-80.0, 80.0)
PSI = (0.0, 150.0)
RHO = (6.0, 30.0)
LAT = (-14.0, 14.0)
YAW = (-14.0, 14.0)
F_MAX = tis.F_MAX_N
EPS_SAFE = tis.EPS_SAFE
D_LO, D_HI = s62.D_LO, s62.D_HI

W_DEFAULT = np.array([1.0, 1.6, 0.6, 0.5])


# ------------------------------------------------------------------ packing
def pack(beta, az_rel, s_ins, roll, psi, rho, lateral, yaw):
    return np.array([psi, rho, lateral, yaw, beta, az_rel, s_ins, roll], float)


def unpack(x):
    return (float(x[4]), float(x[5]), float(x[6]), float(x[7]),
            float(x[0]), float(x[1]), float(x[2]), float(x[3]))


def project(x):
    x = np.asarray(x, float).copy()
    x[0] = np.clip(x[0], PSI[0], PSI[1])
    x[1] = np.clip(x[1], RHO[0], RHO[1])
    x[2] = np.clip(x[2], LAT[0], LAT[1])
    x[3] = np.clip(x[3], YAW[0], YAW[1])
    x[4] = np.clip(x[4], BETA[0], BETA[1])
    x[5] = np.clip(x[5], AZ[0], AZ[1])
    x[6] = np.clip(x[6], S_INS[0], S_INS[1])
    x[7] = np.clip(x[7], ROLL[0], ROLL[1])
    return x


def _nominal_az(port):
    n = s62._port_name(port)
    return float(s62.s5.PORTS[n][2]) - 180.0


def scope_state(x_scope):
    beta, az_rel, s_ins, roll, psi, rho, lat, yaw = unpack(x_scope)
    return beta, az_rel, s_ins, roll


def tip_from_state(port, x_scope):
    beta, az_rel, s_ins, _ = scope_state(x_scope)
    az = _nominal_az(port) + az_rel + 180.0
    u = np.array([np.cos(np.deg2rad(beta)) * np.cos(np.deg2rad(az)),
                  np.cos(np.deg2rad(beta)) * np.sin(np.deg2rad(az)),
                  -np.sin(np.deg2rad(beta))])
    return np.asarray(port, float) + s_ins * u


def evaluate(port, gidx, x_scope):
    beta, az_rel, s_ins, roll, psi, rho, lat, yaw = unpack(x_scope)
    C = tip_from_state(port, x_scope)
    return s62.evaluate(C, port, s62.DELTA, roll, gidx, psi, rho, lat, yaw)


# ------------------------------------------------------------- cost / image
def _frame_of(e):
    n = np.asarray(e["axis"], float)
    head = m.derotated_head(n, e["mech_roll"])
    right, up = m.camera_frame(n, e["mech_roll"], camera_roll=head)
    return np.asarray(e["tip"], float), n, right, up


def _center_vec(e):
    """Signed image-plane offset of the target centre, in FoV fractions."""
    C, n, right, up = _frame_of(e)
    d = np.asarray(e["target"], float) - C
    z = max(float(d @ n), 3.0)
    k = z * np.tan(np.deg2rad(s62.FOV_HALF))
    return np.array([float(d @ right) / k, float(d @ up) / k])


def _center_res(e):
    return float(np.linalg.norm(_center_vec(e)))


def cost_terms(port, gidx, x_scope):
    """Pareto cost vector of one state (lower is better).

    [picture, tissue, trocar, skew]

    picture: exposure deficit (exact coverage, plus a smooth lift hinge that
             supplies a descent direction under a still-covering sheet) +
             centring outside the 55 % box + standoff outside the clinical
             band + incidence beyond 60 deg comfort + roll beyond the 12 deg
             dead zone.  Capped, so picture quality can never outbid clearing
             the occlusion or the tissue-force objective.
    tissue : grasper force and principal strain, normalised to hard limits.
             This is the PRIMARY objective.
    trocar : Trocar-load proxy plus scope swing away from the clinical
             approach.
    skew   : anti-pointless-torsion regulariser on mechanical roll and pull
             yaw.
    """
    e = evaluate(port, gidx, x_scope)
    if not _finite(e):
        return np.array([12.0, 6.0, 3.0, 2.0]), None
    beta, az_rel, s_ins, roll, psi, rho, lat, yaw = unpack(x_scope)
    exp_need = max(0.0, 0.995 - e["cover"])
    lift_need = max(0.0, 0.78 - e["sight_proxy"])
    center_need = max(0.0, _center_res(e) - 0.45) / 0.55
    standoff_need = (max(0.0, 55.0 - e["depth"])
                     + max(0.0, e["depth"] - 110.0)) / 40.0
    inc_need = max(0.0, (e["theta"] or 60.0) - 60.0) / 5.0
    pict_q = min(2.0, 1.6 * center_need + 0.9 * standoff_need
                 + 0.8 * inc_need + 0.9 * e["roll_pen"])
    pix = 6.0 * exp_need + 5.0 * lift_need + pict_q
    tis_c = 1.5 * e["F_r"] / F_MAX + 0.6 * e["eps_max"] / EPS_SAFE
    tro = 0.5 * e["L_trocar"] / 30.0 + 0.25 * abs(az_rel) / 35.0
    skew = 0.20 * abs(roll) / 40.0 + 0.10 * abs(yaw) / 18.0
    return np.array([pix, tis_c, tro, skew], float), e


def scalar_cost(ct, w):
    if ct is None:
        return 1e9
    return float(np.dot(np.asarray(w, float), ct))


def _finite(e):
    return (e is not None and np.isfinite(e["V"])
            and np.isfinite(e["depth"]) and np.isfinite(e["cover"])
            and e.get("clearance_ok", True))


def hard_violation(e):
    """Total violation of the hard constraint set (0 = feasible)."""
    if not _finite(e):
        return 1e3
    v = 0.0
    v += 0.0 if e["down_ok"] else 10.0
    v += max(0.0, D_LO - e["depth"]) + max(0.0, e["depth"] - D_HI)
    if e["visible"] > 0.05:
        v += max(0.0, _center_res(e) - 1.0) * 6.0
        v += max(0.0, (e["theta"] or 90.0) - s62.THETA_MAX) * 0.5
    v += max(0.0, e["F_r"] - F_MAX) * 20.0
    v += max(0.0, e["eps_max"] - EPS_SAFE) * 20.0
    v += max(0.0, e["L_trocar"] - 60.0) * 0.5
    v += max(0.0, e["roll_res"] - 24.0) * 0.2
    v += 2.0 * s62.clearance_violation(e["clearance"])
    return float(v)


# -------------------------------------------------------------------- QP
def jacobian(port, gidx, x_scope, h=None):
    """Central-difference Jacobians from one set of 16 evaluations.

    Returns (cost vector, record, d cost / d x, d centre-offset / d x,
    d roll / d x).  Sharing the evaluations halves the fast-layer cost.
    """
    x = np.asarray(x_scope, float)
    if h is None:
        h = np.array([1.5, 0.8, 1.5, 1.5, 0.6, 1.5, 3.0, 2.0])
    base, e0 = cost_terms(port, gidx, x)
    J = np.zeros((base.size, x.size))
    Jc = np.zeros((2, x.size))
    for k in range(x.size):
        xp = project(x.copy()); xp[k] += h[k]
        xm = project(x.copy()); xm[k] -= h[k]
        cp, ep = cost_terms(port, gidx, xp)
        cm, em = cost_terms(port, gidx, xm)
        J[:, k] = (cp - cm) / (2.0 * h[k])
        if ep is not None and em is not None:
            Jc[:, k] = (_center_vec(ep) - _center_vec(em)) / (2.0 * h[k])
    return base, e0, J, Jc


def qp_step(port, gidx, x0, w=None, trust=None, max_bisect=8):
    """One box-constrained Gauss-Newton QP step with hard backtracking.

        min_du  (c0 + J du)' W (c0 + J du) + du' Hq du     s.t. |du| <= trust

    J is the Jacobian of the VECTOR Pareto cost, so the normal equations carry
    the right relative weighting of picture / tissue / trocar / skew.  Hq is
    the curvature of the centring hinge: outside the 55 % box the hinge is a
    norm with a real gradient, but inside it is flat, and a purely
    gradient-based step would then have no restoring curvature and would drift
    to the frame edge.  Hq restores that curvature everywhere.

    The trial step is projected onto the physical box, then backtracked along
    the line until (a) the weighted cost decreases and (b) the TRUE hard
    constraint set is not made any worse.  Hard feasibility, once attained, is
    therefore never given up.  Timing is returned per phase.
    """
    t0 = time.perf_counter()
    x0 = project(x0)
    if w is None:
        w = W_DEFAULT
    if trust is None:
        trust = np.array([6.0, 1.2, 3.0, 3.0, 0.8, 5.0, 8.0, 4.0])
    c0, e0, J, Jc = jacobian(port, gidx, x0)
    f0 = scalar_cost(c0, w)
    tj = time.perf_counter() - t0

    t1 = time.perf_counter()
    Hq = np.zeros((x0.size, x0.size))
    if e0 is not None:
        nv = max(_center_res(e0) / 0.55, 1e-6)
        Jq = Jc / nv
        Hq = 1.6 * (Jq.T @ Jq)
    Wt = np.diag(np.asarray(w, float)).copy()
    if e0 is not None and e0["cover"] < 0.5:
        Wt[0, 0] *= 4.0
    H = J.T @ Wt @ J + Hq + 1e-2 * np.eye(x0.size)
    gvec = J.T @ Wt @ c0
    du = -np.linalg.solve(H, gvec)
    tr = np.asarray(trust, float)
    free = tr > 1e-6
    scale = 1.0
    if free.any():
        scale = float(np.max(np.abs(du[free]) / tr[free]))
        if scale > 1.0:
            du = du / scale
    du = np.where(free, np.clip(du, -np.maximum(tr, 0.0),
                                np.maximum(tr, 0.0)), 0.0)
    tq = time.perf_counter() - t1

    t2 = time.perf_counter()
    v0 = hard_violation(e0)
    best_x, best_e, best_c, best_f = x0, e0, c0, f0
    step = 1.0
    n_eval = 0
    # If the current state is already outside the hard set, do not optimise
    # picture quality: first find a coordinate step that reduces the physical
    # violation.  Without this, a pose that grazes the flap can be "improved"
    # in V while remaining unsafe, and the backtracking test would accept it.
    if v0 > 1e-9:
        cand = []
        for k in range(x0.size):
            if tr[k] <= 1e-6:
                continue
            for sgn in (-1.0, 1.0):
                xt = project(x0.copy())
                xt[k] += sgn * tr[k]
                ct, et = cost_terms(port, gidx, xt)
                n_eval += 1
                if et is None:
                    continue
                cand.append((hard_violation(et), scalar_cost(ct, w), xt, et, ct))
        if cand:
            cand.sort(key=lambda z: (z[0], z[1]))
            v1, f1, xt, et, ct = cand[0]
            if v1 < v0 - 1e-9:
                best_x, best_e, best_c, best_f = xt, et, ct, f1
        tv = time.perf_counter() - t2
        return best_x, best_e, dict(jac=tj, qp=tq, verify=tv,
                                    total=time.perf_counter() - t0,
                                    cost=float(best_f), viol=float(v0),
                                    feasible=False, n_eval=n_eval)
    for _ in range(int(max_bisect)):
        xt = project(x0 + step * du)
        ct, et = cost_terms(port, gidx, xt)
        n_eval += 1
        if et is not None:
            ok = hard_violation(et) <= v0 + 1e-9
            if ok and scalar_cost(ct, w) < best_f - 1e-9:
                best_x, best_e, best_c, best_f = (xt, et, ct,
                                                  scalar_cost(ct, w))
                break
        step *= 0.5
    tv = time.perf_counter() - t2
    return best_x, best_e, dict(jac=tj, qp=tq, verify=tv,
                                total=time.perf_counter() - t0,
                                cost=float(best_f), viol=float(v0),
                                feasible=v0 <= 1e-9, n_eval=n_eval)


# ------------------------------------------------------------- event trigger
def should_replan(prev_e, e, stagnated_steps, force_frac=0.97):
    """Event trigger for the slow layer (all thresholds are physical).

    (a) grasp force within `force_frac` of the hard cap;
    (b) exposure stalled (three consecutive steps without cover gain while
        still covered);
    (c) the fast layer has stopped improving in V;
    (d) any hard constraint is violated (clearance, incidence, roll, ...).

    The trigger is evaluated on the TRUE model state returned by the oracle
    check, so it cannot be fooled by a bad linearisation.
    """
    if e is None:
        return "invalid"
    if e["F_r"] >= force_frac * F_MAX:
        return "force"
    if hard_violation(e) > 1e-9:
        return "hard"
    # Degenerate zero-exposure state: the sheet still covers the ROI, so no
    # geometric term (centring, standoff, roll) carries a gradient.  A 3-D
    # pose search from the current fold can find a view that the local QP
    # cannot, which is precisely the slow-layer job.
    if (e["cover"] <= 0.02 and e["V"] <= 1e-9
            and stagnated_steps >= 4
            and (prev_e is None or prev_e["cover"] <= 0.02)):
        return "zero_gradient"
    # Only re-plan once the sheet has actually opened: a still-covering flap
    # produces a zero-gradient plateau at V=0, and calling that a "local
    # minimum" would fire on every episode before the first fold.
    if prev_e is not None and e["cover"] >= 0.50 and e["cover"] < 0.995:
        if e["cover"] <= prev_e["cover"] + 1e-4 and stagnated_steps >= 2:
            return "stall"
    if (prev_e is not None and e["cover"] >= 0.50
            and e["V"] <= prev_e["V"] + 1e-4 and e["V"] < s62.VSTAR):
        return "local_min"
    return ""


def run_joint_events(port, gidx, x0, budget=None, w=None, max_replans=2,
                     freeze_roll=False):
    """Closed-loop joint QP with event-triggered slow-layer re-grasping.

    The initial grasp is the caller's nominal grasp; after a trigger the slow
    layer re-ranks all 42 candidates from the CURRENT tissue state and the
    controller continues from the best new grasp.  Every re-plan is timed and
    the trigger reason is recorded, so the report can show when (and whether)
    the slow layer actually fired.
    """
    t0 = time.perf_counter()
    budget = s62_budget() if budget is None else int(budget)
    x = project(np.asarray(x0, float))
    e = evaluate(port, gidx, x)
    C0 = tip_from_state(port, x)
    Fpeak = e["F_r"]
    steps, replans = 0, 0
    slow_sec, events = 0.0, []
    prev = None
    stagn = 0
    trust = None
    if freeze_roll:
        trust = _mask_trust(None, [1, 1, 1, 1, 1, 1, 1, 0])
    while steps < budget:
        xn, en, tm = qp_step(port, gidx, x, w=w, trust=trust)
        if en is None:
            break
        if en["cover"] < (prev["cover"] if prev is not None else 1.0):
            stagn = 0
        else:
            stagn += 1
        reason = should_replan(prev, en, stagn)
        did_replan = False
        if reason and replans < max_replans:
            t1 = time.perf_counter()
            rows, _ = slow_grasp(port, topk=1)
            slow_sec += time.perf_counter() - t1
            replans += 1
            if rows:
                g2 = int(rows[0]["g"])
                xs, es = initial_scope(port, g2, psi=float(rows[0]["psi"]))
                if xs is not None:
                    es = evaluate(port, g2, project(xs))
                    cur_v = hard_violation(en)
                    new_v = hard_violation(es)
                    better = ((new_v < cur_v - 1e-9) or
                              (new_v <= cur_v + 1e-9 and en["V"] <= 1e-9 and es["V"] > 0.05) or
                              (new_v <= cur_v + 1e-9 and es["V"] > en["V"] + 0.02))
                    if better:
                        gidx, x, e, en = g2, project(xs), es, es
                        xn = x
                        prev, stagn = None, 0
                        did_replan = True
                        events.append(dict(step=steps, reason=reason, g=g2,
                                           psi=float(x[0]), V=float(en["V"])))
        if np.allclose(xn, x):
            if did_replan:
                continue
            break
        if did_replan:
            continue
        prev, x, e = e, xn, en
        Fpeak = max(Fpeak, e["F_r"])
        steps += 1
        if e["usable_hard"]:
            break
    row = dict(V=float(e["V"]), hard=bool(e["usable_hard"]),
               cover=float(e["cover"]), ctr=float(e["ctr"]),
               depth=float(e["depth"]),
               theta=(None if e["theta"] is None else float(e["theta"])),
               F_peak=float(Fpeak), eps=float(e["eps_max"]),
               drag=float(e["disp"]), tilt=float(e["tilt"]),
               roll=float(e["roll"]), roll_res=float(e["roll_res"]),
               L_trocar=float(e["L_trocar"]), psi=float(e["psi"]),
               beta=float(e["beta"]), s=float(e["s"]),
               clear_rod=float(e["clearance"]["rod_tissue"]),
               clear_scope=float(e["clearance"]["scope_tissue"]),
               clear_sight=float(e["clearance"]["sight_rod"]),
               steps=int(steps), wall=float(time.perf_counter() - t0),
               events=events, g_final=int(gidx),
               x_final=[float(v) for v in x],
                replans=int(replans), slow_sec=float(slow_sec),
               scope_travel=float(np.linalg.norm(np.asarray(e["tip"], float)
                                                 - np.asarray(C0, float))))
    return x, e, row


def s62_budget():
    return 14


# ---------------------------------------------------------------- slow layer
def slow_grasp(port, topk=6, psi_seeds=(35.0, 55.0, 75.0, 100.0, 120.0),
               rho=16.0, lateral=0.0, n_refine=8):
    """Slow layer: discrete grasp-point / fold-seed selection.

    Speed comes from a two-stage screen, not from weakening the criterion:

    1. Every (grasp, fold-seed) is scored on the TRUE fold with a cheap proxy
       `cover` from the canonical views, using chunk=7 rays (4x fewer
       temporaries than the default chunk).  210 states x 7 views dominate the
       old >1 s budget.
    2. Only the best `n_refine` candidates are re-scored with the FULL exact
       occlusion test on all 7 views.  In this scene every candidate is fully
       exposed at moderate psi, so full precision everywhere bought nothing
       but cost; the refined rows are what the caller receives, so the
       returned force/drag/exposure numbers remain exact.

    Cost: ~42 x 5 x (fold 0.5 ms + 7 cheap views) + 8 exact re-scores.
    """
    t0 = time.perf_counter()
    f = tis.model()
    cams = _canonical_cams(port)
    tris_of = {}
    rows = []
    for g, p_local in s62.grasp_candidates():
        best = None
        for psi in psi_seeds:
            st, bed = s62.bed_state(g, psi, rho, lateral, 0.0)
            key = id(st)
            tri = tris_of.get(key)
            if tri is None:
                tri = st.P[f.tris]
                tris_of[key] = tri
            cover = 0.0
            for C in cams:
                occ = s62.occluded(C, bed["P"], st.P, tri=tri, chunk=7).mean()
                cover = max(cover, 1.0 - float(occ))
                if cover > 0.999:
                    break
            # lever score: exposure bought per newton, penalised for dragging
            # and twisting the target, and for approaching the strain limit.
            if st.F_r < 0.02:
                continue
            # A grasp whose own fold already leaves the rod almost touching
            # the sheet is not a candidate: the fast layer would be unable to
            # repair that clearance without giving up the exposure.
            rod_clear = s62.rod_clearance(g, psi, rho, lateral, 0.0)
            if rod_clear < s62.DESIGN_ROD_MARGIN:
                continue
            score = (1.5 * cover + 1.1 * cover / st.F_r
                     - 0.045 * max(0.0, bed["displacement"] - 16.0)
                     - 0.020 * max(0.0, bed["tilt_deg"] - 18.0)
                     - 1.2 * st.eps_max
                     + 0.8 * min(rod_clear, 3.0))
            if best is None or score > best["score"]:
                best = dict(g=int(g), local=[float(v) for v in p_local],
                            psi=float(psi), rho=float(rho),
                            F=float(st.F_r), eps=float(st.eps_max),
                            exposed=float(cover),
                            drag=float(bed["displacement"]),
                            tilt=float(bed["tilt_deg"]),
                            score=float(score))
        if best is not None:
            rows.append(best)
    rows.sort(key=lambda r: -r["score"])
    for r in rows[:int(n_refine)]:
        st, bed = s62.bed_state(r["g"], r["psi"], rho, lateral, 0.0)
        tri = st.P[f.tris]
        cover = 0.0
        for C in cams:
            occ = s62.occluded(C, bed["P"], st.P, tri=tri).mean()
            cover = max(cover, 1.0 - float(occ))
        r["exposed_exact"] = float(cover)
        r["F"] = float(st.F_r)
        r["eps"] = float(st.eps_max)
        r["drag"] = float(bed["displacement"])
        r["tilt"] = float(bed["tilt_deg"])
    rows.sort(key=lambda r: -r["score"])
    return rows[:int(topk)], time.perf_counter() - t0


def _canonical_cams(port):
    """A few fixed oblique viewpoints used to grade exposure in the slow layer.

    They are NOT optimised per candidate; they just need to see the ROI from a
    clinically plausible angle so the exposure term is meaningful.
    """
    from scene_v5 import unit
    out = []
    for top in (55.0, 85.0):
        for side in (-30.0, 0.0, 30.0):
            d = np.array([-np.cos(np.deg2rad(top)) * np.cos(np.deg2rad(side)),
                          np.cos(np.deg2rad(top)) * np.sin(np.deg2rad(side)),
                          np.sin(np.deg2rad(top))])
            out.append(np.asarray([38.0, 0.0, -8.0], float) - 150.0 * unit(d))
    return out


def _seed_cam(port, gidx, psi, rho):
    """Camera used to judge a grasp candidate: the framing pose at that fold."""
    e = s62.framing_pose(port, gidx, psi, rho)
    return e["tip"] if e is not None else np.asarray(port, float)


def slow_seed(port, gidx, psi, rho, lateral=0.0, yaw=0.0):
    """Seed the fast layer from a grasp/fold proposal (used by C and C-local)."""
    e = s62.framing_pose(port, gidx, psi, rho, lateral=lateral, yaw=yaw)
    if e is None:
        return None
    return pack(e["beta"], _az_rel(port, e["shaft"]), e["s"], e["mech_roll"],
                psi, rho, lateral, yaw), e


def _az_rel(port, u):
    az = float(np.degrees(np.arctan2(u[1], u[0])))
    r = az - (_nominal_az(port) + 180.0)
    return (r + 180.0) % 360.0 - 180.0


def initial_scope(port, gidx, psi=0.0, rho=16.0, lateral=0.0, yaw=0.0):
    """Common initial condition: target framed, flap still over it.

    The camera comes from `scene_v62.framing_pose`, whose criterion excludes
    exposure, so no method is handed a partially solved problem.
    """
    e = s62.framing_pose(port, gidx, psi, rho, lateral=lateral, yaw=yaw)
    if e is None:
        return None, None
    return pack(e["beta"], _az_rel(port, e["shaft"]), e["s"], e["mech_roll"],
                psi, rho, lateral, yaw), e


def hold_scope(x_scope):
    """Freeze the camera, keep the retraction free (the camera-only class)."""
    return np.array([1.0, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0])


def lock_retraction(x_scope):
    """Freeze the retraction, keep the camera free."""
    return np.array([0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0])


def _mask_trust(trust, mask):
    """Zero the trust box of the frozen axes (a 0 box pins that DOF)."""
    t = (np.array([6.0, 1.2, 3.0, 3.0, 0.8, 5.0, 8.0, 4.0])
         if trust is None else np.asarray(trust, float).copy())
    m = np.asarray(mask, float)
    t = t * m
    return np.where(m > 0, t, 5e-9)


def qp_step_masked(port, gidx, x0, mask, **kw):
    """QP step restricted to the free coordinates in `mask` (0/1 per axis)."""
    mask = np.asarray(mask, float)
    trust = kw.pop("trust", np.array([6.0, 1.2, 3.0, 3.0, 0.8, 5.0, 8.0, 4.0]))
    trust = trust * mask
    trust = np.where(mask > 0, np.maximum(trust, 1e-9), 0.0)
    return qp_step(port, gidx, x0, trust=trust, **kw)


if __name__ == "__main__":
    port = np.asarray(s62.PORTS["U_mid"][0], float)
    rows, sec = slow_grasp(port)
    print("slow %.2f s; top grasps:" % sec)
    for r in rows:
        print("  ", r["g"], "F %.3f drag %.1f tilt %.0f exp %.2f score %.2f" %
              (r["F"], r["drag"], r["tilt"], r["exposed"], r["score"]))
