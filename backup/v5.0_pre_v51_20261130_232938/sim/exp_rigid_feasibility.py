# -*- coding: utf-8 -*-
"""Exact rigid-scope feasibility under a material-coupled ROI (kappa=1).

Geometry.  Let v = t - P (port to target), d the unit line of sight from the
tip to the target, and r = |t - C|.  The tip is C = t - r d.  For a rigid
scope with bevel delta,

    angle( (C-P)/|C-P| , d ) = delta.

Writing a = v.d and b = |v|^2, the near-branch root (tip between port and
target) is

    r = a - cot(delta) * sqrt(b - a^2),

so d must lie within delta of the port-target direction.  This is the whole
rigid constraint: a 30-deg scope can only look at the target from viewing
directions within 30 deg of the port-target line.  The optical axis is d
itself; the required roll is computed in closed form, not searched.

delta=0 is the straight-scope limit: d = v/|v| and any tip on the segment
P->t is admissible (subject to shaft length and clearance).

Output sim/results/e33_rigid_points.json.
"""
import importlib.util, numpy as np, json, os, math, time

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


rs = load("rs", os.path.join(HERE, "rigid_scope.py"))
fs = load("fs", os.path.join(HERE, "feasibility_sim.py"))
_cache = np.load(os.path.join(RES, "_mesh_L_cache.npz"))
LS, PS = _cache["L"], _cache["P"]


def mesh(L):
    i = int(np.clip(np.searchsorted(LS, L) - 1, 0, len(LS) - 2))
    a = (LS[i + 1] - L) / (LS[i + 1] - LS[i])
    return a * PS[i] + (1 - a) * PS[i + 1]


ROI0 = np.array([38.0, 0.0, -0.6])
VSTAR = 0.90
DELTAS = [0.0, 30.0, 70.0]
PORTS = {
    "P_inplane": [70.0, 0.0, 65.0],
    "P_off30":   [80.0, -30.0, 70.0],
    "P_off58":   [92.0, -58.0, 70.0],
    "P_high":    [85.0, -20.0, 90.0],
}
# The port is on the abdominal wall at z=90 mm.  The scope tip must stay
# below the wall (5 mm clearance); the old 30 mm cap was an artefact that
# became active exactly when the lifted ROI rose above 25 mm.
TIP_Z_MAX, TIP_Z_MIN = 85.0, -8.0
SHAFT_MIN, SHAFT_MAX = 45.0, 260.0
TISSUE_CLEAR = 3.0


def dirs_within(vhat, half_deg=70.0, n_polar=10, n_az=36):
    """Unit directions within half_deg of vhat (covers the admissible d)."""
    a = np.array([0.0, 0.0, 1.0]) if abs(vhat[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = rs.unit(np.cross(vhat, a)); e2 = np.cross(vhat, e1)
    out = [vhat.copy()]
    for pol in np.linspace(half_deg / n_polar, half_deg, n_polar):
        for az in np.linspace(0, 360, n_az, endpoint=False):
            out.append(rs.unit(np.cos(np.deg2rad(pol)) * vhat +
                               np.sin(np.deg2rad(pol)) * (np.cos(np.deg2rad(az)) * e1 +
                                                          np.sin(np.deg2rad(az)) * e2)))
    return out


def tip_for_dir(P, t, d, delta):
    v = t - P; a = float(d @ v); b = float(v @ v)
    if delta <= 1e-9:
        # straight scope: d must equal vhat; put the tip at a fixed standoff
        if b - a * a > 1e-9:
            return None
        return t - 50.0 * d
    disc = b - a * a
    if disc < 0:
        return None
    r = a - (math.cos(math.radians(delta)) / math.sin(math.radians(delta))) * math.sqrt(disc)
    if r <= 1e-6:
        return None
    return t - r * d


def roll_for_axis(u, delta, axis):
    """Roll that makes bevel_axis(u, delta, roll) == axis."""
    u = rs.unit(u); axis = rs.unit(axis)
    c = math.cos(math.radians(delta)); s = math.sin(math.radians(delta))
    if s < 1e-9:
        return 0.0
    # axis = c*u + s*(cos(roll)*e1_ref + sin(roll)*e2_ref)
    ref = np.array([1.0, 0.0, 0.0])
    w = ref - (ref @ u) * u
    if np.linalg.norm(w) < 1e-8:
        w, _ = rs.orthonormal_frame(u)
    e1 = rs.unit(w); e2 = np.cross(u, e1)
    target = (axis - c * u) / s
    return float(np.degrees(math.atan2(target @ e2, target @ e1)))


def flap_height(P, xy):
    Q = P.reshape(fs.NX, fs.NY, 3)
    d2 = (Q[:, :, 0] - xy[0]) ** 2 + (Q[:, :, 1] - xy[1]) ** 2
    i, j = np.unravel_index(int(np.argmin(d2)), d2.shape)
    return float(Q[i, j, 2])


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
    if flap is not None and C[2] < flap_height(flap, C) + TISSUE_CLEAR:
        return False
    return True


def state_geometry(P, dx, kappa=1.0, curvature=0.0):
    # Two-layer target model: the ROI is the organ surface *under* the flap,
    # and the flap is the occluder.  Pulling the flap lifts it off the target;
    # a fraction c = kappa*0.45 of the flap motion is transmitted through the
    # surrounding tissue.  kappa=0 is a fixed target, kappa=1 the strongest
    # transmission considered.  L=0 is therefore always occluded.
    fpos, fnrm = rs.material_patch(P, fs.REST, fs.TRIS, ROI0, half=6.5, n=7,
                                   kappa=1.0, curvature=curvature)
    fc = fpos.mean(0); fn = rs.unit(fnrm.mean(0))
    c = float(np.clip(kappa, 0.0, 1.0)) * 0.45
    t = ROI0 + np.array([dx, 0.0, 0.0]) + c * (fc - ROI0)
    n = rs.unit((1.0 - c) * np.array([0.0, 0.0, 1.0]) + c * fn)
    a = np.array([1.0, 0.0, 0.0])
    u = rs.unit(a - (a @ n) * n); v = np.cross(n, u)
    g = np.linspace(-6.5, 6.5, 7); gx, gy = np.meshgrid(g, g)
    pos = t + gx.ravel()[:, None] * u + gy.ravel()[:, None] * v
    nrm = np.tile(n, (len(pos), 1))
    return pos, nrm, t, n


def feasible_state(P, dx, kappa=1.0):
    pos, nrm, t, n = state_geometry(P, dx, kappa)
    # the target is a separate surface below the flap: the flap must occlude
    target_radius = 0.0
    rows = []
    for name, p in PORTS.items():
        p = np.asarray(p, float)
        vhat = rs.unit(t - p)
        for delta in DELTAS:
            for d in dirs_within(vhat, half_deg=max(delta, 1.0)):
                C = tip_for_dir(p, t, d, delta)
                if not valid_tip(p, C, P[fs.TRIS], flap=P):
                    continue
                u = rs.unit(C - p)
                roll = roll_for_axis(u, delta, d)
                sc = rs.RigidScope(p, delta, roll)
                v = sc.evaluate(C, pos, nrm, occluder=P[fs.TRIS],
                                target_radius=target_radius)
                rows.append(dict(port=name, port_xyz=[float(x) for x in p], delta=delta,
                                 tip=[float(x) for x in C],
                                 shaft_len=float(np.linalg.norm(C - p)), roll=float(roll),
                                 usable=v["usable"], theta=v["theta"], alpha=v["alpha"],
                                 fov=v["fov"], occluded=v["occluded"]))
    return dict(t=[float(x) for x in t], n=[float(x) for x in n],
                maxV=float(max([r["usable"] for r in rows], default=0.0)), rows=rows)


def phase_of(maxV):
    if maxV >= VSTAR:
        return "A_free"
    if maxV >= 0.5:
        return "B_partial"
    return "C_blocked"


if __name__ == "__main__":
    t0 = time.time()
    rows = []
    for L in [0, 4, 8, 16, 20, 24, 28, 32, 36, 40, 44]:
        for dx in [0, -8, -16, -24]:
            r = feasible_state(mesh(L), dx)
            rows.append(dict(L=L, dx=dx, kappa=1.0, phase=phase_of(r["maxV"]), **r))
            best = max(r["rows"], key=lambda z: z["usable"]) if r["rows"] else None
            print("L=%2d dx=%3d maxV=%.2f %-9s %s"
                  % (L, dx, r["maxV"], phase_of(r["maxV"]),
                     "" if best is None else "%-9s d=%2.0f len=%5.1f theta=%5.1f"
                     % (best["port"], best["delta"], best["shaft_len"], best["theta"])),
                  flush=True)
    json.dump(dict(Vstar=VSTAR, deltas=DELTAS, ports=PORTS,
                   bounds=dict(tip_z=[TIP_Z_MIN, TIP_Z_MAX], shaft=[SHAFT_MIN, SHAFT_MAX]),
                   points=rows),
              open(os.path.join(RES, "e33_rigid_points.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("wrote e33_rigid_points.json  %.1fs" % (time.time() - t0))
