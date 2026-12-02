# -*- coding: utf-8 -*-
"""E50: v5 main grid -- clinical flat-entry ports x 0/30/70 scopes x kappa x L.

Every entry is the best reachable pose under the v5 constraints (RCM at the
trocar, shaft length, tissue clearance, working-distance band) and is written
verbatim to JSON.  Nothing is post-processed or hand-tuned.
"""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
RES = os.path.join(HERE, "results")
import scene_v5 as s5

LS = [0, 8, 16, 20, 24, 28, 32, 36, 40, 44]
KAPPAS = [0.0, 1.0]

def main():
    t0 = time.time(); rows = []
    for port_name in s5.PORTS:
        port = np.array(s5.PORTS[port_name][0], float)
        u0 = s5.access_dir(port_name)
        for delta in s5.DELTAS:
            for kappa in KAPPAS:
                for L in LS:
                    P = s5.mesh(L)
                    pos, nrm, t, n = s5.target_patch(0, 0, P, lam=kappa)
                    sep, clr = s5.separation_mask(P, pos, 4.0)
                    best = None
                    if L > 0:
                        # The bed must be clear of the flap for BOTH boundary
                        # conditions; kappa only changes whether the bed follows
                        # the pull, not whether a closed flap hides it.
                        exposed_ok = bool(sep.mean() >= 0.90)
                        best = s5.search_pose(P, port, delta, pos, nrm, t, u0,
                                             s_range=(60, 240), polar_max=30.0,
                                             n_polar=6, n_az=16, n_s=22,
                                             require_hard=True, kappa=kappa) if exposed_ok else None
                    row = dict(port=port_name, delta=delta, kappa=kappa, L=L,
                               beta_nom=s5.PORTS[port_name][1],
                               target=t.tolist(), normal=n.tolist(),
                               exposed=float(sep.mean()),
                               sep_frac=float(sep.mean()), gap_min=float(clr.min()))
                    if best is None:
                        row.update(V=None, visible=None, cover=None, vis_frac=None,
                                   usable_hard=False, inc_ok_frac=None,
                                   theta=None, theta_max=None, alpha=None,
                                   depth=None, ctr=None, res_center=None,
                                   roll=None, roll_eff=None, standoff=None,
                                   beta=None, tip=None, axis=None, shaft=None,
                                   s=None, clearance=None, camera_roll=None,
                                   bevel_down_gap=None, bevel_down=False,
                                   mean_theta=None, max_theta=None)
                    else:
                        row.update(V=float(best["V"]), visible=float(best["visible"]),
                                   roll_sign=float(best["roll"]),
                                   inplane_roll=float(best["inplane_roll"]),
                                   camera_roll=float(best["camera_roll"]),
                                   bevel_down_gap=float(best.get("bevel_down_gap", float("nan"))),
                                   bevel_down=bool(best.get("bevel_down", False)),
                                   mean_theta=float(best["theta"]) if best["theta"] is not None else None,
                                   max_theta=float(best["theta_max"]) if best["theta_max"] is not None else None,
                                   roll_pen=float(best["roll_pen"]),
                                   cover=float(best["cover"]), vis_frac=float(best["vis_frac"]),
                                   usable_hard=bool(best["usable_hard"]),
                                   inc_ok_frac=float(best["inc_ok_frac"]),
                                   theta=(None if best["theta"] is None else float(best["theta"])),
                                   theta_max=(None if best["theta_max"] is None else float(best["theta_max"])),
                                   alpha=float(best["alpha"]), depth=float(best["depth"]),
                                   ctr=float(best["ctr"]), res_center=float(best["res_center"]),
                                   roll=float(best["roll"]), roll_eff=float(best["roll_eff"]),
                                   standoff=float(best["standoff"]), beta=float(best["beta"]),
                                   tip=np.asarray(best["tip"], float).tolist(),
                                   axis=np.asarray(best["axis"], float).tolist(),
                                   shaft=np.asarray(best["shaft"], float).tolist(),
                                   s=float(best["s"]), clearance=float(best["clearance"]))
                    rows.append(row)
                print("%-8s d=%2.0f k=%.1f  %.1fs" % (port_name, delta, kappa, time.time()-t0), flush=True)
    out = dict(version="v5.1", Vstar=s5.VSTAR, theta_max=s5.THETA_MAX,
               fov_half=s5.FOV_HALF, L=LS, kappas=KAPPAS, deltas=s5.DELTAS,
               ports={k: dict(pos=v[0], beta=v[1], az=v[2]) for k, v in s5.PORTS.items()},
               rows=rows, wall_sec=float(time.time()-t0))
    json.dump(out, open(os.path.join(RES, "e50_v5_grid.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("wrote e50_v5_grid.json  rows=%d" % len(rows))

if __name__ == "__main__":
    main()
