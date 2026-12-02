# -*- coding: utf-8 -*-
"""E51: lateral target shift x kappa x scope type; fixed pose vs per-state search."""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
RES = os.path.join(HERE, "results")
import scene_v5 as s5
import metrics_v5 as m

LS = [16, 20, 24, 28, 32, 36, 40, 44]
DXS = [0, -12, -24, -36]
PORTS = list(s5.PORTS)
DELTAS = s5.DELTAS
KAPPAS = [0.0, 1.0]

def best_at(P, port, delta, pos, nrm, t, u0, kappa=0.0, derotate=True, exposed=None):
    if kappa < 0.5 and exposed is not None and float(np.mean(exposed)) < 0.90:
        return None
    return s5.search_pose(P, port, delta, pos, nrm, t, u0, s_range=(60, 240),
                          polar_max=30.0, n_polar=5, n_az=14, n_s=18,
                          require_hard=True, derotate=derotate, kappa=kappa)

def eval_fixed(P, port, delta, C, roll, pos, nrm, kappa=0.0, derotate=True):
    if not (0.0 <= C[2] <= 85.0):
        return None
    ax = s5.roll_axis(s5.unit(C - port), delta, roll)
    if ax[2] >= -1e-6:
        return None
    if m.clearance_along_shaft(P, C, port) <= 0:
        return None
    e = m.evaluate(P, C, port, delta, roll, pos, nrm, kappa=kappa, derotate=derotate)
    e["tip"] = C.copy(); e["axis"] = ax
    return e

def main():
    t0 = time.time(); rows = []
    for port_name in PORTS:
        port = np.array(s5.PORTS[port_name][0], float)
        u0 = s5.access_dir(port_name)
        for delta in DELTAS:
            for kappa in KAPPAS:
                for dx in DXS:
                    # reference state at L=32: choose one fixed pose for this (port,delta,kappa,dx)
                    P32 = s5.mesh(32)
                    pos32, nrm32, t32, _ = s5.target_patch(dx, 0, P32, lam=kappa)
                    bref = best_at(P32, port, delta, pos32, nrm32, t32, u0, kappa=kappa)
                    if bref is None:
                        C = None; roll = None
                    else:
                        C = np.asarray(bref["tip"], float); roll = float(bref["roll"])
                    for L in LS:
                        P = s5.mesh(L)
                        pos, nrm, t, n = s5.target_patch(dx, 0, P, lam=kappa)
                        sep, clr = s5.separation_mask(P, pos, 4.0)
                        b = best_at(P, port, delta, pos, nrm, t, u0, kappa=kappa, exposed=sep)
                        f = (None if C is None else
                             eval_fixed(P, port, delta, C, roll, pos, nrm, kappa=kappa))
                        row = dict(port=port_name, delta=delta, kappa=kappa, dx=dx, L=L,
                                   exposed=(1.0 if kappa >= 0.5 else float(sep.mean())),
                                   sep_frac=float(sep.mean()), gap_min=float(clr.min()),
                                   target=t.tolist(), normal=n.tolist(),
                                   fixed=dict(V=None if f is None else float(f["V"]),
                                              theta=None if f is None or f["theta"] is None else float(f["theta"]),
                                              alpha=None if f is None else float(f["alpha"]),
                                              usable_hard=False if f is None else bool(f["usable_hard"]),
                                              cover=None if f is None else float(f["cover"]),
                                              ctr=None if f is None else float(f["ctr"])),
                                   reaim=dict(V=None if b is None else float(b["V"]),
                                              theta=None if b is None or b["theta"] is None else float(b["theta"]),
                                              alpha=None if b is None else float(b["alpha"]),
                                              usable_hard=False if b is None else bool(b["usable_hard"]),
                                              cover=None if b is None else float(b["cover"]),
                                              ctr=None if b is None else float(b["ctr"]),
                                              beta=None if b is None else float(b["beta"]),
                                              depth=None if b is None else float(b["depth"]),
                                              tip=None if b is None else np.asarray(b["tip"], float).tolist(),
                                              roll=None if b is None else float(b["roll"])))
                        rows.append(row)
                    print("%-7s d%2d k%.0f dx%3d  %.1fs" % (port_name, delta, kappa, dx, time.time()-t0), flush=True)
    out = dict(version="v5.0", L=LS, dx=DXS, deltas=DELTAS, kappas=KAPPAS,
               Vstar=s5.VSTAR, rows=rows, wall_sec=float(time.time()-t0))
    json.dump(out, open(os.path.join(RES, "e51_v5_dx.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("wrote e51_v5_dx.json rows=%d" % len(rows))

if __name__ == "__main__":
    main()
