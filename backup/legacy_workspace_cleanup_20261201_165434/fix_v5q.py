from pathlib import Path
p=Path('sim/scene_v5.py'); s=p.read_text(encoding='utf-8')
s=s.replace('b0 = -np.cos(d) * u + np.sin(d) * w','b0 = np.cos(d) * u + np.sin(d) * w')
start=s.index('def roll_for_downward(')
end=s.index('def target_patch(')
new='''def roll_for_downward(u, delta_deg, target=None):
    """Roll angles (deg) for which the bevel optical axis points downward.

    The optical axis is  delta  from the forward shaft direction u:
        axis = cos(delta) u + sin(delta) (w cos r + v sin r)
    with w,v an orthonormal basis of the plane perpendicular to u.  Its z
    component is  base + A cos(r-phi).  The downward set is therefore one
    contiguous arc (not "all or nothing"), and is solved analytically here.
    This replaces the v4 practice of selecting the roll that made one
    particular port work.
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
    if q <= -1.0:
        return []
    phi = np.arctan2(v[2], w[2])
    if q >= 1.0:
        lo, hi = -np.pi, np.pi
    else:
        half = np.pi - np.arccos(q)
        lo, hi = phi + np.pi - half, phi + np.pi + half
    rolls = np.rad2deg(np.linspace(lo, hi, 73))
    rolls = ((rolls + 180.0) % 360.0) - 180.0
    rolls = np.unique(np.round(rolls, 6))
    if target is not None:
        t = unit(np.asarray(target, float) - np.asarray(u, float) * 0.0)
        rolls = sorted(rolls, key=lambda r: -float(roll_axis(u, delta_deg, r) @ t))
    return [float(r) for r in rolls]


'''
p.write_text(s[:start]+new+s[end:],encoding='utf-8')
print('roll arc fixed')
