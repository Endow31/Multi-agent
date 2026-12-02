# -*- coding: utf-8 -*-
"""V5 flap morphology: a curtain that is lifted and *curled aside* by traction.

v4's cached flap behaved like a rigid wall raised on its left edge: at L=44 the
tissue directly overhead of the target sat at z=+38 mm, so a shallow scope
could not see past it.  A gallbladder/omentum flap pulled up and laterally does
not do that: it lifts, curls over, and hangs to the side, leaving a cave over the
bed.  This module builds that morphology from the same cached pull field so the
traction mechanics (strain / force) are still the v4 energy solution, but the
*configuration* is the physical one.

Construction (pure geometry, no fitted parameters beyond the curl)
-----------------------------------------------------------------
1. take the v4 pulled field as the "pull magnitude" p(x,y) = z_pull(x,y)
2. define the roll axis at the fixed edge and a curl radius R(L)
3. fold the field over that axis: points above the fold height h_c(L) are
   rotated about the axis by the local pull angle, which caps the height and
   sweeps the tissue laterally
4. flip the resulting surface's normal consistently (curtain faces the bed)
"""
import numpy as np
import scene_v5 as s5

NX, NY = s5.NX, s5.NY
LX, HY = s5.LX, s5.HY
ZFLOOR = s5.ZFLOOR
TY = 48.0   # lateral slide of the retracted sheet at L=44 mm
TZ = 18.0   # lift at L=44 mm
TX = 4.0    # slight medial shift
L_REF = 44.0

def _rest_grid():
    i, j = np.meshgrid(np.arange(NX), np.arange(NY), indexing="ij")
    x = i * LX / (NX - 1)
    y = -HY + j * 2 * HY / (NY - 1)
    z = ZFLOOR + (-ZFLOOR) * (1.0 - x / LX) ** 2
    return np.stack([x, y, z], axis=-1)


_REST = _rest_grid()


def flap(L):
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
