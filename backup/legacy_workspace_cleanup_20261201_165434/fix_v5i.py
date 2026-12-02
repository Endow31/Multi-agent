from pathlib import Path
p=Path('sim/flap_v5.py'); s=p.read_text(encoding='utf-8')
start=s.index('H_MAX = 26.0')
new='''H_MAX = 26.0           # the lifted curtain does not tower over the bed
X_CURL0 = 26.0         # curl starts just past the ROI
PHI_MAX = 82.0

_W = 1.0 / (1.0 + np.exp(-(s5._rest_point(0, 0)[0] - X_CURL0 + 0.0) / 6.0))  # unused


def flap(L):
    """Curtain morphology: lift + roll-over that leaves a cave over the bed.

    The v4 pull field raises the free edge almost vertically (L=44 puts tissue
    at z~41 mm directly over the ROI), which no shallow scope can see past.
    Here the same pull magnitude is passed through a roll-over about an axis
    near the ROI: the surface rises, then curls towards +x.  The map is built
    on the *rest* x coordinate so it is monotone and remains a height field.
    """
    raw = s5.mesh(L).reshape(NX, NY, 3)
    Q = raw.copy()
    z = np.maximum(Q[:, :, 2] - s5.ZFLOOR, 0.0)
    z = H_MAX * np.tanh(z / H_MAX)
    x0 = s5._rest_point(0, 0)[0] * 0.0 + np.arange(NX) * LX / (NX - 1)
    t = np.clip((x0 - X_CURL0) / max(LX - X_CURL0, 1.0), 0.0, 1.0)
    zz = z[:, :] 
    phi = np.deg2rad(PHI_MAX) * np.clip(zz / H_MAX, 0.0, 1.0) * t[:, None]
    xr = np.tile(x0[:, None], (1, NY))
    x_new = X_CURL0 + (xr - X_CURL0) * np.cos(phi) + zz * np.sin(phi)
    z_new = s5.ZFLOOR + zz * np.cos(phi) - (xr - X_CURL0) * np.sin(phi)
    keep = xr <= X_CURL0
    x_new[keep] = xr[keep]
    z_new[keep] = s5.ZFLOOR + zz[keep]
    Q[:, :, 0] = x_new
    Q[:, :, 2] = z_new
    return Q.reshape(-1, 3)
'''
p.write_text(s[:start]+new, encoding='utf-8')
print('flap rewritten')
