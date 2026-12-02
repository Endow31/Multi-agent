import io
p='sim/flap_v5.py'
s=io.open(p,encoding='utf-8').read()
i=s.index('def flap(L):')
new = '''def flap(L):
    """Retracted curtain from the cached v4 pull field.

    At L=0 it lies on the bed and covers the ROI; as L grows the free edge
    rises, opening a cave underneath.  That is the morphology for lifting
    the gallbladder off the Calot triangle.
    """
    return s5.mesh_raw(L)


def material_index(near=None):
    near = s5.ROI0 if near is None else np.asarray(near, float)
    i = int(round(near[0] / LX * (NX - 1)))
    j = int(round((near[1] + HY) / (2.0 * HY) * (NY - 1)))
    return int(np.clip(i, 0, NX - 1)), int(np.clip(j, 0, NY - 1))
'''
io.open(p,'w',encoding='utf-8').write(s[:i]+new)
print('flap cache now')
