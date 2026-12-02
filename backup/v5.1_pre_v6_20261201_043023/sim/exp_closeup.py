# -*- coding: utf-8 -*-
"""E28: close-up + clearance data for S7.

Close-up: the projected ROI footprint and the optical axis in the ROI plane,
so that "how far off-axis is the target" is a measured distance, not a guess.
Clearance: min distance between the two instrument shafts vs elevation.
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

DX = -16.0


def clear_at(C, P):
    return float(m._seg_seg_dist(m.CAM_PIVOT, C, m.RET_PIVOT, P[m.GRASP]))


def foot(C, rc, u, v):
    """ROI-plane coordinates of a 3-D point, in an orthonormal ROI basis."""
    p = np.asarray(rc, float)
    return float((np.asarray(C, float) - p) @ u), float((np.asarray(C, float) - p) @ v)


rows = {"roi": [], "target": []}
for mode in ("roi", "target"):
    base = ROI0 if mode == "roi" else ROI0 + np.array([DX, 0, 0])
    for el in np.arange(28.0, 70.01, 1.0):
        C = base + 45.0 * np.array([np.cos(np.deg2rad(el)), 0.0, np.sin(np.deg2rad(el))])
        cv = m.camera_feasible(P32, C)
        rows[mode].append(dict(el=round(float(el), 2), C=[round(float(x), 3) for x in C],
                               clear_mm=round(clear_at(C, P32), 2),
                               rcm=bool(cv["rcm_ok"]),
                               shaft_len=round(float(cv["shaft_len"]), 1)))

# close-up geometry at failure: where does the optical axis hit the ROI plane,
# and where does the 65-deg cone intersect that plane?
F = [g for g in json.load(open(os.path.join(RES, "e27_pose_atlas.json"),
                               encoding="utf-8"))["cases"] if g["tag"] == "P2_failure"][0]
C = np.array(F["C"]); rc = np.array(F["rc"])
aim = (rc - C) / np.linalg.norm(rc - C)
t = (rc[2] - C[2]) / aim[2]
hit = C + t * aim
h = float(C[2] - rc[2])
# the 65-deg cone cuts the ROI plane in a circle of radius h*tan(65)
rad = h * np.tan(np.deg2rad(65.0))
out = dict(failure=dict(C=F["C"], rc=F["rc"], r=F["r"], theta=F["theta"],
                        hit_xy=[round(float(hit[0]), 2), round(float(hit[1]), 2)],
                        miss_mm=round(float(np.linalg.norm(hit[:2] - rc[:2])), 2),
                        cone_radius_mm=round(float(rad), 2),
                        roi_half_mm=6.5, h_mm=round(float(h), 2)),
           clearance=rows, dx=DX)
with open(os.path.join(RES, "e28_closeup.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print(json.dumps(out["failure"], ensure_ascii=False, indent=1))
for mode in ("roi", "target"):
    bad = [q["el"] for q in rows[mode] if not q["rcm"]]
    print(mode, "first RCM FAIL", bad[0] if bad else None,
          "min clearance", min(q["clear_mm"] for q in rows[mode]))
