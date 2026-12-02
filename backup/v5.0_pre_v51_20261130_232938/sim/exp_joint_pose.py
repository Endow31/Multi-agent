# -*- coding: utf-8 -*-
"""E31: arthroscopy pose -- when does retraction alone fail?

Model: convex articular surface = sphere R; scope on the pole axis at standoff
s; target at angular position alpha.  theta(alpha,s) is exact.  A meniscal /
synovial flap is a spherical cap of angular radius beta centred on the target,
lifted radially by h_f; retraction increases h_f and eventually clears the
line of sight (O -> 1), but it does NOT change alpha and therefore does NOT
change theta (I stays 0).  This is the cleanest "pulling more is useless"
example, and it is the joint-scope counterpart of the laparoscopic failure.
"""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
R = 25.0
FOV_HALF = 37.5
ALPHA = 40.0
BETA = 32.0


def theta(alpha_deg, s):
    a = np.deg2rad(alpha_deg); d = R + s
    return float(np.degrees(np.arccos(np.clip((d * np.cos(a) - R) /
                                             np.sqrt(d * d + R * R - 2 * d * R * np.cos(a)), -1, 1))))


# required standoff to bring theta back to 65 deg
def s_required(alpha, target=65.0):
    ss = np.arange(1.0, 150.01, 0.05)
    for s in ss:
        if theta(alpha, s) <= target:
            return float(s)
    return None


rows = []
for alpha in (20, 30, 34, 35, 36, 40, 45, 50, 55, 60):
    rows.append(dict(alpha=alpha, th20=round(theta(alpha, 20), 2),
                     th30=round(theta(alpha, 30), 2), th40=round(theta(alpha, 40), 2),
                     th60=round(theta(alpha, 60), 2),
                     s_req=(None if s_required(alpha) is None else round(s_required(alpha), 1))))
    print(rows[-1])

# ---------------------------------------------------------------- alpha sweep
alphas = np.arange(0, 75.1, 1.0)
curves = {}
for s in (20, 30, 40, 60):
    curves[str(s)] = dict(alpha=[round(float(a), 1) for a in alphas],
                          theta=[round(theta(float(a), s), 2) for a in alphas])

out = dict(R=R, rows=rows, s_req={str(a): s_required(a) for a in (35, 40, 45, 50, 55, 60)},
           curves=curves, alpha=ALPHA, beta=BETA, s=20.0,
           fov_half=FOV_HALF)
with open(os.path.join(RES, "e31_joint_pose.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("s_req", out["s_req"])
print("wrote", os.path.join(RES, "e31_joint_pose.json"))
