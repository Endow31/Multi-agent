"""约束交接（constraint handover）机制图：在 (L, dx) 平面上判定失效来源。
对每个状态，用标称固定镜头（L=16、中心 ROI 摆位一次）分解：
  fov, occ_free, inc_ok, usable = fov & occ_free & inc_ok
分类：
  FEASIBLE       usable >= 0.9
  OCCLUSION      遮挡是瓶颈（occ_free < 0.9 且 occ_free <= inc_ok）
  INCIDENCE      入射角是瓶颈（inc_ok < 0.9 且 inc_ok < occ_free）
  BOTH           两者都不合格
输出 sim/results/e20_regime.json
"""
import importlib.util, numpy as np, json, time
spec = importlib.util.spec_from_file_location("fs", "sim/feasibility_sim.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

ROI0 = np.array([38.0, 0.0, -0.6])
LGRID = list(range(0, 45, 2))
DXGRID = list(range(-18, 19, 2))
t0 = time.time()

_mesh = {}
def mesh(L):
    if L not in _mesh:
        _mesh[L] = m.solve_retraction(m.G0 + L*np.array(
            [-np.cos(np.deg2rad(70)), 0.0, np.sin(np.deg2rad(70))]))
    return _mesh[L]

roi_nom = m.roi_patch(ROI0, half=6.5, n=7)
C = m.usable_at(mesh(16), ROI0, roi_nom, 30, 0, 45)["camera"]
aim = (ROI0 - C); aim = aim/np.linalg.norm(aim)
print("nominal static camera", np.round(C, 2), flush=True)

def decompose(L, dx):
    rc = ROI0 + np.array([dx, 0.0, 0.0])
    roi = m.roi_patch(rc, half=6.5, n=7); P = mesh(L)
    d = roi - C; dist = np.linalg.norm(d, axis=1); dirs = d/dist[:, None]
    fov = (dirs @ aim) > np.cos(np.deg2rad(m.FOV_HALF))
    occ = m._ray_hit(C, dirs, P[m.TRIS], t_max=dist) | m._capsule_occ(C, dirs, m.RET_PIVOT, P[m.GRASP], 2.5)
    inc_ok = np.clip(-dirs[:, 2], 0, 1) > m.INC_MIN_COS
    return (float(fov.mean()), float((~occ).mean()), float(inc_ok.mean()),
            float((fov & ~occ & inc_ok).mean()))

cells = []
for L in LGRID:
    for dx in DXGRID:
        f, o, i, u = decompose(L, dx)
        if u >= 0.9:        cls = "FEASIBLE"
        elif o < 0.9 and o <= i: cls = "OCCLUSION"
        elif i < 0.9 and i < o:  cls = "INCIDENCE"
        else:               cls = "BOTH"
        cells.append(dict(L=L, dx=dx, fov=f, occ_free=o, inc_ok=i, usable=u, klass=cls))
    print("L", L, "done", round(time.time()-t0, 1), flush=True)

json.dump(dict(camera=list(C), L=LGRID, dx=DXGRID, cells=cells),
          open("sim/results/e20_regime.json", "w"), ensure_ascii=False, indent=1)
import collections
print(collections.Counter(c["klass"] for c in cells))
# 关键单调性检验：对每个 dx，occ_free 与 inc_ok 是否随 L 饱和
print("\ndx  occ@8  occ@16 occ@24 occ@40 | inc@8 inc@40")
idx = {(c["L"], c["dx"]): c for c in cells}
for dx in [-16, -10, -6, 0, 6]:
    def at(L, k):
        return idx[(L, dx)][k]
    print(f"{dx:+03d} {at(8,'occ_free'):.2f}  {at(16,'occ_free'):.2f}  "
          f"{at(24,'occ_free'):.2f}  {at(40,'occ_free'):.2f}  | "
          f"{at(8,'inc_ok'):.2f}  {at(40,'inc_ok'):.2f}")

# the identity should hold exactly; print the worst deviation so a regression is visible
gap = max(abs(c["usable"] - min(c["occ_free"], c["inc_ok"])) for c in cells)
print("max |V - min(O,I)| = %.3e over %d states" % (gap, len(cells)))
n_inc = sum(1 for c in cells if c["klass"] == "INCIDENCE")
dvdl_inc = []
for c in cells:
    a = idx.get((c["L"] - 2, c["dx"])); b = idx.get((c["L"] + 2, c["dx"]))
    if a and b and c["klass"] == "INCIDENCE":
        dvdl_inc.append(abs(b["usable"] - a["usable"]) / 4.0)
print("incidence-limited states: %d, max |dV/dL| = %.3e" % (len(dvdl_inc), max(dvdl_inc)))
