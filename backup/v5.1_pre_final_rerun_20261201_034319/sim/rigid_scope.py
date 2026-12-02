# -*- coding: utf-8 -*-
"""v4 rigid-scope + material-coupled ROI geometry (single source of truth).

Two v3.1 idealisations are removed here:

1. The camera tip used to be a free point that always aimed at the ROI
   (a steerable/bendable tip).  A rigid laparoscope instead pivots about the
   abdominal port P (RCM): the shaft axis u = (P - C)/|P - C| is fixed by the
   tip position, the optical axis n is obtained by rotating u about the
   shaft by the fixed bevel delta in {0, 30, 70} deg, and the field of view
   is the cone {d : angle(d, n) <= half FOV}.  A target is visible only if
   the shaft-axis/line-of-sight angle satisfies alpha <= delta + half FOV,
   which is checked exactly by the ray/cone test below.

2. The ROI used to be a fixed world-space plane.  Here the ROI is a material
   patch on the retracted flap: it translates and rotates with the tissue,
   controlled by kappa in [0, 1] (kappa=0 recovers the old fixed plane,
   kappa=1 is full material coupling).

Sign conventions
----------------
* Ports sit on the abdominal wall (z > 0); the tissue is below (z < 0).
* theta is the incidence angle: angle between the line of sight (camera tip
  -> ROI) and the local surface normal.  It is NOT the shaft elevation.
* alpha is the shaft-axis/line-of-sight angle.  A rigid scope cannot make
  alpha arbitrary: the port decides it.
"""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-12)


def rot_axis(n, v, ang):
    """Rodrigues rotation of v about unit axis n by ang radians."""
    n = unit(n); v = np.asarray(v, float)
    c, s = np.cos(ang), np.sin(ang)
    return v * c + np.cross(n, v) * s + n * (n @ v) * (1.0 - c)


def orthonormal_frame(u):
    """Return (e1, e2) spanning the plane perpendicular to u."""
    u = unit(u)
    a = np.array([0.0, 0.0, 1.0]) if abs(u[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = unit(np.cross(u, a))
    e2 = np.cross(u, e1)
    return e1, e2


def bevel_axis(u, delta_deg, roll_deg, ref=None):
    """Optical axis for a rigid scope.

    The bevel is a fixed rotation delta away from the shaft axis.  Roll turns
    the bevel direction around the shaft (the surgeon/robot can roll the
    scope).  ref fixes the zero-roll direction: the projection of ref onto
    the plane perpendicular to u (default: +x, so roll=0 points the bevel
    toward the patient's right).
    """
    u = unit(u)
    ref = np.array([1.0, 0.0, 0.0]) if ref is None else np.asarray(ref, float)
    w = ref - (ref @ u) * u
    if np.linalg.norm(w) < 1e-8:
        e1, _ = orthonormal_frame(u); w = e1
    w = unit(w)
    d = np.deg2rad(delta_deg)
    ax0 = np.cos(d) * u + np.sin(d) * w
    if abs(roll_deg) > 1e-12:
        ax0 = rot_axis(u, ax0, np.deg2rad(roll_deg))
    return unit(ax0)


def tissue_material(rest, P, tris, near, radius=6.0, max_vertices=12):
    """Material vertices of the flap closest to a rest-space ROI point."""
    d = np.linalg.norm(rest - near, axis=1)
    idx = np.where(d < radius)[0]
    if len(idx) < 4:
        idx = np.argsort(d)[:max_vertices]
    return np.sort(idx)


def vertex_normals(P, tris):
    v0 = P[tris[:, 0]]
    e1 = P[tris[:, 1]] - v0
    e2 = P[tris[:, 2]] - v0
    fn = np.cross(e1, e2)
    N = np.zeros_like(P)
    for k in range(3):
        np.add.at(N, tris[:, k], fn)
    ln = np.linalg.norm(N, axis=1)
    ln[ln < 1e-12] = 1.0
    return N / ln[:, None]


def idw_weights(points, sources):
    d = np.linalg.norm(points[:, None, :] - sources[None, :, :], axis=2)
    w = 1.0 / np.maximum(d, 1e-3) ** 3
    return w / w.sum(1, keepdims=True)


def material_patch(P, rest, tris, near, half=6.5, n=7, kappa=1.0, curvature=0.0):
    """ROI patch that follows the tissue for kappa=1.

    kappa=0 returns the v3.1 fixed plane (world-space, normal +z).
    For 0<kappa<=1 the patch is generated in rest space (optionally curved),
    then mapped by inverse-distance interpolation of the surrounding material
    vertices (positions and normals).  The map is NOT forced back to the
    original centre: that centring was exactly the v3.1 bug that made
    kappa=1 look stationary.
    """
    g = np.linspace(-half, half, n)
    gx, gy = np.meshgrid(g, g)
    z = 0.5 * curvature * (gx ** 2 + gy ** 2)
    local = np.stack([gx.ravel(), gy.ravel(), z.ravel()], 1)
    nloc = np.stack([-curvature * gx.ravel(), -curvature * gy.ravel(),
                     np.ones(gx.size)], 1)
    nloc /= np.linalg.norm(nloc, axis=1)[:, None]
    rest_pts = local + np.asarray(near, float)
    if kappa <= 0.0:
        return rest_pts, nloc.copy()

    mat = tissue_material(rest, P, tris, near)
    W = idw_weights(rest_pts, rest[mat])
    pos = W @ P[mat]
    nrm = W @ vertex_normals(P, tris)[mat]
    nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    pos = (1.0 - kappa) * rest_pts + kappa * pos
    nrm = (1.0 - kappa) * nloc + kappa * nrm
    nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    return pos, nrm


class RigidScope:
    """A rigid scope defined by its port, bevel and roll."""

    def __init__(self, port, delta=30.0, roll=0.0, fov_half=37.5,
                 shaft_min=40.0, shaft_max=300.0):
        self.port = np.asarray(port, float)
        self.delta = float(delta)
        self.roll = float(roll)
        self.fov_half = float(fov_half)
        self.shaft_min = float(shaft_min)
        self.shaft_max = float(shaft_max)

    def tip_from_shaft(self, u, length):
        """Tip position for a shaft direction u that points port -> tip.

        u points *into the patient* (downward), so the tip is port + L*u.
        The earlier minus sign placed the tip above the abdominal wall.
        """
        u = unit(u)
        return self.port + length * u

    def shaft_dir(self, tip):
        return unit(np.asarray(tip, float) - self.port)

    def axis(self, tip, ref=None):
        return bevel_axis(self.shaft_dir(tip), self.delta, self.roll, ref)

    def geometry(self, tip, ref=None):
        u = self.shaft_dir(tip)
        n = self.axis(tip, ref)
        return dict(port=self.port.copy(), tip=np.asarray(tip, float).copy(),
                    shaft=u, axis=n, shaft_len=float(np.linalg.norm(tip - self.port)),
                    delta=self.delta, roll=self.roll)

    def evaluate(self, tip, points, normals, occluder=None,
                 ref=None, occlusion=True, target_radius=9.0,
                 point_mask=None):
        """Evaluate a target patch as seen through this rigid scope."""
        g = self.geometry(tip, ref)
        C = g["tip"]; n = g["axis"]
        d = np.asarray(points, float) - C
        dist = np.linalg.norm(d, axis=1)
        dirs = d / dist[:, None]
        fov = (dirs @ n) > np.cos(np.deg2rad(self.fov_half))
        # incidence: angle between the surface normal and the line of sight
        # *towards the camera* (-dirs).  Using +dirs would report 180-theta.
        inc = np.clip(((-dirs) * np.asarray(normals, float)).sum(1), -1.0, 1.0)
        inc_ok = inc > np.cos(np.deg2rad(65.0))
        if occlusion and occluder is not None:
            # A ray that hits the tissue *at the target* is not occluded: the
            # target is painted on that surface.  Only triangles whose
            # vertices all lie near a target point are excluded, so an
            # unrelated flap in front of the target still counts.
            tri = np.asarray(occluder, float)
            if target_radius and target_radius > 0:
                keep = np.ones(len(tri), bool)
                for p in np.asarray(points, float):
                    near = np.all(np.linalg.norm(tri - p, axis=2) < target_radius, axis=1)
                    keep &= ~near
                tri = tri[keep]
            occ = ray_hit(C, dirs, tri, t_max=dist) if len(tri) else np.zeros(len(dirs), bool)
        else:
            occ = np.zeros(len(dirs), bool)
        vis = fov & ~occ
        usable = vis & inc_ok
        if point_mask is not None:
            usable &= np.asarray(point_mask, bool)
        inc_pass = inc_ok
        alpha = float(np.degrees(np.arccos(np.clip(
            g["shaft"] @ unit(np.mean(points, axis=0) - C), -1, 1))))
        return dict(visible=float(vis.mean()), occluded=float(occ.mean()),
                    fov=float(fov.mean()), incidence=float(inc.mean()),
                    usable=float(usable.mean()), inc_pass=float(inc_pass.mean()),
                    alpha=alpha,
                    theta=float(np.degrees(np.arccos(np.clip(inc.mean(), -1, 1)))),
                    fov_half=self.fov_half, delta=self.delta,
                    shaft_len=g["shaft_len"], shaft=g["shaft"].tolist(),
                    axis=n.tolist(), tip=C.tolist(), port=self.port.tolist())


def ray_hit(orig, dirs, tris, t_max=None, eps=1e-9):
    """Vectorised Moller-Trumbore: which rays hit any triangle in [0,t_max]?"""
    orig = np.asarray(orig, float); dirs = np.asarray(dirs, float)
    tris = np.asarray(tris, float)
    v0 = tris[:, 0]; e1 = tris[:, 1] - v0; e2 = tris[:, 2] - v0
    p = np.cross(dirs[:, None, :], e2[None, :, :])
    det = (e1[None, :, :] * p).sum(-1)
    ok = np.abs(det) > eps
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    tv = orig[None, None, :] - v0[None, :, :]
    u = (tv * p).sum(-1) * inv
    q = np.cross(tv, e1[None, :, :])
    v = (dirs[:, None, :] * q).sum(-1) * inv
    t = (e2[None, :, :] * q).sum(-1) * inv
    hit = ok & (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1 + 1e-7) & (t > 1e-6)
    if t_max is not None:
        hit = hit & (t <= np.asarray(t_max).reshape(-1, 1) + 1e-6)
    return hit.any(1)


def segment_triangle_distance(p0, p1, tris, samples=13):
    """Approximate minimum distance from a segment to a triangle soup."""
    s = np.linspace(0, 1, samples)[:, None, None]
    pts = np.asarray(p0, float) + s * (np.asarray(p1, float) - np.asarray(p0, float))
    v0 = tris[None, :, 0]; e1 = tris[None, :, 1] - v0; e2 = tris[None, :, 2] - v0
    d = pts - v0
    a = (e1 * e1).sum(-1); b = (e1 * e2).sum(-1); c = (e2 * e2).sum(-1)
    dd = (e1 * d).sum(-1); ee = (e2 * d).sum(-1)
    det = a * c - b * b
    s1 = np.where(np.abs(det) > 1e-12, (b * ee - c * dd) / np.where(np.abs(det) > 1e-12, det, 1), 0)
    t1 = np.where(np.abs(det) > 1e-12, (a * ee - b * dd) / np.where(np.abs(det) > 1e-12, det, 1), 0)
    s1 = np.clip(s1, 0, 1); t1 = np.clip(t1, 0, 1)
    proj = v0 + s1[..., None] * e1 + t1[..., None] * e2
    return float(np.linalg.norm(pts - proj, axis=-1).min())


def segment_segment_distance(p0, p1, a, b):
    d1 = np.asarray(p1) - np.asarray(p0); d2 = np.asarray(b) - np.asarray(a)
    r = np.asarray(p0) - np.asarray(a)
    a11 = d1 @ d1; a22 = d2 @ d2; a12 = d1 @ d2; b1 = d1 @ r; b2 = d2 @ r
    den = a11 * a22 - a12 * a12
    if den < 1e-12:
        s = 0.0; t = np.clip(b2 / a22, 0, 1)
    else:
        s = np.clip((a12 * b2 - a22 * b1) / den, 0, 1)
        t = np.clip((a11 * b2 - a12 * b1) / den, 0, 1)
    return float(np.linalg.norm((np.asarray(p0) + s * d1) - (np.asarray(a) + t * d2)))
