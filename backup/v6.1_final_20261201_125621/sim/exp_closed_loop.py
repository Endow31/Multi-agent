"""闭环可行性实验：目标迁移 + 主刀器械占用镜头方位带。
比较 B1 固定镜头 / B2 主动镜头(牵拉锁死) / C 联合(最小充分牵拉)。
输出 sim/results/e12_closed_loop.json
"""
import importlib.util, numpy as np, json, time
spec = importlib.util.spec_from_file_location("fs", "sim/feasibility_sim.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

ELEVS = [10, 20, 30, 40, 50]
RADII = [55, 75, 95]
AZIMS = list(range(-180, 180, 15))
LIFTS = list(range(8, 42, 2))
STRAIN_CAP = 0.10

_t0 = time.time()
_mesh = {}
def mesh(L):
    if L not in _mesh:
        _mesh[L] = m.solve_retraction(m.G0 + L*np.array(
            [np.cos(np.deg2rad(70))*np.cos(np.deg2rad(180)),
             np.cos(np.deg2rad(70))*np.sin(np.deg2rad(180)),
             np.sin(np.deg2rad(70))]))
    return _mesh[L]

_mech = {}
def mech(L):
    if L not in _mech: _mech[L] = m.metrics_mech(mesh(L))
    return _mech[L]

def scan(L, roi_c, excluded):
    """best usable over camera grid, skipping azimuths inside the exclusion band."""
    P = mesh(L); roi = m.roi_patch(roi_c, half=6.5, n=7)
    best, bc = 0.0, None
    for az in AZIMS:
        if any(lo <= az <= hi for lo, hi in excluded):
            continue
        for el in ELEVS:
            for r in RADII:
                v = m.usable_at(P, roi_c, roi, el, az, r)
                if not m.camera_feasible(P, v["camera"])["rcm_ok"]:
                    continue
                if v["usable"] > best:
                    best, bc = v["usable"], (el, az, r)
    return best, bc

def joint_step(roi_c, excluded, Vstar=0.95):
    """monotone search over L: smallest L meeting V* (retraction buys camera workspace)."""
    for L in LIFTS:
        if mech(L)["max_strain"] > STRAIN_CAP:
            return None, None, L
        v, c = scan(L, roi_c, excluded)
        if v >= Vstar:
            return L, c, v
    return None, None, None

def main():
    T = 24
    path = [np.array([30.0 + 16.0*t/(T-1), -14.0 + 28.0*t/(T-1), -0.6]) for t in range(T)]
    L0 = 16
    # B1: static camera, calibrated at t=0 at elevation 30, azim 0, radius 75
    roi0 = m.roi_patch(path[0], half=6.5, n=7)
    Cst = m.usable_at(mesh(L0), path[0], roi0, 30, 0, 75)["camera"]
    aim = (path[0] - Cst); aim = aim/np.linalg.norm(aim)

    rows = []
    for t, rc in enumerate(path):
        band_c = -30.0 + 60.0*t/(T-1)
        excluded = [(band_c-12.0, band_c+12.0)]
        roi = m.roi_patch(rc, half=6.5, n=7)
        # B1
        d = roi - Cst; dist = np.linalg.norm(d, axis=1); dirs = d/dist[:,None]
        fov = (dirs@aim) > np.cos(np.deg2rad(m.FOV_HALF))
        occ = m._ray_hit(Cst, dirs, mesh(L0)[m.TRIS], t_max=dist) | m._capsule_occ(Cst, dirs, m.RET_PIVOT, mesh(L0)[m.GRASP], 2.5)
        inc = np.clip(-dirs[:,2], 0, 1)
        b1 = float((fov & ~occ & (inc > m.INC_MIN_COS)).mean())
        # B2
        b2, c2 = scan(L0, rc, excluded)
        # C
        Lc, cc, vc = joint_step(rc, excluded)
        rows.append(dict(t=t, roi=rc.tolist(), band=band_c, b1=b1, b2=b2,
                         L=Lc, c=cc, c_joint=vc,
                         strain=float(mech(L0)["max_strain"]) if Lc is None else float(mech(Lc)["max_strain"]),
                         force=float(mech(L0)["force_n"]) if Lc is None else float(mech(Lc)["force_n"])))
        print(f"t{t:02d} band[{band_c-12:+.0f},{band_c+12:+.0f}] B1={b1:.2f} B2={b2:.2f} C:L={Lc} V={vc if vc is None else round(vc,2)} cam={cc} t={time.time()-_t0:.0f}s", flush=True)

    json.dump(rows, open("sim/results/e12_closed_loop.json", "w"), ensure_ascii=False, indent=1)
    for key in ("b1", "b2"):
        vals = [r[key] for r in rows]
        print(key, "mean", round(float(np.mean(vals)), 3), "succ", round(float(np.mean(np.array(vals) >= 0.9)), 3))
    print("C succ", round(float(np.mean([r["c_joint"] is not None and r["c_joint"] >= 0.9 for r in rows])), 3),
          "mean L", round(float(np.mean([r["L"] or 0 for r in rows])), 1),
          "max strain", round(float(np.max([r["strain"] for r in rows]))*100, 2), "%")

if __name__ == "__main__":
    main()
