import sys
import numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
import metrics_v5 as m

P = s5.mesh(24.0)
pos, nrm, t, n = s5.target_patch(0.0, 0.0, P, lam=1.0)
print("target =", np.round(t, 2), "normal =", np.round(n, 3))
for name in s5.PORTS:
    port = np.array(s5.PORTS[name][0], float)
    u = s5.access_dir(name)
    s = float((t - port) @ u)
    C = port + s * u if s > 0 else None
    print("\n%s port=%s u=%s s=%.1f beta=%.1f" % (name, np.round(port,1), np.round(u,3), s,
          np.degrees(np.arcsin(abs(u[2])))))
    if C is None:
        continue
    print("   tip =", np.round(C, 2), " shaft_len=%.1f" % np.linalg.norm(C-port))
    for delta in (0.0, 30.0, 70.0):
        downs = [r for r in np.arange(-180,180,5.0) if m.look_down(C, port, delta, r)]
        if not downs:
            # how close can we get?
            zs = [s5.roll_axis(s5.unit(C-port), delta, r)[2] for r in np.arange(-180,180,5.0)]
            print("   d=%2.0f  no downward roll; best axis_z=%+.3f" % (delta, max(zs)))
            continue
        e = m.evaluate(P, C, port, delta, downs[len(downs)//2], pos, nrm)
        print("   d=%2.0f  downward rolls=%3d  V=%.2f vis=%.2f theta=%.1f res=%.2f depth=%.1f" % (
            delta, len(downs), e["V"], e["visible"], e["theta"] or -1, e["res_mean"], e["depth"]))
