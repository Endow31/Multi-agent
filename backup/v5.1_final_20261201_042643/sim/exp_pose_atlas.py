# -*- coding: utf-8 -*-
"""E27: pose-diagram numbers for the "same scene, two rods" figure.

Everything here is derived from feasibility_sim.py (the same ray caster that
produces every visibility number in the report).  Outputs
sim/results/e27_pose_atlas.json.

The point of this file is to make the geometry auditable:
  * camera TIP C, camera PORT Pc, retraction PORT Pr, grasp point g
  * incident angle theta per ROI sample (not just the centre)
  * shaft elevation / azimuth (derived from the two ports, NOT el/az)
  * the angle alpha between the shaft axis and the line of sight
  * rigid-scope coverage for delta = 0/30/70 deg
"""
import importlib.util, json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(HERE, "results")

_src = open(os.path.join(HERE, "make_fig_pose.py"), encoding="utf-8").read()
_head = _src[:_src.index("MA = evaluate(")]
_ns = {"__file__": os.path.join(HERE, "make_fig_pose.py"), "__name__": "pose_lib"}
exec(compile(_head, "pose_lib", "exec"), _ns)
m = _ns["m"]; ROI0 = _ns["ROI0"]; P16 = _ns["P16"]; P32 = _ns["P32"]; evaluate = _ns["evaluate"]

DX = -16.0


def line_angles(v):
    v = np.asarray(v, float); v = v / np.linalg.norm(v)
    return dict(elev=float(np.degrees(np.arcsin(v[2]))),
                azim=float(np.degrees(np.arctan2(v[1], v[0]))))


def rigid_scope(C, rc, P, delta_deg):
    """What a fixed-delta rigid scope would actually see.

    The optical axis is the shaft axis rotated by delta towards the target,
    inside the plane spanned by (shaft, line-of-sight).  This is the simplest
    faithful model of a 0/30/70 deg Hopkins scope: delta is a HARD constraint,
    the surgeon cannot re-aim the optical axis independently of the shaft.
    """
    roi = m.roi_patch(rc, half=6.5, n=7)
    d = roi - C; dist = np.linalg.norm(d, axis=1); dirs = d / dist[:, None]
    u = (C - m.CAM_PIVOT); u = u / np.linalg.norm(u)
    s = (rc - C); s = s / np.linalg.norm(s)
    alpha = float(np.degrees(np.arccos(np.clip(u @ s, -1.0, 1.0))))
    perp = s - (u @ s) * u
    if np.linalg.norm(perp) < 1e-9:
        perp = np.cross(u, [0.0, 0.0, 1.0])
    perp = perp / np.linalg.norm(perp)
    opt = np.cos(np.deg2rad(delta_deg)) * u + np.sin(np.deg2rad(delta_deg)) * perp
    fov = (dirs @ opt) > np.cos(np.deg2rad(m.FOV_HALF))
    occ = m._ray_hit(C, dirs, P[m.TRIS], t_max=dist) | m._capsule_occ(C, dirs, m.RET_PIVOT, P[m.GRASP], 2.5)
    inc = np.clip(-dirs[:, 2], 0.0, 1.0)
    inc_ok = inc > m.INC_MIN_COS
    return dict(delta=delta_deg, alpha=round(alpha, 2), axis=[round(float(x), 4) for x in opt],
                F=round(float(fov.mean()), 3), O=round(float((~occ).mean()), 3),
                I=round(float(inc_ok.mean()), 3),
                V=round(float((fov & ~occ & inc_ok).mean()), 3),
                n_ok=int((fov & ~occ & inc_ok).sum()), n=int(len(roi)),
                covers_centre=bool((dirs[len(roi) // 2] @ opt) > np.cos(np.deg2rad(m.FOV_HALF))))


def case(L, dx, C, tag):
    P = P16 if L <= 16 else P32
    rc = ROI0 + np.array([float(dx), 0.0, 0.0])
    aim = (rc - C) / np.linalg.norm(rc - C)
    M = evaluate(P, rc, C, aim, n=7)
    cv = m.camera_feasible(P, C)
    roi = m.roi_patch(rc, half=6.5, n=7)
    d = roi - C; dist = np.linalg.norm(d, axis=1); dirs = d / dist[:, None]
    inc = np.clip(-dirs[:, 2], 0.0, 1.0)
    th_pts = np.degrees(np.arccos(np.clip(inc, -1, 1)))
    u = (C - m.CAM_PIVOT); u = u / np.linalg.norm(u)
    s = (rc - C); s = s / np.linalg.norm(s)
    alpha = float(np.degrees(np.arccos(np.clip(u @ s, -1.0, 1.0))))
    g = P[m.GRASP]
    rv = g - m.RET_PIVOT
    return dict(tag=tag, L=L, dx=dx, C=[round(float(x), 3) for x in C],
                rc=[round(float(x), 3) for x in rc],
                grasp=[round(float(x), 3) for x in g],
                ret_port=[round(float(x), 3) for x in m.RET_PIVOT],
                cam_port=[round(float(x), 3) for x in m.CAM_PIVOT],
                r=round(float(np.linalg.norm(C - rc)), 2),
                theta=round(M["theta"], 2),
                theta_min=round(float(th_pts.min()), 2),
                theta_max=round(float(th_pts.max()), 2),
                V=round(M["V"], 3), O=round(M["O"], 3), I=round(M["I"], 3),
                cam_shaft=line_angles(C - m.CAM_PIVOT),
                cam_shaft_len=round(float(np.linalg.norm(C - m.CAM_PIVOT)), 2),
                ret_shaft=line_angles(rv),
                ret_shaft_len=round(float(np.linalg.norm(rv)), 2),
                alpha=round(alpha, 2),
                el=round(float(np.degrees(np.arcsin((C[2] - ROI0[2]) / np.linalg.norm(C - ROI0)))), 2),
                rcm_ok=bool(cv["rcm_ok"]),
                rigid=[rigid_scope(C, rc, P, dd) for dd in (0.0, 30.0, 70.0)])


# G1 nominal ------------------------------
C0 = ROI0 + 45.0 * np.array([np.cos(np.deg2rad(30)), 0.0, np.sin(np.deg2rad(30))])
nom = case(16, 0, C0, "P1_nominal")
fail = case(32, DX, C0, "P2_failure")
broad = case(32, DX, ROI0 + 45.0 * np.array([np.cos(np.deg2rad(40)), 0.0, np.sin(np.deg2rad(40))]), "P3_roi40")
reaim = case(32, DX, ROI0 + np.array([DX, 0, 0]) + 45.0 * np.array([np.cos(np.deg2rad(40)), 0.0, np.sin(np.deg2rad(40))]), "P4_target40")
reaim30 = case(32, DX, ROI0 + np.array([DX, 0, 0]) + 45.0 * np.array([np.cos(np.deg2rad(30)), 0.0, np.sin(np.deg2rad(30))]), "P5_reaim30")

# how far can each strategy go before RCM / rod clearance fails?
def el_limit(mode):
    for el in np.arange(30.0, 75.01, 0.25):
        base = ROI0 if mode == "roi" else ROI0 + np.array([DX, 0, 0])
        C = base + 45.0 * np.array([np.cos(np.deg2rad(el)), 0.0, np.sin(np.deg2rad(el))])
        if not m.camera_feasible(P32, C)["rcm_ok"]:
            return round(float(el - 0.25), 2)
    return None

# a small elevation scan that the text can cite (both centres)
scan = {}
for mode in ("roi", "target"):
    base = ROI0 if mode == "roi" else ROI0 + np.array([DX, 0, 0])
    rows = []
    for el in (30, 35, 40, 42, 44, 45):
        C = base + 45.0 * np.array([np.cos(np.deg2rad(el)), 0.0, np.sin(np.deg2rad(el))])
        G = case(32, DX, C, "%s_%d" % (mode, el))
        rows.append(dict(el=el, C=G["C"], theta=G["theta"], V=G["V"], r=G["r"],
                         shaft_elev=G["cam_shaft"]["elev"], rcm=G["rcm_ok"]))
    scan[mode] = rows

out = dict(dx=DX, L=32, cases=[nom, fail, broad, reaim, reaim30], el_limit=dict(roi=el_limit("roi"), target=el_limit("target")),
           scan=scan, fov_half=m.FOV_HALF, inc_min_deg=65.0,
           note="alpha = angle(shaft axis, line of sight). Rigid-scope V recomputed with delta fixed; "
                "delta=70 covers the nominal pose only because alpha is ~89 deg, i.e. the existing sim "
                "is a free-aiming / deflectable-tip model.")
os.makedirs(RES, exist_ok=True)
with open(os.path.join(RES, "e27_pose_atlas.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)

for g in out["cases"]:
    print("%-12s C=%s r=%5.1f th=%5.2f [%.1f,%.1f] V=%.2f O=%.2f I=%.2f alpha=%5.1f shaft_el=%5.1f rcm=%s"
          % (g["tag"], g["C"], g["r"], g["theta"], g["theta_min"], g["theta_max"],
             g["V"], g["O"], g["I"], g["alpha"], g["cam_shaft"]["elev"], g["rcm_ok"]))
    print("   rigid:", [(q["delta"], q["V"], q["F"]) for q in g["rigid"]])
print("el_limit", out["el_limit"])
print("wrote", os.path.join(RES, "e27_pose_atlas.json"))
