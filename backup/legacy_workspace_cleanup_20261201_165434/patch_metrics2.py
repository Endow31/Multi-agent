import io
p='sim/metrics_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''def horizon_roll(n_axis, up_world=np.array([0.0, 0.0, 1.0])):
    """Angle (rad) between the image-up vector and the projection of world-up."""
    _, up = look_at_frame(n_axis, up_world)
    proj = up_world - (up_world @ s5.unit(n_axis)) * s5.unit(n_axis)
    if np.linalg.norm(proj) < 1e-6:
        return 0.0
    proj = s5.unit(proj)
    right = np.cross(up, s5.unit(n_axis))
    return float(np.arctan2(up @ right, up @ proj))
''','''def camera_frame(n_axis, roll_deg):
    """Image frame produced by a camera rigidly mounted on the scope.

    The camera's own ``up`` is carried by the scope: zero mechanical roll is
    defined as the frame whose up-projection is closest to world +z, and then
    the *whole camera* rotates with roll_deg.  This is the un-derotated case.
    """
    n_axis = s5.unit(n_axis)
    right0, up0 = look_at_frame(n_axis)
    r = np.deg2rad(roll_deg)
    c, sn = np.cos(r), np.sin(r)
    right = c * right0 + sn * up0
    up = -sn * right0 + c * up0
    return right, up


def horizon_roll(n_axis, roll_deg, up_world=np.array([0.0, 0.0, 1.0])):
    """Horizon roll left in the image if the camera is NOT electronically derotated.

    With a camera rigidly mounted to the scope, spinning the 30/70 deg scope
    about its shaft rotates the image.  The residual is the angle between the
    camera up vector and the projection of world up onto the image plane.
    Electronic derotation sets this to zero by construction and is reported as
    a separate condition, not silently assumed.
    """
    right, up = camera_frame(n_axis, roll_deg)
    proj = np.asarray(up_world, float) - (np.asarray(up_world, float) @ s5.unit(n_axis)) * s5.unit(n_axis)
    if np.linalg.norm(proj) < 1e-6:
        return 0.0
    proj = s5.unit(proj)
    return float(np.arctan2(up @ right, up @ proj))
''')
# evaluate signature and body changes
s=s.replace('''def evaluate(P, C, port, delta, roll_deg, pos, nrm, point_mask=None,
             derotate=True, need_uncovered=True):''','''def evaluate(P, C, port, delta, roll_deg, pos, nrm, point_mask=None,
             derotate=True, need_uncovered=True, horizon_weight=0.5):''')
old='''    ctr = centering(g["res"])
    visible_any = vis.any()
    inc_frac = float(np.mean(g["inc_ok"][vis])) if visible_any else 0.0
    # aggregate: mean centering over visible points; usable weighted by centering
    mean_res = float(np.mean(g["res"][vis])) if visible_any else float("nan")
    ctr_score = float(np.mean(ctr[vis])) if vis.any() else 0.0
    V = float(np.mean(ctr[usable_pt])) if len(ctr) else 0.0
    roll = horizon_roll(axis)
    roll_eff = 0.0 if derotate else roll
    depth = float(np.median(g["dist"]))
'''
new='''    ctr = centering(g["res"])
    visible_any = vis.any()
    inc_frac = float(np.mean(g["inc_ok"][vis])) if visible_any else 0.0
    mean_res = float(np.mean(g["res"][vis])) if visible_any else float("nan")
    ctr_score = float(np.mean(ctr[vis])) if vis.any() else 0.0
    # V must fall when only a fraction of the ROI is usable.  The old version
    # averaged centering over usable points only, so a 29% exposed patch could
    # score 0.98 -- a coverage hole that dominated the first v5 grid.
    cover = float(usable_pt.mean())
    q_ctr = float(np.mean(ctr[usable_pt])) if usable_pt.any() else 0.0
    depth = float(np.median(g["dist"]))
    so = float(standoff_score(depth))
    roll = horizon_roll(axis, roll_deg)
    roll_eff = 0.0 if derotate else roll
    roll_pen = float(np.exp(-(roll_eff / ROLL_SOFT) ** 2))
    V = cover * q_ctr * so * ((1.0 - horizon_weight) + horizon_weight * roll_pen)
'''
assert old in s
s=s.replace(old,new)
s=s.replace('''        usable_hard=float(np.mean(vis & g["inc_ok"] & (~occ))),
        depth=depth, standoff=float(standoff_score(depth)),
        roll=float(np.degrees(roll)), roll_eff=float(np.degrees(roll_eff)),''','''        usable_hard=float(np.mean((vis & g["inc_ok"] & (~occ)) & (point_mask if point_mask is not None else True))),
        cover=cover, depth=depth, standoff=so,
        roll=float(np.degrees(roll)), roll_eff=float(np.degrees(roll_eff)),
        roll_pen=roll_pen,''')
io.open(p,'w',encoding='utf-8').write(s)
print('patched metrics_v5')
