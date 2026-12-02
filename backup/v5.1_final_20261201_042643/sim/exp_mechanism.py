"""机制分解：可见性 = FoV ∩ 无遮挡 ∩ 入射角合格。
比较三种镜头策略：
  N  标称固定（L=16、中心 ROI 处按临床习惯摆位一次）
  O  最优固定（在 42 个状态上离线挑一个固定位姿，作为“固定镜头上界”）
  A  主动（每个状态重优化）
并统计每个状态的三个失效来源，回答“多拉能否替代动镜”。
输出 sim/results/e19_mechanism.json
"""
import importlib.util, numpy as np, json, time
spec = importlib.util.spec_from_file_location("fs", "sim/feasibility_sim.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

ROI0 = np.array([38.0, 0.0, -0.6])
LIFTS = [8, 12, 16, 20, 24, 32]
OFFS = [-15, -10, -5, 0, 5, 10, 15]
ELEVS = [10, 20, 30, 40, 50, 60]
AZIMS = list(range(0, 360, 30))
RADII = [45, 60, 75, 90, 105]
t0 = time.time()

_mesh = {}
def mesh(L):
    if L not in _mesh:
        _mesh[L] = m.solve_retraction(m.G0 + L*np.array(
            [-np.cos(np.deg2rad(70)), 0.0, np.sin(np.deg2rad(70))]))
    return _mesh[L]

def terms(L, rc, C, aim):
    roi = m.roi_patch(rc, half=6.5, n=7); P = mesh(L)
    d = roi - C; dist = np.linalg.norm(d, axis=1); dirs = d/dist[:, None]
    fov = (dirs @ aim) > np.cos(np.deg2rad(m.FOV_HALF))
    occ = m._ray_hit(C, dirs, P[m.TRIS], t_max=dist) | m._capsule_occ(C, dirs, m.RET_PIVOT, P[m.GRASP], 2.5)
    inc = np.clip(-dirs[:, 2], 0, 1)
    inc_ok = inc > m.INC_MIN_COS
    return dict(fov=float(fov.mean()), occ_free=float((~occ).mean()),
                inc_ok=float(inc_ok.mean()), usable=float((fov & ~occ & inc_ok).mean()),
                inc_mean=float(inc.mean()), mask=(fov & ~occ, inc_ok))

_vcache = {}
EXTRA = []
def active(L, rc):
    key = (L, round(float(rc[0]), 3), round(float(rc[1]), 3))
    if key in _vcache: return _vcache[key]
    roi = m.roi_patch(rc, half=6.5, n=7); P = mesh(L); best = (-1.0, None)
    for az in AZIMS:
        for el in ELEVS:
            for r in RADII:
                v = m.usable_at(P, rc, roi, el, az, r)
                if not m.camera_feasible(P, v["camera"])["rcm_ok"]:
                    continue
                if v["usable"] > best[0]:
                    best = (v["usable"], (el, az, r))
    for C in EXTRA:
        if not m.camera_feasible(P, C)["rcm_ok"]:
            continue
        aim = (rc - C); aim = aim/np.linalg.norm(aim)
        t = terms(L, rc, C, aim)
        if t["usable"] > best[0]:
            best = (t["usable"], ("world", tuple(np.round(C, 1))))
    _vcache[key] = best
    return best

STATES = [(L, dx) for L in LIFTS for dx in OFFS]

# N: nominal static camera at L=16, centre, elevation 30 / az 0 / radius 45
roi_nom = m.roi_patch(ROI0, half=6.5, n=7)
CN = m.usable_at(mesh(16), ROI0, roi_nom, 30, 0, 45)["camera"]
aimN = (ROI0 - CN); aimN = aimN/np.linalg.norm(aimN)

# world-fixed camera positions that the active camera may also occupy: nominal one now;
# the oracle static camera is added after it is selected (and the cache is then cleared).
EXTRA.append(CN)
_vcache.clear()
ACT = {}
for L, dx in STATES:
    rc = ROI0 + np.array([dx, 0.0, 0.0])
    ACT[(L, dx)] = active(L, rc)[0]
print("active table done", round(time.time()-t0, 1), flush=True)

# O: one fixed camera maximising mean(S - lambda*|S-ACT|)? use mean usable over states,
# with tie-break toward success count. Coarse-to-fine.
def score(cam):
    el, az, r = cam
    vals = []
    for L, dx in STATES:
        rc = ROI0 + np.array([dx, 0.0, 0.0])
        v = m.usable_at(mesh(L), rc, m.roi_patch(rc, half=6.5, n=7), el, az, r)
        if not m.camera_feasible(mesh(L), v["camera"])["rcm_ok"]:
            return (-1.0, -1.0)
        vals.append(v["usable"])
    vals = np.array(vals)
    return (float(np.mean(vals >= 0.9)), float(np.mean(vals)))

bestO = ((-1, -1), None)
for az in range(0, 360, 15):
    for el in ELEVS:
        for r in RADII:
            s = score((el, az, r))
            if s > bestO[0]:
                bestO = (s, (el, az, r))
print("oracle static", bestO, round(time.time()-t0, 1), flush=True)
CO = m.usable_at(mesh(16), ROI0, roi_nom, *bestO[1])["camera"]
aimO = (ROI0 - CO); aimO = aimO/np.linalg.norm(aimO)
# now add the oracle-static position to the active set and refresh cached values
EXTRA.append(CO)
_vcache.clear()
for L, dx in STATES:
    rc = ROI0 + np.array([dx, 0.0, 0.0])
    ACT[(L, dx)] = active(L, rc)[0]
print("active table refreshed", round(time.time()-t0, 1), flush=True)

rows = []
for L, dx in STATES:
    rc = ROI0 + np.array([dx, 0.0, 0.0])
    n = terms(L, rc, CN, aimN)
    o = terms(L, rc, CO, aimO)
    a, cam = active(L, rc)
    fov_free, inc_ok = n["mask"]
    # 失效归因：在“视线内且无遮挡”的点里，有多少因入射角不合格而丢失
    n_in = int(fov_free.sum())
    n_inc_fail = int((fov_free & ~inc_ok).sum())
    rows.append(dict(L=L, dx=dx, N=n["usable"], O=o["usable"], A=a,
                     N_fov=n["fov"], N_occ_free=n["occ_free"], N_inc_ok=n["inc_ok"],
                     N_inc_mean=n["inc_mean"],
                     n_visible=n_in, n_inc_fail=n_inc_fail,
                     inc_fail_share=(n_inc_fail/n_in if n_in else 0.0),
                     camA=cam))
    print(f"L{L:02d} dx{dx:+03d} N{n['usable']:.3f} O{o['usable']:.3f} A{a:.3f} "
          f"fov{n['fov']:.2f} occfree{n['occ_free']:.2f} inc{n['inc_ok']:.2f} "
          f"incfail_share{(n_inc_fail/n_in if n_in else 0):.2f} t{time.time()-t0:.0f}s", flush=True)

summary = {}
for name, key in [("N", "N"), ("O", "O"), ("A", "A")]:
    v = np.array([r[key] for r in rows])
    summary[name] = dict(mean=float(v.mean()), succ=float((v >= 0.9).mean()))
# 按 dx 聚合：机制签名
by_dx = {}
for dx in OFFS:
    rs = [r for r in rows if r["dx"] == dx]
    by_dx[str(dx)] = dict(
        N=float(np.mean([r["N"] for r in rs])), O=float(np.mean([r["O"] for r in rs])),
        A=float(np.mean([r["A"] for r in rs])),
        N_fov=float(np.mean([r["N_fov"] for r in rs])),
        N_occ_free=float(np.mean([r["N_occ_free"] for r in rs])),
        N_inc_ok=float(np.mean([r["N_inc_ok"] for r in rs])),
        inc_fail_share=float(np.mean([r["inc_fail_share"] for r in rs])))
json.dump(dict(nominal_cam=[30, 0, 45], oracle_cam=list(bestO[1]), oracle_score=list(bestO[0]),
               rows=rows, summary=summary, by_dx=by_dx),
          open("sim/results/e19_mechanism.json", "w"), ensure_ascii=False, indent=1)
print("\n=== summary ===", json.dumps(summary, ensure_ascii=False))
for k, v in by_dx.items():
    print(k, {kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in v.items()})
