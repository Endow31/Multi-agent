# -*- coding: utf-8 -*-
"""v6.2 event-triggered slow-layer rescue study."""
from __future__ import annotations
import os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import protocol_v62 as P
import scene_v62 as s62
import tissue_3d_v62 as tis
import controller_v62 as ctrl

CASES = (
    ("trap_Uleft", "U_left", [1.9908004919880442, -0.9899142177060067]),
    ("trap_Uleft2", "U_left", [-5.0, 4.0]),
    ("low_Llow", "L_low", [0.0, 0.0]),
    ("low_Llow2", "L_low", [4.0, 5.0]),
)


def _run(port, gidx, x0, events):
    t0 = time.perf_counter()
    if events:
        x, e, r = ctrl.run_joint_events(port, gidx, x0, budget=14)
    else:
        e0 = ctrl.evaluate(port, gidx, x0)
        x, e, r = P.run_joint(port, gidx, x0, e0)
    r["wall"] = float(time.perf_counter() - t0)
    r["x_final"] = [float(v) for v in x]
    return r


def main():
    t0 = time.perf_counter()
    out = dict(version="v6.2", experiment="e62_v62_events",
               kappa=1.0, delta=30.0, cases=[], wall_sec=0.0)
    for name, pname, lesion in CASES:
        s62.set_kappa(1.0); s62.DELTA = 30.0
        P.set_lesion(lesion)
        port = P.trial_port(pname)
        gidx = tis.model().node_at(72.0, 0.0)
        x0, e0 = ctrl.initial_scope(port, gidx)
        if x0 is None:
            out["cases"].append(dict(name=name, port=pname, lesion=list(lesion), skipped=True))
            continue
        local = _run(port, gidx, x0, False)
        ev = _run(port, gidx, x0, True)
        out["cases"].append(dict(name=name, port=pname, lesion=list(lesion), skipped=False,
                                 local=local, events=ev,
                                 gain_V=float(ev["V"] - local["V"]),
                                 gain_hard=int(bool(ev["hard"]) - bool(local["hard"]))))
        print("  %-12s local V %.3f hard %d (%.2fs) | events V %.3f hard %d repl %d (%.2fs) gain %.3f"
              % (name, local["V"], local["hard"], local["wall"], ev["V"], ev["hard"],
                 ev.get("replans", 0), ev["wall"], ev["V"] - local["V"]), flush=True)
    out["wall_sec"] = time.perf_counter() - t0
    P.save("e62_v62_events.json", out)


if __name__ == "__main__":
    main()