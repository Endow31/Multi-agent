# -*- coding: utf-8 -*-
"""V5 single source of truth: clinically-shaped rigid laparoscope + elastic ROI coupling.

What changed from v4 (and why)
------------------------------
1. PORT / SHAFT GEOMETRY.  v4's only usable port was P_high=(85,-20,90), i.e. the
   shaft came down at beta=68.5 deg -- almost vertical -- so a 30 deg bevel had to
   be rolled *upward* (+z) to see the horizon.  Real laparoscopic cholecystectomy
   approaches the Calot triangle obliquely from the umbilicus at beta ~ 20-35 deg.
   V5 defines ports by their clinical access direction and REQUIRES a bevelled
   scope to look DOWNWARD relative to its own shaft (n_z < u_z).  For a 0 deg
   scope the separate requirement is only that the shaft itself looks down
   (u_z < 0).  The bevel roll is then a search variable, not something we pick
   to make the picture work.

2. ROI COUPLING.  v4 moved the target by an arbitrary 45% of the flap motion and
   hard-locked z.  V5 uses two *explicit and kinematically separate* boundary
   conditions:
       kappa=0 : deep fixed bed.  The marker is in the Calot bed, normal +z;
                 its lateral position is set by the surgical field, z is free.
       kappa=1 : weakly fascia-coupled bed.  The marker is still a bed-side
                 anatomical landmark, NOT a material point of the flap.  It is
                 connected to the local flap material point by a linear spring,
                 so its displacement is lambda*(q_flap-x_rest) with
                 lambda=k_fascia/(k_bed+k_fascia)=0.20 (k_f/k_b=1/4).  Its normal
                 is the bed normal from the same deformation gradient, hence it
                 stays upward-facing while tilting slightly with the pull.
   The early v5.0 draft used the flap's *underside* normal, which faced the floor
   and rejected every downward-looking scope; that was replaced.

3. FIELD-OF-VIEW QUALITY.  v4's inFoV was a 0/1 step, so the optimum parked the
   target on the FOV rim.  V5 scores centering continuously (soft margin), adds an
   explicit standoff band for fine dissection, and charges for the horizon roll
   that a bevelled scope's self-rotation puts into the image.

4. OCCLUSION.  The flap is a height field z(x,y) over the bed.  A ray from the tip
   to a target point is occluded iff it passes below the flap surface.  This is
   exact for a height field and ~two orders of magnitude cheaper than the v4
   per-triangle ray cast, which is what makes a closed-loop QP feasible.

Angles (unchanged definitions, now enforced <= 90 deg)
-----------------------------------------------------
theta : incidence, line-of-sight (tip -> target) vs. target normal
alpha : shaft axis vs. line-of-sight
delta : fixed bevel, 0/30/70 deg
beta  : shaft elevation (diagnostic)
"""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")

VSTAR = 0.90
DELTAS = [0.0, 30.0, 70.0]
FOV_HALF = 37.5
THETA_MAX = 65.0
ROI0 = np.array([38.0, 0.0, -0.6])
ZFLOOR = -0.6

# Weak elastic fascia between the retracted flap and the deformable bed.  A
# bed point is not a material point of the flap (that made the ROI normal face
# the floor) and is not rigidly pinned (that ignored coupling).  The two
# springs in series give the equilibrium displacement
#     u_bed = lambda (q_flap - x_rest),   lambda = k_fascia/(k_bed+k_fascia).
# We use k_fascia/k_bed = 1/4, a deliberately weak connection, hence lambda=0.20.
# The value is a material ratio, not a fitted 45% displacement discount; the
# sensitivity of the conclusions to it (lambda = 0.15/0.20/0.25/0.35) is
# reported as e59 and in Appendix A.
FASCIA_STIFFNESS_RATIO = 0.25
BED_LAMBDA = FASCIA_STIFFNESS_RATIO / (1.0 + FASCIA_STIFFNESS_RATIO)

# ---- ports: clinical access direction (NOT tuned so that a scope "works") ----
# The umbilicus is at the patient's feet-side midline.  In laparoscopic
# cholecystectomy the scope is introduced obliquely and the shaft descends
# into the abdomen at beta ~ 20-35 deg for a shallow, "flat" approach.
# beta (elevation) is the angle of the shaft BELOW the horizontal, so the
# shaft direction is  a = (cos(beta)*cos(az), cos(beta)*sin(az), -sin(beta)).
def _port_from_roi(beta_deg, az_deg, shaft_mm, roi=None):
    """Trocar position that gives the requested clinical access ray.

    The port is placed on the ray from the target back towards the abdominal
    wall, so the shaft really has the stated elevation.  The previous draft
    specified the port and the direction independently; they were mirrored and
    the ray could not reach the ROI (s<0 for U_left, s=3 mm for U_mid).
    """
    r = ROI0 if roi is None else np.asarray(roi, float)
    b = np.deg2rad(beta_deg); a = np.deg2rad(az_deg)
    u = np.array([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), -np.sin(b)])
    return (r - float(shaft_mm) * u).tolist()


# Clinical laparoscopic-cholecystectomy access.  beta is the shaft elevation
# (below horizontal); az is the azimuth of the *forward* shaft direction.  The
# umbilicus (x~0 in this bed frame) is behind the Calot triangle (x~38), so a
# flat approach looks in the -x direction.  Each port is placed on that access
# ray at a realistic shaft length; it is NOT tuned so that a scope "works".
PORTS = {
    # The sheet is fixed at x=0 and its free edge is at high x, so the open
    # cave faces +x.  The laparoscope therefore enters from the high-x side
    # (umbilicus/patient feet side in this bed frame) and looks back along -x.
    "U_mid":   (_port_from_roi(28.0, 180.0, 210.0), 28.0, 180.0),
    "U_left":  (_port_from_roi(25.0, 196.0, 215.0), 25.0, 196.0),
    "U_right": (_port_from_roi(30.0, 164.0, 220.0), 30.0, 164.0),
    "L_low":   (_port_from_roi(22.0, 180.0, 190.0), 22.0, 180.0),
}


def access_dir(port_name, beta_deg=None, az_deg=None):
    """Unit shaft direction for a port's clinical approach (port -> tip).

    beta is the shaft ELEVATION above the horizontal (clinical convention:
    "shaft at 30 deg"), so
        a = (cos(beta)cos(az), cos(beta)sin(az), -sin(beta))
    A 20-35 deg approach is a shallow, flat laparoscope insertion.
    """
    _, b0, a0 = PORTS[port_name]
    b = np.deg2rad(b0 if beta_deg is None else beta_deg)
    a = np.deg2rad(a0 if az_deg is None else az_deg)
    return np.array([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), -np.sin(b)], float)


def tip_on_access(port_name, t, beta_deg=None, az_deg=None, s_rel=1.0):
    """Tip on the port's access ray; s_rel<1 pulls the tip back along the ray."""
    port = np.asarray(PORTS[port_name][0], float)
    u = access_dir(port_name, beta_deg, az_deg)
    v = np.asarray(t, float) - port
    s = float(v @ u) * float(s_rel)
    if s <= 5.0:
        return None
    return port + s * u


_cache = np.load(os.path.join(RES, "_mesh_L_cache.npz"))
LS, PS = _cache["L"], _cache["P"]
NX, NY = 17, 15
LX, HY = 55.0, 28.0


def load(name, path):
    import importlib.util
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


rs = load("rs", os.path.join(HERE, "rigid_scope.py"))


def _rest_point(i, j):
    x = i * LX / (NX - 1)
    y = -HY + j * 2 * HY / (NY - 1)
    z = ZFLOOR + (-ZFLOOR) * (1.0 - x / LX) ** 2
    return np.array([x, y, z], float)


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-12)


def mesh_raw(L):
    """Cached v4 retraction field: the mechanics solution (no morphology)."""
    L = float(L)
    if L < LS[0] - 1e-9 or L > LS[-1] + 1e-9:
        raise ValueError("L=%.1f outside cached range [%.1f, %.1f]" % (L, LS[0], LS[-1]))
    i = int(np.clip(np.searchsorted(LS, L) - 1, 0, len(LS) - 2))
    a = (LS[i + 1] - L) / (LS[i + 1] - LS[i])
    return a * PS[i] + (1 - a) * PS[i + 1]


def mesh(L):
    """Retracted curtain used by v5 (cached mechanics, physically shaped)."""
    import flap_v5
    return flap_v5.flap(L)


def grid(P):
    """Flap as a height field: (x, y) sample vectors + z grid."""
    Q = np.asarray(P, float).reshape(NX, NY, 3)
    return Q[:, 0, 0], Q[0, :, 1], Q[:, :, 2]


def _bilinear(xs, ys, Z, x, y):
    """Bilinear sample of the flap height at (x, y); NaN outside the patch."""
    x = np.asarray(x, float); y = np.asarray(y, float)
    fx = (x - xs[0]) / (xs[-1] - xs[0]) * (NX - 1)
    fy = (y - ys[0]) / (ys[-1] - ys[0]) * (NY - 1)
    inside = (fx >= -1e-9) & (fx <= NX - 1 + 1e-9) & (fy >= -1e-9) & (fy <= NY - 1 + 1e-9)
    i = np.clip(np.floor(fx).astype(int), 0, NX - 2)
    j = np.clip(np.floor(fy).astype(int), 0, NY - 2)
    tx = np.clip(fx - i, 0, 1); ty = np.clip(fy - j, 0, 1)
    z = ((1 - tx) * (1 - ty) * Z[i, j] + tx * (1 - ty) * Z[i + 1, j] +
         (1 - tx) * ty * Z[i, j + 1] + tx * ty * Z[i + 1, j + 1])
    return z, inside


def flap_height(P, x, y):
    xs, ys, Z = grid(P)
    z, inside = _bilinear(xs, ys, Z, x, y)
    return z, inside


def separation_mask(P, pos, need=4.0):
    z, _ = flap_height(P, pos[:, 0], pos[:, 1])
    clr = z - pos[:, 2]
    return clr >= need, clr


def occluded_heightfield(C, dirs, dist, P, nstep=None, self_xy=None, self_r=9.0):
    """Occlusion by a thin sheet, with optional exclusion of the target's own patch.

    The flap is a membrane over an open cave, so a ray below the membrane is in
    the cave and is not occluded; only a sign crossing of h = z_ray - z_sheet
    counts (the earlier "below the surface" test marked the whole cave solid).

    In v5.1 the ROI is a bed-side marker for BOTH kappa values, so the flap is
    always the occluder and no self-exclusion disk is applied.  The sample
    range must include s=1.0: stopping at s=0.985 let a bed point lying 0.6 mm
    under a closed flap appear fully visible, which is what produced the old
    "kappa=1, L=0, exposure=100%" artefact.
    """
    xs, ys, Z = grid(P)
    C = np.asarray(C, float)
    dirs = np.asarray(dirs, float)
    dist = np.asarray(dist, float)
    if nstep is None:
        nstep = int(np.clip(np.ceil(np.max(dist)) / 0.5, 32, 220))
    s = np.linspace(0.002, 1.0, nstep)[None, :]
    pts = C[None, None, :] + s[:, :, None] * dist[:, None, None] * dirs[:, None, :]
    zf, inside = _bilinear(xs, ys, Z, pts[:, :, 0], pts[:, :, 1])
    h = pts[:, :, 2] - zf
    valid = inside & np.isfinite(h)
    cross = (valid[:, :-1] & valid[:, 1:] &
             (np.sign(h[:, :-1]) != np.sign(h[:, 1:])))
    if self_xy is not None:
        sx, sy = float(self_xy[0]), float(self_xy[1])
        pm = pts[:, :-1, :]
        d2 = (pm[:, :, 0] - sx) ** 2 + (pm[:, :, 1] - sy) ** 2
        cross = cross & (d2 > float(self_r) ** 2)
    return cross.any(1)


class RigidScope:
    def __init__(self, port, delta=30.0, fov_half=FOV_HALF,
                 shaft_min=60.0, shaft_max=300.0):
        self.port = np.asarray(port, float)
        self.delta = float(delta)
        self.fov_half = float(fov_half)
        self.shaft_min = float(shaft_min)
        self.shaft_max = float(shaft_max)

    def shaft(self, C):
        return unit(np.asarray(C, float) - self.port)

    def axis(self, C, roll_deg):
        return roll_axis(self.shaft(C), self.delta, roll_deg)

    def look_down_ok(self, C, roll_deg):
        return self.axis(C, roll_deg)[2] < -1e-6

    def geometry(self, C, roll_deg):
        u = self.shaft(C); n = self.axis(C, roll_deg)
        return dict(port=self.port.copy(), tip=np.asarray(C, float).copy(),
                    shaft=u, axis=n, shaft_len=float(np.linalg.norm(np.asarray(C, float) - self.port)),
                    delta=self.delta, roll=float(roll_deg))


def down_ref(u):
    """In-plane direction that maximises downward tilt for a given shaft.

    A bevel rotation of zero must not mean ``+x`` or ``+y``; those conventions
    silently let a 30/70 deg scope look *upward* by rolling the cone around.
    The physical zero is the in-plane component of world ``-z``: a bevel whose
    window faces down.  When the shaft is nearly vertical the in-plane down
    direction is ill-conditioned, so we use a deterministic perpendicular.
    """
    u = unit(u)
    d = np.array([0.0, 0.0, -1.0]) - (np.array([0.0, 0.0, -1.0]) @ u) * u
    if np.linalg.norm(d) < 1e-8:
        a = np.array([0.0, 1.0, 0.0]) if abs(u[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
        d = np.cross(u, a)
    return unit(d)


def roll_axis(u, delta_deg, roll_deg, ref=None):
    """Optical axis of a rigid bevel scope, zero-roll facing down.

    A 0 deg laparoscope looks along the forward shaft (port->tip).  A bevel of
    delta=30/70 deg is a fixed rotation away from the shaft.  Its sign is NOT
    free: a 30 deg laparoscope is manufactured to look 30 deg off the shaft,
    and the clinically usable direction is the downward one.  We therefore
    define

        axis(r) = cos(delta) u + sin(delta) e(r),      e(0) = down_ref(u)

    so at r=0 the line of sight is tilted *below* the shaft, and
    ``n_z = cos(delta) u_z + sin(delta) e_z(0) < u_z`` for every downward
    shaft.  Positive/negative roll then sweeps the bevel sideways (and, at
    large |r|, back toward the shaft), but a pose is only admissible if it
    retains the downward bevel, ``n_z < u_z``.  This is the convention the
    report's figures and search gates use; v5.0 previously used ``+x`` as the
    zero-roll direction, which made a 30 deg scope look *up* relative to its
    shaft in the coupled case.
    """
    u = unit(u)
    d = np.deg2rad(delta_deg); r = np.deg2rad(roll_deg)
    e0 = down_ref(u) if ref is None else unit(np.asarray(ref, float) -
                                             (np.asarray(ref, float) @ u) * u)
    # perpendicular in-plane basis: e(r) = cos(r) e0 + sin(r) (u x e0)
    e = np.cos(r) * e0 + np.sin(r) * np.cross(u, e0)
    return unit(np.cos(d) * u + np.sin(d) * e)


def downward_gap(u, delta_deg, roll_deg):
    """n_z - u_z: negative means the bevel looks below the shaft."""
    u = unit(u)
    return float(roll_axis(u, delta_deg, roll_deg)[2] - u[2])


def is_downward_bevel(u, delta_deg, roll_deg=None, margin_deg=1.0):
    """True when the bevel is tilted downward relative to the shaft.

    For delta=0 the optical axis is the shaft, so there is no bevel to tilt;
    the shaft itself must still descend into the abdomen.  Requiring
    ``n_z < u_z - sin(margin)`` would reject every 0 deg scope, so delta=0 is
    checked with the shaft-descends test instead.
    """
    u = unit(u)
    if abs(delta_deg) <= 1e-9:
        return bool(u[2] < -1e-6)
    rr = 0.0 if roll_deg is None else float(roll_deg)
    return bool(downward_gap(u, delta_deg, rr) < -np.sin(np.deg2rad(margin_deg)))


def roll_for_downward(u, delta_deg, target=None):
    """Rolls for which the bevel is tilted below its shaft.

    With the new zero-roll convention,

        axis(r) = cos(d) u + sin(d) [cos(r) e0 + sin(r) (u x e0)]

    and with e0 the in-plane downward direction, g(r) = axis_z - u_z is
    maximal negative at r=0 and grows as the bevel is rolled sideways/upward.
    We return the arc g(r) < -sin(margin) on a deterministic scan; this is
    used by diagnostics and by the roll study, never as a hidden search
    shortcut.  A 0 deg scope has no bevel: it is admissible only when the
    shaft itself descends.
    """
    u = unit(u)
    if delta_deg <= 1e-9:
        return [0.0] if u[2] < -1e-6 else []
    rolls = np.linspace(-180.0, 180.0, 721)
    ok = [float(rr) for rr in rolls if is_downward_bevel(u, delta_deg, rr)]
    if target is not None and ok:
        dir_t = unit(np.asarray(target, float) - np.asarray(u, float))
        ok = sorted(ok, key=lambda r: -float(roll_axis(u, delta_deg, r) @ dir_t))
    return ok


def upright_roll(u, delta_deg, n_scan=721):
    """Mechanical roll whose residual horizon tilt is smallest.

    The camera is rigidly mounted on the scope.  For delta=0 the optical axis
    is roll-invariant, and with the upright image frame of ``metrics_v5`` the
    residual is exactly zero at roll=0; returning 0 is therefore the physical
    branch, not a degenerate one.  For a bevelled scope the axis itself moves
    with roll, so scan only the *downward* arc and minimise the actual signed
    in-plane residual (not a proxy dot product, which previously selected the
    150-180 deg upside-down branch).
    """
    import metrics_v5 as m
    u = unit(u)
    if delta_deg <= 1e-9:
        return 0.0
    best = None
    for rr in np.linspace(-180.0, 180.0, n_scan):
        ax = roll_axis(u, delta_deg, rr)
        if not is_downward_bevel(u, delta_deg, rr):
            continue
        phi = abs(float(m.inplane_roll(ax, rr, camera_roll=rr)))
        # prefer the least tilt; break ties by the smallest mechanical roll
        key = (phi, abs(rr))
        if best is None or key < best[0]:
            best = (key, rr)
    return 0.0 if best is None else float(best[1])


def target_patch(dx=0.0, dy=0.0, P=None, lam=1.0, half=6.5, grid_n=7,
                 standoff=3.0):
    """ROI boundary conditions: rigid deep bed (kappa=0) vs. elastic bed (kappa=1).

    kappa=0 : deep fixed bed.  The marker is pinned to the Calot bed at
              z=ZFLOOR and translated in-plane by the requested (dx,dy).
    kappa=1 : weakly fascia-coupled bed.  The bed point is connected to the
              local flap material point by a linear spring.  For a uniform
              elastic foundation the equilibrium displacement is

                  u_bed = lambda (q_flap - x_rest),
                  lambda = k_fascia / (k_bed + k_fascia),

              with k_fascia/k_bed = 1/3 (lambda=0.25).  The marker therefore
              rises, translates and tilts with the pull, but its normal is the
              normal of the *bed surface* (upward-facing), not the underside
              normal of a folded sheet.  z is free; no coordinate is locked and
              no arbitrary 45% discount is applied.

    Only kappa in {0,1} is accepted: an interpolated scalar would blur two
    different boundary conditions and would not be a force balance.  The
    elastic case already contains its own physically derived fraction.
    """
    lam = float(lam)
    if abs(lam) > 1e-12 and abs(lam - 1.0) > 1e-12:
        raise ValueError("v5 evidence uses kappa in {0,1}; got %r" % lam)
    near = ROI0 + np.array([dx, dy, 0.0])
    n_bed = np.array([0.0, 0.0, 1.0])
    if P is None or lam <= 0.0:
        t, n = near.copy(), n_bed
    else:
        mat = material_frame(P, near)
        q_flap, _ = mat.apply(near)
        # Bed map B(x) = x + lambda (S(x)-x), where S is the local flap
        # material map.  Its tangents give the bed normal, so tilt emerges
        # from the same stiffness ratio as the displacement.
        ex = np.array([1.0, 0.0, 0.0])
        ey = np.array([0.0, 1.0, 0.0])
        tx = (1.0 - BED_LAMBDA) * ex + BED_LAMBDA * (mat.di / max(mat.a0, 1e-9))
        ty = (1.0 - BED_LAMBDA) * ey + BED_LAMBDA * (mat.dj / max(mat.b0, 1e-9))
        n = unit(np.cross(tx, ty))
        if n[2] < 0:
            n = -n
        t = near + BED_LAMBDA * (q_flap - near)
    a = np.array([1.0, 0.0, 0.0])
    u = unit(a - (a @ n) * n)
    v = np.cross(n, u)
    g = np.linspace(-half, half, int(grid_n))
    gx, gy = np.meshgrid(g, g)
    pos = t + gx.ravel()[:, None] * u + gy.ravel()[:, None] * v
    nrm = np.tile(n, (len(pos), 1))
    return pos, nrm, t, n


def _closest_material_point(P, near):
    """Point on the current sheet carrying the rest-space material ``near``."""
    Q = np.asarray(P, float).reshape(NX, NY, 3)
    i = int(round(near[0] / LX * (NX - 1)))
    j = int(round((near[1] + HY) / (2.0 * HY) * (NY - 1)))
    i = int(np.clip(i, 0, NX - 1)); j = int(np.clip(j, 0, NY - 1))
    return Q[i, j].copy()


class material_frame:
    """Affine (position + normal) map of the flap around a rest-space ROI point.

    Uses the 3x3 neighbourhood around the ROI in rest space, so the map is a
    genuine local material frame: it carries translation, in-plane strain and
    the local surface tilt produced by the pull.
    """

    def __init__(self, P, near):
        Q = np.asarray(P, float).reshape(NX, NY, 3)
        d2 = ((Q[:, :, 0] - near[0]) ** 2 + (Q[:, :, 1] - near[1]) ** 2)
        i, j = np.unravel_index(int(np.argmin(d2)), (NX, NY))
        i = int(np.clip(i, 1, NX - 2)); j = int(np.clip(j, 1, NY - 2))
        self.Q = Q; self.i = i; self.j = j
        di = Q[min(i + 2, NX - 1), j] - Q[max(i - 2, 0), j]
        dj = Q[i, min(j + 2, NY - 1)] - Q[i, max(j - 2, 0)]
        self.a0 = float(np.linalg.norm(_rest_point(min(i + 2, NX - 1), j)
                                       - _rest_point(max(i - 2, 0), j)))
        self.b0 = float(np.linalg.norm(_rest_point(i, min(j + 2, NY - 1))
                                       - _rest_point(i, max(j - 2, 0))))
        n = unit(np.cross(di, dj))
        if n[2] < 0:
            n = -n
        self.di = di; self.dj = dj; self.n = n
        self.e1 = unit(di)
        self.e2 = unit(dj - (dj @ self.e1) * self.e1)
        self.rest = _rest_point(i, j)

    def apply(self, x):
        """Map a rest-space point through the deformed material frame.

        S(x) = x_deformed_origin + (a/a0)*di + (b/b0)*dj  with (a,b) the
        rest-space coordinates along the local edges and (a0,b0) the rest edge
        lengths.  At zero deformation S(x)=x, so the spring fixed point is the
        identity -- this is what the first draft got wrong.
        """
        dloc = np.asarray(x, float) - self.rest
        a = float(dloc @ self.e1); b = float(dloc @ self.e2)
        a0 = max(self.a0, 1e-6); b0 = max(self.b0, 1e-6)
        return self.Q[self.i, self.j] + (a / a0) * self.di + (b / b0) * self.dj, self.n


def dirs_within(vhat, half_deg, n_polar=8, n_az=24):
    a = np.array([0.0, 0.0, 1.0]) if abs(vhat[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = unit(np.cross(vhat, a)); e2 = np.cross(vhat, e1)
    out = [np.asarray(vhat, float).copy()]
    for pol in np.linspace(half_deg / n_polar, half_deg, n_polar):
        for az in np.linspace(0, 360, n_az, endpoint=False):
            out.append(unit(np.cos(np.deg2rad(pol)) * vhat +
                            np.sin(np.deg2rad(pol)) *
                            (np.cos(np.deg2rad(az)) * e1 + np.sin(np.deg2rad(az)) * e2)))
    return out


def tip_for_dir(port, t, d, delta):
    """Tip position on the delta-cone: optical axis from tip is d, shaft is P->C."""
    port = np.asarray(port, float); t = np.asarray(t, float)
    d = unit(d)
    v = t - port
    a = float(d @ v); b = float(v @ v)
    if delta <= 1e-9:
        if b - a * a > 1e-6:
            return None
        return t - 50.0 * d
    disc = b - a * a
    if disc < 0:
        return None
    r = a - (np.cos(np.deg2rad(delta)) / np.sin(np.deg2rad(delta))) * np.sqrt(disc)
    if r <= 5.0:
        return None
    return t - r * d



def _down_arc_limits(u, delta_deg, margin_deg=1.0):
    """Analytic limits of the admissible roll arc, or None.

    On the cone, g(r) = axis_z - u_z = A cos(r) + B sin(r) + C with
    A = sin(d) e0_z, B = sin(d) (u x e0)_z, C = cos(d) u_z - u_z.
    The downward condition is g(r) < -sin(margin).  Returning the arc bounds
    avoids a 721-point brute-force scan inside every pose evaluation.
    """
    u = unit(u); d = np.deg2rad(delta_deg)
    if delta_deg <= 1e-9:
        return None
    e0 = down_ref(u); q = np.cross(u, e0)
    A = np.sin(d) * e0[2]
    B = np.sin(d) * q[2]
    C = np.cos(d) * u[2] - u[2]
    R = np.hypot(A, B)
    if R < 1e-12:
        return None
    phi = np.arctan2(B, A)
    rhs = (-np.sin(np.deg2rad(margin_deg)) - C) / R
    if rhs <= -1.0:
        return None
    if rhs >= 1.0:
        lo = -np.pi
    else:
        lo = np.arccos(np.clip(rhs, -1.0, 1.0))
    # admissible: phi + r in (lo, 2*pi-lo)
    a0 = (phi + lo + np.pi) % (2 * np.pi) - np.pi
    a1 = (phi + 2 * np.pi - lo + np.pi) % (2 * np.pi) - np.pi
    return float(np.rad2deg(a0)), float(np.rad2deg(a1))


def best_roll(u, delta_deg, C, target=None):
    """Roll that aims the bevel at the target while keeping it downward.

    Closed form on the bevel cone: project the target direction into the plane
    perpendicular to the shaft and read its azimuth in the (e0, u x e0) basis.
    The result is then clamped/projected into the analytic downward arc.  This
    replaces a 721-point scan that ran inside every pose evaluation and made
    the full grid >100x slower.
    """
    u = unit(u)
    if delta_deg <= 1e-9:
        return 0.0
    e0 = down_ref(u); qv = np.cross(u, e0)
    if target is None:
        lim = _down_arc_limits(u, delta_deg)
        return 0.0 if lim is None else _nearest_in_arc(0.0, lim)
    dir_t = unit(np.asarray(target, float) - np.asarray(C, float))
    inplane = dir_t - (dir_t @ u) * u
    if np.linalg.norm(inplane) < 1e-9:
        return 0.0
    r = float(np.degrees(np.arctan2(inplane @ qv, inplane @ e0)))
    r = ((r + 180.0) % 360.0) - 180.0
    lim = _down_arc_limits(u, delta_deg)
    if lim is None:
        return 0.0
    return _nearest_in_arc(r, lim)


def _circ_dist(a, b):
    return abs(((a - b + 180.0) % 360.0) - 180.0)


def _nearest_in_arc(r, lim):
    """Clamp an angle to the (possibly wrapped) admissible arc."""
    lo, hi = lim
    # arc from lo to hi increasing in angle (may wrap through +/-180)
    span = (hi - lo) % 360.0
    rel = (r - lo) % 360.0
    if span >= 359.999 or rel <= span:
        return float(((r + 180.0) % 360.0) - 180.0)
    d0 = _circ_dist(r, lo); d1 = _circ_dist(r, hi)
    return float(lo if d0 <= d1 else hi)


def best_upright_down_roll(u, delta_deg):
    """Compatibility alias used by the roll study (mechanical upright branch)."""
    return upright_roll(u, delta_deg)


def _pose_ok(P, port, delta, C, r, target, pos, nrm, require_hard, down_only,
             beta_range, derotate, kappa=0.0):
    """Evaluate one candidate and return (key, record) or None."""
    import metrics_v5 as m
    if not (0.0 <= C[2] <= 85.0):
        return None
    u = unit(C - port)
    beta = float(np.degrees(np.arcsin(abs(u[2]))))
    if beta_range is not None and not (beta_range[0] - 1e-9 <= beta <= beta_range[1] + 1e-9):
        return None
    ax = roll_axis(u, delta, r)
    if down_only and not is_downward_bevel(u, delta, r):
        return None
    if np.linalg.norm(C - target) < 35.0:
        return None
    cl = m.clearance_along_shaft(P, C, port, r_tissue=3.0)
    if cl <= 0.0:
        return None
    e = m.evaluate(P, C, port, delta, r, pos, nrm, kappa=kappa, derotate=derotate)
    if not np.isfinite(e["depth"]) or not (35.0 <= e["depth"] <= 130.0):
        return None
    if e.get("inc_ok_frac", 0.0) < m.MIN_INC_FRAC:
        return None
    if require_hard and not e.get("usable_hard", False):
        return None
    key = (e["V"], e["usable"], -abs(e.get("res_center", 1.0)),
           e["ctr"], -abs(e["beta"] - 28.0))
    return key, dict(e, u=u, s=float(np.linalg.norm(C - port)), roll=float(r),
                     clearance=float(cl),
                     bevel_down_gap=float(ax[2] - u[2]),
                     bevel_down=bool(is_downward_bevel(u, delta, r)))


def _pose_ok(P, port, delta, C, r, target, pos, nrm, require_hard, down_only,
             beta_range, derotate, kappa=0.0):
    """Evaluate one candidate and return (key, record) or None."""
    import metrics_v5 as m
    if not (0.0 <= C[2] <= 85.0):
        return None
    u = unit(C - port)
    beta = float(np.degrees(np.arcsin(abs(u[2]))))
    if beta_range is not None and not (beta_range[0] - 1e-9 <= beta <= beta_range[1] + 1e-9):
        return None
    ax = roll_axis(u, delta, r)
    if down_only and ax[2] >= -1e-6:
        return None
    if np.linalg.norm(C - target) < 35.0:
        return None
    cl = m.clearance_along_shaft(P, C, port, r_tissue=3.0)
    if cl <= 0.0:
        return None
    e = m.evaluate(P, C, port, delta, r, pos, nrm, kappa=kappa, derotate=derotate)
    if not np.isfinite(e["depth"]) or not (35.0 <= e["depth"] <= 130.0):
        return None
    if e.get("inc_ok_frac", 0.0) < m.MIN_INC_FRAC:
        return None
    if require_hard and not e.get("usable_hard", False):
        return None
    key = (e["V"], e["usable"], -abs(e.get("res_center", 1.0)),
           e["ctr"], -abs(e["beta"] - 28.0))
    return key, dict(e, u=u, s=float(np.linalg.norm(C - port)), roll=float(r),
                     clearance=float(cl))


def _search_dirs(nominal_u, polar_max, n_polar, n_az):
    a = np.array([0.0, 0.0, 1.0]) if abs(nominal_u[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = unit(np.cross(nominal_u, a)); e2 = np.cross(nominal_u, e1)
    dirs = [nominal_u]
    for pol in np.linspace(polar_max / n_polar, polar_max, n_polar):
        for az in np.linspace(0, 360, n_az, endpoint=False):
            dirs.append(unit(np.cos(np.deg2rad(pol)) * nominal_u +
                             np.sin(np.deg2rad(pol)) *
                             (np.cos(np.deg2rad(az)) * e1 + np.sin(np.deg2rad(az)) * e2)))
    return dirs


def search_pose(P, port, delta, pos, nrm, target, nominal_u, s_range=(50, 170),
                polar_max=32.0, n_polar=8, n_az=20, n_s=25, down_only=True,
                beta_range=(20.0, 35.0), derotate=True, require_hard=False,
                refine=2, kappa=0.0):
    """4-DoF rigid-scope search: shaft direction (2) + insertion (1) + roll (1).

    The shaft must pass through the trocar, so a pose is u (unit, port->tip),
    s (insertion) and roll.  The bevel roll is set analytically to aim the
    delta-cone at the target.  This is the search that a real 30/70 deg scope
    needs; sampling only along the port-target line would force the bevel to
    look away from the bed.
    """
    """4-DoF rigid-scope search: shaft direction (2) + insertion (1) + roll (1).

    Coarse spherical sampling is followed by local refinement.  A coarse
    grid can miss a narrow admissible arc (this happened for U_left + 0 deg),
    and reporting "no admissible pose" then becomes a numerical artefact
    rather than a physical result.
    """
    nominal_u = unit(nominal_u)
    best = None
    for u in _search_dirs(nominal_u, polar_max, n_polar, n_az):
        for s_ins in np.linspace(s_range[0], s_range[1], n_s):
            C = port + s_ins * u
            r = upright_roll(u, delta) if delta <= 1e-9 else best_roll(u, delta, C, target)
            got = _pose_ok(P, port, delta, C, r, target, pos, nrm, require_hard,
                           down_only, beta_range, derotate, kappa=kappa)
            if got is not None and (best is None or got[0] > best[0]):
                best = got
    if best is None and refine > 0:
        # Fallback when the coarse spherical grid misses a narrow admissible
        # arc (a real failure mode: U_left + 0 deg was missed entirely at a
        # 5 deg polar step).  A deterministic low-discrepancy scan over the
        # same 3-DoF direction/insertion space is cheap enough (a few thousand
        # candidates) and only runs when the coarse pass found nothing.
        def _halton(n, base):
            out = np.zeros(n)
            for i in range(n):
                f = 1.0; r = 0.0; k = i + 1
                while k > 0:
                    f /= base
                    r += f * (k % base)
                    k //= base
                out[i] = r
            return out
        n_pert = 6000
        h1 = _halton(n_pert, 2); h2 = _halton(n_pert, 3); h3 = _halton(n_pert, 5)
        a = np.array([0.0, 0.0, 1.0]) if abs(nominal_u[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        e1 = unit(np.cross(nominal_u, a)); e2 = np.cross(nominal_u, e1)
        for k in range(n_pert):
            pol = float(h1[k] * polar_max)
            az = float(h2[k] * 360.0)
            s_ins = float(s_range[0] + h3[k] * (s_range[1] - s_range[0]))
            u = unit(np.cos(np.deg2rad(pol)) * nominal_u +
                     np.sin(np.deg2rad(pol)) *
                     (np.cos(np.deg2rad(az)) * e1 + np.sin(np.deg2rad(az)) * e2))
            C = port + s_ins * u
            r = upright_roll(u, delta) if delta <= 1e-9 else best_roll(u, delta, C, target)
            got = _pose_ok(P, port, delta, C, r, target, pos, nrm, require_hard,
                           down_only, beta_range, derotate, kappa=kappa)
            if got is not None and (best is None or got[0] > best[0]):
                best = got
    if best is not None and refine > 0:
        got = best
        for _ in range(int(refine)):
            rec = got[1]
            C0 = np.asarray(rec["tip"], float)
            u0loc = np.asarray(rec["u"], float)
            s0 = float(rec["s"])
            beta0 = float(np.degrees(np.arcsin(abs(u0loc[2]))))
            az0 = float(np.degrees(np.arctan2(u0loc[1], u0loc[0])))
            for du in (0.25, 0.5):
                near = _search_dirs(u0loc, du, 2, 8)
                for u in near:
                    for s_ins in np.linspace(max(s_range[0], s0 - 12.0),
                                             min(s_range[1], s0 + 12.0), 9):
                        C = port + s_ins * u
                        r = upright_roll(u, delta) if delta <= 1e-9 else best_roll(u, delta, C, target)
                        got2 = _pose_ok(P, port, delta, C, r, target, pos, nrm,
                                        require_hard, down_only, beta_range, derotate,
                                        kappa=kappa)
                        if got2 is not None and got2[0] > got[0]:
                            got = got2
        best = got
    return None if best is None else best[1]
