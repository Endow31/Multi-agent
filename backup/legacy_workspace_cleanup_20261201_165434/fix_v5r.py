from pathlib import Path
p=Path('sim/scene_v5.py'); s=p.read_text(encoding='utf-8')
start=s.index('def roll_axis(')
end=s.index('def roll_for_downward(')
new='''def roll_axis(u, delta_deg, roll_deg, ref=None):
    """Optical axis of a rigid bevel scope (clinical bevel convention).

    A 0 deg laparoscope looks along the forward shaft (port->tip).  A bevel of
    delta=30/70 deg cuts the window so the line of sight is tilted by delta
    *away from* the forward shaft, and spinning the scope about the shaft
    (roll) sweeps that tilted view around a cone.  This is the model a surgeon
    uses: rotate the 30 deg scope to look around the operative field.

        axis = cos(delta) u + sin(delta) e(roll),   e perpendicular to u

    (The sign of the tilt does not matter for the cone; roll selects it.)
    """
    u = unit(u)
    ref = np.array([1.0, 0.0, 0.0]) if ref is None else np.asarray(ref, float)
    w = ref - (ref @ u) * u
    if np.linalg.norm(w) < 1e-8:
        a = np.array([0.0, 0.0, 1.0]) if abs(u[2]) < 0.9 else np.array([0.0, 1.0, 0.0])
        w = np.cross(u, a)
    w = unit(w)
    d = np.deg2rad(delta_deg); r = np.deg2rad(roll_deg)
    b0 = np.cos(d) * u + np.sin(d) * w
    c, sn = np.cos(r), np.sin(r)
    b = b0 * c + np.cross(u, b0) * sn + u * (u @ b0) * (1 - c)
    return unit(b)


'''
p.write_text(s[:start]+new+s[end:],encoding='utf-8')
print('axis cone model')
