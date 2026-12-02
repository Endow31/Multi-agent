# -*- coding: utf-8 -*-
"""V4 main grid on scene_v4 (single source of truth).

Outputs e40_grid.json: 4 ports x 3 bevels x 12 L x 4 dx.
"""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_v4 as sv

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
LS = [0, 4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44]
DXS = [0, -8, -16, -24]

def phase(v):
    if v >= sv.VSTAR: return "A_usable"
    if v >= 0.5: return "B_partial"
    return "C_blocked"

def run():
    t0 = time.time(); out = {}
    for pname, xyz in sv.PORTS.items():
        for delta in sv.DELTAS:
            key = "%s_d%02d" % (pname, int(delta))
            rows = []
            for L in LS:
                P = sv.mesh(L)
                for dx in DXS:
                    r = sv.best_view(P, delta, dx, L, kappa=1.0, port=xyz)
                    if r is None:
                        rows.append(dict(L=L, dx=dx, usable=0.0, theta=None,
                                         alpha=None, fov=0.0, occluded=1.0,
                                         tip=None, shaft=None, phase="C_blocked"))
                        continue
                    v = r["v"]
                    rows.append(dict(L=L, dx=dx, usable=v["usable"], theta=v["theta"],
                                     alpha=v["alpha"], fov=v["fov"],
                                     occluded=v["occluded"], tip=r["tip"].tolist(),
                                     shaft=float(np.linalg.norm(r["tip"] - r["port"])),
                                     phase=phase(v["usable"])))
            vs = np.array([r["usable"] for r in rows])
            out[key] = dict(port=pname, port_xyz=xyz, delta=delta, rows=rows,
                            n_ok=int((vs >= sv.VSTAR).sum()), meanV=float(vs.mean()))
            print("%-14s n>=.9 %2d/%2d  meanV %.3f  (%.0fs)" %
                  (key, out[key]["n_ok"], len(rows), out[key]["meanV"], time.time() - t0), flush=True)
    json.dump(dict(Vstar=sv.VSTAR, deltas=sv.DELTAS, ports=sv.PORTS,
                   L=LS, dx=DXS, results=out),
              open(os.path.join(RES, "e40_grid.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("wrote e40_grid.json", time.time() - t0)

if __name__ == "__main__":
    run()
