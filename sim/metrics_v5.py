# -*- coding: utf-8 -*-
"""V5 evaluation layer: rigid scope + downward-looking bevel + image quality.

Metric design (fixes v4's 0/1 inFoV defect)
-------------------------------------------
res : radial position of the target in the image, in units of the FOV half-angle
      (res=0 centre, res=1 rim).  Image coordinates come from an orthonormal
      frame (right, up, optical axis); "up" is corrected for horizon roll when
      derotation is available.
ctr : centering score, 1 at the centre and 0 at the rim, smooth (no step):
          ctr = clip(1 - (res/m)^2, 0, 1)
      with m the "safe" fraction of the FOV kept free around the target.
d   : standoff (tip -> target distance).  A band [d_lo, d_hi] is preferred for
      fine dissection; outside it the score decays smoothly.
roll: horizon roll left in the image after the chosen derotation strategy.
      Mechanical roll of a 30 deg bevel about the shaft rotates the horizon by
      roll; if the camera is electronically derotated we remove it, otherwise
      we charge it.
V   : usable fraction = visible & incidence-ok & exposed, weighted by ctr.
"""
import numpy as np
import scene_v5 as s5

FOV_HALF = s5.FOV_HALF
THETA_MAX = s5.THETA_MAX
D_LO, D_HI = 55.0, 130.0
D_SOFT = 25.0
MARGIN = 0.55          # target should sit inside 55% of the half-FOV
ROLL_SOFT = np.deg2rad(12.0)
MIN_VIS_FRAC = 0.90    # a usable view must show essentially the whole ROI
MIN_INC_FRAC = 0.60    # and at least this fraction must pass the 65 deg gate


def _bilinear(xs, ys, Z, x, y):
    return s5._bilinear(xs, ys, Z, x, y)


def look_at_frame(n, up_hint=None):
    """Image frame for an optical axis n: (right, up)."""
    n = s5.unit(n)
    if up_hint is None:
        up_hint = np.array([0.0, 0.0, 1.0])
    up = np.asarray(up_hint, float) - (np.asarray(up_hint, float) @ n) * n
    if np.linalg.norm(up) < 1e-6:
        up = np.cross(n, np.array([1.0, 0.0, 0.0]))
    up = s5.unit(up)
    # Right-handed camera frame.  (up x n) points LEFT for a forward-looking
    # camera, so the image x-axis would have been mirrored.  With n pointing
    # away from the camera, right = n x up and up x right = n.
    right = np.cross(n, up)
    return right, up


def target_geometry(pos, nrm, C, n_axis, dist=None):
    """Pinhole projection, incidence and axial depth for one pose.

    For a point X, the camera ray r = X-C has axial depth z = r.n_axis and
    lateral components (r.right, r.up).  The normalized image radius is
    sqrt(xr^2+xu^2)/z / tan(FOV_HALF).  The first draft normalized by |r|,
    which is only the small-angle approximation and reported res>1 for a
    target that was actually well inside the cone.
    """
    pos = np.asarray(pos, float); nrm = np.asarray(nrm, float)
    C = np.asarray(C, float); n_axis = s5.unit(n_axis)
    d = pos - C
    rng = np.linalg.norm(d, axis=1)
    dirs = d / np.maximum(rng[:, None], 1e-12)
    right, up = look_at_frame(n_axis)
    z = d @ n_axis
    front = z > 1.0
    res = np.full(len(pos), np.inf)
    xr = d @ right
    xu = d @ up
    res[front] = np.sqrt(xr[front] ** 2 + xu[front] ** 2) / z[front] / np.tan(np.deg2rad(FOV_HALF))
    fov = front & (res <= 1.0)
    # incidence uses the line of sight towards the camera: theta in [0, 90]
    inc = np.clip(((-dirs) * nrm).sum(1), -1.0, 1.0)
    theta = np.degrees(np.arccos(inc))
    inc_ok = inc > np.cos(np.deg2rad(THETA_MAX))
    if dist is not None:
        z = np.asarray(dist, float)
    return dict(dirs=dirs, dist=z, range=rng, fov=fov, theta=theta,
                inc_ok=inc_ok, res=res, right=right, up=up)


def centering(res, margin=MARGIN):
    r = np.clip(np.asarray(res, float) / margin, 0.0, 1.0)
    return 1.0 - r ** 2


def standoff_score(d, lo=D_LO, hi=D_HI, soft=D_SOFT):
    d = np.asarray(d, float)
    below = np.maximum(0.0, lo - d) / soft
    above = np.maximum(0.0, d - hi) / soft
    return np.exp(-(below ** 2 + above ** 2))


def camera_frame(n_axis, roll_deg, camera_roll=None):
    """Image frame of a scope.

    ``camera_roll`` is the rotation of the *camera head* about the optical
    axis.  A mechanically rigid bevel scope has camera_roll = roll (the whole
    scope rotates), but an electronically derotated camera can hold the image
    upright while the shaft/bevel rotate.  Keeping these two angles separate is
    what makes the derotation question well posed; conflating them made
    "upright roll" and "aim roll" produce identical images in the first v5
    draft.
    """
    n_axis = s5.unit(n_axis)
    right0, up0 = look_at_frame(n_axis)
    r = np.deg2rad(float(roll_deg if camera_roll is None else camera_roll))
    c, sn = np.cos(r), np.sin(r)
    # Rotate (right, up) as a right-handed 2-D frame about n_axis.  The old
    # matrix was the transpose of this and mirrored the image; the residual
    # roll sign was consequently opposite to the mechanical roll and made the
    # 0 deg branch look like a 150-180 deg flip in the first v5 study.
    right = c * right0 - sn * up0
    up = sn * right0 + c * up0
    return right, up


def horizon_roll(n_axis, roll_deg, camera_roll=None):
    """Residual horizon tilt (rad) seen by the camera (alias of inplane_roll)."""
    return inplane_roll(n_axis, roll_deg, camera_roll=camera_roll)


def inplane_roll(n_axis, roll_deg, camera_roll=None):
    """Signed angle from image up to the projected world vertical.

    This is what a surgeon sees as a tilted horizon: it depends on the optical
    axis (which a bevel changes) and on the camera-head roll.  For a rigidly
    mounted camera camera_roll=roll; for an electronically derotated camera
    camera_roll is chosen to null this angle.
    """
    n = s5.unit(n_axis)
    right, up = camera_frame(n, roll_deg, camera_roll)
    p = np.array([0.0, 0.0, 1.0]) - n[2] * n
    if np.linalg.norm(p) < 1e-6:
        return 0.0
    p = s5.unit(p)
    return float(np.arctan2(p @ right, p @ up))


def derotated_head(n_axis, roll_deg):
    """Camera-head roll that makes the projected world vertical point up."""
    n = s5.unit(n_axis)
    p = np.array([0.0, 0.0, 1.0]) - n[2] * n
    if np.linalg.norm(p) < 1e-6:
        return 0.0
    right, up = camera_frame(n, roll_deg, 0.0)
    p = s5.unit(p)
    # Rotating the head by phi sends up -> -sin(phi) right + cos(phi) up.
    # Solve up_new == p: phi = atan2(-p.right, p.up).  The previous
    # +atan2(p.right,p.up) compensated the wrong way and produced the
    # spurious ~180 deg residuals for a 0 deg scope.
    phi = np.arctan2(-(p @ right), p @ up)
    return float(((np.degrees(phi) + 180.0) % 360.0) - 180.0)


def evaluate(P, C, port, delta, roll_deg, pos, nrm, kappa=0.0,
             derotate=True, need_uncovered=True, horizon_weight=0.5):
    """Full metric evaluation for one scope pose on one tissue state.

    kappa=1 is a weakly fascia-coupled BED marker, not a material point of the
    flap.  The flap is therefore an occluder for both kappa values, and the same
    4 mm clearance test applies: a bed point still within 4 mm of the sheet is
    not exposed.  Excluding the flap around the target (the old self-occlusion
    disk) hid the occluder exactly where it matters and made kappa=1, L=0 look
    fully exposed.
    """
    kappa = float(kappa)
    if abs(kappa) > 1e-12 and abs(kappa - 1.0) > 1e-12:
        raise ValueError("kappa must be 0 or 1 for v5 evidence")
    sc = s5.RigidScope(port, delta, fov_half=FOV_HALF)
    axis = sc.axis(C, roll_deg)
    g = target_geometry(pos, nrm, C, axis)
    # occlusion: exact height-field test; the flap occludes the bed marker in
    # both boundary conditions (there is no surface-attached case in v5.1).
    occ = s5.occluded_heightfield(C, g["dirs"], g["dist"], P)
    vis = g["fov"] & ~occ
    usable_pt = vis & g["inc_ok"]
    if need_uncovered and P is not None:
        # A bed point still within 4 mm of the sheet is in contact, not exposed.
        sep, _ = s5.separation_mask(P, pos, 4.0)
        usable_pt = usable_pt & sep
    ctr = centering(g["res"])
    visible_any = vis.any()
    inc_frac = float(np.mean(g["inc_ok"][vis])) if visible_any else 0.0
    mean_res = float(np.mean(g["res"][vis])) if visible_any else float("nan")
    ctr_score = float(np.mean(ctr[vis])) if vis.any() else 0.0
    # V must fall when only a fraction of the ROI is usable.  The old version
    # averaged centering over usable points only, so a 29% exposed patch could
    # score 0.98 -- a coverage hole that dominated the first v5 grid.
    cover = float(usable_pt.mean())
    q_ctr = float(np.mean(ctr[usable_pt])) if usable_pt.any() else 0.0
    depth = float(np.median(g["dist"]))
    so = float(standoff_score(depth))
    # The physically visible tilt is the angle between the projected world
    # vertical and the camera's up vector.  ``horizon_roll`` alone is just the
    # mechanical roll angle and cannot distinguish a bevelled view from a
    # camera-mount rotation; it was responsible for the spurious 180-deg
    # readings in the first v5 draft.
    # The metric is the *residual horizon tilt after the chosen correction*,
    # not the absolute mechanical head angle.  A rigid bevel scope carries a
    # camera head fixed to the shaft, so camera_roll = mechanical roll.  With
    # electronic derotation the head is driven to whatever angle nulls the
    # projected world vertical; the residual is then zero by construction.
    # Keep both quantities separately for the roll study (otherwise one can
    # neither reproduce nor audit the claimed residual).
    if derotate:
        head = derotated_head(axis, roll_deg)
        roll = inplane_roll(axis, roll_deg, camera_roll=head)
    else:
        head = float(roll_deg)
        roll = inplane_roll(axis, roll_deg, camera_roll=head)
    roll_eff = roll
    roll_pen = float(np.exp(-(roll_eff / ROLL_SOFT) ** 2))
    # A view that loses a fifth of the ROI is not a usable exposure even if
    # every point it does show is perfectly centered.  Keep the continuous
    # product for ranking, but expose the hard coverage gates separately.
    vis_frac = float(vis.mean())
    V_geom = cover * q_ctr * so
    V = V_geom * ((1.0 - horizon_weight) + horizon_weight * roll_pen)
    usable_hard = (V >= s5.VSTAR and vis_frac >= MIN_VIS_FRAC
                   and inc_frac >= MIN_INC_FRAC
                   and cover >= MIN_VIS_FRAC * 0.999 and so >= 0.5)
    # An "air" view of an unexposed bed is not an exposure.  Without this an
    # unexposed L=0 state with V=0.0 could still pass the geometry gates,
    # which silently inflated success counts in the first e50/e51 drafts.
    return dict(
        visible=float(vis.mean()), exposed=float(cover),
        fov=float(g["fov"].mean()), theta=float(np.mean(g["theta"][vis])) if visible_any else None,
        theta_max=float(np.max(g["theta"][vis])) if visible_any else None,
        inc_ok_frac=inc_frac,
        alpha=float(np.degrees(np.arccos(np.clip(
            sc.shaft(C) @ s5.unit(np.mean(pos, axis=0) - C), -1, 1)))),
        beta=float(np.degrees(np.arcsin(abs(sc.shaft(C)[2])))),  # elevation above horizontal
        res_mean=mean_res, res_center=float(g["res"][g["res"].size//2]) if g["res"].size else float("nan"),
        ctr=ctr_score, V=V, V_geom=V_geom,
        usable=float(usable_pt.mean()),
        usable_mask=float(np.mean(vis & g["inc_ok"] & (~occ))),
        usable_hard=usable_hard, vis_frac=vis_frac,
        cover=cover, depth=depth, standoff=so,
        roll=float(np.degrees(roll)), roll_eff=float(np.degrees(roll_eff)),
        inplane_roll=float(np.degrees(roll)),
        camera_roll=float(head) if abs(head) <= 180.0 else 0.0,
        roll_pen=roll_pen,
        axis=axis, shaft=sc.shaft(C), tip=np.asarray(C, float))


def look_down(C, port, delta, roll_deg):
    return s5.RigidScope(port, delta).look_down_ok(C, roll_deg)


def clearance_along_shaft(P, C, port, r_tissue=3.0, n_samp=60):
    """Minimum clearance between the shaft and the thin sheet (sign-aware).

    A shaft inside the open cave under the tent is valid; what matters is the
    distance to the membrane, not whether it is below it.  Crossing the sheet
    is a violation and returns a negative clearance.
    """
    C = np.asarray(C, float); port = np.asarray(port, float)
    s = np.linspace(0.0, 1.0, n_samp)
    pts = C[None, :] + s[:, None] * (port - C)[None, :]
    zf, inside = _bilinear(*s5.grid(P), pts[:, 0], pts[:, 1])
    h = pts[:, 2] - zf
    valid = inside & np.isfinite(h)
    cross = valid[:-1] & valid[1:] & (np.sign(h[:-1]) != np.sign(h[1:]))
    if cross.any():
        return -1.0
    gap = np.abs(h[valid])
    if not len(gap):
        return np.inf
    return float(gap.min()) - r_tissue


def roi_clear_of_shaft(P, C, port, pos, r_clear=6.0):
    """Does the shaft pass through the exposed ROI patch?"""
    C = np.asarray(C, float); port = np.asarray(port, float)
    seg = port - C
    L = np.linalg.norm(seg)
    u = seg / max(L, 1e-9)
    w = np.asarray(pos, float) - C
    t = np.clip(w @ u, 0.0, L)
    perp = np.linalg.norm(w - t[:, None] * u[None, :], axis=1)
    return bool(np.all(perp > r_clear))
