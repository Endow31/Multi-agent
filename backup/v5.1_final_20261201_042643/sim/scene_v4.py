# -*- coding: utf-8 -*-
"""V4 single source of truth: two-layer rigid-scope scene.

Scene
-----
A fixed organ bed holds the target ROI (the structure to expose).  A
traction flap lies on top of it.  At L=0 the flap covers the target, so the
target is not visible.  Pulling the flap lifts it off the bed and creates a
cavity.  The flap is the only occluder.

Scope
-----
A rigid scope enters through a trocar P on the abdominal wall (z>0), pivots
about P (RCM), and has a fixed bevel delta.  Its shaft is P->tip, its optical
axis is the shaft rotated by delta about the shaft, and a roll turns the bevel
around the shaft.  Visibility is a pointwise cone test plus ray casting.

Angles
------
theta = incidence at the target (line of sight vs. local normal)
alpha = shaft axis vs. line of sight (constrained by port, tip, delta)
delta = fixed bevel angle (0, 30, 70 deg)
beta  = shaft elevation above the horizontal (diagnostic only)
"""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")

VSTAR = 0.90
DELTAS = [0.0, 30.0, 70.0]
TIP_Z_MAX, TIP_Z_MIN = 85.0, -8.0
SHAFT_MIN, SHAFT_MAX = 45.0, 260.0
TISSUE_CLEAR = 3.0
FOV_HALF = 37.5
THETA_MIN = 65.0
ROI0 = np.array([38.0, 0.0, -0.6])

PORTS = {
    "P_inplane": [70.0, 0.0, 65.0],
    "P_off30":   [80.0, -30.0, 70.0],
    "P_off58":   [92.0, -58.0, 70.0],
    "P_high":    [85.0, -20.0, 90.0],
}


def load(name, path):
    import importlib.util
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


rs = load("rs", os.path.join(HERE, "rigid_scope.py"))
fs = load("fs", os.path.join(HERE, "feasibility_sim.py"))
_cache = np.load(os.path.join(RES, "_mesh_L_cache.npz"))
LS, PS = _cache["L"], _cache["P"]


def mesh(L):
    L = float(L)
    if L < LS[0] - 1e-9 or L > LS[-1] + 1e-9:
        raise ValueError("retraction L=%.1f outside cached range [%.1f, %.1f]; "
                         "refusing to extrapolate" % (L, LS[0], LS[-1]))
    i = int(np.clip(np.searchsorted(LS, L) - 1, 0, len(LS) - 2))
    a = (LS[i + 1] - L) / (LS[i + 1] - LS[i])
    return a * PS[i] + (1 - a) * PS[i + 1]


def flap_point(P, xy):
    Q = P.reshape(fs.NX, fs.NY, 3)
    d2 = (Q[:, :, 0] - xy[0]) ** 2 + (Q[:, :, 1] - xy[1]) ** 2
    i, j = np.unravel_index(int(np.argmin(d2)), d2.shape)
    return Q[i, j]


def target_patch(dx=0.0, kappa=0.0, P=None, half=6.5, grid_n=7):
    """Target on the fixed organ bed, with partial traction transmission.

    The target remains on the organ bed: it is not allowed to ride up on the
    flap.  Traction can only drag it in-plane and tilt its local normal.  This
    keeps the flap as the sole occluder and makes the L=0 case completely
    covered for every dx and kappa.

    kappa=0: fixed target.  kappa=1: the target translates in-plane by 45% of
    the flap-centre in-plane motion and tilts 45% toward the flap normal.
    """
    c = float(np.clip(kappa, 0.0, 1.0)) * 0.45
    t = ROI0 + np.array([dx, 0.0, 0.0])
    n = np.array([0.0, 0.0, 1.0])
    if P is not None and c > 0:
        f = flap_point(P, [ROI0[0], ROI0[1]])
        t = t + c * np.array([f[0] - ROI0[0], f[1] - ROI0[1], 0.0])
        Q = P.reshape(fs.NX, fs.NY, 3)
        i, j = np.unravel_index(
            int(np.argmin(((Q[:, :, 0] - ROI0[0]) ** 2 +
                           (Q[:, :, 1] - ROI0[1]) ** 2).ravel())), (fs.NX, fs.NY))
        du = Q[min(i + 1, fs.NX - 1), j] - Q[max(i - 1, 0), j]
        dv = Q[i, min(j + 1, fs.NY - 1)] - Q[i, max(j - 1, 0)]
        fn = rs.unit(np.cross(du, dv))
        if fn[2] < 0:
            fn = -fn
        n = rs.unit((1.0 - c) * n + c * fn)
    a = np.array([1.0, 0.0, 0.0])
    u = rs.unit(a - (a @ n) * n)
    v = np.cross(n, u)
    g = np.linspace(-half, half, int(grid_n))
    gx, gy = np.meshgrid(g, g)
    pos = t + gx.ravel()[:, None] * u + gy.ravel()[:, None] * v
    nrm = np.tile(n, (len(pos), 1))
    return pos, nrm, t, n


def dirs_within(vhat, half_deg=70.0, n_polar=10, n_az=36):
    a = np.array([0.0, 0.0, 1.0]) if abs(vhat[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = rs.unit(np.cross(vhat, a))
    e2 = np.cross(vhat, e1)
    out = [np.asarray(vhat, float).copy()]
    for pol in np.linspace(half_deg / n_polar, half_deg, n_polar):
        for az in np.linspace(0, 360, n_az, endpoint=False):
            out.append(rs.unit(np.cos(np.deg2rad(pol)) * vhat +
                               np.sin(np.deg2rad(pol)) *
                               (np.cos(np.deg2rad(az)) * e1 +
                                np.sin(np.deg2rad(az)) * e2)))
    return out


def tip_for_dir(P, t, d, delta):
    v = np.asarray(t, float) - np.asarray(P, float)
    a = float(d @ v); b = float(v @ v)
    if delta <= 1e-9:
        if b - a * a > 1e-9:
            return None
        return np.asarray(t, float) - 50.0 * d
    disc = b - a * a
    if disc < 0:
        return None
    r = a - (np.cos(np.deg2rad(delta)) / np.sin(np.deg2rad(delta))) * np.sqrt(disc)
    if r <= 1e-6:
        return None
    return np.asarray(t, float) - r * d


def roll_for_axis(u, delta, axis):
    u = rs.unit(u); axis = rs.unit(axis)
    c = np.cos(np.deg2rad(delta)); s = np.sin(np.deg2rad(delta))
    if s < 1e-9:
        return 0.0
    ref = np.array([1.0, 0.0, 0.0])
    w = ref - (ref @ u) * u
    if np.linalg.norm(w) < 1e-8:
        w, _ = rs.orthonormal_frame(u)
    e1 = rs.unit(w); e2 = np.cross(u, e1)
    target = (axis - c * u) / s
    return float(np.degrees(np.arctan2(target @ e2, target @ e1)))


def valid_tip(P, C, tris, flap=None):
    if C is None or not np.all(np.isfinite(C)):
        return False
    sl = float(np.linalg.norm(C - np.asarray(P, float)))
    if not (SHAFT_MIN <= sl <= SHAFT_MAX):
        return False
    if not (TIP_Z_MIN <= C[2] <= TIP_Z_MAX):
        return False
    if rs.segment_triangle_distance(P, C, tris) < TISSUE_CLEAR:
        return False
    if flap is not None and C[2] < flap_point(flap, C)[2] + TISSUE_CLEAR:
        return False
    return True



def separation_mask(P, pos, need=4.0):
    """Target points actually uncovered by the flap."""
    clr = np.array([flap_point(P, p)[2] - p[2] for p in pos])
    return clr >= need, clr


def best_view(P, delta, dx, L, kappa=1.0, port=None, n_polar=10, n_az=36,
              need=4.0):
    """Best rigid-scope pose for one (port, bevel, target, L) cell."""
    port = np.asarray(port if port is not None else PORTS["P_high"], float)
    pos, nrm, t, n = target_patch(dx, kappa, P)
    exposed, clr = separation_mask(P, pos, need)
    if not exposed.any():
        return None
    best = None
    for d in dirs_within(rs.unit(t - port), max(delta, 1.0), n_polar, n_az):
        C = tip_for_dir(port, t, d, delta)
        if not valid_tip(port, C, P[fs.TRIS], flap=P):
            continue
        roll = roll_for_axis(rs.unit(C - port), delta, rs.unit(t - C))
        v = rs.RigidScope(port, delta, roll, fov_half=FOV_HALF).evaluate(
            C, pos, nrm, occluder=P[fs.TRIS], target_radius=0.0,
            point_mask=exposed)
        key = (v["usable"], v["fov"], -abs(v["theta"] - 45.0))
        if best is None or key > best[0]:
            best = (key, C, roll, v, pos, nrm, t, n, clr)
    if best is None:
        return None
    _, C, roll, v, pos, nrm, t, n, clr = best
    return dict(tip=C, roll=roll, v=v, pos=pos, nrm=nrm, t=t, n=n,
                port=port, delta=delta, clearance=clr)
