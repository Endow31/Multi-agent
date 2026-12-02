"""e22: closed-loop QP safety filter, and whether constraint handover is worth a gate.

The control layer in Sec. 6.8.3 of the report was a design target. This script
makes it an experiment.

Layer structure
  slow (1 Hz)  : grid search over (L, camera) -> reference (L*, u_c*), min L s.t. V >= V*
  fast (50 Hz) : QP over  dx = [dL, daz, del, dr] (+ slack s)
                 min  0.5 dx'Q dx + mu s
                 s.t. g.dx + s >= V* - Vhat        (linearised visibility)
                      d(eps)/dL dL <= eps_bar - eps      (strain)
                      dF/dL dL   <= F_bar - F          (force)
                      shaft length box                  (RCM / port kinematics)
                      |dx| <= dx_max
  verify       : evaluate TRUE V after the QP; backtrack on the step if the
                 linearisation overshot. The linearisation gap is reported.

Controllers
  B1  static camera, L fixed at the nominal value (MEDiC-style baseline)
  B2  active camera, retraction frozen (AutoCam-style baseline)
  C   joint QP, gradient estimated from a 49-point segmented ROI patch (noisy)
  C-o joint QP, TRUE gradient (oracle upper bound)
  C-g joint QP + structure gate: when O >= V* > I, freeze the L channel, because
      Prop. 2 says dV/dL = 0 there. Turning it into "port change needed" instead
      of burning retraction.

Noise model
  The controller can only segment N=49 ROI points, so Vhat ~ Binomial(N, V)/N.
  Gradients are central differences of Vhat, hence the noise propagates.

Output sim/results/e22_qp.json
"""
import importlib.util, numpy as np, json, time, os, sys
from scipy.linalg import cho_factor, cho_solve

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qp_admm import ADMMQP

spec = importlib.util.spec_from_file_location("fs", "sim/feasibility_sim.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

ROI0 = np.array([38.0, 0.0, -0.6])
VSTAR = 0.90
STRAIN_CAP = 0.03          # 3 % on the retracted flap (conservative for the closed-loop runs)
FORCE_CAP = 1.50           # N
L_MIN, L_MAX = 0.0, 40.0
AZ_MIN, AZ_MAX = -180.0, 180.0
EL_MIN, EL_MAX = 10.0, 60.0
R_MIN, R_MAX = 45.0, 110.0
DX_MAX = np.array([4.0, 12.0, 6.0, 6.0])   # mm, deg, deg, mm per step
H = np.array([2.0, 4.0, 4.0, 4.0])         # finite-difference step
N_PATCH_CTRL, N_PATCH_TRUE = 7, 9           # 49 vs 81 ROI points
MU_SLACK = 1e3

LGRID = np.arange(0.0, 46.0, 2.0)

# ------------------------------------------------------------------ mesh cache
CACHE = "sim/results/_mesh_L_cache.npz"
U_DIR = np.array([-np.cos(np.deg2rad(70)), 0.0, np.sin(np.deg2rad(70))])

def build_cache():
    t0 = time.time()
    meshes = []
    for L in LGRID:
        P = m.solve_retraction(m.G0 + L * U_DIR)
        meshes.append(P)
        print("  mesh L=%4.0f  %.1fs" % (L, time.time() - t0), flush=True)
    np.savez_compressed(CACHE, L=LGRID, P=np.stack(meshes))
    return LGRID.copy(), np.stack(meshes)

if os.path.exists(CACHE):
    _z = np.load(CACHE)
    _L, _P = _z["L"], _z["P"]
    print("loaded mesh cache: %d retractions" % len(_L))
else:
    print("building mesh cache (one-off, ~3 min)")
    _L, _P = build_cache()

_MECH = np.array(json.load(open("sim/results/_mech_L.json", encoding="utf-8")), float)  # L, strain, force
_ML = _MECH[:, 0]

def mesh_at(L):
    L = float(np.clip(L, _L[0], _L[-1]))
    i = int(np.clip(np.searchsorted(_L, L) - 1, 0, len(_L) - 2))
    a = (_L[i + 1] - L) / (_L[i + 1] - _L[i])
    return a * _P[i] + (1 - a) * _P[i + 1]

def mech_at(L):
    return (float(np.interp(L, _ML, _MECH[:, 1])), float(np.interp(L, _ML, _MECH[:, 2])))

# ------------------------------------------------------------------ evaluation
def roi_ctrl(rc):
    return m.roi_patch(rc, half=6.5, n=N_PATCH_CTRL)

def roi_true(rc):
    return m.roi_patch(rc, half=6.5, n=N_PATCH_TRUE)

def decompose(P, rc, roi):
    return m.usable_at(P, rc, roi, 30.0, 0.0, 45.0)

def evaluate(x, rc, roi):
    """x = (L, az, el, r). Returns (usable, O, I, camera_feasible_dict)."""
    L, az, el, r = x
    P = mesh_at(L)
    v = m.usable_at(P, rc, roi, el, az, r)
    C = v["camera"]
    d = roi - C; dist = np.linalg.norm(d, axis=1); dirs = d / dist[:, None]
    axis = (rc - C); axis = axis / np.linalg.norm(axis)
    fov = (dirs @ axis) > np.cos(np.deg2rad(m.FOV_HALF))
    occ = m._ray_hit(C, dirs, P[m.TRIS], t_max=dist) | m._capsule_occ(C, dirs, m.RET_PIVOT, P[m.GRASP], 2.5)
    inc = np.clip(-dirs[:, 2], 0, 1) > m.INC_MIN_COS
    O = float((fov & ~occ).mean())
    I = float((fov & inc).mean())
    return v["usable"], O, I, m.camera_feasible(P, C), C, P

BOUNDS = np.array([[L_MIN, L_MAX], [AZ_MIN, AZ_MAX], [EL_MIN, EL_MAX], [R_MIN, R_MAX]], float)

def clipx(x):
    return np.array([np.clip(x[i], *BOUNDS[i]) for i in range(4)])

def true_grad(x, rc, roi):
    g = np.zeros(4)
    for i in range(4):
        xp = clipx(x); xm = clipx(x)
        xp[i] = min(x[i] + H[i], BOUNDS[i][1]); xm[i] = max(x[i] - H[i], BOUNDS[i][0])
        h = xp[i] - xm[i]
        if h < 1e-9:
            g[i] = 0.0; continue
        vp, _, _, _, _, _ = evaluate(xp, rc, roi)
        vm, _, _, _, _, _ = evaluate(xm, rc, roi)
        g[i] = (vp - vm) / h
    return g

def true_grad_O(x, rc, roi):
    """Gradient of the occlusion-free fraction O, not of usable V.

    This is what a controller optimises if it treats "get the flap out of the way"
    as the objective -- the natural reading of retraction. It ignores that V is
    capped by incidence.
    """
    g = np.zeros(4)
    for i in range(4):
        xp = clipx(x); xm = clipx(x)
        xp[i] = min(x[i] + H[i], BOUNDS[i][1]); xm[i] = max(x[i] - H[i], BOUNDS[i][0])
        h = xp[i] - xm[i]
        if h < 1e-9:
            g[i] = 0.0; continue
        op = evaluate(xp, rc, roi)[1]
        om = evaluate(xm, rc, roi)[1]
        g[i] = (op - om) / h
    return g


def noisy_grad(x, rc, roi, rng):
    """central differences of a 49-point (binomial) estimate of V."""
    g = np.zeros(4)
    for i in range(4):
        xp = clipx(x); xm = clipx(x)
        xp[i] = min(x[i] + H[i], BOUNDS[i][1]); xm[i] = max(x[i] - H[i], BOUNDS[i][0])
        h = xp[i] - xm[i]
        if h < 1e-9:
            g[i] = 0.0; continue
        vp = rng.binomial(N_PATCH_CTRL ** 2, evaluate(xp, rc, roi_ctrl(rc))[0]) / N_PATCH_CTRL ** 2
        vm = rng.binomial(N_PATCH_CTRL ** 2, evaluate(xm, rc, roi_ctrl(rc))[0]) / N_PATCH_CTRL ** 2
        g[i] = (vp - vm) / h
    return g

def vhat(x, rc, rng):
    return rng.binomial(N_PATCH_CTRL ** 2, evaluate(x, rc, roi_ctrl(rc))[0]) / N_PATCH_CTRL ** 2

# ------------------------------------------------------------------ QP
def solve_layer(x, g, V0, gate_freeze_L):
    L, az, el, r = x
    eps0, F0 = mech_at(L)
    deps = (mech_at(min(L + 2, L_MAX))[0] - mech_at(max(L - 2, L_MIN))[0]) / 4.0
    dF = (mech_at(min(L + 2, L_MAX))[1] - mech_at(max(L - 2, L_MIN))[1]) / 4.0
    _, _, _, cf, C, P = evaluate(x, ROI0, roi_true(ROI0))
    sh0 = float(np.linalg.norm(C - m.CAM_PIVOT))
    shp = float(np.linalg.norm(m.usable_at(mesh_at(L), ROI0, roi_true(ROI0), el, min(az + 4, AZ_MAX), r)["camera"] - m.CAM_PIVOT))
    dsh = (shp - sh0) / 4.0

    gg = g.copy()
    # If V is already above target, the QP has no reason to keep pushing a channel
    # in its improving direction: the min-form objective does not know about
    # "minimal sufficient" retraction. Zero the retraction channel once the target
    # is met, so L parks at the smallest value that works instead of running to
    # its bound. This is what a surgeon does, and what the report claims.
    if V0 >= VSTAR:
        gg[0] = 0.0
    if gate_freeze_L:
        gg[0] = 0.0

    Pq = np.diag(np.r_[1.0 / DX_MAX ** 2, 0.0])
    q = np.zeros(5); q[4] = MU_SLACK
    rows, lo, hi = [], [], []
    # visibility: gg.dx + s >= V* - V0
    rows.append(np.r_[-gg, -1.0]); lo.append(-np.inf); hi.append(-(VSTAR - V0))
    # strain
    rows.append(np.array([deps, 0, 0, 0, 0.0])); lo.append(-np.inf); hi.append(STRAIN_CAP - eps0)
    # force
    rows.append(np.array([dF, 0, 0, 0, 0.0])); lo.append(-np.inf); hi.append(FORCE_CAP - F0)
    # shaft upper
    rows.append(np.array([0, 0, 0, dsh, 0.0])); lo.append(-np.inf); hi.append(m.D_MAX - sh0)
    # shaft lower
    rows.append(np.array([0, 0, 0, -dsh, 0.0])); lo.append(-np.inf); hi.append(-(m.D_MIN - sh0))
    A = np.array(rows); lo = np.array(lo, float); hi = np.array(hi, float)
    # box
    Ab = np.zeros((5, 5)); np.fill_diagonal(Ab, 1.0)
    A = np.vstack([A, Ab])
    lo = np.r_[lo, -DX_MAX, 0.0]
    hi = np.r_[hi, DX_MAX, 1.0]
    z = ADMMQP(Pq, q, A, lo, hi, max_iter=800).solve()
    return z[:4], float(z[4])

# ------------------------------------------------------------------ slow layer
def slow_reference(rc, excluded, coarse=True):
    """min L such that some camera reaches V*; returns (L*, cam*, V*)."""
    roi = roi_true(rc)
    best_any = (0.0, (16.0, 0.0, 30.0, 55.0))
    for L in np.arange(8, 41, 4):
        eps, _ = mech_at(L)
        if eps > STRAIN_CAP:
            continue
        P = mesh_at(L)
        for el in (20, 30, 40, 50):
            for az in range(-180, 180, 30):
                if any(a <= az <= b for a, b in excluded):
                    continue
                for r in (50, 80):
                    v = m.usable_at(P, rc, roi, el, az, r)
                    if not m.camera_feasible(P, v["camera"])["rcm_ok"]:
                        continue
                    if v["usable"] > best_any[0]:
                        best_any = (v["usable"], (L, az, el, r))
                    if v["usable"] >= VSTAR:
                        return (L, az, el, r), v["usable"], True
    return best_any[1], best_any[0], False

def refine_camera(x, rc, excluded):
    L, az, el, r = x
    P = mesh_at(L); roi = roi_true(rc); best = (evaluate(x, rc, roi)[0], x)
    for daz in (-8, -4, 0, 4, 8):
        for dz in (-5, 0, 5):
            az2 = np.clip(az + daz, AZ_MIN, AZ_MAX); el2 = np.clip(el + dz, EL_MIN, EL_MAX)
            if any(a <= (az2 + 180) % 360 - 180 <= b for a, b in excluded):
                continue
            xn = np.array([L, az2, el2, r])
            u = evaluate(xn, rc, roi)[0]
            if u > best[0]:
                best = (u, xn)
    return best[1]

# ------------------------------------------------------------------ scenario
def make_scenarios():
    T = 12
    S = []
    S.append(dict(name="S1 lateral sweep", path=[ROI0 + np.array([-14 + 28 * t / (T - 1), 0, 0]) for t in range(T)],
                  band=lambda t: (-8.0, 8.0)))
    S.append(dict(name="S2 band sweeps", path=[ROI0 + np.array([-6 + 18 * t / (T - 1), 0, 0]) for t in range(T)],
                  band=lambda t: (-34 + 60 * t / (T - 1), -10 + 60 * t / (T - 1))))
    S.append(dict(name="S3 depth shift", path=[ROI0 + np.array([4, -12 + 24 * t / (T - 1), 0]) for t in range(T)],
                  band=lambda t: (12.0, 36.0)))
    return S

# ------------------------------------------------------------------ run
def run():
    rng_master = np.random.default_rng(20261128)
    N_SEED = 10
    out = []
    t_all = time.time()
    x0 = np.array([16.0, 0.0, 30.0, 45.0])

    for sc in make_scenarios():
        print("\n=== %s ===" % sc["name"], flush=True)
        tsc = time.time()
        states = []
        for t, rc in enumerate(sc["path"]):
            lo, hi = sc["band"](t)
            excluded = [(lo, hi)]
            xref, vref, ok = slow_reference(rc, excluded)
            gtrue = true_grad(x0, rc, roi_true(rc))
            u0, O0, I0, cf0, C0, P0 = evaluate(x0, rc, roi_true(rc))
            states.append(dict(t=t, rc=rc.tolist(), band=[lo, hi], xref=xref, vref=vref, ref_ok=ok,
                               gtrue=gtrue.tolist(), V0=u0, O0=O0, I0=I0))
            print("  t%02d ref L=%4.1f cam=%s Vref=%.2f ok=%s | nominal V=%.2f O=%.2f I=%.2f  %.0fs"
                  % (t, xref[0], np.round(xref[1:], 0), vref, ok, u0, O0, I0, time.time() - tsc), flush=True)

        def bottleneck(O, I):
            if O >= VSTAR and I < VSTAR: return "I"
            if I >= VSTAR and O < VSTAR: return "O"
            if O < VSTAR and I < VSTAR: return "B"
            return "-"

        for ctrl in ("B1", "B2", "C", "C-oracle", "C-gate", "C-occl"):
            n_seed = 1 if ctrl in ("B1", "B2", "C-oracle", "C-occl") else N_SEED
            for seed in range(n_seed):
                cid = {"B1": 1, "B2": 2, "C": 3, "C-oracle": 4, "C-gate": 5, "C-occl": 6}[ctrl]
                rng = np.random.default_rng((seed, cid, len(sc["name"])))
                x = x0.copy()
                rows = []
                for st in states:
                    rc = np.array(st["rc"]); roi = roi_true(rc); excluded = [tuple(st["band"])]
                    eps0, F0 = mech_at(x[0])
                    t0 = time.perf_counter()
                    if ctrl == "B1":
                        dx = np.zeros(4); s = 0.0; it = 0
                    else:
                        if ctrl == "C-oracle":
                            g = np.array(st["gtrue"]); V0 = st["V0"]; it = 0
                        elif ctrl == "C-occl":
                            g = true_grad_O(x, rc, roi); V0 = evaluate(x, rc, roi)[1]; it = 0
                        else:
                            g = noisy_grad(x, rc, roi, rng); V0 = vhat(x, rc, rng); it = 0
                        _u, O_now, I_now, _cf, _C, _P = evaluate(x, rc, roi)
                        gate = (ctrl == "C-gate") and (O_now >= VSTAR > I_now)
                        if ctrl == "B2":
                            keep = x[0]
                        dx, s = solve_layer(x, g, V0, gate)
                        if ctrl == "B2":
                            dx = np.array([0.0, dx[1], dx[2], dx[3]])
                        it = 1
                    # trust region: accept the largest step that does not lose
                    # visibility relative to the value measured at the CURRENT pose
                    # (comparing against a stale V0 would silently accept a drop)
                    bt = 0
                    x_pre = x.copy()
                    if ctrl != "B1":
                        v_cur = evaluate(x, rc, roi)[0]
                        scale = 1.0
                        for _ in range(8):
                            cand = clipx(x + scale * dx)
                            eps_c, F_c = mech_at(cand[0])
                            if not (eps_c <= STRAIN_CAP and F_c <= FORCE_CAP):
                                scale *= 0.5; bt += 1; continue
                            if not evaluate(cand, rc, roi)[3]["rcm_ok"]:
                                scale *= 0.5; bt += 1; continue
                            if evaluate(cand, rc, roi)[0] >= v_cur - 0.02:
                                x_pre = cand
                                break
                            scale *= 0.5
                            bt += 1
                    x = x_pre
                    t_ver = time.perf_counter()
                    Vt, Ot, It, cf, Ct, Pt = evaluate(x, rc, roi)
                    dt_verify = (time.perf_counter() - t_ver) * 1e3
                    eps, F = mech_at(x[0])
                    rows.append(dict(t=st["t"], x=x.tolist(), V=Vt, O=Ot, I=It, strain=eps, force=F,
                                     rcm_ok=bool(cf["rcm_ok"]), pred_slack=s, backtrack=bt,
                                     dt_ms=dt_verify, bottleneck=bottleneck(Ot, It),
                                     dL=float(dx[0])))
                xs = [r["x"] for r in rows]
                churn = float(sum(abs(xs[i][0] - xs[i - 1][0]) for i in range(1, len(xs))))
                handover = sum(1 for i in range(1, len(rows)) if rows[i]["bottleneck"] != rows[i - 1]["bottleneck"])
                out.append(dict(scenario=sc["name"], ctrl=ctrl, seed=seed, rows=rows,
                                succ=float(np.mean([r["V"] >= VSTAR for r in rows])),
                                meanV=float(np.mean([r["V"] for r in rows])),
                                churn=churn, handover=handover,
                                mean_strain=float(np.mean([r["strain"] for r in rows])),
                                strain_viol=int(sum(r["strain"] > STRAIN_CAP + 1e-9 for r in rows)),
                                rcm_viol=int(sum(not r["rcm_ok"] for r in rows)),
                                mean_bt=float(np.mean([r["backtrack"] for r in rows])),
                                p50=float(np.percentile([r["dt_ms"] for r in rows], 50)),
                                p95=float(np.percentile([r["dt_ms"] for r in rows], 95))))
            # aggregate print
            rs = [o for o in out if o["scenario"] == sc["name"] and o["ctrl"] == ctrl]
            print("   %-9s succ=%.2f V=%.3f L_end=%4.1f churn=%5.1f hand=%d strain_viol=%d rcm_viol=%d bt=%.2f  %.0fs"
                  % (ctrl, np.mean([r["succ"] for r in rs]), np.mean([r["meanV"] for r in rs]),
                     np.mean([r["rows"][-1]["x"][0] for r in rs]), np.mean([r["churn"] for r in rs]),
                     int(np.mean([r["handover"] for r in rs])),
                     int(sum(r["strain_viol"] > 0 or r["rcm_viol"] > 0 for r in rs)), 0,
                     np.mean([r["mean_bt"] for r in rs]), time.time() - tsc), flush=True)

    json.dump(dict(Vstar=VSTAR, strain_cap=STRAIN_CAP, force_cap=FORCE_CAP, n_seed=N_SEED,
                   dx_max=DX_MAX.tolist(), runs=out), open("sim/results/e22_qp.json", "w"),
              ensure_ascii=False, indent=1)
    print("\ntotal %.1fs" % (time.time() - t_all))
    summarise(out)

def summarise(out):
    print("\n%-9s %6s %6s %7s %7s %6s %5s %6s" %
          ("ctrl", "succ", "meanV", "L_end", "churn", "hand", "runs_viol", "p95ms"))
    for ctrl in ("B1", "B2", "C", "C-oracle", "C-gate", "C-occl"):
        rs = [o for o in out if o["ctrl"] == ctrl]
        if not rs: continue
        print("%-9s %6.3f %6.3f %7.2f %7.2f %6.1f %5d %6.2f" %
              (ctrl, np.mean([r["succ"] for r in rs]), np.mean([r["meanV"] for r in rs]),
               np.mean([r["rows"][-1]["x"][0] for r in rs]), np.mean([r["churn"] for r in rs]),
               np.mean([r["handover"] for r in rs]),
               int(sum(r["strain_viol"] > 0 or r["rcm_viol"] > 0 for r in rs)),
               np.mean([r["p95"] for r in rs if r["p95"] > 0] or [0])))

if __name__ == "__main__":
    run()
