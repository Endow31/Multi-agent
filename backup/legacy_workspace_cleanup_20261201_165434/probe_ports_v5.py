import sys
import numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
import metrics_v5 as m

P = s5.mesh(24.0)
pos, nrm, t, n = s5.target_patch(0.0, 0.0, P, lam=1.0)

print("port      delta  best_roll  beta   theta  V     ctr   depth  roll")
for name, (pp, beta_nom, az) in s5.PORTS.items():
    port = np.array(pp, float)
    for delta in (0.0, 30.0, 70.0):
        best = None
        for frac in np.linspace(0.45, 0.9, 10):
            for daz in (-10, 0, 10):
                el = np.deg2rad(beta_nom + daz * 0.0)
                azr = np.deg2rad(az + daz)
                u = np.array([np.cos(el) * np.cos(azr), np.cos(el) * np.sin(azr), -np.sin(el)])
                # aim shaft at a point near the target along the access direction
                v = t - port
                # choose tip distance so the shaft elevation equals beta_nom
                s = (t - port) @ u
                C = port + s * u if s > 20 else None
                if C is None:
                    continue
                for roll in np.arange(-180, 180, 5.0):
                    if not m.look_down(C, port, delta, roll):
                        continue
                    e = m.evaluate(P, C, port, delta, roll, pos, nrm)
                    if e["V"] <= 0:
                        continue
                    key = (e["V"], e["ctr"], -abs(e["beta"] - beta_nom))
                    if best is None or key > best[0]:
                        best = (key, roll, e)
        if best is None:
            print("%-9s %5.0f   none" % (name, delta))
            continue
        _, roll, e = best
        print("%-9s %5.0f  %8.1f  %4.1f  %5.1f  %.2f  %.2f  %5.1f  %5.1f" % (
            name, delta, roll, e["beta"], e["theta"] or -1, e["V"], e["ctr"], e["depth"], e["roll"]))
