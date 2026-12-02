from pathlib import Path
Path('sim/scene_v62.py').write_text(r'''# -*- coding: utf-8 -*-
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

PORTS = s5.PORTS

# retraction trocar: oblique, lateral and behind the free edge
P_R = np.array([118.0, 62.0, 126.0])
ROD_R = 2.2

# grasp workspace on the free edge / near-edge surface
G_X = [55.0, 50.0, 45.0, 40.0, 35.0]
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


def tissue_state(gidx, pull, n_steps=8):
    key = (int(gidx), round(float(pull[0]), 3), round(float(pull[1]), 3),
           round(float(pull[2]), 3))
    got = _STATE_CACHE.get(key)
    if got is None:
        got = model().solve(int(gidx), np.asarray(pull, float), n_steps=int(n_steps))
        if len(_STATE_CACHE) > 4096:
            _STATE_CACHE.clear()
        _STATE_CACHE[key] = got
    return got


def bed_state(gidx, pull, n_steps=8):
    st = tissue_state(gidx, pull, n_steps=n_steps)
    bed = tis.FasciaBed(model())
    b = bed.state(st.P)
    return st, b


# --------------------------------------------------------------- occlusion
def occluded(C, points, P, pad=0.0):
    """Exact ray/triangle occlusion for a 3D sheet (vectorised)."""
    tri = P[model().tris]
    pts = np.atleast_2d(np.asarray(points, float))
    d = pts - np.asarray(C, float)
    rng = np.linalg.norm(d, axis=1)
    dirs = d / np.maximum(rng[:, None], 1e-9)
    hit = rs.ray_hit(np.asarray(C, float), dirs, tri, t_max=rng - 0.25)
    return hit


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
    """Proxy for RCM/trocar interaction load.

    L_trocar = lateral deviation of the shaft from the port's natural access
    axis (deg) + insertion-depth excess (mm).  Both are what a bedside
    assistant actually feels: levering at the fascial defect and pushing the
    scope deeper.
    """
    name = None
    for k, v in PORTS.items():
        if np.linalg.norm(np.asarray(v[0], float) - np.asarray(port, float)) < 1e-6:
            name = k
    if name is None:
        return float("nan")
    a = s5.access_dir(name)
    lat = float(np.degrees(np.arccos(np.clip(float(np.clip(u @ a, -1, 1)), -1, 1))))
    depth = max(0.0, float(s_ins) - 170.0)
    return lat + 0.25 * depth


def _roll_terms(n, roll, t_target):
    head = m.derotated_head(n, roll)
    right, up = m.camera_frame(n, roll, camera_roll=head)
    horizon = float(np.degrees(m.inplane_roll(n, roll, camera_roll=head)))
    # target reference axis projected on the derotated image plane
    tt = np.asarray(t_target, float)
    tt = tt - (tt @ n) * n
    if np.linalg.norm(tt) < 1e-9:
        return dict(head=head, right=right, up=up, horizon=horizon,
                    roll_deg=0.0, roll_res=0.0, roll_pen=1.0, e_img=np.array([1.0, 0.0]))
    e = np.array([tt @ right, tt @ up])
    e /= max(np.linalg.norm(e), 1e-12)
    dphi = float(np.degrees(np.arctan2(e[1], e[0])))
    dphi = (dphi + 180.0) % 360.0 - 180.0
    a = abs(dphi)
    if a <= ROLL_DEAD:
        pen = 0.0
        res = 0.0
    else:
        res = a - ROLL_DEAD
        pen = (res / 18.0) ** 2
    return dict(head=head, right=right, up=up, horizon=horizon,
                roll_deg=dphi, roll_res=res, roll_pen=pen, e_img=e)


def evaluate(C, port, delta, roll, gidx, pull, n_steps=8,
             derotate=True, horizon_weight=0.45):
    """Full v6.2 evaluation of one scope pose on one 3D tissue state."""
    st, bed = bed_state(gidx, pull, n_steps=n_steps)
    P = st.P
    pos = bed["P"]
    nrm = np.tile(bed["normal"], (len(pos), 1))
    t_axis = bed["tangent"]

    u = s5.unit(np.asarray(C, float) - np.asarray(port, float))
    n = s5.roll_axis(u, delta, roll)
    down_ok = bool(s5.is_downward_bevel(u, delta, roll))
    axis = n

    head = m.derotated_head(axis, roll) if derotate else float(roll)
    right, up = m.camera_frame(axis, roll, camera_roll=head)
    d = pos - np.asarray(C, float)
    z = d @ axis
    zs = np.maximum(z, 3.0)
    rad = np.hypot(d @ right, d @ up) / zs / np.tan(np.deg2rad(FOV_HALF))
    fov = rad <= MARGIN
    dirs = d / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    theta = np.degrees(np.arccos(np.clip((-dirs * nrm).sum(1), -1, 1)))
    inc_ok = theta <= THETA_MAX
    occ = occluded(C, pos, P)
    vis = fov & ~occ
    usable = vis & inc_ok
    ctr = 1.0 - np.clip(rad / MARGIN, 0, 1) ** 2
    cover = float(usable.mean())
    q_ctr = float(ctr[usable].mean()) if usable.any() else 0.0
    depth = float(np.median(np.linalg.norm(d, axis=1)))
    so = float(m.standoff_score(depth, lo=D_LO, hi=D_HI, soft=18.0))
    rt = _roll_terms(axis, roll, t_axis)
    roll_pen = float(rt["roll_pen"])
    V = cover * q_ctr * so * ((1 - horizon_weight) + horizon_weight *
                              np.exp(-roll_pen))
    vis_frac = float(vis.mean())
    inc_frac = float(inc_ok[vis].mean()) if vis.any() else 0.0
    hard = (V >= VSTAR and vis_frac >= m.MIN_VIS_FRAC and
            inc_frac >= m.MIN_INC_FRAC and cover >= m.MIN_VIS_FRAC * 0.999 and
            so >= 0.5 and d is not None and down_ok)
    s_ins = float(np.linalg.norm(np.asarray(C, float) - np.asarray(port, float)))
    lat = float(np.degrees(np.arccos(np.clip(u @ s5.access_dir(_port_name(port)), -1, 1))))
    return dict(
        V=float(V), visible=vis_frac, cover=cover, exposed=cover,
        ctr=q_ctr, res_center=float(rad[len(rad) // 2]), depth=depth,
        standoff=so, theta=(float(theta[vis].mean()) if vis.any() else None),
        theta_max=(float(theta[vis].max()) if vis.any() else None),
        inc_ok_frac=inc_frac, usable_hard=bool(hard), down_ok=down_ok,
        roll=float(rt["roll_deg"]), roll_res=float(rt["roll_res"]),
        roll_pen=roll_pen, horizon=float(rt["horizon"]),
        camera_roll=float(head), beta=float(np.degrees(np.arcsin(abs(u[2])))),
        alpha=float(np.degrees(np.arccos(np.clip(
            u @ s5.unit(pos.mean(0) - np.asarray(C, float)), -1, 1)))),
        axis=axis, shaft=u, tip=np.asarray(C, float), port=np.asarray(port, float),
        s=s_ins, lateral=lat, L_trocar=float(trocar_load(port, u, s_ins)),
        F_r=float(st.F_r), eps_max=float(st.eps_max),
        target=bed["centre"].copy(), normal=bed["normal"].copy(),
        tangent=bed["tangent"].copy(),
        disp=float(bed["displacement"]),
        tilt=float(bed["tilt_deg"]),
        strain=st, bed=bed)


def _port_name(port):
    p = np.asarray(port, float)
    for k, v in PORTS.items():
        if np.linalg.norm(np.asarray(v[0], float) - p) < 1e-6:
            return k
    raise KeyError("unknown port")


# ------------------------------------------------------------------ search
def _dirs(nominal, polar_max, n_polar, n_az):
    return s5._search_dirs(np.asarray(nominal, float), float(polar_max),
                           int(n_polar), int(n_az))


def search_pose(port, gidx, pull, delta=DELTA, beta_range=(20.0, 35.0),
                s_range=(60.0, 240.0), polar_max=26.0, n_polar=7, n_az=18,
                n_s=18, require_hard=True, n_steps=8, refine=1):
    """Coarse 4-DoF RCM search; returns the best record or None."""
    st, bed = bed_state(gidx, pull, n_steps=n_steps)
    if st.cover_ok if False else False:
        return None
    target = bed["centre"]
    nominal = s5.unit(target - np.asarray(port, float))
    best = None
    for u in _dirs(nominal, polar_max, n_polar, n_az):
        for s_ins in np.linspace(s_range[0], s_range[1], n_s):
            C = np.asarray(port, float) + s_ins * u
            if not (0.0 <= C[2] <= 120.0):
                continue
            beta = float(np.degrees(np.arcsin(abs(u[2]))))
            if not (beta_range[0] - 1e-9 <= beta <= beta_range[1] + 1e-9):
                continue
            r = 0.0 if delta <= 1e-9 else s5.best_roll(u, delta, C, target)
            if not s5.is_downward_bevel(u, delta, r):
                continue
            e = evaluate(C, port, delta, r, gidx, pull, n_steps=n_steps)
            if not (D_LO <= e["depth"] <= D_HI) or e["inc_ok_frac"] < m.MIN_INC_FRAC:
                continue
            if e["L_trocar"] > 55.0:
                continue
            if require_hard and not e["usable_hard"]:
                continue
            key = (e["V"], e["ctr"], -abs(e["roll_res"]), -e["L_trocar"])
            if best is None or key > best[0]:
                best = (key, e)
    if best is None:
        return None
    return best[1]


def search_roll(port, C, gidx, pull, delta=DELTA):
    u = s5.unit(np.asarray(C, float) - np.asarray(port, float))
    best = None
    for r in np.linspace(-70.0, 70.0, 57):
        if not s5.is_downward_bevel(u, delta, r):
            continue
        e = evaluate(C, port, delta, r, gidx, pull)
        if e["roll_res"] < 0.5 and (best is None or e["V"] > best[1]["V"]):
            best = (r, e)
    if best is None:
        return None
    return best[1]


def rod_clearance(gidx, pull):
    st = tissue_state(gidx, pull)
    G = st.P[int(gidx)]
    P = st.P
    tri = P[model().tris]
    d = float(rs.segment_triangle_distance(P_R, G, tri))
    return d - ROD_R


def clearance_along_shaft(C, port, gidx, pull, r_tissue=3.0):
    st = tissue_state(gidx, pull)
    tri = st.P[model().tris]
    d = float(rs.segment_triangle_distance(C, port, tri))
    return d - r_tissue


def sight_rod_clearance(C, target, gidx, pull, r_clear=6.0):
    st = tissue_state(gidx, pull)
    G = st.P[int(gidx)]
    return rs.segment_segment_distance(np.asarray(C, float), np.asarray(target, float),
                                       P_R, G) - r_clear
''', encoding='utf-8')
print('ok')
