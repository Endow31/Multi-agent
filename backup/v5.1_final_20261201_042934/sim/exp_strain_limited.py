"""应变上限受限实验：K_EDGE=1.0（较硬组织），10% 应变上限使牵拉饱和，
考察此时镜头权限是否成为唯一可用的可观测性来源。"""
import numpy as np, json, time

src = open("sim/feasibility_sim.py", encoding="utf-8").read()
src = src.replace("K_EDGE, ALPHA, K_BEND, K_GRASP = 0.25", "K_EDGE, ALPHA, K_BEND, K_GRASP = 1.0")
ns = {}
exec(compile(src.split("if __name__")[0], "fs_hard", "exec"), ns)

ROI0 = np.array([38.0, 0.0, -0.6])
ELEVS = [10, 20, 30, 40, 50, 60]
RADII = [45, 60, 75, 90, 105]
AZIMS = list(range(0, 360, 30))
CAP = 0.10
t0 = time.time()

def mk(L):
    u = np.array([-np.cos(np.deg2rad(70)), 0.0, np.sin(np.deg2rad(70))])
    return ns["solve_retraction"](ns["G0"] + L*u)

curve = []
meshes = {}
for L in range(4, 45, 2):
    P = mk(L); meshes[L] = P
    mm = ns["metrics_mech"](P)
    curve.append({"lift": L, "strain": mm["max_strain"], "force": mm["force_n"],
                  "exposed": mm["exposed_area"]})
    print(f"L{L:02d} strain{mm['max_strain']*100:5.2f}% force{mm['force_n']:6.2f}N t{time.time()-t0:.0f}s", flush=True)

cap_L = max(c["lift"] for c in curve if c["strain"] <= CAP)
print("cap_L =", cap_L, " t", time.time()-t0)

def vis_static(L, roi_c, C, aim):
    roi = ns["roi_patch"](roi_c, half=6.5, n=7); P = meshes[L]
    d = roi - C; dist = np.linalg.norm(d, axis=1); dirs = d/dist[:, None]
    fov = (dirs@aim) > np.cos(np.deg2rad(ns["FOV_HALF"]))
    occ = ns["_ray_hit"](C, dirs, P[ns["TRIS"]], t_max=dist) | ns["_capsule_occ"](C, dirs, ns["RET_PIVOT"], P[ns["GRASP"]], 2.5)
    inc = np.clip(-dirs[:, 2], 0, 1)
    return float((fov & ~occ & (inc > ns["INC_MIN_COS"])).mean())

def vis_active(L, roi_c):
    roi = ns["roi_patch"](roi_c, half=6.5, n=7); P = meshes[L]
    best, bc = 0.0, None
    for el in ELEVS:
        for az in AZIMS:
            for r in RADII:
                v = ns["usable_at"](P, roi_c, roi, el, az, r)
                if not ns["camera_feasible"](P, v["camera"])["rcm_ok"]: continue
                if v["usable"] > best: best, bc = v["usable"], (el, az, r)
    return best, bc

roi0 = ns["roi_patch"](ROI0, half=6.5, n=7)
# calibrate the static camera at the centre ROI, at cap_L, elevation 30 / azim 0 / r 75
Cst = ns["usable_at"](meshes[cap_L], ROI0, roi0, 30, 0, 75)["camera"]
aim = (ROI0 - Cst); aim /= np.linalg.norm(aim)

rows = []
for dx in [-10, 0, 10]:
    for dy in [-8, 0, 8]:
        rc = ROI0 + np.array([dx, dy, 0.0])
        s = vis_static(cap_L, rc, Cst, aim)
        a, c = vis_active(cap_L, rc)
        rows.append({"dx": dx, "dy": dy, "static": s, "active": a, "cam": c})
        print(f"  off({dx:+d},{dy:+d}) static{s:.2f} active{a:.2f}", flush=True)

s = np.array([r["static"] for r in rows]); a = np.array([r["active"] for r in rows])
print("static mean %.3f succ %.2f | active mean %.3f succ %.2f" % (s.mean(), (s >= 0.9).mean(), a.mean(), (a >= 0.9).mean()))
json.dump({"K_EDGE": 1.0, "cap": CAP, "cap_L": cap_L, "curve": curve, "states": rows,
           "summary": {"static_mean": float(s.mean()), "active_mean": float(a.mean()),
                       "static_succ": float((s >= 0.9).mean()), "active_succ": float((a >= 0.9).mean())}},
          open("sim/results/e15_strain_limited.json", "w"), ensure_ascii=False, indent=1)
