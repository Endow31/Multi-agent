import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''    lam = float(np.clip(lam, 0.0, 1.0))
    t_bed = ROI0 + np.array([dx, dy, 0.0])
    n_bed = np.array([0.0, 0.0, 1.0])
    if P is None or lam <= 0.0:
        t, n = t_bed, n_bed
    else:
        mat = material_frame(P, ROI0)''','''    lam = float(np.clip(lam, 0.0, 1.0))
    near = ROI0 + np.array([dx, dy, 0.0])
    t_bed = near.copy()
    n_bed = np.array([0.0, 0.0, 1.0])
    if P is None or lam <= 0.0:
        t, n = t_bed, n_bed
    else:
        # The material point is selected in REST space at the requested (dx,dy);
        # otherwise every lateral target shift would silently collapse onto the
        # same central marker on the flap.
        mat = material_frame(P, near)''')
s=s.replace('''        n_srf = -mat.n
        t_srf = _closest_material_point(P, ROI0) + float(standoff) * n_srf''','''        n_srf = -mat.n
        t_srf = _closest_material_point(P, near) + float(standoff) * n_srf''')
io.open(p,'w',encoding='utf-8').write(s)
print('dx now applies to material ROI')
