from pathlib import Path
p=Path('sim/scene_v5.py'); s=p.read_text(encoding='utf-8')
start=s.index('def roll_for_downward(')
end=s.index('def target_patch(')
new='''def roll_for_downward(u, delta_deg, target=None):
    """Rolls for which the bevel optical axis points downward (analytic arc).

    axis_z(r) = cos(delta) u_z + sin(delta)(w_z cos r + v_z sin r)
              = base + A cos(r - phi).
    The downward set {axis_z < 0} is the arc where cos(r-phi) < -base/A.
    For delta=0 it is the single roll 0 when the shaft itself points down.
    """
    u = unit(u)
    d = np.deg2rad(delta_deg)
    if delta_deg <= 1e-9:
        return [0.0] if u[2] < -1e-6 else []
    ref = np.array([1.0, 0.0, 0.0])
    w = ref - (ref @ u) * u
    if np.linalg.norm(w) < 1e-8:
        w = np.cross(u, np.array([0.0, 0.0, 1.0]))
    w = unit(w); v = np.cross(u, w)
    base = np.cos(d) * u[2]
    amp = np.sin(d) * np.hypot(w[2], v[2])
    if amp < 1e-12:
        return [0.0] if base < -1e-9 else []
    q = -base / amp
    phi = np.arctan2(v[2], w[2])
    if q <= -1.0:
        return []
    if q >= 1.0:
        lo, hi = phi + np.pi, phi + 3 * np.pi
    else:
        half = np.arccos(q)
        lo, hi = phi + np.pi - half, phi + np.pi + half
    rolls = np.rad2deg(np.linspace(lo, hi, 73))
    rolls = ((rolls + 180.0) % 360.0) - 180.0
    rolls = np.unique(np.round(rolls, 6))
    if target is not None:
        dir_t = unit(np.asarray(target, float) - np.asarray(u, float) * 0.0)
        rolls = sorted(rolls, key=lambda r: -float(roll_axis(u, delta_deg, r) @ dir_t))
    return [float(r) for r in rolls]


'''
p.write_text(s[:start]+new+s[end:],encoding='utf-8')
print('down arc')
