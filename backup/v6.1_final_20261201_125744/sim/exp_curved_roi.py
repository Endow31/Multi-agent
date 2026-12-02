"""曲面 / 随动 ROI：检验 V=min{O,I} 的前提被破坏到什么程度。

两种效应必须分开：
  (1) 曲率：ROI 本身是曲面（法向随位置变化），但目标在空间中固定；
  (2) 随动：ROI 附着在组织上，随牵拉一起平移/转动。

预测：(1) 不破坏 dI/dL=0（射线方向仍只由镜头位置决定）；
      (2) 才破坏它。因此论文里该说的不是“平面假设很脆弱”，
      而是“目标是否随牵拉运动”才是判据——这可以用术前/术中配准来检验。

kappa=0  -> ROI 固定在床上（原始模型）
kappa=1  -> ROI 是组织上的材料点（完全随动）
输出 sim/results/e21_curved_roi.json
"""
import importlib.util, numpy as np, json, time
spec = importlib.util.spec_from_file_location("fs", "sim/feasibility_sim.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

ROI0 = np.array([38.0, 0.0, -0.6])
LIFTS = [0, 8, 16, 24, 32]
OFFS = [-15, -10, -5, 0, 5]
KAPPAS = [0.0, 0.25, 0.5, 1.0]
CURV = 1.0 / 12.0          # 1/mm, 曲率半径 12 mm（胆囊壁量级）
t0 = time.time()

def curved_patch(center, half=6.5, n=7, curv=CURV):
    g = np.linspace(-half, half, n)
    gx, gy = np.meshgrid(g, g)
    z = 0.5*curv*(gx**2 + gy**2)
    P = np.stack([gx.ravel(), gy.ravel(), z.ravel()], 1) + center
    # dz/dx = curv*x, dz/dy = curv*y  => n ∝ (-curv*x, -curv*y, 1)
    N = np.stack([-curv*gx.ravel(), -curv*gy.ravel(), np.ones(gx.size)], 1)
    N /= np.linalg.norm(N, axis=1)[:, None]
    return P, N

PATCH0, NPATCH0 = curved_patch(ROI0)          # 固定坐标系下的曲面 ROI
print("patch pts", len(PATCH0), "curv R = %.1f mm" % (1/CURV))

_mesh = {}
def mesh(L):
    if L not in _mesh:
        _mesh[L] = m.solve_retraction(m.G0 + L*np.array(
            [-np.cos(np.deg2rad(70)), 0.0, np.sin(np.deg2rad(70))]))
    return _mesh[L]

# 材料点：静止时最靠近 ROI0 的网格顶点
Prest = m.REST
d0 = np.linalg.norm(Prest - ROI0, axis=1)
MAT = np.where(d0 < 6.0)[0]
if len(MAT) < 4:
    MAT = np.argsort(d0)[:6]
MAT = np.sort(MAT)
print("material vertices", len(MAT), "max rest dist %.2f mm" % d0[MAT].max())

def vertex_normals(P):
    v0 = P[m.TRIS[:,0]]; e1 = P[m.TRIS[:,1]]-v0; e2 = P[m.TRIS[:,2]]-v0
    fn = np.cross(e1, e2)
    N = np.zeros_like(P)
    for k in range(3):
        np.add.at(N, m.TRIS[:,k], fn)
    ln = np.linalg.norm(N, axis=1); ln[ln < 1e-12] = 1.0
    return N/ln[:,None]

REST_MAT = Prest[MAT]
_W0 = None
def _idw_weights():
    global _W0
    if _W0 is None:
        d = np.linalg.norm(PATCH0[:, None, :] - REST_MAT[None, :, :], axis=2)
        w = 1.0/np.maximum(d, 1e-3)**3
        _W0 = w/w.sum(1, keepdims=True)
    return _W0

def _idw(vals):
    return _idw_weights() @ vals

def tracked(L, kappa):
    """把曲面 ROI 的材料点插值到变形后的网格上（IDW），只保留形变部分。"""
    P = mesh(L)
    Pm = _idw(P[MAT]); Nm = _idw(vertex_normals(P)[MAT])
    Pm = Pm - (Pm.mean(0) - ROI0)                  # 对齐到同一中心，只保留形变
    return (1-kappa)*PATCH0 + kappa*Pm, _unit((1-kappa)*NPATCH0 + kappa*Nm)

def _unit(N):
    ln = np.linalg.norm(N, axis=1); ln[ln < 1e-12] = 1.0
    return N/ln[:,None]

C_nom, v_nom = m.viewpoint_position(30, 0, 45)
print("camera", np.round(C_nom, 2))

def terms(P, pts, nrm):
    d = pts - C_nom; dist = np.linalg.norm(d, axis=1); dirs = d/dist[:, None]
    fov = (dirs @ (-v_nom)) > np.cos(np.deg2rad(m.FOV_HALF))   # v_nom: ROI->camera
    occ = m._ray_hit(C_nom, dirs, P[m.TRIS], t_max=dist) | m._capsule_occ(C_nom, dirs, m.RET_PIVOT, P[m.GRASP], 2.5)
    inc = np.clip((-dirs*nrm).sum(1), 0, 1)
    inc_ok = inc > m.INC_MIN_COS
    V = float((fov & ~occ & inc_ok).mean())
    O = float((fov & ~occ).mean()); I = float((fov & inc_ok).mean())
    return dict(V=V, O=O, I=I, fov=float(fov.mean()), inc_mean=float(inc.mean()))

rows = []
for kappa in KAPPAS:
    for dx in OFFS:
        base = None
        for L in LIFTS:
            P = mesh(L)
            pts, nrm = tracked(L, kappa)
            pts = pts + np.array([dx, 0.0, 0.0])
            t = terms(P, pts, nrm)
            rows.append(dict(kappa=kappa, dx=dx, L=L, **t))
            if L == 0: base = t["I"]
        for r in rows:
            if r["kappa"] == kappa and r["dx"] == dx:
                r["dI_vs_L0"] = abs(r["I"] - base)
    print("kappa", kappa, "done", round(time.time()-t0, 1), flush=True)

# 曲率敏感性：同一条 ROI 采样、同一中心，只改曲率
curv_rows = []
for R in [1e6, 60.0, 30.0, 12.0]:
    P, N = curved_patch(ROI0, curv=1.0/R)
    for dx in OFFS:
        for L in LIFTS:
            t = terms(mesh(L), P + np.array([dx,0,0]), N)
            curv_rows.append(dict(R=R, dx=dx, L=L, **t))
print("curvature sweep done", round(time.time()-t0,1), flush=True)

summ = {}
for kappa in KAPPAS:
    rs = [r for r in rows if r["kappa"] == kappa]
    summ[str(kappa)] = dict(
        max_abs_dI=float(max(r["dI_vs_L0"] for r in rs)),
        mean_abs_dI=float(np.mean([r["dI_vs_L0"] for r in rs])),
        max_gap_V_minOI=float(max(abs(r["V"] - min(r["O"], r["I"])) for r in rs)))
csum = {}
for R in [1e6, 60.0, 30.0, 12.0]:
    rs = [r for r in curv_rows if r["R"] == R]
    csum[str(R)] = dict(
        max_abs_dI=float(max(abs(r["I"] - next(q["I"] for q in rs if q["L"] == 0 and q["dx"] == r["dx"])) for r in rs)),
        max_gap_V_minOI=float(max(abs(r["V"] - min(r["O"], r["I"])) for r in rs)))

json.dump(dict(rows=rows, curvature_rows=curv_rows, summary=summ, curvature_summary=csum,
               curvature_R_mm=1/CURV, patch_pts=len(PATCH0), material_vertices=len(MAT),
               camera=np.round(C_nom,3).tolist()),
          open("sim/results/e21_curved_roi.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(summ, ensure_ascii=False, indent=1))
print(json.dumps(csum, ensure_ascii=False, indent=1))
