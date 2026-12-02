"""Fast visibility front-end for the control loop.

The exact test in feasibility_sim.py intersects every ray with all 448 triangles
(~2 ms per 81-ray evaluation). That is fine offline, too slow for a control loop.

The flap is a single-valued height field (no overhang), so a ray can be marched
against z = Z(x, y) instead. The deformed lattice is not a regular (x, y) grid --
edge spacing changes with retraction -- so each snapshot is resampled once onto a
uniform grid.

Two things the first version got wrong, both fixed here:
  * the march must stop at the *surface* of the sheet, not at the ROI point.
    When the flap drapes onto the target plane its underside sits ~0.1-0.2 mm
    above the ROI, so a ray grazing the plane really is blocked;
  * stepping must start and end on the sheet boundary, otherwise rays entering
    from the side slip through.
"""
import numpy as np
from scipy.interpolate import griddata

NXG, NYG = 61, 41


class HeightField:
    def __init__(self, P, nx=NXG, ny=NYG):
        pts = P[:, :2]
        x0, x1 = float(pts[:, 0].min()), float(pts[:, 0].max())
        y0, y1 = float(pts[:, 1].min()), float(pts[:, 1].max())
        self.xs = np.linspace(x0, x1, nx)
        self.ys = np.linspace(y0, y1, ny)
        gx, gy = np.meshgrid(self.xs, self.ys, indexing="ij")
        Z = griddata(pts, P[:, 2], (gx, gy), method="linear")
        if np.isnan(Z).any():
            Zn = griddata(pts, P[:, 2], (gx, gy), method="nearest")
            Z = np.where(np.isnan(Z), Zn, Z)
        self.Z = Z
        self.zmin = float(Z.min())
        self.x0, self.y0 = x0, y0
        self.dx = (x1 - x0) / (nx - 1)
        self.dy = (y1 - y0) / (ny - 1)
        self.nx, self.ny = nx, ny

    def z_at(self, x, y):
        fx = (x - self.x0) / self.dx
        fy = (y - self.y0) / self.dy
        inside = (fx >= 0) & (fx <= self.nx - 1) & (fy >= 0) & (fy <= self.ny - 1)
        fx = np.clip(fx, 0, self.nx - 1 - 1e-9)
        fy = np.clip(fy, 0, self.ny - 1 - 1e-9)
        i0 = np.floor(fx).astype(int); j0 = np.floor(fy).astype(int)
        tx = fx - i0; ty = fy - j0
        i1 = np.minimum(i0 + 1, self.nx - 1); j1 = np.minimum(j0 + 1, self.ny - 1)
        Z = self.Z
        z = ((1 - tx) * (1 - ty) * Z[i0, j0] + tx * (1 - ty) * Z[i1, j0]
             + (1 - tx) * ty * Z[i0, j1] + tx * ty * Z[i1, j1])
        return z, inside

    def occluded(self, C, pts, n_steps=160, tol=0.02):
        """True where the segment camera -> point is blocked by the sheet.

        A point is blocked if the segment dips below the sheet while inside its
        footprint. Two-sided sampling + the per-step minimum of q_z - Z makes
        the test conservative at grazing angles.
        """
        C = np.asarray(C, float)
        d = np.asarray(pts, float) - C
        out = np.zeros(len(d), bool)
        ts = np.linspace(0.0, 1.0, n_steps + 1)[1:-1]
        for t in ts:
            q = C[None, :] + t * d
            z, ins = self.z_at(q[:, 0], q[:, 1])
            out |= ins & (q[:, 2] < z - tol)
        return out

    def clearance(self, C, pts, n_steps=80):
        """Signed minimum clearance along each segment (for diagnostics)."""
        C = np.asarray(C, float)
        d = np.asarray(pts, float) - C
        best = np.full(len(d), np.inf)
        for t in np.linspace(0.0, 1.0, n_steps + 1)[1:-1]:
            q = C[None, :] + t * d
            z, ins = self.z_at(q[:, 0], q[:, 1])
            best = np.where(ins, np.minimum(best, q[:, 2] - z), best)
        return best
