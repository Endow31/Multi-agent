# -*- coding: utf-8 -*-
import importlib.util, json, os, numpy as np
spec = importlib.util.spec_from_file_location("fs", "sim/feasibility_sim.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
z = np.load("sim/results/_mesh_L_cache.npz")
CL, CP = z["L"], z["P"]
P32 = CP[int(np.argmin(np.abs(CL - 32.0)))]
roi = m.roi_patch(np.array([22.0, 0.0, -0.6]), 6.5, 7)
C = np.array([76.971, 0.0, 21.9])
d = roi - C
dist = np.linalg.norm(d, axis=1)
dirs = d / dist[:, None]
inc = np.clip(-dirs[:, 2], 0, 1)
occ = m._ray_hit(C, dirs, P32[m.TRIS], t_max=dist) | m._capsule_occ(C, dirs, m.RET_PIVOT, P32[m.GRASP], 2.5)
theta_pts = np.degrees(np.arccos(np.clip(inc, -1, 1)))
rows = []
for th in (55, 60, 65, 70, 75):
    ok = inc > np.cos(np.deg2rad(th))
    rows.append(dict(threshold_deg=th, I=round(float(ok.mean()), 3), V=round(float((ok & ~occ).mean()), 3)))
out = dict(condition=dict(L=32, dx=-16.0, C=[76.971, 0.0, 21.9], rc=[22.0, 0.0, -0.6]),
           theta_min=round(float(theta_pts.min()), 2), theta_max=round(float(theta_pts.max()), 2),
           theta_mean=round(float(theta_pts.mean()), 2), O=round(float(1 - occ.mean()), 3), rows=rows,
           note="65 deg is an engineering assumption, not a clinical guideline. Failure is threshold-dependent: I=0 for 55-65, I=1 for 70-75.")
os.makedirs("sim/results", exist_ok=True)
with open("sim/results/e32_threshold_sensitivity.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))