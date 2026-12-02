from pathlib import Path
p=Path('sim/flap_v5.py')
s=p.read_text(encoding='utf-8')
start=s.index('TY = 34.0')
new='''def flap(L):
    """Retracted curtain from the cached v4 pull field (no artificial slide).

    The cached field is the mechanics solution: a sheet attached at x=0 whose
    free edge (x=LX) is pulled up, forming a tent/curtain over the bed.  At
    L=0 it lies on the bed and covers the ROI; as L grows the free edge rises
    to ~41 mm at L=44, opening a cave underneath.  That is the physically
    meaningful morphology for "lift the gallbladder off the Calot triangle";
    the earlier slide/curl variants moved the sheet off the ROI and made the
    coupling meaningless.
    """
    return s5.mesh_raw(L)


def material_index(near=None):
    """Rest-grid index of the material point nearest a rest-space point."""
    near = s5.ROI0 if near is None else np.asarray(near, float)
    i = int(round(near[0] / LX * (NX - 1)))
    j = int(round((near[1] + HY) / (2.0 * HY) * (NY - 1)))
    return int(np.clip(i, 0, NX - 1)), int(np.clip(j, 0, NY - 1))
'''
p.write_text(s[:start]+new, encoding='utf-8')
print('flap reverted to cache')
