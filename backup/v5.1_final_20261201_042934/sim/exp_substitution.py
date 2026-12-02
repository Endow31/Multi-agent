"""替代前沿的严格版本：把“动镜头”的可见性增益折算成“等效牵拉量” ΔL_eq。
对每个状态 (L, ROI 偏移)：
  V_static(L)  = 固定镜头（在标称状态标定一次）下的可用率
  V_active(L)  = 重优化镜头位姿后的可用率
  ΔL_eq        = 使 V_static(L+δ) >= V_active(L) 的最小 δ（mm）
ΔL_eq 越大，说明镜头越“值钱”；若在 L_max 内无解，则记为 null（牵拉无法替代）。
输出 sim/results/e18_substitution_equiv.json
"""
import importlib.util, numpy as np, json, time
spec = importlib.util.spec_from_file_location("fs", "sim/feasibility_sim.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

ROI0 = np.array([38.0, 0.0, -0.6])
LIFTS = [8, 12, 16, 20, 24, 28, 32, 36, 40]
OFFS = [(-10, 0), (0, 0), (10, 0), (0, -8), (0, 8)]
ELEVS = [10, 20, 30, 40, 50, 60]
AZIMS = list(range(0, 360, 30))
RADII = [45, 60, 75, 90, 105]
LMAX = 44
TOL = 0.005
t0 = time.time()

_mesh = {}
def mesh(L):
    if L not in _mesh:
        _mesh[L] = m.solve_retraction(m.G0 + L*np.array(
            [-np.cos(np.deg2rad(70)), 0.0, np.sin(np.deg2rad(70))]))
    return _mesh[L]

def vis_static(L, rc, C, aim):
    roi = m.roi_patch(rc, half=6.5, n=7); P = mesh(L)
    d = roi - C; dist = np.linalg.norm(d, axis=1); dirs = d/dist[:, None]
    fov = (dirs @ aim) > np.cos(np.deg2rad(m.FOV_HALF))
    occ = m._ray_hit(C, dirs, P[m.TRIS], t_max=dist) | m._capsule_occ(C, dirs, m.RET_PIVOT, P[m.GRASP], 2.5)
    inc = np.clip(-dirs[:, 2], 0, 1)
    return float((fov & ~occ & (inc > m.INC_MIN_COS)).mean())

_cache = {}
def vis_active(L, rc):
    key = (L, round(float(rc[0]), 3), round(float(rc[1]), 3))
    if key in _cache: return _cache[key]
    roi = m.roi_patch(rc, half=6.5, n=7); P = mesh(L); best, bc = 0.0, None
    for az in AZIMS:
        for el in ELEVS:
            for r in RADII:
                v = m.usable_at(P, rc, roi, el, az, r)
                if not m.camera_feasible(P, v["camera"])["rcm_ok"]:
                    continue
                if v["usable"] > best:
                    best, bc = v["usable"], (el, az, r)
    _cache[key] = (best, bc)
    return _cache[key]

# 标称状态：L=16、中心 ROI，选可见率最高的固定镜头（近似术中一次性摆位）
roi_nom = m.roi_patch(ROI0, half=6.5, n=7)
best_nom = (-1.0, None)
for az in AZIMS:
    for el in ELEVS:
        for r in RADII:
            v = m.usable_at(mesh(16), ROI0, roi_nom, el, az, r)
            if not m.camera_feasible(mesh(16), v["camera"])["rcm_ok"]:
                continue
            if v["usable"] > best_nom[0]:
                best_nom = (v["usable"], (el, az, r))
el0, az0, r0 = best_nom[1]
C0 = m.usable_at(mesh(16), ROI0, roi_nom, el0, az0, r0)["camera"]
aim0 = (ROI0 - C0); aim0 = aim0/np.linalg.norm(aim0)
print("static camera", best_nom[1], "V_nom", round(best_nom[0], 3), "t", round(time.time()-t0, 1), flush=True)

rows = []
for L in LIFTS:
    for dx, dy in OFFS:
        rc = ROI0 + np.array([dx, dy, 0.0])
        s = vis_static(L, rc, C0, aim0)
        a, cam = vis_active(L, rc)
        dleq, hit = None, None
        if a > s + TOL:
            for delta in range(0, LMAX - L + 1):
                if vis_static(L + delta, rc, C0, aim0) >= a - TOL:
                    dleq, hit = float(delta), L + delta
                    break
        rows.append(dict(L=L, dx=dx, dy=dy, static=s, active=a,
                         delta_v=a - s, dleq=dleq, reached_L=hit, cam=cam))
        print(f"L{L:02d} off({dx:+d},{dy:+d}) S{s:.3f} A{a:.3f} dV{a-s:+.3f} dLeq{dleq} t{time.time()-t0:.0f}s", flush=True)

summary = {}
for L in LIFTS:
    rs = [r for r in rows if r["L"] == L]
    vals = [r["dleq"] for r in rs if r["dleq"] is not None]
    summary[str(L)] = dict(
        n=len(rs), cam_help=float(np.mean([r["delta_v"] > TOL for r in rs])),
        median_dleq=float(np.median(vals)) if vals else None,
        mean_dleq=float(np.mean(vals)) if vals else None,
        unsubstitutable=float(np.mean([r["dleq"] is None and r["delta_v"] > TOL for r in rs])),
        mean_dv=float(np.mean([r["delta_v"] for r in rs])))

json.dump(dict(static_cam=[el0, az0, r0], rows=rows, summary=summary),
          open("sim/results/e18_substitution_equiv.json", "w"), ensure_ascii=False, indent=1)
print("\n=== summary ===")
for L in LIFTS:
    s = summary[str(L)]
    print(f"L{L:02d} cam_help{s['cam_help']:.2f} median_dLeq{s['median_dleq']} unsubst{s['unsubstitutable']:.2f} mean_dV{s['mean_dv']:.3f}")
