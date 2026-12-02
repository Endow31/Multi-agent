# -*- coding: utf-8 -*-
"""V6 single source of truth: arc-fold retraction + rigid bevel laparoscope.

Changes from v5.1
-----------------
1. TRACTION.  The flap is no longer lifted along a fixed vertical path.  It is
   a developable strip of rest length 55 mm, fixed at x=0, folded backwards by
   (psi, rho) with arc-length preservation (flap_v6).  The grasp point is the
   free edge; the retraction trocar P_r is re-placed so that the rod stays
   above the folding sheet and outside the line of sight.
2. OCCLUSION.  Because the strip is invariant along y, occlusion by the sheet
   and the shaft-sheet clearance are exact 2-D segment problems in (x, z).
   A folded sheet is multi-valued in z(x); the old height-field test cannot
   represent it, which is why the fold needs its own geometry.
3. COUPLING.  The bed marker is still a bed-side landmark.  It is tied to the
   material point of the strip that sits above it at rest by a weak linear
   fascia spring:  u_bed = lambda (q_flap(s0) - x_rest),  lambda = 0.20.
   The bed normal comes from the same affine material map and stays upward
   facing because the strip is only folded, never inverted.
4. SAME SCOPE.  The rigid 4-DoF RCM scope (shaft 2-DoF + insertion + roll) and
   the downward-bevel convention n_z < u_z are inherited from scene_v5.
"""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")

import flap_v6 as f6
import scene_v5 as s5

VSTAR = 0.90
DELTAS = [0.0, 30.0, 70.0]
FOV_HALF = 37.5
THETA_MAX = 65.0
ROI0 = np.array([38.0, 0.0, -0.6])
ZFLOOR = -0.6

FASCIA_RATIO = 0.25
BED_LAMBDA = FASCIA_RATIO / (1.0 + FASCIA_RATIO)

# Fold workspace.  rho is the fold radius (mm); psi the swept fold angle.
PSI_MIN, PSI_MAX = 0.0, 150.0
RHO_MIN, RHO_MAX = 10.0, 30.0
PSI_DEFAULT = 16.0

# Retraction trocar.  Placed high, lateral and behind the free edge so that a
# backwards fold (psi -> 150 deg) pulls the sheet away from the camera rather
# than sweeping the rod across the operative window.  The previous [78,34,66]
# was too low: the rod grazed the fold at large psi.  This port keeps a positive
# rod-sheet clearance over the whole (psi, rho) workspace and remains off the
# camera-to-ROI sight line for the shallow clinical scope ports.
P_R = np.array([120.0, 70.0, 120.0])
ROD_R = 2.2

# Clinical scope ports are unchanged from v5.1 (flat oblique entry, beta ~ 22-30).
PORTS = s5.PORTS
access_dir = s5.access_dir


def fold(psi=PSI_DEFAULT, rho=16.0, nx=17, ny=15):
    return f6.mesh(float(psi), float(rho), nx, ny)


def curve(psi=PSI_DEFAULT, rho=16.0, n=241):
    return f6.curve(float(psi), float(rho), n)


def grasp_point(psi=PSI_DEFAULT, rho=16.0):
    return f6.grasp(float(psi), float(rho))


def rod(psi=PSI_DEFAULT, rho=16.0):
    return P_R.copy(), grasp_point(psi, rho)


# ---------------------------------------------------------------- 2-D geometry
def _seg_intersect(p, q, a, b, eps=1e-12):
    """Intersection parameters (t on p->q, u on a->b), or None."""
    r = q - p; s = b - a
    den = r[0] * s[1] - r[1] * s[0]
    if abs(den) < eps:
        return None
    t = ((a[0] - p[0]) * s[1] - (a[1] - p[1]) * s[0]) / den
    u = ((a[0] - p[0]) * r[1] - (a[1] - p[1]) * r[0]) / den
    if -eps <= t <= 1 + eps and -eps <= u <= 1 + eps:
        return float(t), float(u)
    return None


_CURVE_CACHE = {}


def _curve_cached(psi, rho, n=241):
    key = (round(float(psi), 6), round(float(rho), 6), int(n))
    got = _CURVE_CACHE.get(key)
    if got is None:
        x, z, s_arc, ps, rh = f6.curve(float(psi), float(rho), int(n))
        got = (x, z)
        if len(_CURVE_CACHE) > 4096:
            _CURVE_CACHE.clear()
        _CURVE_CACHE[key] = got
    return got


def sheet_gaps(targets, psi, rho, n=481):
    """Vertical clearance from each bed point up to the sheet (vectorised).

    The folded strip is multi-valued in z(x); for each target we therefore
    collect every sheet crossing of the vertical line x = x_t and keep the
    lowest one above the bed.  Returns (gaps, covered) with gaps=inf where the
    vertical line misses the sheet.
    """
    x, z = _curve_cached(psi, rho, n)
    x = np.asarray(x); z = np.asarray(z)
    T = np.atleast_2d(np.asarray(targets, float))
    tx = T[:, 0]; tz = T[:, 2]
    x0 = x[:-1][None, :]; x1 = x[1:][None, :]
    z0 = z[:-1][None, :]; z1 = z[1:][None, :]
    hit = ((x0 - tx[:, None]) * (x1 - tx[:, None]) <= 0) & (np.abs(x1 - x0) > 1e-12)
    a = np.where(hit, (tx[:, None] - x0) / np.where(hit, x1 - x0, 1.0), 0.0)
    zc = z0 + a * (z1 - z0)
    above = hit & (zc >= tz[:, None] - 1e-9)
    # The folded strip is multi-valued in z(x).  A point is covered if ANY
    # material sheet lies above it, not only if its lowest crossing is above.
    # Taking only the minimum crossing made a ROI that still had a sheet
    # overhead look "exposed" whenever a lower fold branch happened to pass
    # above it -- the exact bug that made psi=56 deg report 100% exposure.
    covered = above.any(axis=1)
    gaps = np.where(covered, np.where(above, zc - tz[:, None], np.inf).min(axis=1),
                    np.inf)
    return gaps, covered


def separation(targets, psi, rho, need=4.0):
    gaps, covered = sheet_gaps(targets, psi, rho)
    # A target is exposed only when the vertical line through it misses the
    # sheet entirely.  A large vertical gap to a sheet that still hangs over
    # the target is not exposure: the camera ray can still intersect the
    # folded sheet.  `gaps` is retained as a clearance diagnostic only.
    ok = ~covered
    return ok, gaps


def exposure_progress(targets, psi, rho, span=7.0):
    """Continuous exposure proxy for gradient-based control.

    The exact exposure test is binary (a sheet still above the target is not
    exposure, no matter how large the vertical gap), so it has zero gradient
    inside the fully covered region.  The folded strip is continuous in x
    from the fixed root to its free edge, so a target becomes geometrically
    clear once its x exceeds the sheet's maximum x.  That maximum decreases
    monotonically as the fold sweeps backwards and correctly penalises a large
    fold radius (large rho leaves material over the ROI):

        q = clip(1 + (x_t - x_max(psi,rho)) / span, 0, 1)

    Used ONLY as a smooth QP residual; acceptance and every reported success
    number still use the exact ``separation`` test.
    """
    x, _ = _curve_cached(psi, rho, 481)
    x_max = float(np.max(x))
    T = np.atleast_2d(np.asarray(targets, float))
    q = np.minimum(1.0, 1.0 + (T[:, 0] - x_max) / float(span))
    gaps, covered = sheet_gaps(targets, psi, rho)
    return q, covered, gaps


def occluded_many(C, targets, psi, rho, n=481):
    """Exact 2-D ray/sheet crossings for a sheet invariant along y."""
    x, z = _curve_cached(psi, rho, n)
    x = np.asarray(x); z = np.asarray(z)
    T = np.atleast_2d(np.asarray(targets, float))
    p = np.array([float(C[0]), float(C[2])])[None, :]
    q = T[:, [0, 2]]
    rx = q[:, 0] - p[0, 0]; rz = q[:, 1] - p[0, 1]
    sx = x[1:] - x[:-1]; sz = z[1:] - z[:-1]
    den = rx[:, None] * sz[None, :] - rz[:, None] * sx[None, :]
    ok = np.abs(den) > 1e-12
    den_safe = np.where(ok, den, 1.0)
    ax = x[:-1][None, :] - p[0, 0]; az = z[:-1][None, :] - p[0, 1]
    t = (ax * sz[None, :] - az * sx[None, :]) / den_safe
    u = (ax * rz[:, None] - az * rx[:, None]) / den_safe
    hit = ok & (t > 0.02) & (t < 0.985) & (u >= -1e-12) & (u <= 1 + 1e-12)
    return hit.any(axis=1)


def occluded(C, target, psi, rho):
    return bool(occluded_many(C, np.atleast_2d(target), psi, rho)[0])


def clearance_along_shaft(C, port, psi, rho, r_tissue=3.0):
    x, z = _curve_cached(psi, rho, 241)
    p = np.array([float(C[0]), float(C[2])]); q = np.array([float(port[0]), float(port[2])])
    d = q - p; L2 = float(d @ d)
    if L2 < 1e-12:
        return -1.0
    P = np.stack([x, z], axis=1)
    t = np.clip((P - p) @ d / L2, 0.0, 1.0)
    dist = np.linalg.norm(P - (p + t[:, None] * d[None, :]), axis=1)
    # Signed clearance: negative means the shaft intersects the sheet.
    # Returning a constant -1 here destroyed the gradient, so a QP starting
    # behind a covered flap could never learn to back out.
    return float(dist.min()) - r_tissue


def rod_clearance(psi, rho):
    pr, gp = rod(psi, rho)
    x, z = _curve_cached(psi, rho, 241)
    P = np.stack([x, z], axis=1)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.r_[0.0, np.cumsum(seg)]
    p = np.array([pr[0], pr[2]]); q = np.array([gp[0], gp[2]])
    d = q - p; L2 = max(float(d @ d), 1e-12)
    t = np.clip((P - p) @ d / L2, 0.0, 1.0)
    dist = np.linalg.norm(P - (p + t[:, None] * d[None, :]), axis=1)
    # The grasp point is the free edge itself, so the distance to the polyline
    # is zero there by construction.  Penetration means a non-endpoint part of
    # the sheet intersects the rod; ignore an 8 mm neighbourhood of the grasp.
    keep = s <= (s[-1] - 8.0)
    return float(dist[keep].min() - ROD_R)


def sight_rod_clearance(C, target, psi, rho, r_clear=6.0):
    pr, gp = rod(psi, rho)
    return s5.rs.segment_segment_distance(np.asarray(pr, float), np.asarray(gp, float),
                                          np.asarray(C, float), np.asarray(target, float)) - r_clear


def _material_arclength(x):
    return f6.rest_arclength(float(x))


def target_patch(psi=PSI_DEFAULT, rho=16.0, dx=0.0, dy=0.0, lam=1.0,
                 half=6.5, grid_n=7):
    """ROI boundary conditions on the arc-fold model.

    lam=0 : deep fixed bed at z=ZFLOOR, shifted by (dx,dy).
    lam=1 : weakly fascia-coupled bed.  The bed point above the rest ROI follows
            the strip material point at the same rest arclength with coefficient
            lambda = 0.20, and its normal is the affine bed normal (upward).
    """
    lam = float(lam)
    if abs(lam) > 1e-12 and abs(lam - 1.0) > 1e-12:
        raise ValueError("v6 evidence uses kappa in {0,1}")
    near = ROI0 + np.array([dx, dy, 0.0])
    n_bed = np.array([0.0, 0.0, 1.0])
    if lam <= 0.0:
        t, n = near.copy(), n_bed
    else:
        s0 = _material_arclength(near[0])
        qx, qz = f6.point_at(psi, rho, s0)
        q = np.array([qx, near[1], qz])
        # local material tangent of the strip (x-z), mapped into 3-D
        eps = 0.75
        ax, az = f6.point_at(psi, rho, min(s0 + eps, f6.S_SHEET))
        bx, bz = f6.point_at(psi, rho, max(s0 - eps, 0.0))
        tan = np.array([ax - bx, 0.0, az - bz])
        tan = tan / max(np.linalg.norm(tan), 1e-9)
        # Strip normal in the x-z plane (upward branch), blended with the
        # bed normal by the same stiffness ratio as the displacement.  Blending
        # the normal (not building it from a blended tangent) keeps it
        # well-defined for every fold angle.
        # The strip is folded backwards from a nearly horizontal rest sheet, so
        # its (fixed) material normal keeps the same side it had at rest: the
        # +z side.  tan is the tangent in the fold direction, hence the normal
        # that stays on the +z side is (-tan_z, 0, tan_x) up to sign.
        # Continuous material normal.  Do NOT flip it when n_z < 0: the strip
        # is a single-sided material surface, and an artificial flip would
        # introduce a discontinuous jump at psi=90 deg.  The bed spring
        # dominates the blend, so the coupled target normal stays upward.
        n_strip = np.array([-tan[2], 0.0, tan[0]])
        n = (1.0 - BED_LAMBDA) * n_bed + BED_LAMBDA * n_strip
        n = n / max(np.linalg.norm(n), 1e-9)
        t = near + BED_LAMBDA * (q - near)
    a = np.array([1.0, 0.0, 0.0])
    u = s5.unit(a - (a @ n) * n)
    v = np.cross(n, u)
    g = np.linspace(-half, half, int(grid_n))
    gx, gy = np.meshgrid(g, g)
    pos = t + gx.ravel()[:, None] * u + gy.ravel()[:, None] * v
    nrm = np.tile(n, (len(pos), 1))
    return pos, nrm, t, n


# ------------------------------------------------------------------- metrics
def _look_frame(n, up_hint=None):
    return s5.__dict__.get("_unused") or _frame(n, up_hint)


def _frame(n, up_hint=None):
    n = s5.unit(n)
    if up_hint is None:
        up_hint = np.array([0.0, 0.0, 1.0])
    up = np.asarray(up_hint, float) - (np.asarray(up_hint, float) @ n) * n
    if np.linalg.norm(up) < 1e-6:
        up = np.cross(n, np.array([1.0, 0.0, 0.0]))
    up = s5.unit(up)
    right = np.cross(n, up)
    return right, up


def _camera_frame(n, roll_deg, camera_roll=None):
    import metrics_v5 as m
    return m.camera_frame(n, roll_deg, camera_roll)


def evaluate(C, port, delta, roll_deg, pos, nrm, psi, rho, kappa=0.0,
             derotate=True, horizon_weight=0.5):
    import metrics_v5 as m
    sc = s5.RigidScope(port, delta, fov_half=FOV_HALF)
    axis = sc.axis(C, roll_deg)
    right, up = _frame(axis)
    d = np.asarray(pos, float) - np.asarray(C, float)
    z = d @ axis
    zs = np.maximum(z, 3.0)
    xr = d @ right; xu = d @ up
    FOV_MARGIN = m.MARGIN
    rad = np.hypot(xr / zs, xu / zs) / np.tan(np.deg2rad(FOV_HALF))
    fov = rad <= FOV_MARGIN
    dn = d / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    inc = np.clip((-dn * nrm).sum(axis=1), -1.0, 1.0)
    theta = np.degrees(np.arccos(inc))
    inc_ok = theta <= THETA_MAX
    occ = occluded_many(C, pos, psi, rho)
    vis = fov & ~occ
    sep_ok, _ = separation(pos, psi, rho, 4.0)
    usable = vis & inc_ok & sep_ok
    ctr = m.centering(rad)
    cover = float(usable.mean())
    q_ctr = float(np.mean(ctr[usable])) if usable.any() else 0.0
    depth = float(np.median(np.linalg.norm(d, axis=1)))
    so = float(m.standoff_score(depth))
    if derotate:
        head = m.derotated_head(axis, roll_deg)
        roll = m.inplane_roll(axis, roll_deg, camera_roll=head)
    else:
        head = float(roll_deg)
        roll = m.inplane_roll(axis, roll_deg, camera_roll=head)
    roll_pen = float(np.exp(-(np.degrees(roll) / m.ROLL_SOFT) ** 2))
    V = cover * q_ctr * so * ((1 - horizon_weight) + horizon_weight * roll_pen)
    vis_frac = float(vis.mean())
    inc_frac = float(np.mean(inc_ok[vis])) if vis.any() else 0.0
    hard = (V >= VSTAR and vis_frac >= m.MIN_VIS_FRAC and inc_frac >= m.MIN_INC_FRAC
            and cover >= m.MIN_VIS_FRAC * 0.999 and so >= 0.5)
    return dict(V=float(V), visible=vis_frac, cover=cover, exposed=cover,
                ctr=float(q_ctr), depth=depth, standoff=so,
                theta=(float(np.mean(theta[vis])) if vis.any() else None),
                theta_max=(float(np.max(theta[vis])) if vis.any() else None),
                inc_ok_frac=inc_frac, usable_hard=bool(hard),
                roll=float(np.degrees(roll)), inplane_roll=float(np.degrees(roll)),
                camera_roll=float(head), roll_pen=roll_pen,
                alpha=float(np.degrees(np.arccos(np.clip(
                    sc.shaft(C) @ s5.unit(np.mean(pos, axis=0) - C), -1, 1)))),
                beta=float(np.degrees(np.arcsin(abs(sc.shaft(C)[2])))),
                axis=axis, shaft=sc.shaft(C), tip=np.asarray(C, float),
                res_center=float(rad[len(rad)//2]))


# ------------------------------------------------------------ pose search
def _search_dirs(nominal_u, polar_max, n_polar, n_az):
    return s5._search_dirs(np.asarray(nominal_u, float), float(polar_max),
                           int(n_polar), int(n_az))


def _pose_ok(port, delta, C, roll_deg, pos, nrm, psi, rho, kappa,
             require_hard, beta_range, derotate, down_only=True):
    import metrics_v5 as m
    C = np.asarray(C, float)
    if not (0.0 <= C[2] <= 110.0):
        return None
    u = s5.unit(C - port)
    beta = float(np.degrees(np.arcsin(abs(u[2]))))
    if beta_range is not None and not (beta_range[0] - 1e-9 <= beta <= beta_range[1] + 1e-9):
        return None
    if down_only and not s5.is_downward_bevel(u, delta, roll_deg):
        return None
    target = np.mean(pos, axis=0)
    if np.linalg.norm(C - target) < 35.0:
        return None
    cl = clearance_along_shaft(C, port, psi, rho, r_tissue=3.0)
    if cl <= 0.0:
        return None
    if sight_rod_clearance(C, target, psi, rho) <= 0.0:
        return None
    e = evaluate(C, port, delta, roll_deg, pos, nrm, psi, rho, kappa=kappa,
                 derotate=derotate)
    if not np.isfinite(e["depth"]) or not (35.0 <= e["depth"] <= 130.0):
        return None
    if e["inc_ok_frac"] < m.MIN_INC_FRAC:
        return None
    if require_hard and not e["usable_hard"]:
        return None
    key = (e["V"], e["ctr"], -abs(e["res_center"]),
           -abs(e["beta"] - 28.0), -abs(e["theta"] - 30.0) if e["theta"] is not None else -1e9)
    return key, dict(e, u=u, s=float(np.linalg.norm(C - port)),
                     roll=float(roll_deg), clearance=float(cl),
                     rod_clearance=float(rod_clearance(psi, rho)),
                     sight_rod_clearance=float(sight_rod_clearance(C, target, psi, rho)),
                     bevel_down_gap=float(s5.downward_gap(u, delta, roll_deg)),
                     bevel_down=bool(s5.is_downward_bevel(u, delta, roll_deg)))


def search_pose(port, delta, psi, rho, kappa=1.0, s_range=(60.0, 240.0),
                polar_max=32.0, n_polar=8, n_az=24, n_s=25,
                beta_range=(20.0, 35.0), derotate=True, require_hard=True,
                refine=2, dx=0.0, dy=0.0):
    """4-DoF rigid-scope search for the v6 arc-fold scene.

    The shaft must pass through the trocar (RCM), so the unknowns are shaft
    direction (2), insertion (1) and mechanical roll (1).  A bevelled scope's
    roll is aimed at the target, then gated by the downward-bevel test
    n_z < u_z.  Rod and sight-line clearances are hard gates.
    """
    pos, nrm, target, target_n = target_patch(psi, rho, dx=dx, dy=dy, lam=kappa)
    if separation(pos, psi, rho)[0].mean() < 0.90:
        return None
    port = np.asarray(port, float)
    nominal_u = s5.access_dir(_port_name(port), None, None) if False else None
    # Nominal approach: port -> current target (the RCM port defines the cone).
    nominal_u = s5.unit(target - port)
    best = None
    for u in _search_dirs(nominal_u, polar_max, n_polar, n_az):
        for s_ins in np.linspace(s_range[0], s_range[1], n_s):
            C = port + s_ins * u
            r = s5.upright_roll(u, delta) if delta <= 1e-9 else s5.best_roll(u, delta, C, target)
            got = _pose_ok(port, delta, C, r, pos, nrm, psi, rho, kappa,
                           require_hard, beta_range, derotate)
            if got is not None and (best is None or got[0] > best[0]):
                best = got
    if best is None:
        return None
    got = best
    for _ in range(int(refine)):
        rec = got[1]
        C0 = np.asarray(rec["tip"], float)
        u0 = np.asarray(rec["u"], float)
        s0 = float(rec["s"])
        for du in (0.2, 0.4, 0.8):
            for u in _search_dirs(u0, du, 2, 10):
                for s_ins in np.linspace(max(s_range[0], s0 - 12.0),
                                         min(s_range[1], s0 + 12.0), 9):
                    C = port + s_ins * u
                    r = s5.upright_roll(u, delta) if delta <= 1e-9 else s5.best_roll(u, delta, C, target)
                    got2 = _pose_ok(port, delta, C, r, pos, nrm, psi, rho, kappa,
                                    require_hard, beta_range, derotate)
                    if got2 is not None and got2[0] > got[0]:
                        got = got2
    return got[1]


def _port_name(port):
    p = np.asarray(port, float)
    for k, v in PORTS.items():
        if np.linalg.norm(np.asarray(v[0], float) - p) < 1e-6:
            return k
    raise KeyError("unknown port")
