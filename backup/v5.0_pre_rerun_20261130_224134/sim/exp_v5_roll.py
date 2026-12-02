# -*- coding: utf-8 -*-
"""E50b: roll study on the final v5 model.

For every grid state we compare the target-seeking roll (the bevel must aim at
the ROI) with the horizon-upright roll (a surgeon's natural choice when the
flat approach makes it possible), under both a scope-mounted camera (no
derotation) and electronic derotation.  This separates two questions that were
mixed in the draft: does the 30/70 deg scope need roll to aim, and how much
image tilt does that roll leave?
"""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
RES = os.path.join(HERE, "results")
import scene_v5 as s5
import metrics_v5 as m


def upright_roll(u, delta):
    u = s5.unit(u)
    # For delta=0 the optical axis is independent of roll, but the camera head
    # still rotates with the shaft.  Scanning the circle gives two equivalent
    # image orientations (+/-180 deg), and -180 is the horizon-upright branch
    # for a shaft-mounted camera whose head is upside-down at roll=0.  Returning
    # the canonical 0 here was a degenerate-branch bug: it made "upright without
    # derotation" look perfectly level for a 0 deg scope.

    ref = np.array([1.0, 0.0, 0.0])
    w = ref - (ref @ u) * u
    if np.linalg.norm(w) < 1e-8:
        w = np.cross(u, np.array([0.0, 0.0, 1.0]))
    w = s5.unit(w); v = np.cross(u, w)
    best = None
    for rr in np.linspace(-180.0, 180.0, 721):
        ax = s5.roll_axis(u, delta, rr)
        up = np.array([0.0, 0.0, 1.0]) - ax[2] * ax
        if np.linalg.norm(up) < 1e-9:
            up = w
        up = s5.unit(up)
        val = float(up @ (np.cos(np.deg2rad(rr)) * w + np.sin(np.deg2rad(rr)) * v))
        if best is None or val > best[0]:
            best = (val, rr)
    return float(best[1])


def evaluate_roll(P, port, delta, C, roll, pos, nrm, kappa, derotate):
    ax = s5.roll_axis(s5.unit(C - port), delta, roll)
    if ax[2] >= -1e-6:
        return None
    if m.clearance_along_shaft(P, C, port) <= 0:
        return None
    e = m.evaluate(P, C, port, delta, roll, pos, nrm, kappa=kappa, derotate=derotate)
    e["axis"] = ax
    return e


def main():
    g = json.load(open(os.path.join(RES, "e50_v5_grid.json"), encoding="utf-8"))
    rows = []
    t0 = time.time()
    for r in g["rows"]:
        if r.get("tip") is None:
            continue
        P = s5.mesh(r["L"])
        pos, nrm, t, n = s5.target_patch(0, 0, P, lam=r["kappa"])
        port = np.array(s5.PORTS[r["port"]][0], float)
        C = np.array(r["tip"], float)
        u = s5.unit(C - port)
        r_aim = float(r["roll"])
        r_up = upright_roll(u, r["delta"])
        rec = dict(port=r["port"], delta=r["delta"], kappa=r["kappa"], L=r["L"])
        for tag, roll in (("aim", r_aim), ("up", r_up)):
            for der in (True, False):
                name = "%s_%s" % (tag, "der" if der else "raw")
                e = evaluate_roll(P, port, r["delta"], C, roll, pos, nrm,
                                  r["kappa"], der)
                rec[name] = None if e is None else dict(
                    V=float(e["V"]), cover=float(e["cover"]), ctr=float(e["ctr"]),
                    inplane=float(e["inplane_roll"]),
                    hard=bool(e["usable_hard"]),
                    theta=None if e["theta"] is None else float(e["theta"]))
        rec["roll_aim"] = r_aim
        rec["roll_up"] = r_up
        rec["droll"] = float(((r_up - r_aim + 180.0) % 360.0) - 180.0)
        rows.append(rec)
        if len(rows) % 40 == 0:
            print("done", len(rows), "%.1fs" % (time.time()-t0), flush=True)
    json.dump(dict(version="v5.0", rows=rows, wall_sec=float(time.time()-t0)),
              open(os.path.join(RES, "e53_v5_roll.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("wrote e53_v5_roll.json rows=%d" % len(rows))


if __name__ == "__main__":
    main()
