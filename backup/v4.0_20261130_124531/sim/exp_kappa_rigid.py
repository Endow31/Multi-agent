# -*- coding: utf-8 -*-
"""E35: how much of the rigid-scope failure is caused by the moving ROI?

At a fixed port + bevel, compare kappa = 0 (v3.1 idealisation) with
kappa = 0.25/0.5/1.0.  This isolates the material-coupling effect instead of
conflating it with port choice or scope bevel.  kappa=0 is the debugging
reference: it must reproduce the old "fixed world plane" behaviour.
"""
import importlib.util, numpy as np, json, os, time

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")

def load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

e34 = load("e34", os.path.join(HERE, "exp_fixed_port.py"))
e33 = e34.e33; rs = e34.rs; fs = e34.fs; mesh = e34.mesh
VSTAR = e34.VSTAR
PORT = [85.0, -20.0, 90.0]        # P_high: the best 30-deg port in E34
KAPPAS = [0.0, 0.25, 0.5, 1.0]


def run():
    t0 = time.time()
    rows = []
    for kappa in KAPPAS:
        for delta in (30.0, 70.0):
            for L in [0, 4, 8, 16, 20, 24, 28, 32, 36, 40, 44]:
                for dx in [0, -8, -16, -24]:
                    r = e34.best_fixed(PORT, delta, dx, L, kappa=kappa)
                    r.update(kappa=kappa, phase=e34.phase(r["usable"]))
                    rows.append(r)
        print("kappa %.2f done  %.1fs" % (kappa, time.time() - t0), flush=True)
    # isolate the marginal effect of the coupling on I, with the camera frozen
    frozen = []
    for kappa in KAPPAS:
        for L in [8, 16, 24, 32, 40, 44]:
            Pms = mesh(L)
            pos, nrm, t, n = e33.state_geometry(Pms, 0.0, kappa)
            # a camera aligned with the target normal at a fixed 60 mm
            C = t + 60.0 * n
            u = rs.unit(C - np.array(PORT, float))
            sc = rs.RigidScope(PORT, 30.0, 0.0)
            v = sc.evaluate(C, pos, nrm, occluder=Pms[fs.TRIS], occlusion=False)
            frozen.append(dict(kappa=kappa, L=L, theta=v["theta"], incidence=v["incidence"]))
    json.dump(dict(Vstar=VSTAR, port=PORT, kappas=KAPPAS, rows=rows, frozen=frozen),
              open(os.path.join(RES, "e35_kappa.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("wrote e35_kappa.json %.1fs" % (time.time() - t0))


if __name__ == "__main__":
    run()
