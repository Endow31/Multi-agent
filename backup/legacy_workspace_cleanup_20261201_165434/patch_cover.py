import io
p='sim/metrics_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''D_LO, D_HI = 55.0, 130.0
D_SOFT = 25.0
MARGIN = 0.55          # target should sit inside 55% of the half-FOV
ROLL_SOFT = np.deg2rad(12.0)''','''D_LO, D_HI = 55.0, 130.0
D_SOFT = 25.0
MARGIN = 0.55          # target should sit inside 55% of the half-FOV
ROLL_SOFT = np.deg2rad(12.0)
MIN_VIS_FRAC = 0.90    # a usable view must show essentially the whole ROI
MIN_INC_FRAC = 0.60    # and at least this fraction must pass the 65 deg gate''')
s=s.replace('''    cover = float(usable_pt.mean())
    q_ctr = float(np.mean(ctr[usable_pt])) if usable_pt.any() else 0.0
    depth = float(np.median(g["dist"]))
    so = float(standoff_score(depth))
    roll = horizon_roll(axis, roll_deg)
    roll_eff = 0.0 if derotate else roll
    roll_pen = float(np.exp(-(roll_eff / ROLL_SOFT) ** 2))
    V = cover * q_ctr * so * ((1.0 - horizon_weight) + horizon_weight * roll_pen)
''','''    cover = float(usable_pt.mean())
    q_ctr = float(np.mean(ctr[usable_pt])) if usable_pt.any() else 0.0
    depth = float(np.median(g["dist"]))
    so = float(standoff_score(depth))
    roll = horizon_roll(axis, roll_deg)
    roll_eff = 0.0 if derotate else roll
    roll_pen = float(np.exp(-(roll_eff / ROLL_SOFT) ** 2))
    # A view that loses a fifth of the ROI is not a usable exposure even if
    # every point it does show is perfectly centered.  Keep the continuous
    # product for ranking, but expose the hard coverage gates separately.
    vis_frac = float(vis.mean())
    V = cover * q_ctr * so * ((1.0 - horizon_weight) + horizon_weight * roll_pen)
    usable_hard = (vis_frac >= MIN_VIS_FRAC and inc_frac >= MIN_INC_FRAC
                   and cover >= MIN_VIS_FRAC * 0.999 and so >= 0.5)
''')
s=s.replace('''        usable_hard=float(np.mean((vis & g["inc_ok"] & (~occ)) & (point_mask if point_mask is not None else True))),
        cover=cover, depth=depth, standoff=so,''','''        usable_mask=float(np.mean((vis & g["inc_ok"] & (~occ)) & (point_mask if point_mask is not None else True))),
        usable_hard=usable_hard, vis_frac=vis_frac,
        cover=cover, depth=depth, standoff=so,''')
io.open(p,'w',encoding='utf-8').write(s)
print('patched min coverage gates')
