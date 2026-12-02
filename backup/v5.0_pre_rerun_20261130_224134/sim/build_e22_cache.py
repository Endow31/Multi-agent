"""Generate the mechanics table and retraction mesh cache used by exp_e22_qp.py.

    python sim/build_e22_cache.py

Writes
  sim/results/_mech_L.json       L -> (max_strain, force_N)   (23 levels)
  sim/results/_mesh_L_cache.npz  full node positions per level

Both are deterministic. The closed-loop experiment loads them, so a rerun takes
~90 s instead of ~5 min.
"""
import importlib.util, json, time, numpy as np

spec = importlib.util.spec_from_file_location("fs", "sim/feasibility_sim.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

LGRID = np.arange(0.0, 46.0, 2.0)
U = np.array([-np.cos(np.deg2rad(70)), 0.0, np.sin(np.deg2rad(70))])

t0 = time.time()
meshes, mech = [], []
for L in LGRID:
    P = m.solve_retraction(m.G0 + L * U)
    mm = m.metrics_mech(P)
    meshes.append(P)
    mech.append([float(L), mm["max_strain"], mm["force_n"]])
    print("L=%4.1f  strain %5.2f%%  F %.2f N   %.1fs"
          % (L, 100 * mm["max_strain"], mm["force_n"], time.time() - t0), flush=True)

np.savez_compressed("sim/results/_mesh_L_cache.npz", L=LGRID, P=np.stack(meshes))
json.dump(mech, open("sim/results/_mech_L.json", "w"))
print("wrote _mesh_L_cache.npz and _mech_L.json")
