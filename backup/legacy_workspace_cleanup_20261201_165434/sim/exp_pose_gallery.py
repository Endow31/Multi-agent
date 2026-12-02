# -*- coding: utf-8 -*-
"""Pose-gallery / retraction-lever / joint-scope numbers.

All quantities are recomputed from feasibility_sim.py (laparoscopic CVS model)
or from the analytic spherical-condyle model (joint-scope illustration).
Nothing here is hand-typed: every number quoted in the text or drawn in
figS2-S4 comes out of this file.
"""
import importlib.util, json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(HERE, "results")

# reuse the drawing/geometry library (everything before the first figure)
_src = open(os.path.join(HERE, "make_fig_pose.py"), encoding="utf-8").read()
_head = _src[:_src.index("MA = evaluate(")]
_ns = {"__file__": os.path.join(HERE, "make_fig_pose.py"), "__name__": "pose_lib"}
exec(compile(_head, "pose_lib", "exec"), _ns)
m = _ns["m"]
ROI0 = _ns["ROI0"]
P16, P32 = _ns["P16"], _ns["P32"]
C_NOM = _ns["C_NOM"]
AIM_NOM = _ns["AIM_NOM"]
evaluate = _ns["evaluate"]
EL = 30.0
ELEV = np.array([np.cos(np.deg2rad(EL)), 0.0, np.sin(np.deg2rad(EL))])


def shaft(C):
    v = np.asarray(C, float) - m.CAM_PIVOT
    L = float(np.linalg.norm(v))
    d = v / L
    return dict(length=L, elev=float(np.degrees(np.arcsin(d[2]))),
                azim=float(np.degrees(np.arctan2(d[1], d[0]))))


def case(L, dx, C, aim, tag):
    P = P16 if L <= 16 else P32
    rc = ROI0 + np.array([dx, 0.0, 0.0])
    M = evaluate(P, rc, C, aim, n=7)
    cv = m.camera_feasible(P, C)
    h = float(C[2] - ROI0[2])
    xc = float(C[0] - ROI0[0])
    return dict(tag=tag, L=L, dx=dx, C=[round(float(x), 3) for x in C],
                r=float(np.linalg.norm(C - rc)),
                theta=round(M["theta"], 2),
                V=round(M["V"], 3), O=round(M["O"], 3), I=round(M["I"], 3),
                height=round(h, 2), lever=round(xc, 2),
                shaft={k: round(v, 2) for k, v in shaft(C).items()},
                rcm_ok=bool(cv["rcm_ok"]))


def aim_at(p, C):
    d = np.asarray(p, float) - np.asarray(C, float)
    return d / np.linalg.norm(d)


# ---------------------------------------------------------------- gallery
gallery = []
gallery.append(case(16, 0, C_NOM, AIM_NOM, "G1_nominal"))
gallery.append(case(32, 0, C_NOM, AIM_NOM, "G2_pull_only"))
gallery.append(case(32, -8, C_NOM, AIM_NOM, "G3_shift8"))
gallery.append(case(32, -16, C_NOM, AIM_NOM, "G4_shift16"))

# G5: re-aim: put the tip 45 mm from the shifted target at 40 deg elevation
rc16 = ROI0 + np.array([-16.0, 0.0, 0.0])
C_re = rc16 + 45.0 * np.array([np.cos(np.deg2rad(40)), 0.0, np.sin(np.deg2rad(40))])
gallery.append(case(32, -16, C_re, aim_at(rc16, C_re), "G5_reaim40"))

# G6: back off along the SAME 30 deg ray until V >= 0.9
rs = np.arange(45.0, 161.0, 1.0)
Vs, ths = [], []
for r in rs:
    C = ROI0 + r * ELEV
    M = evaluate(P32, rc16, C, AIM_NOM, n=7)
    Vs.append(M["V"]); ths.append(M["theta"])
Vs = np.array(Vs); ths = np.array(ths)
k = int(np.argmax(Vs >= 0.9))
R_MIN = float(rs[k])
C_bo = ROI0 + R_MIN * ELEV
gallery.append(case(32, -16, C_bo, AIM_NOM, "G6_backoff"))
print("r_min for V>=0.9 at dx=-16:", R_MIN, "V=", Vs[k], "theta=", ths[k])

# ------------------------------------------------------- retraction lever
# Two DIFFERENT operations must not be conflated:
#   (i)  back off along the SAME 30 deg ray   -> C = ROI0 + r*e30  (keeps el)
#   (ii) withdraw along the REAL shaft axis   -> C = C0 - s*u_shaft (RCM-true)
# (i) helps an off-axis target; (ii) HURTS it, because the shaft elevation is
# only ~21.7 deg, i.e. flatter than el=30 deg, so pulling back tilts the line
# of sight away from the normal.  Both are dumped so the text can say which.
DXS = [0, -8, -12, -16, -20]
R_SWEEP = [45, 60, 75, 90, 105, 120, 135, 150]
sweep = {}
for dx in DXS:
    rc = ROI0 + np.array([float(dx), 0.0, 0.0])
    row = []
    for r in R_SWEEP:
        C = ROI0 + r * ELEV
        M = evaluate(P32, rc, C, AIM_NOM, n=7)
        row.append(dict(r=r, V=round(M["V"], 3), theta=round(M["theta"], 2),
                        I=round(M["I"], 3), O=round(M["O"], 3)))
    sweep[str(dx)] = row

# (ii) shaft-axis withdrawal, RCM-true
u_sh = (C_NOM - m.CAM_PIVOT) / np.linalg.norm(C_NOM - m.CAM_PIVOT)
shaft_pull = {}
for dx in [0, -8, -16]:
    rc = ROI0 + np.array([float(dx), 0.0, 0.0])
    row = []
    for s in [0, 5, 10, 15, 20, 25, 30]:
        C = C_NOM - s * u_sh
        cv = m.camera_feasible(P32, C)
        M = evaluate(P32, rc, C, AIM_NOM, n=7)
        row.append(dict(s=s, shaft_len=round(cv["shaft_len"], 2),
                        V=round(M["V"], 3), theta=round(M["theta"], 2),
                        rcm_ok=bool(cv["rcm_ok"])))
    shaft_pull[str(dx)] = row
print("shaft-axis pull, dx=-16:",
      [(q["s"], q["theta"], q["V"]) for q in shaft_pull["-16"]])

# (iii) elevation sweep: the lever that actually works
elev_sweep = {}
for dx in [0, -8, -16]:
    rc = ROI0 + np.array([float(dx), 0.0, 0.0])
    row = []
    for el in range(30, 81, 5):
        e = np.array([np.cos(np.deg2rad(el)), 0.0, np.sin(np.deg2rad(el))])
        best = None
        for r in (45, 52, 60, 68, 75, 83, 90, 98, 105):
            C = ROI0 + r * e
            if not m.camera_feasible(P32, C)["rcm_ok"]:
                continue
            M = evaluate(P32, rc, C, AIM_NOM, n=7)
            if best is None or M["V"] > best["V"] + 1e-9:
                best = dict(el=el, r=r, V=round(M["V"], 3), theta=round(M["theta"], 2),
                            O=round(M["O"], 3), I=round(M["I"], 3))
        if best is not None:
            row.append(best)
    elev_sweep[str(dx)] = row
print("elev sweep dx=-16:", [(q["el"], q["theta"], q["V"]) for q in elev_sweep["-16"]])

# azimuth sweep at the shifted target: SCALAR geometry + explicit aim.
# NOTE: m.usable_at(P, rc, roi, el, az, r) places the tip using (el, az) about
# rc AND recomputes the aim from rc, so it cannot be reused with a shifted rc
# while the sphere origin stays ROI0.  Evaluate the visibility inline.
az_scan = []
rc16 = ROI0 + np.array([-16.0, 0.0, 0.0])
roi16 = m.roi_patch(rc16, 6.5, 7)
for az in range(0, 360, 5):
    e = np.radians(30.0); a = np.radians(az)
    C = ROI0 + 45.0 * np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    aim = (rc16 - C) / np.linalg.norm(rc16 - C)
    d = roi16 - C; dist = np.linalg.norm(d, axis=1); dirs = d / dist[:, None]
    fov = (dirs @ aim) > np.cos(np.deg2rad(m.FOV_HALF))
    occ = m._ray_hit(C, dirs, P32[m.TRIS], t_max=dist) | m._capsule_occ(C, dirs, m.RET_PIVOT, P32[m.GRASP], 2.5)
    inc = np.clip(-dirs[:, 2], 0.0, 1.0)
    inc_ok = inc > m.INC_MIN_COS
    usable = fov & ~occ & inc_ok
    cv = m.camera_feasible(P32, C)
    th = float(np.degrees(np.arccos(np.clip(-(rc16 - C)[2] / np.linalg.norm(rc16 - C), -1, 1))))
    az_scan.append(dict(az=az, V=round(float(usable.mean()), 3),
                        O=round(float((~occ).mean()), 3),
                        I=round(float(inc_ok.mean()), 3), F=round(float(fov.mean()), 3),
                        theta=round(th, 2), rcm=bool(cv["rcm_ok"])))
az_ok = [q["az"] for q in az_scan if q["V"] >= 0.9 and q["rcm"]]
print("az window r=45:", az_ok)
print("best az:", max(az_scan, key=lambda q: q["V"]))

tan65 = np.tan(np.deg2rad(65.0))
slope = float(np.cos(np.deg2rad(EL)) - np.sin(np.deg2rad(EL)) * tan65)
boundary = [dict(r=float(r), dx_dagger=round(float(r * slope), 2)) for r in R_SWEEP]
print("slope", slope, "dx_dagger(45)", 45 * slope, "dx_dagger(105)", 105 * slope)


# ----------------------------------------------------------------- joint
# Convex articular surface: sphere radius R, cap facing the scope, scope on the
# pole axis at standoff s.  theta(alpha) is exact.
RJ = 25.0
def theta_joint(alpha, s):
    d = RJ + s
    return np.degrees(np.arccos(np.clip((d * np.cos(alpha) - RJ) /
                                       np.sqrt(d * d + RJ * RJ - 2 * d * RJ * np.cos(alpha)), -1, 1)))


joint = {"R": RJ, "rows": [], "curves": {}}
for s in [20, 30, 40, 50, 60]:
    d = RJ + s
    a = np.linspace(0.0, np.arccos(RJ / d), 2001)
    t = theta_joint(a, s)
    ok = a[t <= 65.0]
    a_max = float(ok.max()) if ok.size else 0.0
    joint["rows"].append(dict(
        s=s, d=d, horizon=round(float(np.degrees(np.arccos(RJ / d))), 2),
        alpha_max=round(float(np.degrees(a_max)), 2),
        arc_max=round(float(RJ * a_max), 2),
        chord_max=round(float(2 * RJ * np.sin(a_max / 2)), 2),
        th30=round(float(theta_joint(np.deg2rad(30), s)), 2),
        th45=round(float(theta_joint(np.deg2rad(45), s)), 2),
        th60=round(float(theta_joint(np.deg2rad(60), s)), 2)))
    aa = np.linspace(0.0, np.degrees(np.arccos(RJ / d)), 181)
    joint["curves"][str(s)] = dict(alpha=[round(float(x), 2) for x in aa],
                                   theta=[round(float(theta_joint(np.deg2rad(x), s)), 2) for x in aa])

# ------------------------------------------------- joint occlusion: ribben
def tri_mesh_ribbon(R, thickness, phi0, phi1, nphi=36, nr=4):
    """Meniscal-flap-like annular sector, slightly below the cap."""
    z = RJ - thickness
    phis = np.linspace(np.radians(phi0), np.radians(phi1), nphi)
    rads = np.linspace(0.52 * R, 1.02 * R, nr)
    P = []
    for rr in rads:
        for ph in phis:
            P.append([rr * np.cos(ph), rr * np.sin(ph), z + 0.10 * (rr / R) * np.sin(3 * ph)])
    P = np.array(P)
    T = []
    for i in range(nr - 1):
        for j in range(nphi - 1):
            a = i * nphi + j; b = a + 1; c = a + nphi; d = c + 1
            T += [(a, b, d), (a, d, c)]
    return P, np.array(T)


def occl_frac(C, pts, Prib, Trib, R):
    d = pts - C
    dist = np.linalg.norm(d, axis=1)
    dirs = d / dist[:, None]
    hit_rib = m._ray_hit(C, dirs, Prib[Trib], t_max=dist)
    # sphere self-occlusion: ray leaves the tangent point
    b = dirs @ (C - np.zeros(3))
    cc = C @ C - R * R
    disc = b * b - cc
    t_hit = -b - np.sqrt(np.maximum(disc, 0.0))
    hit_sph = (disc > 0) & (t_hit > 1e-6) & (t_hit < dist - 1e-6)
    return float((~(hit_rib | hit_sph)).mean())


Cj = np.array([0.0, 0.0, RJ + 30.0])
alpha_g = np.linspace(0.0, 75.0, 31)
phi_g = np.linspace(-70.0, 70.0, 29)
AA, PP = np.meshgrid(alpha_g, phi_g)
pts = np.stack([RJ * np.sin(np.radians(AA.ravel())) * np.cos(np.radians(PP.ravel())),
                RJ * np.sin(np.radians(AA.ravel())) * np.sin(np.radians(PP.ravel())),
                RJ * np.cos(np.radians(AA.ravel()))], 1)
normals = pts / RJ
d = pts - Cj; dist = np.linalg.norm(d, axis=1); dirs = d / dist[:, None]
inc = np.clip((Cj - pts) @ np.zeros(3) * 0 + np.sum(((Cj - pts) / dist[:, None]) * normals, 1), 0, 1)
theta_pts = np.degrees(np.arccos(inc))

joint["occl"] = []
for flap in [0.0, 25.0, 50.0, 75.0]:
    Prib, Trib = tri_mesh_ribbon(RJ, 2.0, -flap, flap)
    of = occl_frac(Cj, pts, Prib, Trib, RJ)
    joint["occl"].append(dict(flap_half_deg=flap, exposed=round(float(1.0 - of), 3)))
joint["C"] = [0.0, 0.0, RJ + 30.0]
joint["grid"] = dict(alpha=alpha_g.tolist(), phi=phi_g.tolist(),
                     theta=[round(float(x), 2) for x in theta_pts],
                     exposed=None)

out = dict(gallery=gallery, r_min_backoff=R_MIN, elev=EL,
           sweep=sweep, shaft_pull=shaft_pull, elev_sweep=elev_sweep,
           az_scan=az_scan, az_ok=az_ok, r_sweep=R_SWEEP, boundary=boundary,
           slope=slope, joint=joint)
with open(os.path.join(RES, "e25_pose_gallery.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
for g in gallery:
    print(f"{g['tag']:14s} L={g['L']:2d} dx={g['dx']:3d} r={g['r']:6.1f} "
          f"th={g['theta']:5.1f} V={g['V']:.3f} O={g['O']:.3f} I={g['I']:.3f} "
          f"shaft el={g['shaft']['elev']:5.1f} len={g['shaft']['length']:5.1f}")
print("wrote", os.path.join(RES, "e25_pose_gallery.json"))
