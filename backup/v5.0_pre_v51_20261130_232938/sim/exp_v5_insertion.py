# -*- coding: utf-8 -*-
"""E52: along-shaft insertion vs incidence.  Fixed shaft direction and port;
only insertion s changes.  Reports theta, centering, depth and exposure."""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
RES = os.path.join(HERE, "results")
import scene_v5 as s5
import metrics_v5 as m

PORT_NAMES = ["U_mid", "U_left"]
DELTAS = [0.0, 30.0, 70.0]
KS = [0.0, 1.0]
LS = [20, 28, 36, 44]
S_OFF = [-60, -40, -20, 0, 20, 40]   # mm along shaft relative to the reference tip

def ref_tip(P, port_name, delta, pos, nrm, t, kappa=0.0):
    port = np.array(s5.PORTS[port_name][0], float)
    u0 = s5.access_dir(port_name)
    b = s5.search_pose(P, port, delta, pos, nrm, t, u0, s_range=(60, 240),
                       polar_max=24.0, n_polar=4, n_az=12, n_s=16,
                       require_hard=True, kappa=kappa)
    return None if b is None else b

def main():
    t0 = time.time(); rows = []
    for pn in PORT_NAMES:
        port = np.array(s5.PORTS[pn][0], float)
        u0 = s5.access_dir(pn)
        for k in KS:
            for L in LS:
                P = s5.mesh(L)
                pos, nrm, t, n = s5.target_patch(0, 0, P, lam=k)
                for delta in DELTAS:
                    b = ref_tip(P, pn, delta, pos, nrm, t, kappa=k)
                    if b is None:
                        for off in S_OFF:
                            rows.append(dict(port=pn, delta=delta, kappa=k, L=L, ds=off,
                                             V=None, theta=None, alpha=None, ctr=None,
                                             depth=None, beta=None, tip=None,
                                             plausible=False))
                        continue
                    u = np.asarray(b["u"], float)
                    for off in S_OFF:
                        C = port + (float(b["s"]) + off) * u
                        if not (0.0 <= C[2] <= 85.0):
                            rows.append(dict(port=pn, delta=delta, kappa=k, L=L, ds=off,
                                             V=None, theta=None, alpha=None, ctr=None,
                                             depth=None, beta=None, tip=C.tolist(),
                                             plausible=False))
                            continue
                        r = s5.best_roll(u, delta, C, t)
                        ax = s5.roll_axis(u, delta, r)
                        cl = m.clearance_along_shaft(P, C, port)
                        e = m.evaluate(P, C, port, delta, r, pos, nrm, kappa=k)
                        plaus = (ax[2] < -1e-6 and cl > 0 and 35.0 <= e["depth"] <= 130.0
                                 and e["inc_ok_frac"] >= m.MIN_INC_FRAC)
                        rows.append(dict(port=pn, delta=delta, kappa=k, L=L, ds=off,
                                         V=float(e["V"]), theta=None if e["theta"] is None else float(e["theta"]),
                                         theta_max=None if e["theta_max"] is None else float(e["theta_max"]),
                                         alpha=float(e["alpha"]), ctr=float(e["ctr"]),
                                         cover=float(e["cover"]), depth=float(e["depth"]),
                                         beta=float(e["beta"]), roll=float(r),
                                         tip=C.tolist(), clearance=float(cl),
                                         plausible=bool(plaus)))
                    print("%-6s k%.0f L%2d d%2.0f %.1fs" % (pn, k, L, delta, time.time()-t0), flush=True)
    json.dump(dict(version="v5.0", ports=PORT_NAMES, deltas=DELTAS, kappas=KS,
                   L=LS, ds=S_OFF, rows=rows, wall_sec=float(time.time()-t0)),
              open(os.path.join(RES, "e52_v5_insertion.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("wrote e52_v5_insertion.json rows=%d" % len(rows))

if __name__ == "__main__":
    main()
