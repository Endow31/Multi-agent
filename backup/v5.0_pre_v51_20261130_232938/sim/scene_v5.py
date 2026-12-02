# -*- coding: utf-8 -*-
"""V5 single source of truth: clinically-shaped rigid laparoscope + elastic ROI coupling.

What changed from v4 (and why)
------------------------------
1. PORT / SHAFT GEOMETRY.  v4's only usable port was P_high=(85,-20,90), i.e. the
   shaft came down at beta=68.5 deg -- almost vertical -- so a 30 deg bevel had to
   be rolled *upward* (+z) to see the horizon.  Real laparoscopic cholecystectomy
   approaches the Calot triangle obliquely from the umbilicus at beta ~ 20-35 deg.
   V5 defines ports by their clinical access direction and REQUIRES the bevel to
   look DOWNWARD (optical axis z-component < 0).  The bevel roll is then a
   gradient-descent variable, not something we pick to make the picture work.

2. ROI COUPLING.  v4 moved the target by an arbitrary 45% of the flap motion and
   hard-locked z.  V5 uses two *explicit and kinematically separate* boundary
   conditions, plus a physical interpolation between them:
       kappa=0 : deep fixed bed.  The marker is in the Calot bed, normal +z;
                 its lateral position is set by the surgical field, z is free.
       kappa=1 : surface-attached marker.  The marker is a material point of the
                 retracted sheet.  Its position AND normal come from the local
                 material frame of the flap; it rises, translates and tilts
                 naturally with the pull, with no 45% discount and no locked z.
   The earlier draft tried to interpolate position and normal between these two
   with one scalar; that is not a force balance and was removed.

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

    For a surface-attached ROI (kappa=1), the membrane at the target is the
    target itself, not an occluder.  ``self_xy`` / ``self_r`` mask out crossings
    that occur within a disk around the target's (x,y), so a marker point on
    the sheet does not occlude itself.
    """
    xs, ys, Z = grid(P)
    C = np.asarray(C, float)
    dirs = np.asarray(dirs, float)
    dist = np.asarray(dist, float)
    if nstep is None:
        nstep = int(np.clip(np.ceil(np.max(dist)) / 0.5, 32, 220))
    s = np.linspace(0.015, 0.985, nstep)[None, :]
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


def roll_axis(u, delta_deg, roll_deg, ref=None):
    """Optical axis of a rigid bevel scope (clinical bevel convention).

    A 0 deg laparoscope looks along the forward shaft (port->tip).  A bevel of
    delta=30/70 deg cuts the window so the line of sight is tilted by delta
    *away from* the forward shaft, and spinning the scope about the shaft
    (roll) sweeps that tilted view around a cone.  This is the model a surgeon
    uses: rotate the 30 deg scope to look around the operative field.

        axis = cos(delta) u + sin(delta) e(roll),   e perpendicular to u

    (The sign of the tilt does not matter for the cone; roll selects it.)
    """
    u = unit(u)
    ref = np.array([1.0, 0.0, 0.0]) if ref is None else np.asarray(ref, float)
    w = ref - (ref @ u) * u
    if np.linalg.norm(w) < 1e-8:
        a = np.array([0.0, 0.0, 1.0]) if abs(u[2]) < 0.9 else np.array([0.0, 1.0, 0.0])
        w = np.cross(u, a)
    w = unit(w)
    d = np.deg2rad(delta_deg); r = np.deg2rad(roll_deg)
    b0 = np.cos(d) * u + np.sin(d) * w
    c, sn = np.cos(r), np.sin(r)
    b = b0 * c + np.cross(u, b0) * sn + u * (u @ b0) * (1 - c)
    return unit(b)


def roll_for_downward(u, delta_deg, target=None):
    """Rolls for which the bevel optical axis points downward (analytic arc).

    axis_z(r) = cos(delta) u_z + sin(delta)(w_z cos r + v_z sin r)
              = base + A cos(r - phi).
    The downward set {axis_z < 0} is the arc where cos(r-phi) < -base/A.
    For delta=0 it is the single roll 0 when the shaft itself points down.
    """
    u = unit(u)
    d = np.deg2rad(delta_deg)
    if delta_deg <= 1e-9:
        return [0.0] if u[2] < -1e-6 else []
    ref = np.array([1.0, 0.0, 0.0])
    w = ref - (ref @ u) * u
    if np.linalg.norm(w) < 1e-8:
        w = np.cross(u, np.array([0.0, 0.0, 1.0]))
    w = unit(w); v = np.cross(u, w)
    base = np.cos(d) * u[2]
    amp = np.sin(d) * np.hypot(w[2], v[2])
    if amp < 1e-12:
        return [0.0] if base < -1e-9 else []
    q = -base / amp
    phi = np.arctan2(v[2], w[2])
    if q <= -1.0:
        return []
    if q >= 1.0:
        lo, hi = phi + np.pi, phi + 3 * np.pi
    else:
        half = np.arccos(q)
        lo, hi = phi + np.pi - half, phi + np.pi + half
    rolls = np.rad2deg(np.linspace(lo, hi, 73))
    rolls = ((rolls + 180.0) % 360.0) - 180.0
    rolls = np.unique(np.round(rolls, 6))
    if target is not None:
        dir_t = unit(np.asarray(target, float) - np.asarray(u, float) * 0.0)
        rolls = sorted(rolls, key=lambda r: -float(roll_axis(u, delta_deg, r) @ dir_t))
    return [float(r) for r in rolls]



def upright_roll(u, delta_deg, n_scan=721):
    """Roll that makes the image horizon as level as possible.

    delta=0: the optical axis is independent of roll, so the horizon-upright
    roll is closed form (rotate the zero-roll image frame about the optical
    axis until its up-vector is the projected world +z; that angle is zero by
    construction).  delta>0: the axis itself moves with roll; scan the downward
    arc and return the best compromise, which is then reported honestly as a
    residual rather than assumed away.
    """
    u = unit(u); d = np.deg2rad(delta_deg)
    if delta_deg <= 1e-9:
        # A 0-deg scope's optical axis does not depend on roll.  The canonical
        # horizon-upright branch is roll=0; returning the opposite branch
        # (180 deg) is degenerate and would manufacture a 180-deg horizon flip.
        return 0.0
    ref = np.array([1.0, 0.0, 0.0])
    w = ref - (ref @ u) * u
    if np.linalg.norm(w) < 1e-8:
        w = np.cross(u, np.array([0.0, 0.0, 1.0]))
    w = unit(w); v = np.cross(u, w)
    best = None
    for rr in np.linspace(-180.0, 180.0, n_scan):
        ax = roll_axis(u, delta_deg, rr)
        if ax[2] >= -1e-6:
            continue
        up = np.array([0.0, 0.0, 1.0]) - ax[2] * ax
        if np.linalg.norm(up) < 1e-9:
            up = w
        up = unit(up)
        cam_up = -np.sin(np.deg2rad(rr)) * w + np.cos(np.deg2rad(rr)) * v
        val = float(up @ cam_up)
        if best is None or val > best[0]:
            best = (val, rr)
    return 0.0 if best is None else float(best[1])

def target_patch(dx=0.0, dy=0.0, P=None, lam=1.0, half=6.5, grid_n=7,
                 standoff=3.0):
    """Two boundary conditions for the ROI (kappa = 0 / 1).

    kappa is kept as a diagnostic 0/1 boundary-condition switch, not a
    discount factor.  Callers must pass exactly 0 or 1 for v5 evidence.

    kappa=0 : deep fixed bed.  Normal +z, target translates in-plane by the
              surgeon's requested (dx,dy), z not pinned.
    kappa=1 : surface-attached marker.  The ROI is a material point of the
              retracted sheet; it inherits the sheet's translation and normal,
              and is lifted off the sheet by a small standoff so it is a
              visible plaque on the surface rather than a point buried in the
              membrane.  No 45%% discount and no locked z: a marker on a steep
              sheet is kept as a genuine failure boundary condition.
    Any other kappa is rejected: a linear blend of two boundary conditions is a
    modelling shortcut, not a force balance, and must not be reported as one.
    """
    lam = float(lam)
    if abs(lam) > 1e-12 and abs(lam - 1.0) > 1e-12:
        raise ValueError("v5 evidence uses kappa in {0,1}; got %r" % lam)
    near = ROI0 + np.array([dx, dy, 0.0])
    t_bed = near.copy()
    n_bed = np.array([0.0, 0.0, 1.0])
    if P is None or lam <= 0.0:
        t, n = t_bed, n_bed
    else:
        # The material point is selected in REST space at the requested (dx,dy);
        # otherwise every lateral target shift would silently collapse onto the
        # same central marker on the flap.
        mat = material_frame(P, near)
        # The lumen-facing side of the lifted sheet is its underside.  When
        # the free edge at high x rises, the top face turns towards -x (away
        # from a scope on the +x side) while the underside turns towards the
        # scope.  That underside is the surface a surgeon actually inspects.
        n_srf = -mat.n
        t = _closest_material_point(P, near) + float(standoff) * n_srf
        n = n_srf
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



def best_roll(u, delta_deg, C, target=None):
    """Roll that points the delta-cone axis as close as possible at target.

    For delta>0 this is the target-seeking roll.  If ``target`` is None we
    return the horizon-upright roll instead, i.e. the roll whose image up
    vector best matches the projection of world +z.  (v4 searched roll to make
    a steep port "work"; v5 keeps the roll as a real 4th DoF and can choose the
    upright branch because a 20-35 deg flat entry can look down naturally.)
    """
    u = unit(u)
    ref = np.array([1.0, 0.0, 0.0])
    w = ref - (ref @ u) * u
    if np.linalg.norm(w) < 1e-8:
        w = np.cross(u, np.array([0.0, 0.0, 1.0]))
    w = unit(w); v = np.cross(u, w)
    d = np.deg2rad(delta_deg)
    if target is None:
        # axis(r) = cos(d) u + sin(d)(w cos r + v sin r); choose r so the
        # projected world-up is closest to the resulting image-up.  For a
        # shallow flat-entry scope this is the natural "horizon level" roll.
        # Tie-breaking uses the smallest |r| so the 0/180 twin is not chosen.
        b0 = np.cos(d) * u + np.sin(d) * w
        # image up for roll r is approximately the component of world up
        # perpendicular to axis; searching the analytic cone is cheap and exact.
        best = None
        for rr in np.linspace(-180.0, 180.0, 721):
            ax = roll_axis(u, delta_deg, rr)
            up = np.array([0.0, 0.0, 1.0]) - ax[2] * ax
            if np.linalg.norm(up) < 1e-9:
                up = b0
            up = unit(up)
            val = float(up @ (np.cos(np.deg2rad(rr)) * w + np.sin(np.deg2rad(rr)) * v))
            if best is None or val > best[0] + 1e-12:
                best = (val, rr)
            elif abs(val - best[0]) <= 1e-12 and abs(rr) < abs(best[1]):
                best = (val, rr)
        return float(best[1])
    q = np.asarray(target, float) - np.asarray(C, float)
    q = q - (q @ u) * u
    if np.linalg.norm(q) < 1e-8:
        return 0.0
    q = unit(q)
    r = np.rad2deg(np.arctan2(q @ v, q @ w))
    return float(((r + 180.0) % 360.0) - 180.0)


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
