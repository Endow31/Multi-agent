# -*- coding: utf-8 -*-
"""E29: camera-port feasibility for a RIGID scope.

For a rigid scope with bevel delta and half-FOV 37.5 deg, the target is inside
the field only if angle(shaft axis, line of sight) <= delta + 37.5 deg.
This script maps that angle over candidate camera ports, for the nominal and
the failure pose, and checks the other hard constraints (shaft length,
clearance to tissue, clearance to the retraction rod, tip above floor).

Why it matters: the report's current port (92,-58,-2) lies BELOW the tissue
plane and 58 mm off the working plane, which makes alpha ~89 deg.  That is a
port-model artefact, not a law of nature.  A port above the abdominal wall can
make a 30-deg scope feasible -- or show that it cannot.
"""
import importlib.util, json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")

_src = open(os.path.join(HERE, "make_fig_pose.py"), encoding="utf-8").read()
_head = _src[:_src.index("MA = evaluate(")]
_ns = {"__file__": os.path.join(HERE, "make_fig_pose.py"), "__name__": "pose_lib"}
exec(compile(_head, "pose_lib", "exec"), _ns)
m = _ns["m"]; ROI0 = _ns["ROI0"]; P16 = _ns["P16"]; P32 = _ns["P32"]

C_NOM = np.array([76.971, 0.0, 21.9])          # nominal tip (L=16)
C_FAIL = C_NOM.copy()                          # failure: tip unchanged
RC_NOM = ROI0.copy()
RC_FAIL = ROI0 + np.array([-16.0, 0.0, 0.0])
DX = -16.0
FOV_HALF = m.FOV_HALF


def alpha_at(P, C, target):
    u = C - np.asarray(P, float); u /= np.linalg.norm(u)
    s = np.asarray(target, float) - C; s /= np.linalg.norm(s)
    return float(np.degrees(np.arccos(np.clip(u @ s, -1.0, 1.0))))


def valid_port(P, C, target):
    P = np.asarray(P, float)
    u = C - P
    L = float(np.linalg.norm(u))
    # tip must be reachable: not beyond a 300 mm shaft, and not behind the port
    if not (40.0 <= L <= 300.0):
        return False
    u /= L
    # shaft must stay above the tissue plane except at the tip, and outside
    # the 3 mm tissue clearance used elsewhere
    if m._seg_tri_dist(P, C, P32[m.TRIS]) <= 3.0:
        return False
    if m._seg_seg_dist(P, C, m.RET_PIVOT, P32[m.GRASP]) <= 8.0:
        return False
    # the port itself must be above the working plane (abdominal wall side)
    if P[2] <= ROI0[2] + 10.0:
        return False
    return True


# candidate ports: y = 0 (in the plane of the line of sight) and y = -30/-58
xs = np.linspace(60.0, 200.0, 57)
zs = np.linspace(5.0, 90.0, 44)
grid = {}
for yport in (0.0, -30.0, -58.0):
    rows = []
    for x in xs:
        for z in zs:
            P = np.array([x, yport, z])
            a_n = alpha_at(P, C_NOM, RC_NOM)
            a_f = alpha_at(P, C_FAIL, RC_FAIL)
            ok = valid_port(P, C_NOM, RC_NOM)
            rows.append((round(float(x), 1), round(float(z), 1),
                         round(a_n, 2), round(a_f, 2), bool(ok)))
    grid[str(yport)] = rows
    ok30 = [r for r in rows if r[4] and r[2] <= 30 + FOV_HALF and r[3] <= 30 + FOV_HALF]
    ok70 = [r for r in rows if r[4] and r[2] <= 70 + FOV_HALF and r[3] <= 70 + FOV_HALF]
    ok0 = [r for r in rows if r[4] and r[2] <= 0 + FOV_HALF and r[3] <= 0 + FOV_HALF]
    print("yport", yport, "feasible ports (geometry only):", len([r for r in rows if r[4]]),
          "| delta=0:", len(ok0), "delta=30:", len(ok30), "delta=70:", len(ok70))
    if ok30:
        best = min(ok30, key=lambda r: max(r[2], r[3]))
        print("   best delta=30 port x,z =", best[0], best[1], "alpha nom/fail =", best[2], best[3])

# specific candidate: port on the line of sight behind the tip
s_nom = (RC_NOM - C_NOM) / np.linalg.norm(RC_NOM - C_NOM)
cand = {}
for L in (80.0, 100.0, 120.0):
    P = C_NOM - L * s_nom
    cand["L%d" % L] = dict(P=[round(float(v), 2) for v in P],
                           alpha_nom=round(alpha_at(P, C_NOM, RC_NOM), 2),
                           alpha_fail=round(alpha_at(P, C_FAIL, RC_FAIL), 2),
                           valid=bool(valid_port(P, C_NOM, RC_NOM)))
print("candidates on the line of sight:", json.dumps(cand, ensure_ascii=False))

out = dict(grid=grid, xs=[round(float(v), 1) for v in xs], zs=[round(float(v), 1) for v in zs],
           current_port=[round(float(v), 2) for v in m.CAM_PIVOT],
           current_alpha=round(alpha_at(m.CAM_PIVOT, C_NOM, RC_NOM), 2),
           current_valid=bool(valid_port(m.CAM_PIVOT, C_NOM, RC_NOM)),
           candidates=cand, fov_half=FOV_HALF,
           note="valid_port = 40..300 mm shaft, 3 mm tissue clearance, 8 mm rod clearance, "
                "port at least 10 mm above the working plane.")
with open(os.path.join(RES, "e29_port_map.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("current port valid?", out["current_valid"], "alpha", out["current_alpha"])
print("wrote", os.path.join(RES, "e29_port_map.json"))
