import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''def search_pose(P, port, delta, pos, nrm, target, nominal_u, s_range=(50, 170),
                polar_max=32.0, n_polar=8, n_az=20, n_s=25, down_only=True,
                beta_range=(20.0, 35.0), derotate=True, require_hard=False):''','''def _pose_ok(P, port, delta, C, r, target, pos, nrm, require_hard, down_only,
             beta_range, derotate):
    """Evaluate one candidate and return (key, record) or None."""
    import metrics_v5 as m
    if not (0.0 <= C[2] <= 85.0):
        return None
    u = unit(C - port)
    beta = float(np.degrees(np.arcsin(abs(u[2]))))
    if beta_range is not None and not (beta_range[0] - 1e-9 <= beta <= beta_range[1] + 1e-9):
        return None
    ax = roll_axis(u, delta, r)
    if down_only and ax[2] >= -1e-6:
        return None
    if np.linalg.norm(C - target) < 35.0:
        return None
    cl = m.clearance_along_shaft(P, C, port, r_tissue=3.0)
    if cl <= 0.0:
        return None
    e = m.evaluate(P, C, port, delta, r, pos, nrm, derotate=derotate)
    if not np.isfinite(e["depth"]) or not (35.0 <= e["depth"] <= 130.0):
        return None
    if e.get("inc_ok_frac", 0.0) < m.MIN_INC_FRAC:
        return None
    if require_hard and not e.get("usable_hard", False):
        return None
    key = (e["V"], e["usable"], -abs(e.get("res_center", 1.0)),
           e["ctr"], -abs(e["beta"] - 28.0))
    return key, dict(e, u=u, s=float(np.linalg.norm(C - port)), roll=float(r),
                     clearance=float(cl))


def _search_dirs(nominal_u, polar_max, n_polar, n_az):
    a = np.array([0.0, 0.0, 1.0]) if abs(nominal_u[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = unit(np.cross(nominal_u, a)); e2 = np.cross(nominal_u, e1)
    dirs = [nominal_u]
    for pol in np.linspace(polar_max / n_polar, polar_max, n_polar):
        for az in np.linspace(0, 360, n_az, endpoint=False):
            dirs.append(unit(np.cos(np.deg2rad(pol)) * nominal_u +
                             np.sin(np.deg2rad(pol)) *
                             (np.cos(np.deg2rad(az)) * e1 + np.sin(np.deg2rad(az)) * e2)))
    return dirs


def search_pose(P, port, delta, pos, nrm, target, nominal_u, s_range=(50, 170),
                polar_max=32.0, n_polar=8, n_az=20, n_s=25, down_only=True,
                beta_range=(20.0, 35.0), derotate=True, require_hard=False,
                refine=2):''')
# replace body of search_pose with coarse+refine
start=s.index('''    """4-DoF rigid-scope search: shaft direction (2) + insertion (1) + roll (1).''')
body_start=s.index('    import metrics_v5 as m\n    nominal_u = unit(nominal_u)',start)
newbody='''    """4-DoF rigid-scope search: shaft direction (2) + insertion (1) + roll (1).

    Coarse spherical sampling is followed by local refinement.  A coarse
    grid can miss a narrow admissible arc (this happened for U_left + 0 deg),
    and reporting "no admissible pose" then becomes a numerical artefact
    rather than a physical result.
    """
    nominal_u = unit(nominal_u)
    best = None
    for u in _search_dirs(nominal_u, polar_max, n_polar, n_az):
        for s_ins in np.linspace(s_range[0], s_range[1], n_s):
            C = port + s_ins * u
            r = upright_roll(u, delta) if delta <= 1e-9 else best_roll(u, delta, C, target)
            got = _pose_ok(P, port, delta, C, r, target, pos, nrm, require_hard,
                           down_only, beta_range, derotate)
            if got is not None and (best is None or got[0] > best[0]):
                best = got
    if best is not None and refine > 0:
        got = best
        for _ in range(int(refine)):
            rec = got[1]
            C0 = np.asarray(rec["tip"], float)
            u0loc = np.asarray(rec["u"], float)
            s0 = float(rec["s"])
            beta0 = float(np.degrees(np.arcsin(abs(u0loc[2]))))
            az0 = float(np.degrees(np.arctan2(u0loc[1], u0loc[0])))
            for du in (0.25, 0.5):
                near = _search_dirs(u0loc, du, 2, 8)
                for u in near:
                    for s_ins in np.linspace(max(s_range[0], s0 - 12.0),
                                             min(s_range[1], s0 + 12.0), 9):
                        C = port + s_ins * u
                        r = upright_roll(u, delta) if delta <= 1e-9 else best_roll(u, delta, C, target)
                        got2 = _pose_ok(P, port, delta, C, r, target, pos, nrm,
                                        require_hard, down_only, beta_range, derotate)
                        if got2 is not None and got2[0] > got[0]:
                            got = got2
        best = got
    return None if best is None else best[1]
'''
s=s[:body_start]+newbody
io.open(p,'w',encoding='utf-8').write(s)
print('coarse+refine search installed')
