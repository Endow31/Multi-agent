import io
p='sim/metrics_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''    occ = s5.occluded_heightfield(C, g["dirs"], g["dist"], P)''','''    self_xy = None
    if point_mask is not None and np.mean(np.asarray(point_mask, bool)) > 0.9:
        self_xy = (float(np.mean(pos[:, 0])), float(np.mean(pos[:, 1])))
    occ = s5.occluded_heightfield(C, g["dirs"], g["dist"], P, self_xy=self_xy)''')
io.open(p,'w',encoding='utf-8').write(s)
print('metrics mask wired')
