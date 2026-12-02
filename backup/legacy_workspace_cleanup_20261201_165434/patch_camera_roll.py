from pathlib import Path
p=Path('sim/metrics_v5.py'); s=p.read_text(encoding='utf-8')
start=s.index('def camera_frame(n_axis, roll_deg):')
end=s.index('def evaluate(', start)
new='''def camera_frame(n_axis, roll_deg, camera_roll=None):
    """Image frame of a scope.

    ``camera_roll`` is the rotation of the *camera head* about the optical
    axis.  A mechanically rigid bevel scope has camera_roll = roll (the whole
    scope rotates), but an electronically derotated camera can hold the image
    upright while the shaft/bevel rotate.  Keeping these two angles separate is
    what makes the derotation question well posed; conflating them made
    "upright roll" and "aim roll" produce identical images in the first v5
    draft.
    """
    n_axis = s5.unit(n_axis)
    right0, up0 = look_at_frame(n_axis)
    r = np.deg2rad(float(roll_deg if camera_roll is None else camera_roll))
    c, sn = np.cos(r), np.sin(r)
    right = c * right0 + sn * up0
    up = -sn * right0 + c * up0
    return right, up


def horizon_roll(n_axis, roll_deg, ref=None):
    """Signed image roll (rad) of the camera head about the optical axis."""
    r = np.deg2rad(float(roll_deg))
    return float(np.arctan2(np.sin(r), np.cos(r)))


def inplane_roll(n_axis, roll_deg, camera_roll=None):
    """Signed angle from image up to the projected world vertical.

    This is what a surgeon sees as a tilted horizon: it depends on the optical
    axis (which a bevel changes) and on the camera-head roll.  For a rigidly
    mounted camera camera_roll=roll; for an electronically derotated camera
    camera_roll is chosen to null this angle.
    """
    n = s5.unit(n_axis)
    right, up = camera_frame(n, roll_deg, camera_roll)
    p = np.array([0.0, 0.0, 1.0]) - n[2] * n
    if np.linalg.norm(p) < 1e-6:
        return 0.0
    p = s5.unit(p)
    return float(np.arctan2(p @ right, p @ up))


def derotated_head(n_axis, roll_deg):
    """Camera-head roll that makes the projected world vertical point up."""
    n = s5.unit(n_axis)
    p = np.array([0.0, 0.0, 1.0]) - n[2] * n
    if np.linalg.norm(p) < 1e-6:
        return 0.0
    right, up = camera_frame(n, roll_deg, 0.0)
    p = s5.unit(p)
    # rotate the zero-head frame by phi so that up_new == p
    phi = np.arctan2(p @ right, p @ up)
    return float(((np.degrees(phi) + 180.0) % 360.0) - 180.0)


'''
s=s[:start]+new+s[end:]
s=s.replace('''    roll = inplane_roll(axis, roll_deg)
    roll_eff = 0.0 if derotate else roll
    roll_pen = float(np.exp(-(roll_eff / ROLL_SOFT) ** 2))''','''    if derotate:
        head = derotated_head(axis, roll_deg)
    else:
        head = float(roll_deg)
    roll = inplane_roll(axis, roll_deg, camera_roll=head)
    roll_eff = roll
    roll_pen = float(np.exp(-(roll_eff / ROLL_SOFT) ** 2))''')
s=s.replace('''        roll=float(np.degrees(roll)), roll_eff=float(np.degrees(roll_eff)),
        inplane_roll=float(np.degrees(roll)),''','''        roll=float(np.degrees(roll)), roll_eff=float(np.degrees(roll_eff)),
        inplane_roll=float(np.degrees(roll)),
        camera_roll=float(head) if abs(head) <= 180.0 else 0.0,''')
p.write_text(s,encoding='utf-8')
print('patched camera frame')
