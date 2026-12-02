# -*- coding: utf-8 -*-
from pathlib import Path
p = Path("sim/exp_v6_closed_loop.py")
s = p.read_text(encoding="utf-8-sig")
head = s.split("def run(mode, kappa, nsteps=20):", 1)[0]
tail = r'''def _scope_traj(x0, psi_seq, rho, port, kappa, tacc=None):
    """Evaluate one fixed scope pose over the common retraction sequence."""
    hs, vs, rows = [], [], []
    for psi in psi_seq:
        x = np.array(x0, float)
        x[4] = float(psi); x[5] = float(rho)
        e = true_eval(x, port, kappa, tacc)
        hard = bool(e is not None and e["usable_hard"])
        v = 0.0 if e is None else float(e["V"])
        hs.append(1.0 if hard else 0.0); vs.append(v)
        rows.append((float(psi), v, hard))
    return float(np.mean(hs)), float(np.mean(vs)), rows


def _offline_fixed_scope(port, kappa, psi_seq, rho):
    """Offline best single fixed scope for the whole dynamic pull sequence.

    B0 must not freeze the target state.  The target follows the same 20-step
    arc-fold plan as every other baseline; only (beta, s, roll) are held fixed.
    Selection is lexicographic: trajectory hard-success fraction first, then
    mean V.  This is a deliberately strong, non-causal baseline.
    """
    best = None
    t0 = time.perf_counter()
    for beta in np.arange(20.0, 35.1, 2.5):
        for s_ins in np.arange(80.0, 220.1, 20.0):
            for roll in (-20.0, -10.0, 0.0, 10.0, 20.0):
                x0 = np.array([beta, 180.0, s_ins, roll, psi_seq[0], rho])
                h, v, _ = _scope_traj(x0, psi_seq, rho, port, kappa)
                key = (h, v)
                if best is None or key > best[0]:
                    best = (key, x0.copy())
    if best is not None:
        b0 = best[1]
        for beta in np.arange(max(20.0, b0[0] - 2.5), min(35.0, b0[0] + 2.5) + 0.1, 1.25):
            for s_ins in np.arange(max(80.0, b0[2] - 20.0), min(220.0, b0[2] + 20.0) + 0.1, 10.0):
                for roll in np.arange(max(-25.0, b0[3] - 10.0), min(25.0, b0[3] + 10.0) + 0.1, 5.0):
                    x0 = np.array([beta, 180.0, s_ins, roll, psi_seq[0], rho])
                    h, v, _ = _scope_traj(x0, psi_seq, rho, port, kappa)
                    key = (h, v)
                    if key > best[0]:
                        best = (key, x0.copy())
    return best, float(time.perf_counter() - t0)


def run(mode, kappa, nsteps=20):
    port = np.asarray(s6.PORTS["U_mid"][0], float)
    psi_seq = np.linspace(20.0, 140.0, int(nsteps))
    rho = 16.0
    x = np.array([22.0, 180.0, 190.0, 0.0, psi_seq[0], rho])
    nominal = x.copy()
    tacc = dict(grad=0.0, qp=0.0, verify=0.0, step=0.0, n=0, qp_iters=0)
    offline = dict(used=False, sec=0.0, hard=None, meanV=None, x=None)
    fixed = nominal.copy()
    if mode == "B0":
        best, sec = _offline_fixed_scope(port, kappa, psi_seq, rho)
        if best is not None:
            fixed = best[1]
            offline = dict(used=True, sec=float(sec), hard=float(best[0][0]),
                           meanV=float(best[0][1]), x=[float(v) for v in fixed])
        print("B0 offline fixed hard %.3f meanV %.3f x=%s (%.1f s)" %
              (offline["hard"] or -1, offline["meanV"] or -1,
               np.round(fixed, 2), sec), flush=True)
    oracle = fixed.copy()
    rows = []
    for k in range(nsteps):
        t0 = time.perf_counter()
        psi_k = float(psi_seq[k])
        if mode == "B0":
            fixed[4] = psi_k; fixed[5] = rho
            e = true_eval(fixed, port, kappa, tacc)
            x_used = fixed
        elif mode == "B1":
            fixed[4] = psi_seq[0]; fixed[5] = rho
            e = true_eval(fixed, port, kappa, tacc)
            x_used = fixed
        elif mode == "B2":
            fixed[4] = psi_k; fixed[5] = rho
            e = true_eval(fixed, port, kappa, tacc)
            x_used = fixed
        elif mode == "B2o":
            bb = s6.search_pose(port, s6.DELTAS[1], psi_k, rho,
                                kappa=kappa, require_hard=False, refine=1)
            if bb is not None:
                uu = np.asarray(bb["shaft"], float)
                oracle[:] = [float(bb["beta"]),
                             float(np.degrees(np.arctan2(uu[1], uu[0]))),
                             float(bb["s"]), float(bb["roll"]), psi_k, rho]
            e = true_eval(oracle, port, kappa, tacc)
            x_used = oracle
        elif mode == "B3":
            x[4] = psi_k; x[5] = rho
            if k <= nsteps // 2:
                # Pull-only phase: scope stays at its nominal pose.
                x[:4] = nominal[:4]
                e = true_eval(x, port, kappa, tacc)
            else:
                # Aim-only phase: the retraction is frozen at the plan's end.
                x[4] = psi_seq[-1]; x[5] = rho
                x_try, _, _ = qp_step(x, port, kappa, tacc)
                x_try[4] = psi_seq[-1]; x_try[5] = rho
                e_try = true_eval(x_try, port, kappa, tacc)
                e_old = true_eval(x, port, kappa, tacc)
                if _better(e_try, e_old):
                    x, e = x_try, e_try
                else:
                    e = e_old
            x_used = x
        else:
            if mode == "C":
                # Slow layer: follow the clinical pull plan with a 20 deg lead,
                # rather than jumping the fold to 75 deg at the first sample.
                lead = min(100.0, psi_k + 20.0)
                x[4] = max(float(x[4]), lead)
                x = project(x)
            x_try, rnorm, J = qp_step(x, port, kappa, tacc)
            e_try = true_eval(x_try, port, kappa, tacc)
            e_old = true_eval(x, port, kappa, tacc)
            best_x, best_e = x_try, e_try
            for scale in (1.0, 0.6, 0.3, 0.1):
                xx = project(x + scale * (x_try - x))
                ee = true_eval(xx, port, kappa, tacc)
                if _better(ee, best_e):
                    best_x, best_e = xx, ee
            if _better(best_e, e_old):
                x, e = best_x, best_e
            else:
                e = e_old
            x_used = x
        tacc["step"] += time.perf_counter() - t0
        tacc["n"] += 1
        rows.append(dict(
            k=k, x=[float(v) for v in x_used],
            psi=float(x_used[4]), rho=float(x_used[5]),
            V=None if e is None else float(e["V"]),
            hard=False if e is None else bool(e["usable_hard"]),
            exposed=None if e is None else float(e["exposed"]),
            geom_exposed=None if e is None else float(e["geom_exposed"]),
            theta=None if e is None else e["theta"],
            depth=None if e is None else float(e["depth"]),
            beta=None if e is None else float(e["beta"]),
            roll=None if e is None else float(e["roll"]),
            rod=None if e is None else float(e.get("rod_clearance", float("nan"))),
            clearance=None if e is None else float(e.get("clearance", float("nan"))),
            sight_rod=None if e is None else float(e.get("sight_rod_clearance", float("nan")))))
        if k % 5 == 0:
            print("  %s step %2d V=%s psi=%.1f (%.2f s)" %
                  (mode, k, "NA" if e is None else "%.2f" % e["V"], x_used[4],
                   tacc["step"]), flush=True)
    vs = np.array([r["V"] if r["V"] is not None else 0.0 for r in rows])
    hards = np.array([1.0 if r["hard"] else 0.0 for r in rows])
    return dict(rows=rows, succ=float(hards.mean()), meanV=float(vs.mean()),
                psi_end=float(rows[-1]["psi"]), psi_seq=[float(v) for v in psi_seq],
                rho_ref=float(rho), offline=offline,
                definition=("fixed scope over dynamic pull sequence" if mode == "B0"
                            else "nominal fixed scope, no pull" if mode == "B1"
                            else "nominal fixed scope + pull plan" if mode == "B2"
                            else "per-state offline 4-DoF re-aim" if mode == "B2o"
                            else "pull-then-aim serial" if mode == "B3"
                            else "joint QP, slow plan seed" if mode == "C"
                            else "joint QP, local only"),
                timing={k2: float(v) / max(1, int(tacc["n"]))
                        for k2, v in tacc.items()
                        if k2 not in ("qp_iters", "n")},
                qp_iters=int(tacc["qp_iters"]),
                timing_unit="s/step")


def main():
    t0 = time.time()
    out = {}
    for kappa in (1.0, 0.0):
        kk = {}
        for mode in ("B0", "B1", "B2", "B2o", "B3", "C", "C-local"):
            print("running kappa=%.0f %s" % (kappa, mode), flush=True)
            kk[mode] = run(mode, kappa)
            print("%-7s succ %5.1f%% meanV %.3f psi_end %.1f" %
                  (mode, 100 * kk[mode]["succ"], kk[mode]["meanV"],
                   kk[mode]["psi_end"]), flush=True)
        out["kappa%d" % int(kappa)] = kk
    json.dump(dict(version="v6.0", port="U_mid", delta=s6.DELTAS[1],
                   nsteps=20, psi_plan=[20.0 + (140.0 - 20.0) * i / 19.0
                                        for i in range(20)],
                   rho_plan=16.0,
                   results=out, wall_sec=float(time.time() - t0)),
              open(os.path.join(RES, "e64_v6_closed_loop.json"), "w",
                   encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote e64_v6_closed_loop.json")


if __name__ == "__main__":
    main()
'''
p.write_text(head + tail, encoding="utf-8")
print("patched", p, "chars", len(head + tail))
