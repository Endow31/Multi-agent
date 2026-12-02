import io
p='sim/metrics_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''    usable_pt = vis & g["inc_ok"]
    if point_mask is not None:
        usable_pt = usable_pt & np.asarray(point_mask, bool)''','''    usable_pt = vis & g["inc_ok"]
    if point_mask is not None:
        usable_pt = usable_pt & np.asarray(point_mask, bool)
    elif need_uncovered and P is not None:
        # contact release: a point still within 4 mm of the sheet is covered
        sep, _ = s5.separation_mask(P, pos, 4.0)
        usable_pt = usable_pt & sep''')
io.open(p,'w',encoding='utf-8').write(s)
print('V now requires contact release')
