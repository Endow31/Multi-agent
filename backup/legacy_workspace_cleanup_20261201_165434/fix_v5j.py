from pathlib import Path
p=Path('sim/flap_v5.py')
s=p.read_text(encoding='utf-8')
start=s.index('H_MAX = 26.0')
new='''TY = 34.0   # lateral slide of the retracted sheet at L=44 mm
TZ = 24.0   # lift at L=44 mm
TX = 2.0    # slight medial shift
L_REF = 44.0

_REST = s5.mesh(0.0).reshape(NX, NY, 3)


def flap(L):
    """Retracted sheet: bulk lift + lateral slide, still a height field.

    v4's pull raised the free edge almost vertically (z~41 mm at L=44 directly
    over the ROI), so the sheet became a wall.  A gallbladder/omentum grasped
    and pulled cephalad-laterally does not do that: it translates and lifts,
    sliding off the Calot triangle.  This is the minimal morphology that keeps
    the cached traction mechanics but reproduces the clinical exposure.

    The map is a smooth translation with a modest free-edge lift:
        y' = y + TY*s
        z' = z + TZ*s*(0.65 + 0.35*(y+HY)/(2HY))
        x' = x + TX*s
    with s = L/L_REF.  It is monotone in both x and y and therefore remains a
    valid height field for the fast occlusion test.
    """
    s = float(np.clip(L / L_REF, 0.0, 1.0))
    Q = _REST.copy()
    Q[:, :, 0] += TX * s
    Q[:, :, 1] += TY * s
    w = 0.65 + 0.35 * (Q[:, :, 1] - TY * s + HY) / (2.0 * HY)
    Q[:, :, 2] += TZ * s * w
    return Q.reshape(-1, 3)


def material_index(near=None):
    """Rest-grid index of the material point nearest a rest-space point."""
    near = s5.ROI0 if near is None else np.asarray(near, float)
    i = int(round(near[0] / LX * (NX - 1)))
    j = int(round((near[1] + HY) / (2.0 * HY) * (NY - 1)))
    return int(np.clip(i, 0, NX - 1)), int(np.clip(j, 0, NY - 1))
'''
p.write_text(s[:start]+new, encoding='utf-8')
print('flap slide written')
