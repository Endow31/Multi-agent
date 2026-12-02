import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
helper = '''def _closest_material_point(P, near):
    """Point on the current sheet carrying the rest-space material ``near``."""
    Q = np.asarray(P, float).reshape(NX, NY, 3)
    i = int(round(near[0] / LX * (NX - 1)))
    j = int(round((near[1] + HY) / (2.0 * HY) * (NY - 1)))
    i = int(np.clip(i, 0, NX - 1)); j = int(np.clip(j, 0, NY - 1))
    return Q[i, j].copy()


class material_frame:
'''
s=s.replace('class material_frame:\n', helper, 1)
io.open(p,'w',encoding='utf-8').write(s)
print('helper restored')
