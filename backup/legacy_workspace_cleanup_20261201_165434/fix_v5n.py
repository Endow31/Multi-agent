from pathlib import Path
p=Path('sim/scene_v5.py'); s=p.read_text(encoding='utf-8')
start=s.index('def roll_for_downward(')
end=s.index('def target_patch(')
new='''def roll_for_downward(u, delta_deg, target=None):
    """Roll angles (deg) for which the bevel looks downward, best-first.

    For delta>0 the optical axis is cos(delta)*u + sin(delta)*e, where e is a
    unit vector perpendicular to u that the roll rotates in the image plane.
    Its minimum possible z is cos(delta)*u_z - sin(delta).  There is a whole
    arc of downward-looking rolls whenever that minimum is negative:
        axis_z(roll) = cos(delta)*u_z + sin(delta)*(cos(roll)*w_z + sin(roll)*v_z)
    We solve the arc analytically and rank by how directly the axis points at
    the target.  This replaces the v4 habit of picking the roll that happened to
    make one port work (which put a 30 deg bevel looking upward).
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
    amp = np.sin(d)
    cw, sw = w[2], v[2]
    A = amp * np.hypot(cw, sw)
    if A < 1e-12:
        return []
    # base + A*cos(r - phi) < 0
    phi = np.arctan2(sw, cw)
    if base + A >= -1e-9:
        return []
    if base - A >= -1e-9:
        half = np.arccos(np.clip(-base / A, -1, 1))
        lo, hi = phi - half, phi + half
    else:
        lo, hi = -np.pi, np.pi
    rolls = np.rad2deg(np.linspace(lo, hi, 49))
    if target is not None:
        t = unit(np.asarray(target, float) - np.asarray(u, float) * 0.0)
        rolls = sorted(rolls, key=lambda r: -float(roll_axis(u, delta_deg, r) @ t))
    return [float(r) for r in rolls]


'''
p.write_text(s[:start]+new+s[end:],encoding='utf-8')
print('roll_for_downward rewritten')
