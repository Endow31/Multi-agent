import io
p='sim/metrics_v5.py'
s=io.open(p,encoding='utf-8').read()
old=s[s.index('def camera_frame('):s.index('def _bilinear') if False else s.index('def evaluate(')]
new='''def camera_frame(n_axis, roll_deg):
    """Image frame produced by a camera rigidly mounted on the scope.

    ``look_at_frame`` is the zero-roll reference (its up-vector is the
    projection of world +z, and it is used for all centering tests).  A
    mechanically rolled camera rotates the whole frame by roll_deg.
    """
    n_axis = s5.unit(n_axis)
    right0, up0 = look_at_frame(n_axis)
    r = np.deg2rad(roll_deg)
    c, sn = np.cos(r), np.sin(r)
    right = c * right0 + sn * up0
    up = -sn * right0 + c * up0
    return right, up


def horizon_roll(n_axis, roll_deg):
    """Signed mechanical image roll (rad) for a scope-mounted camera.

    With the zero-roll frame defined by the projection of world +z, a rigidly
    mounted camera is rotated by the scope roll itself; electronic derotation
    removes it.  Keeping this separate from the projection lets us report the
    residual instead of collapsing to a spurious 0/180 deg on a near-top-down
    view.
    """
    r = np.deg2rad(float(roll_deg))
    return float(np.arctan2(np.sin(r), np.cos(r)))


def inplane_roll(n_axis, roll_deg):
    """Signed angle between image up and the projected world vertical (rad).

    This is the clinically visible horizon tilt of the *scene*; it is only
    well conditioned when the optical axis is not parallel to world +z.
    """
    n = s5.unit(n_axis)
    right, up = camera_frame(n, roll_deg)
    p = np.array([0.0, 0.0, 1.0]) - n[2] * n
    if np.linalg.norm(p) < 1e-6:
        return 0.0
    p = s5.unit(p)
    return float(np.arctan2(up @ np.cross(up, n), up @ p))


'''
s=s.replace(old,new)
# add inplane to evaluate output
s=s.replace('''        roll=float(np.degrees(roll)), roll_eff=float(np.degrees(roll_eff)),
        roll_pen=roll_pen,''','''        roll=float(np.degrees(roll)), roll_eff=float(np.degrees(roll_eff)),
        inplane_roll=float(np.degrees(inplane_roll(axis, roll_deg))),
        roll_pen=roll_pen,''')
io.open(p,'w',encoding='utf-8').write(s)
print('patched roll definitions')
