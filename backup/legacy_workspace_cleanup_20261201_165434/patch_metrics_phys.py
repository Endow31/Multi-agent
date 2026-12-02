from pathlib import Path
p=Path('sim/metrics_v5.py')
s=p.read_text(encoding='utf-8')
s=s.replace('''def evaluate(P, C, port, delta, roll_deg, pos, nrm, point_mask=None,
             derotate=True, need_uncovered=True, horizon_weight=0.5):
    """Full metric evaluation for one scope pose on one tissue state."""
    sc = s5.RigidScope(port, delta, fov_half=FOV_HALF)
    axis = sc.axis(C, roll_deg)
    g = target_geometry(pos, nrm, C, axis)
    # occlusion: exact height-field test
    self_xy = None
    if point_mask is not None and np.mean(np.asarray(point_mask, bool)) > 0.9:
        self_xy = (float(np.mean(pos[:, 0])), float(np.mean(pos[:, 1])))
    occ = s5.occluded_heightfield(C, g["dirs"], g["dist"], P, self_xy=self_xy)
    vis = g["fov"] & ~occ
    usable_pt = vis & g["inc_ok"]
    if point_mask is not None:
        usable_pt = usable_pt & np.asarray(point_mask, bool)
    elif need_uncovered and P is not None:
        # contact release: a point still within 4 mm of the sheet is covered
        sep, _ = s5.separation_mask(P, pos, 4.0)
        usable_pt = usable_pt & sep''','''def evaluate(P, C, port, delta, roll_deg, pos, nrm, kappa=0.0,
             derotate=True, need_uncovered=True, horizon_weight=0.5):
    """Full metric evaluation for one scope pose on one tissue state.

    kappa=1 is a surface-attached marker: it is part of the sheet, so the
    "contact release" test (marker at least 4 mm clear of the sheet) does not
    apply -- the marker is the surface.  Its own patch is excluded from the
    occluder, which is the self-occlusion correction.  Applying the 4 mm test
    to a marker placed 3 mm above its own sheet is a category error; it made
    the attached case pass or fail by an arbitrary offset.
    """
    kappa = float(kappa)
    if abs(kappa) > 1e-12 and abs(kappa - 1.0) > 1e-12:
        raise ValueError("kappa must be 0 or 1 for v5 evidence")
    sc = s5.RigidScope(port, delta, fov_half=FOV_HALF)
    axis = sc.axis(C, roll_deg)
    g = target_geometry(pos, nrm, C, axis)
    # occlusion: exact height-field test
    self_xy = None
    if kappa >= 0.5:
        self_xy = (float(np.mean(pos[:, 0])), float(np.mean(pos[:, 1])))
    elif need_uncovered and P is not None:
        self_xy = None
    occ = s5.occluded_heightfield(C, g["dirs"], g["dist"], P, self_xy=self_xy)
    vis = g["fov"] & ~occ
    usable_pt = vis & g["inc_ok"]
    if kappa >= 0.5:
        pass
    elif need_uncovered and P is not None:
        # kappa=0: a deep-bed point still within 4 mm of the sheet is covered.
        sep, _ = s5.separation_mask(P, pos, 4.0)
        usable_pt = usable_pt & sep''')
s=s.replace('''    roll = horizon_roll(axis, roll_deg)
    roll_eff = 0.0 if derotate else roll
    roll_pen = float(np.exp(-(roll_eff / ROLL_SOFT) ** 2))''','''    # The physically visible tilt is the angle between the projected world
    # vertical and the camera's up vector.  ``horizon_roll`` alone is just the
    # mechanical roll angle and cannot distinguish a bevelled view from a
    # camera-mount rotation; it was responsible for the spurious 180-deg
    # readings in the first v5 draft.
    roll = inplane_roll(axis, roll_deg)
    roll_eff = 0.0 if derotate else roll
    roll_pen = float(np.exp(-(roll_eff / ROLL_SOFT) ** 2))''')
s=s.replace('''    usable_hard = usable_hard and (point_mask is None or float(np.mean(point_mask)) >= 0.90)
    return dict(
        visible=float(vis.mean()), exposed=float(np.mean(point_mask)) if point_mask is not None else 1.0,''','''    return dict(
        visible=float(vis.mean()), exposed=1.0 if kappa >= 0.5 else float(cover),''')
s=s.replace('''        usable_mask=float(np.mean((vis & g["inc_ok"] & (~occ)) & (point_mask if point_mask is not None else True))),''','''        usable_mask=float(np.mean(vis & g["inc_ok"] & (~occ))),''')
s=s.replace('''        roll=float(np.degrees(roll)), roll_eff=float(np.degrees(roll_eff)),
        inplane_roll=float(np.degrees(inplane_roll(axis, roll_deg))),''','''        roll=float(np.degrees(roll)), roll_eff=float(np.degrees(roll_eff)),
        inplane_roll=float(np.degrees(roll)),''')
p.write_text(s,encoding='utf-8')

p=Path('sim/scene_v5.py')
s=p.read_text(encoding='utf-8')
s=s.replace('''def _pose_ok(P, port, delta, C, r, target, pos, nrm, require_hard, down_only,
             beta_range, derotate):''','''def _pose_ok(P, port, delta, C, r, target, pos, nrm, require_hard, down_only,
             beta_range, derotate, kappa=0.0):''')
s=s.replace('''    e = m.evaluate(P, C, port, delta, r, pos, nrm, derotate=derotate)''','''    e = m.evaluate(P, C, port, delta, r, pos, nrm, kappa=kappa, derotate=derotate)''')
s=s.replace('''                beta_range=(20.0, 35.0), derotate=True, require_hard=False,
                refine=2):''','''                beta_range=(20.0, 35.0), derotate=True, require_hard=False,
                refine=2, kappa=0.0):''')
s=s.replace('''            got = _pose_ok(P, port, delta, C, r, target, pos, nrm, require_hard,
                           down_only, beta_range, derotate)''','''            got = _pose_ok(P, port, delta, C, r, target, pos, nrm, require_hard,
                           down_only, beta_range, derotate, kappa=kappa)''')
s=s.replace('''            got = _pose_ok(P, port, delta, C, r, target, pos, nrm, require_hard,
                           down_only, beta_range, derotate)''','''            got = _pose_ok(P, port, delta, C, r, target, pos, nrm, require_hard,
                           down_only, beta_range, derotate, kappa=kappa)''')
s=s.replace('''                        got2 = _pose_ok(P, port, delta, C, r, target, pos, nrm,
                                        require_hard, down_only, beta_range, derotate)''','''                        got2 = _pose_ok(P, port, delta, C, r, target, pos, nrm,
                                        require_hard, down_only, beta_range, derotate,
                                        kappa=kappa)''')
p.write_text(s,encoding='utf-8')
print('patched metrics + scene kappa')
