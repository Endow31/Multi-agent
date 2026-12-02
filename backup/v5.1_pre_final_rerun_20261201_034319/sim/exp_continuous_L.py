# -*- coding: utf-8 -*-
"""E30: is the "retraction alone cannot fix incidence" claim grid-dependent?

Sweep L continuously (0..44 mm, 1 mm steps) and dx continuously (-2..-24 mm,
1 mm steps) on the actual mesh cache, and report the maximum V reachable by
retraction alone at each dx.  If Vmax(dx) is flat in L wherever I(dx)=0, the
claim does not depend on the discrete L grid.
"""
import importlib.util, json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")

_src = open(os.path.join(HERE, "make_fig_pose.py"), encoding="utf-8").read()
_head = _src[:_src.index("MA = evaluate(")]
_ns = {"__file__": os.path.join(HERE, "make_fig_pose.py"), "__name__": "pose_lib"}
exec(compile(_head, "pose_lib", "exec"), _ns)
m = _ns["m"]; ROI0 = _ns["ROI0"]; evaluate = _ns["evaluate"]

z = np.load(os.path.join(HERE, "results/_mesh_L_cache.npz"))
CL, CP = z["L"], z["P"]
C0 = np.array([76.971, 0.0, 21.9])
AIM = (ROI0 - C0) / np.linalg.norm(ROI0 - C0)

Ls = np.arange(0.0, 45.01, 1.0)
DXS = np.arange(0.0, -25.01, -1.0)
rows = []
for dx in DXS:
    rc = ROI0 + np.array([dx, 0.0, 0.0])
    Vs, Os = [], []
    for L in Ls:
        P = CP[int(np.argmin(np.abs(CL - L)))]
        M = evaluate(P, rc, C0, AIM, n=7)
        Vs.append(M["V"]); Os.append(M["O"])
    Vs = np.array(Vs); Os = np.array(Os)
    k = int(np.argmax(Vs))
    rows.append(dict(dx=round(float(dx), 1), Vmax=round(float(Vs[k]), 3),
                     L_at_Vmax=float(Ls[k]), O_at_Vmax=round(float(Os[k]), 3),
                     O_min=round(float(Os.min()), 3),
                     V_first09=(float(Ls[np.argmax(Vs >= 0.9)]) if (Vs >= 0.9).any() else None)))

out = dict(dx=rows, L=[float(x) for x in Ls],
           note="Continuous L sweep on the mesh cache; camera and aim fixed at nominal.")
with open(os.path.join(RES, "e30_continuous_L.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
for q in rows:
    if q["dx"] in (-8.0, -9.0, -10.0, -12.0, -16.0, -20.0, -24.0):
        print(q)
print("wrote", os.path.join(RES, "e30_continuous_L.json"))
