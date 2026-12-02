from pathlib import Path
p=Path('sim/scene_v5.py'); s=p.read_text(encoding='utf-8')
s += '''


def best_roll(u, delta_deg, C, target):
    """Roll that points the delta-cone axis as close as possible at target."""
    u = unit(u); d = np.deg2rad(delta_deg)
    ref = np.array([1.0, 0.0, 0.0])
    w = ref - (ref @ u) * u
    if np.linalg.norm(w) < 1e-8:
        w = np.cross(u, np.array([0.0, 0.0, 1.0]))
    w = unit(w); v = np.cross(u, w)
    q = np.asarray(target, float) - np.asarray(C, float)
    q = q - (q @ u) * u
    if np.linalg.norm(q) < 1e-8:
        return 0.0
    q = unit(q)
    r = np.rad2deg(np.arctan2(q @ v, q @ w))
    return float(((r + 180.0) % 360.0) - 180.0)


def search_pose(P, port, delta, pos, nrm, target, nominal_u, s_range=(50, 170),
                polar_max=32.0, n_polar=8, n_az=20, n_s=25, down_only=True):
    """4-DoF rigid-scope search: shaft direction (2) + insertion (1) + roll (1).

    The shaft must pass through the trocar, so a pose is u (unit, port->tip),
    s (insertion) and roll.  The bevel roll is set analytically to aim the
    delta-cone at the target.  This is the search that a real 30/70 deg scope
    needs; sampling only along the port-target line would force the bevel to
    look away from the bed.
    """
    import metrics_v5 as m
    nominal_u = unit(nominal_u)
    a = np.array([0.0, 0.0, 1.0]) if abs(nominal_u[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = unit(np.cross(nominal_u, a)); e2 = np.cross(nominal_u, e1)
    dirs = [nominal_u]
    for pol in np.linspace(polar_max / n_polar, polar_max, n_polar):
        for az in np.linspace(0, 360, n_az, endpoint=False):
            dirs.append(unit(np.cos(np.deg2rad(pol)) * nominal_u +
                             np.sin(np.deg2rad(pol)) *
                             (np.cos(np.deg2rad(az)) * e1 + np.sin(np.deg2rad(az)) * e2)))
    best = None
    for u in dirs:
        for s in np.linspace(s_range[0], s_range[1], n_s):
            C = port + s * u
            if not (0.0 <= C[2] <= 85.0):
                continue
            r = best_roll(u, delta, C, target)
            ax = roll_axis(u, delta, r)
            if down_only and ax[2] >= -1e-6:
                continue
            e = m.evaluate(P, C, port, delta, r, pos, nrm)
            if not np.isfinite(e["V"]):
                continue
            key = (e["V"], e["ctr"], -abs(float(np.degrees(np.arcsin(-u[2]))) - 28.0))
            if best is None or key > best[0]:
                best = (key, dict(e, u=u, s=float(s), roll=float(r)))
    return None if best is None else best[1]
'''
p.write_text(s,encoding='utf-8')
print('search_pose added')
