import sys, time
import numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
import rigid_scope as rs
import feasibility_sim as fs

P = s5.mesh(24.0)
pos, nrm, t, n = s5.target_patch(0.0, 0.0, P, lam=1.0)
C = np.array([30.0, 12.0, 40.0])
d = pos - C; dist = np.linalg.norm(d, axis=1); dirs = d / dist[:, None]
tri = P[fs.TRIS]
keep = np.ones(len(tri), bool)
for p in pos:
    near = np.all(np.linalg.norm(tri - p, axis=2) < 9.0, axis=1)
    keep &= ~near
occ_tri = rs.ray_hit(C, dirs, tri[keep], t_max=dist)
occ_hf = s5.occluded_heightfield(C, dirs, dist, P)
print("occlusion agreement: %d/%d" % (int((occ_tri == occ_hf).sum()), len(pos)))
print("tri occluded %d, heightfield occluded %d" % (occ_tri.sum(), occ_hf.sum()))

t0 = time.perf_counter()
for _ in range(50):
    s5.occluded_heightfield(C, dirs, dist, P)
print("heightfield occlusion: %.3f ms" % ((time.perf_counter()-t0)/50*1000))
t0 = time.perf_counter()
for _ in range(5):
    rs.ray_hit(C, dirs, tri[keep], t_max=dist)
print("triangle raycast:     %.3f ms" % ((time.perf_counter()-t0)/5*1000))

print("")
print("L   lam  t_x     t_z     tilt_deg  clr_max")
for L in (0, 12, 24, 36, 44):
    PL = s5.mesh(L)
    for lam in (0.0, 0.5, 1.0):
        pp, nn, tt, nvec = s5.target_patch(0.0, 0.0, PL, lam=lam)
        ex, clr = s5.separation_mask(PL, pp, 4.0)
        tilt = np.degrees(np.arccos(np.clip(nvec[2], -1, 1)))
        print("%3d %4.1f %7.2f %7.2f %8.1f %8.1f" % (L, lam, tt[0], tt[2], tilt, clr.max()))
