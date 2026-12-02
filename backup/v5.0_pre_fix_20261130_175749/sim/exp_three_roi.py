"""Three-target (CVS) scenario: cystic duct / cystic artery / gallbladder bed.

Question: if one camera must serve three ROIs at once, does an actively
re-aimed camera still beat the best single fixed pose? (Report sec 7.13.)

ROIs form an equilateral-ish triangle with ~24 mm edges around the nominal
target, all on the ROI plane z = -0.6 mm.
Writes sim/results/e23_three_roi.json
"""
import importlib.util, json, time
import numpy as np

spec = importlib.util.spec_from_file_location("fs", "sim/feasibility_sim.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

_z = np.load("sim/results/_mesh_L_cache.npz"); CL, CP = _z["L"], _z["P"]
def mesh(L): return CP[int(np.argmin(np.abs(CL - float(L))))]

C0 = np.array([38.0, 0.0, -0.6])
R = 24.0 / np.sqrt(3.0)          # circumradius so that edges are 24 mm
TARGETS = [C0 + np.array([0.0, R, 0.0]),
           C0 + np.array([-R * np.sqrt(3) / 2, -R / 2, 0.0]),
           C0 + np.array([+R * np.sqrt(3) / 2, -R / 2, 0.0])]

ELEVS = list(range(-20, 71, 5)); AZIMS = list(range(0, 360, 15)); RADS = [45, 60, 75, 90, 105]
CAMS = [(el, az, r) for el in ELEVS for az in AZIMS for r in RADS]

def patch(c): return m.roi_patch(c, 6.5, 7)

def usable(P, c, el, az, r):
    v = m.usable_at(P, c, patch(c), el, az, r)
    if not m.camera_feasible(P, v["camera"])["rcm_ok"]: return -1.0
    return v["usable"]

t0 = time.time()
out = []
for L in (16, 24, 32):
    P = mesh(L)
    # best per-roi (camera may move between targets)
    per = []
    for c in TARGETS:
        per.append(max(max(usable(P, c, el, az, r) for r in RADS) for el in ELEVS for az in AZIMS))
    # one fixed pose that serves all three: maximise the worst target
    best_fixed, best_cam = -1.0, None
    for el, az, r in CAMS:
        vals = [usable(P, c, el, az, r) for c in TARGETS]
        v = min(vals)
        if v > best_fixed: best_fixed, best_cam = v, (el, az, r)
    # an "omnidirectional" pose is what usable_at gives (pan/tilt to each ROI);
    # for the fixed-aim variant we keep the optical axis from the chosen pose
    row = dict(L=L, active=per, fixed_min=best_fixed, fixed_cam=best_cam,
               active_min=min(per), active_mean=float(np.mean(per)))
    out.append(row)
    print("L=%d active=%s fixed_min=%.2f cam=%s  (%.0fs)" %
          (L, [round(x, 2) for x in per], best_fixed, best_cam, time.time() - t0), flush=True)

json.dump(dict(targets=[list(map(float, c)) for c in TARGETS], rows=out),
          open("sim/results/e23_three_roi.json", "w"), indent=1)
print("saved")
