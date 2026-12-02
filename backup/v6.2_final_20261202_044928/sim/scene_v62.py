# -*- coding: utf-8 -*-
"""V6.2 scene: 3D deformable flap + fascia bed + 4-DoF rigid bevel scope.

This module is a *new* scene layer.  It does not modify the frozen v6.1
physics (`flap_v6.py`, `scene_v6.py`, `metrics_v5.py`); it reuses the validated
rigid-scope convention from `scene_v5` (flat entry, beta 20-35 deg, bevel
delta looking DOWN relative to the shaft, electronic derotation, RCM
projection) and replaces only the tissue/occlusion/coupling layer.

Key v6.2 changes
----------------
1. Tissue: `tissue_3d_v62` 3D mesh, arbitrary 3D grasp point and 3D pull.
2. Coupling: weak fascia springs between the flap and a deformable bed patch;
   stiffness ratio -> 15-30 mm target drag, tilt and in-plane roll.
3. Occlusion: exact ray/triangle test on the current 3D mesh (no y-invariance).
4. View: standoff band 35-120 mm, 55 % safe centring, target-axis roll with a
   12 deg dead zone, anti-skew regulariser, Trocar-load proxy L_trocar.
"""
from __future__ import annotations

import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
import scene_v5 as s5
import metrics_v5 as m
import rigid_scope as rs
import tissue_3d_v62 as tis

FOV_HALF = 37.5
THETA_MAX = 65.0
VSTAR = 0.90
DELTA = 30.0
DELTAS = [0.0, 30.0, 70.0]
D_LO, D_HI = 35.0, 120.0       # clinical fine-dissection standoff (v6.2)
ROLL_DEAD = 12.0               # deg dead zone for target-axis roll
MARGIN = m.MARGIN

# Physical clearances of the two instruments and of the line of sight to the
# retraction rod.  They are hard limits: a rod that grazes the sheet can still
# see the ROI numerically, but that pose is not usable in theatre.
MIN_ROD_TISSUE = 0.5           # mm, no-contact hard limit (2 mm is the design margin)
MIN_SIGHT_ROD = 0.5            # mm, no-contact hard limit
MIN_SCOPE_TISSUE = 0.5         # mm, no-contact hard limit
DESIGN_ROD_MARGIN = 2.0        # mm, reported as a port-placement recommendation
GRASPER_LENGTH = 8.0           # mm of jaws/tissue the rod must not count

PORTS = s5.PORTS

# Nominal material axis of the target before retraction.  Roll is measured as
# the drift from this reference (the target's own pre-retraction orientation),
# which is the clinical "is the picture twisted?" question.  The absolute
# projection against world-right is also exposed for audit.
T_NOMINAL = np.array([1.0, 0.0, 0.0])

# retraction trocar: oblique, lateral and behind the free edge
P_R = np.array([118.0, 62.0, 126.0])
ROD_R = 2.2

# grasp workspace: free edge and near-edge surface.  Closer to the ROI means
# stronger self-induced drag (the spec's lever effect); the distal/corner
# points are the "far lever" controls.
G_X = [70.0, 64.0, 58.0, 54.0, 50.0, 46.0]
G_Y = [-20.0, -12.0, -5.0, 0.0, 5.0, 12.0, 20.0]


def model():
    return tis.model()


def grasp_candidates():
    f = model()
    out = []
    for x in G_X:
        for y in G_Y:
            g = f.node_at(x, y)
            out.append((g, np.array([x, y, 0.0])))
    # unique nodes only
    seen, uniq = set(), []
    for g, p in out:
        if g not in seen:
            seen.add(g); uniq.append((g, p))
    return uniq


# ------------------------------------------------------------------ tissue
_STATE_CACHE = {}
_CLEAR_CACHE = {}


def tissue_state(gidx, psi, rho, lateral=0.0, yaw=0.0):
    key = (int(gidx), round(float(psi), 3), round(float(rho), 3),
           round(float(lateral), 3), round(float(yaw), 3))
    got = _STATE_CACHE.get(key)
    if got is None:
        got = model().solve_pull(int(gidx), float(psi), float(rho),
                                 lateral=float(lateral), yaw_deg=float(yaw))
        if len(_STATE_CACHE) > 4096:
            _STATE_CACHE.clear()
        _STATE_CACHE[key] = got
    return got


KAPPA = 1.0          # global coupling switch, set by the experiments


def bed_state(gidx, psi, rho, lateral=0.0, yaw=0.0, kappa=None):
    st = tissue_state(gidx, psi, rho, lateral, yaw)
    k = KAPPA if kappa is None else float(kappa)
    if not hasattr(bed_state, "_beds"):
        bed_state._beds = {}
    bed = bed_state._beds.get(k)
    if bed is None:
        bed = tis.FasciaBed(model(), kappa=k)
        bed_state._beds[k] = bed
    b = bed.state(st.P)
    return st, b


def set_kappa(k):
    """Switch the matched kappa=0 / kappa=1 coupling pair (invalidates caches)."""
    global KAPPA
    KAPPA = float(k)
    _STATE_CACHE.clear()
    _CLEAR_CACHE.clear()


# --------------------------------------------------------------- occlusion
def occluded(C, points, P, tri=None, chunk=7):
    """Exact ray/triangle occlusion for a 3D sheet (vectorised + chunked).

    Rays are tested in small chunks: a 49-ray block against 560 triangles
    allocates several megabytes of temporaries per call, whereas 9-ray chunks
    fit in cache.  Ray geometry is independent, so chunking is exact.
    """
    if tri is None:
        tri = P[model().tris]
    pts = np.atleast_2d(np.asarray(points, float))
    C = np.asarray(C, float)
    d = pts - C
    rng = np.linalg.norm(d, axis=1)
    dirs = d / np.maximum(rng[:, None], 1e-9)
    out = np.zeros(len(dirs), bool)
    for i in range(0, len(dirs), int(chunk)):
        sl = slice(i, i + int(chunk))
        out[sl] = rs.ray_hit(C, dirs[sl], tri, t_max=rng[sl] - 0.25)
    return out


def occluded_views(cams, points, P, tri=None):
    """Occlusion of the same points from SEVERAL cameras in one batch.

    The slow layer grades a grasp from 7 canonical viewpoints.  Calling the
    single-camera test 7 times expands the 560-triangle sheet 7 times and
    repeats the tile/repeat allocations.  Concatenating the rays into one
    (7*n_points) batch keeps the exact same ray/triangle test but amortises
    the triangle expansion, which is where nearly all of the slow-layer time
    went.  Returns a (n_cams, n_points) boolean array.
    """
    if tri is None:
        tri = P[model().tris]
    pts = np.atleast_2d(np.asarray(points, float))
    origs, dirs, rngs = [], [], []
    for C in cams:
        d = pts - np.asarray(C, float)
        r = np.linalg.norm(d, axis=1)
        origs.append(np.repeat(np.asarray(C, float)[None, :], len(pts), axis=0))
        dirs.append(d / np.maximum(r[:, None], 1e-9))
        rngs.append(r)
    orig = np.concatenate(origs, axis=0)
    dirv = np.concatenate(dirs, axis=0)
    tmax = np.concatenate(rngs, axis=0) - 0.25
    hit = rs.ray_hit_multi(orig, dirv, tri, t_max=tmax, chunk=61)
    return hit.reshape(len(cams), len(pts))


def sight_proxy(C, points, P, norm=30.0):
    """Continuous "how far is the flap lifted off the ROI" proxy in [0,1].

    The reported exposure is the fraction of ROI rays that miss the sheet, and
    that test is binary: under a still-covering sheet its gradient is exactly
    zero, which is the plateau that stalls any local solver.

    This proxy is the mean vertical lift of the sheet above the ROI samples,
        mean_i clip( (z_sheet_over(ROI_i) - z_target_i) / norm , 0, 1 )
    using the nearest sheet node to each ROI sample.  It grows monotonically as
    the flap is lifted and rolled back, it is cheap and smooth, and it is used
    ONLY to supply a descent direction.  Every reported exposure value and
    every accept/reject decision still uses the exact ray/triangle test.
    """
    P = np.asarray(P, float)
    pts = np.atleast_2d(np.asarray(points, float))
    d2 = ((pts[:, None, :2] - P[None, :, :2]) ** 2).sum(2)
    near = np.argmin(d2, axis=1)
    lift = P[near, 2] - pts[:, 2]
    return float(np.clip(np.mean(lift) / float(norm), 0.0, 1.0))


# ------------------------------------------------------------------- scope
def scope_pose(port, beta, az, s_ins, roll):
    port = np.asarray(port, float)
    u = np.array([np.cos(np.deg2rad(beta)) * np.cos(np.deg2rad(az)),
                  np.cos(np.deg2rad(beta)) * np.sin(np.deg2rad(az)),
                  -np.sin(np.deg2rad(beta))])
    C = port + float(s_ins) * u
    n = s5.roll_axis(u, DELTA, roll)
    return C, u, n


def trocar_load(port, u, s_ins):
    name = _port_name(port)
    a = s5.access_dir(name)
    lat = float(np.degrees(np.arccos(np.clip(float(u @ a), -1, 1))))
    depth = max(0.0, float(s_ins) - 170.0)
    return lat + 0.25 * depth


def _roll_terms(n, roll, t_target, t_nominal=None):
    """Image frame after electronic derotation, and target-axis roll.

    The derotated camera frame is defined so that its image "up" is the
    projection of world +z onto the image plane.  This is exactly what a
    surgeon means by "horizon is level": the vertical direction of the world
    points up on the monitor.  The target's material axis t_O is then
    projected and compared with image right e*=(1,0).
    """
    n = s5.unit(n)
    pz = np.array([0.0, 0.0, 1.0])
    up = pz - (pz @ n) * n
    if np.linalg.norm(up) < 1e-8:
        up = np.array([1.0, 0.0, 0.0]) - n[0] * n
    up = s5.unit(up)
    right = np.cross(n, up)
    right = s5.unit(right)
    # rotate the camera head so that its up matches the projected vertical
    head = m.derotated_head(n, roll)
    residual = float(np.degrees(m.inplane_roll(n, roll, camera_roll=head)))
    tt = np.asarray(t_target, float)
    tt = tt - (tt @ n) * n
    if np.linalg.norm(tt) < 1e-9:
        return dict(head=head, right=right, up=up, horizon=residual,
                    roll_deg=0.0, roll_res=0.0, roll_pen=0.0,
                    e_img=np.array([1.0, 0.0]))
    e = np.array([tt @ right, tt @ up])
    e /= max(np.linalg.norm(e), 1e-12)
    if t_nominal is not None:
        # Clinical "horizon" convention: the *drift* of the target axis with
        # respect to the nominal (pre-retraction) view, not a hard world-right
        # reference.  Under a steep downward view the absolute projection is
        # near 90 deg by geometry; what the surgeon sees as a torsion is the
        # change from the reference frame.
        tn = np.asarray(t_nominal, float)
        tn = tn - (tn @ n) * n
        if np.linalg.norm(tn) > 1e-9:
            en = np.array([tn @ right, tn @ up])
            en /= max(np.linalg.norm(en), 1e-12)
            dphi = float(np.degrees(np.arctan2(e[0] * en[1] - e[1] * en[0],
                                              e[0] * en[0] + e[1] * en[1])))
        else:
            dphi = 0.0
    else:
        dphi = float(np.degrees(np.arctan2(e[1], e[0])))
    dphi = (dphi + 180.0) % 360.0 - 180.0
    a = abs(dphi)
    res = max(0.0, a - ROLL_DEAD)
    pen = (res / 18.0) ** 2
    return dict(head=head, right=right, up=up, horizon=residual,
                roll_deg=dphi, roll_res=res, roll_pen=pen, e_img=e)


def evaluate(C, port, delta, roll, gidx, psi, rho, lateral=0.0, yaw=0.0,
             derotate=True, horizon_weight=0.45):
    """Full v6.2 evaluation of one scope pose on one 3D tissue state."""
    st, bed = bed_state(gidx, psi, rho, lateral, yaw)
    P = st.P
    pos = bed["P"]
    nrm = np.tile(bed["normal"], (len(pos), 1))
    t_axis = bed["tangent"]

    u = s5.unit(np.asarray(C, float) - np.asarray(port, float))
    n = s5.roll_axis(u, delta, roll)
    down_ok = bool(s5.is_downward_bevel(u, delta, roll))

    head = m.derotated_head(n, roll) if derotate else float(roll)
    right, up = m.camera_frame(n, roll, camera_roll=head)
    d = pos - np.asarray(C, float)
    z = d @ n
    zs = np.maximum(z, 3.0)
    rad = np.hypot(d @ right, d @ up) / zs / np.tan(np.deg2rad(FOV_HALF))
    fov = rad <= MARGIN
    dirs = d / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    theta = np.degrees(np.arccos(np.clip((-dirs * nrm).sum(1), -1, 1)))
    inc_ok = theta <= THETA_MAX
    occ = occluded(C, pos, P, tri=P[model().tris])
    vis = fov & ~occ
    prox = sight_proxy(C, pos, P)
    usable = vis & inc_ok
    ctr = 1.0 - np.clip(rad / MARGIN, 0, 1) ** 2
    cover = float(usable.mean())
    q_ctr = float(ctr[usable].mean()) if usable.any() else 0.0
    depth = float(np.median(np.linalg.norm(d, axis=1)))
    so = float(m.standoff_score(depth, lo=D_LO, hi=D_HI, soft=18.0))
    rt = _roll_terms(n, roll, t_axis, t_nominal=T_NOMINAL)
    V = cover * q_ctr * so * ((1 - horizon_weight) + horizon_weight *
                              np.exp(-rt["roll_pen"]))
    vis_frac = float(vis.mean())
    inc_frac = float(inc_ok[vis].mean()) if vis.any() else 0.0
    hard = (V >= VSTAR and vis_frac >= m.MIN_VIS_FRAC and
            inc_frac >= m.MIN_INC_FRAC and cover >= m.MIN_VIS_FRAC * 0.999 and
            so >= 0.5 and down_ok)
    s_ins = float(np.linalg.norm(np.asarray(C, float) - np.asarray(port, float)))
    clear = clearance_terms(C, port, bed["centre"], gidx, psi, rho, lateral, yaw)
    clear_ok = (clear["rod_tissue"] >= MIN_ROD_TISSUE
                and clear["scope_tissue"] >= MIN_SCOPE_TISSUE
                and (cover <= 0.02 or clear["sight_rod"] >= MIN_SIGHT_ROD))
    hard = bool(hard and clear_ok)
    return dict(
        V=float(V), visible=vis_frac, cover=cover, exposed=cover,
        ctr=q_ctr, res_center=float(rad[len(rad) // 2]), depth=depth,
        standoff=so, theta=(float(theta[vis].mean()) if vis.any() else None),
        theta_max=(float(theta[vis].max()) if vis.any() else None),
        inc_ok_frac=inc_frac, usable_hard=bool(hard), down_ok=down_ok,
        roll=float(rt["roll_deg"]), mech_roll=float(roll),
        roll_res=float(rt["roll_res"]),
        roll_pen=float(rt["roll_pen"]), horizon=float(rt["horizon"]),
        camera_roll=float(head), beta=float(np.degrees(np.arcsin(abs(u[2])))),
        alpha=float(np.degrees(np.arccos(np.clip(
            u @ s5.unit(pos.mean(0) - np.asarray(C, float)), -1, 1)))),
        axis=n, shaft=u, tip=np.asarray(C, float), port=np.asarray(port, float),
        s=s_ins, L_trocar=float(trocar_load(port, u, s_ins)),
        F_r=float(st.F_r), eps_max=float(st.eps_max),
        sight_proxy=float(prox),
        lift=float(prox),
        target=bed["centre"].copy(), normal=bed["normal"].copy(),
        tangent=bed["tangent"].copy(),
        disp=float(bed["displacement"]), tilt=float(bed["tilt_deg"]),
        psi=float(psi), rho=float(rho), lateral=float(lateral), yaw=float(yaw),
        strain=st, bed=bed, clearance=clear, clearance_ok=bool(clear_ok))


def _port_name(port):
    p = np.asarray(port, float)
    for k, v in PORTS.items():
        if np.linalg.norm(np.asarray(v[0], float) - p) < 1e-6:
            return k
    raise KeyError("unknown port")


# ------------------------------------------------------------------ search
def geometry_terms(C, port, delta, roll, pos, nrm, t_axis, t_nominal=None,
                   derotate=True):
    """Occlusion-FREE geometric view terms (vectorised, ~30 micro-s).

    Used for the coarse stage of the pose search.  Everything except the
    ray/triangle occlusion test is computed here, so a whole 4-DoF grid can be
    ranked before paying for the exact visibility check on the few survivors.
    """
    C = np.asarray(C, float)
    u = s5.unit(C - np.asarray(port, float))
    n = s5.roll_axis(u, delta, roll)
    head = m.derotated_head(n, roll) if derotate else float(roll)
    right, up = m.camera_frame(n, roll, camera_roll=head)
    d = pos - C
    z = d @ n
    rad = np.hypot(d @ right, d @ up) / np.maximum(z, 3.0) / np.tan(np.deg2rad(FOV_HALF))
    fov = rad <= MARGIN
    dirs = d / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    theta = np.degrees(np.arccos(np.clip((-dirs * nrm).sum(1), -1, 1)))
    inc_ok = theta <= THETA_MAX
    ctr = 1.0 - np.clip(rad / MARGIN, 0, 1) ** 2
    cover = float((fov & inc_ok).mean())
    q_ctr = float(ctr[fov & inc_ok].mean()) if (fov & inc_ok).any() else 0.0
    depth = float(np.median(np.linalg.norm(d, axis=1)))
    so = float(m.standoff_score(depth, lo=D_LO, hi=D_HI, soft=18.0))
    rt = _roll_terms(n, roll, t_axis, t_nominal=t_nominal)
    s_ins = float(np.linalg.norm(C - np.asarray(port, float)))
    return dict(cover0=cover, ctr0=q_ctr, depth=depth, standoff=so,
                theta0=(float(theta[fov & inc_ok].mean())
                        if (fov & inc_ok).any() else None),
                roll_deg=rt["roll_deg"], roll_res=rt["roll_res"],
                roll_pen=rt["roll_pen"], down_ok=bool(s5.is_downward_bevel(u, delta, roll)),
                s=s_ins, beta=float(np.degrees(np.arcsin(abs(u[2])))),
                L_trocar=float(trocar_load(port, u, s_ins)), axis=n, shaft=u)


def fast_pose(port, gidx, psi, rho, lateral=0.0, yaw=0.0, delta=DELTA,
              beta_range=(20.0, 35.0), s_range=(60.0, 250.0),
              polar_max=26.0, n_polar=7, n_az=18, n_s=18, topk=10):
    """Two-stage 4-DoF pose search: analytic coarse rank + exact top-k.

    The coarse stage scores every (direction, insertion) on geometry alone;
    the exact ray/triangle occlusion test is then run only on the best `topk`.
    The returned record comes from the full :func:`evaluate`, so every number
    in it -- exposure, incidence, force, roll -- is exact.
    """
    st, bed = bed_state(gidx, psi, rho, lateral, yaw)
    pos, nrm, t_axis = bed["P"], np.tile(bed["normal"], (len(bed["P"]), 1)), bed["tangent"]
    target = bed["centre"]
    nominal = s5.unit(target - np.asarray(port, float))
    cand = []
    for u in _dirs(nominal, polar_max, n_polar, n_az):
        for s_ins in np.linspace(s_range[0], s_range[1], n_s):
            C = np.asarray(port, float) + s_ins * u
            if not (0.0 <= C[2] <= 125.0):
                continue
            beta = float(np.degrees(np.arcsin(abs(u[2]))))
            if not (beta_range[0] - 1e-9 <= beta <= beta_range[1] + 1e-9):
                continue
            r = 0.0 if delta <= 1e-9 else s5.best_roll(u, delta, C, target)
            if not s5.is_downward_bevel(u, delta, r):
                continue
            g0 = geometry_terms(C, port, delta, r, pos, nrm, t_axis, T_NOMINAL)
            if not (D_LO <= g0["depth"] <= D_HI):
                continue
            if g0["L_trocar"] > 60.0:
                continue
            if g0["cover0"] < m.MIN_VIS_FRAC:
                continue
            proxy = (g0["cover0"] * g0["ctr0"] * g0["standoff"]
                     * np.exp(-g0["roll_pen"]) * 0.45 + 0.55 * g0["cover0"] * g0["standoff"]
                     - 0.004 * g0["L_trocar"])
            cand.append((proxy, C, r))
    if not cand:
        return None
    cand.sort(key=lambda t: -t[0])
    best = None
    for proxy, C, r in cand[:int(topk)]:
        e = evaluate(C, port, delta, r, gidx, psi, rho, lateral, yaw)
        if not e["clearance_ok"]:
            continue
        key = (e["V"], e["ctr"], -e["roll_res"], -e["L_trocar"])
        if best is None or key > best[0]:
            best = (key, e)
    return best[1]


def framing_pose(port, gidx, psi, rho, lateral=0.0, yaw=0.0, delta=DELTA,
                 beta_range=(20.0, 35.0), s_range=(110.0, 240.0),
                 polar_max=26.0, n_polar=7, n_az=18, n_s=15, topk=8):
    """Camera that FRAMES the target, ignoring whether the flap covers it.

    This is the initial condition of every closed-loop trial: the ROI is
    centred and at clinical standoff in the picture, but the flap still lies
    over it, so the true exposure is ~0.  It is deliberately NOT a "best
    view" search -- exposure is excluded -- so no strategy is handed a
    partially-solved problem.
    """
    st, bed = bed_state(gidx, psi, rho, lateral, yaw)
    pos = bed["P"]
    nrm = np.tile(bed["normal"], (len(pos), 1))
    target = bed["centre"]
    nominal = s5.unit(target - np.asarray(port, float))
    cand = []
    for u in _dirs(nominal, polar_max, n_polar, n_az):
        for s_ins in np.linspace(s_range[0], s_range[1], n_s):
            C = np.asarray(port, float) + s_ins * u
            if not (0.0 <= C[2] <= 125.0):
                continue
            beta = float(np.degrees(np.arcsin(abs(u[2]))))
            if not (beta_range[0] - 1e-9 <= beta <= beta_range[1] + 1e-9):
                continue
            r = 0.0 if delta <= 1e-9 else s5.best_roll(u, delta, C, target)
            if not s5.is_downward_bevel(u, delta, r):
                continue
            g0 = geometry_terms(C, port, delta, r, pos, nrm, bed["tangent"], T_NOMINAL)
            if not (D_LO <= g0["depth"] <= D_HI) or g0["L_trocar"] > 60.0:
                continue
            if g0["cover0"] < 0.90:
                continue
            proxy = (g0["ctr0"] * g0["standoff"] * np.exp(-g0["roll_pen"])
                     - 0.004 * g0["L_trocar"])
            cand.append((proxy, C, r))
    if not cand:
        return None
    cand.sort(key=lambda t: -t[0])
    best = None
    for proxy, C, r in cand[:int(topk)]:
        e = evaluate(C, port, delta, r, gidx, psi, rho, lateral, yaw)
        key = (e["ctr"], e["standoff"], -e["roll_res"], -e["L_trocar"])
        if best is None or key > best[0]:
            best = (key, e)
    return best[1]


def _dirs(nominal, polar_max, n_polar, n_az):
    return s5._search_dirs(np.asarray(nominal, float), float(polar_max),
                           int(n_polar), int(n_az))


def search_pose(port, gidx, psi, rho, lateral=0.0, yaw=0.0, delta=DELTA,
                beta_range=(20.0, 35.0), s_range=(60.0, 250.0),
                polar_max=26.0, n_polar=7, n_az=18, n_s=18,
                require_hard=False, refine=1):
    """Coarse 4-DoF RCM search; returns the best record or None."""
    st, bed = bed_state(gidx, psi, rho, lateral, yaw)
    target = bed["centre"]
    nominal = s5.unit(target - np.asarray(port, float))
    best = None
    for u in _dirs(nominal, polar_max, n_polar, n_az):
        for s_ins in np.linspace(s_range[0], s_range[1], n_s):
            C = np.asarray(port, float) + s_ins * u
            if not (0.0 <= C[2] <= 125.0):
                continue
            beta = float(np.degrees(np.arcsin(abs(u[2]))))
            if not (beta_range[0] - 1e-9 <= beta <= beta_range[1] + 1e-9):
                continue
            r = 0.0 if delta <= 1e-9 else s5.best_roll(u, delta, C, target)
            if not s5.is_downward_bevel(u, delta, r):
                continue
            e = evaluate(C, port, delta, r, gidx, psi, rho, lateral, yaw)
            if not (D_LO <= e["depth"] <= D_HI):
                continue
            if e["inc_ok_frac"] < m.MIN_INC_FRAC:
                continue
            if e["L_trocar"] > 60.0:
                continue
            if require_hard and not e["usable_hard"]:
                continue
            key = (e["V"], e["ctr"], -e["roll_res"], -e["L_trocar"])
            if best is None or key > best[0]:
                best = (key, e)
    if best is None:
        return None
    return best[1]


def rod_clearance(gidx, psi, rho, lateral=0.0, yaw=0.0):
    key = (int(gidx), round(float(psi), 3), round(float(rho), 3),
           round(float(lateral), 3), round(float(yaw), 3))
    got = _CLEAR_CACHE.get(key)
    if got is not None:
        return got
    st = tissue_state(gidx, psi, rho, lateral, yaw)
    G = st.P[int(gidx)]
    # The rod ends at the jaws, which grip the tissue.  Trim the grasper
    # length so this measures the shaft against the sheet, not the grasp.
    u = G - P_R
    u = u / max(np.linalg.norm(u), 1e-9)
    B = G - GRASPER_LENGTH * u
    tri = st.P[model().tris]
    got = float(rs.segment_triangle_distance(P_R, B, tri)) - ROD_R
    _CLEAR_CACHE[key] = got
    return got


def clearance_along_shaft(C, port, gidx, psi, rho, lateral=0.0, yaw=0.0,
                          r_tissue=3.0):
    st = tissue_state(gidx, psi, rho, lateral, yaw)
    tri = st.P[model().tris]
    return float(rs.segment_triangle_distance(C, port, tri)) - r_tissue


def sight_rod_clearance(C, target, gidx, psi, rho, lateral=0.0, yaw=0.0,
                        r_clear=6.0):
    st = tissue_state(gidx, psi, rho, lateral, yaw)
    G = st.P[int(gidx)]
    return rs.segment_segment_distance(np.asarray(C, float), np.asarray(target, float),
                                       P_R, G) - r_clear


def clearance_terms(C, port, target, gidx, psi, rho, lateral=0.0, yaw=0.0):
    """Three physical clearances (mm), all positive when safe."""
    return dict(
        rod_tissue=rod_clearance(gidx, psi, rho, lateral, yaw),
        sight_rod=sight_rod_clearance(C, target, gidx, psi, rho, lateral, yaw,
                                      r_clear=0.0),
        scope_tissue=clearance_along_shaft(C, port, gidx, psi, rho, lateral,
                                           yaw, r_tissue=0.0))


def clearance_violation(clear):
    """Hard violation (mm) of the three clearance limits; 0 means safe."""
    return (max(0.0, MIN_ROD_TISSUE - float(clear["rod_tissue"]))
            + max(0.0, MIN_SIGHT_ROD - float(clear["sight_rod"]))
            + max(0.0, MIN_SCOPE_TISSUE - float(clear["scope_tissue"])))
