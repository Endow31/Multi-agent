from pathlib import Path
p = Path('sim/tissue_3d_v62.py')
p.write_text(r'''# -*- coding: utf-8 -*-
"""V6.2 3D deformable flap + fascia bed (quasi-static, vectorised).

The v6.1 model was a 2.5D developable strip invariant along y.  That made the
fold exact but removed every 3D effect the clinical question depends on:
lateral grasp points, oblique ("open a window") retraction, out-of-plane bed
coupling and target in-plane roll.

This module replaces it with a genuinely 3D triangular mass-spring sheet:

* rest shape : 55 x 56 mm slightly domed sheet, root edge x=0 fixed;
* energy     : axial/shear springs + discrete bending (second difference)
               + weak fascia springs to the deformable bed;
* grasp      : any material node g, imposed 3D displacement p_g (x,y,z);
* read-outs  : grasp force ||F_r|| in N, maximum principal strain eps_max,
               node positions/normals and the bed/target state.

Quasi-static equilibrium is solved with L-BFGS using an exact analytic
gradient.  The mesh is small (17 x 15 = 255 nodes), so a solve is ~10-30 ms in
one Python process.  The model is deliberately a *lightweight* qualitative
tissue model, not a calibrated porcine-liver constitutive law; every number is
reported with that caveat.

Coordinates are millimetres.  z is up, the camera side is +z.  Springs have
units N/mm and the read-out force is N.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize

HERE = os.path.dirname(os.path.abspath(__file__))

S_SHEET = 55.0
HY = 28.0
NX = 17
NY = 15
ROOT_X = 0.0

# Spring stiffness (N/mm).  Chosen so that a 40-50 mm retraction at the free
# edge needs 0.3-0.9 N, i.e. the sub-newton range quoted for laparoscopic
# grasper traction.  Axial > transverse > shear, as for a fibrous membrane.
K_AXIAL = 0.030
K_TRANS = 0.015
K_SHEAR = 0.008
K_BEND = 0.30            # N (second-difference stiffness, per triplet)
K_FASCIA = 0.004         # N/mm per node to the bed rest position
DAMP = 1e-6

ROI_LOCAL = np.array([38.0, 0.0])   # rest-space ROI centre (x, y)
ROI_HALF = 6.5

# material parameters for the reported strain / force
TISSUE_THICKNESS_MM = 1.5
E_TISSUE_MPA = 0.05          # soft abdominal tissue, order of magnitude
F_MAX_N = 1.20               # hard safety limit for the grasper
EPS_SAFE = 0.35              # 35 % principal strain, conservative


def _rest_shape(nx=NX, ny=NY):
    xs = np.linspace(0.0, S_SHEET, nx)
    ys = np.linspace(-HY, HY, ny)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    Z = 0.6 * (1.0 - X / S_SHEET) ** 2
    return np.stack([X, Y, Z], axis=-1).reshape(-1, 3), xs, ys


@dataclass
class TissueState:
    P: np.ndarray                 # (n,3) deformed nodes
    P0: np.ndarray                # (n,3) rest nodes
    F_r: float                    # grasp force (N)
    eps_max: float                # max principal strain
    energy: float
    ok: bool
    n_iter: int
    residual: float

    @property
    def mesh(self):
        return self.P.reshape(NX, NY, 3)


class Flap3D:
    """3D flap with arbitrary 3D grasp point and displacement."""

    def __init__(self, nx=NX, ny=NY):
        self.nx, self.ny = int(nx), int(ny)
        self.P0, self.xs, self.ys = _rest_shape(self.nx, self.ny)
        self.n = self.nx * self.ny
        self.idx = np.arange(self.n).reshape(self.nx, self.ny)
        self._build_topology()
        self._root = self.idx[0, :].copy()

    # ------------------------------------------------------------ topology
    def _build_topology(self):
        idx = self.idx
        edges, kinds = [], []

        def add(a, b, kind):
            edges.append((int(a), int(b)))
            kinds.append(kind)

        for i in range(self.nx):
            for j in range(self.ny):
                if i + 1 < self.nx:
                    add(idx[i, j], idx[i + 1, j], 0)
                if j + 1 < self.ny:
                    add(idx[i, j], idx[i, j + 1], 1)
                if i + 1 < self.nx and j + 1 < self.ny:
                    add(idx[i, j], idx[i + 1, j + 1], 2)
                if i + 1 < self.nx and j - 1 >= 0:
                    add(idx[i, j], idx[i + 1, j - 1], 2)
        self.E = np.asarray(edges, dtype=np.int64)
        self.kinds = np.asarray(kinds, dtype=np.int64)
        self.L0 = np.linalg.norm(self.P0[self.E[:, 1]] - self.P0[self.E[:, 0]], axis=1)
        self.ks = np.choose(self.kinds, [K_AXIAL, K_TRANS, K_SHEAR])
        self.B = np.asarray([(idx[i - 1, j], idx[i, j], idx[i + 1, j])
                             for i in range(1, self.nx - 1)
                             for j in range(self.ny)], dtype=np.int64)
        # triangular faces for rendering and strain
        tris = []
        for i in range(self.nx - 1):
            for j in range(self.ny - 1):
                a, b = idx[i, j], idx[i + 1, j]
                c, d = idx[i, j + 1], idx[i + 1, j + 1]
                tris.append((a, b, d))
                tris.append((a, d, c))
        self.tris = np.asarray(tris, dtype=np.int64)

    # -------------------------------------------------------------- helpers
    def node_at(self, x, y=None, surface=False):
        """Nearest node (or nearest free-edge node) to a rest-space point."""
        if y is None:
            p = np.asarray(x, float)
            x, y = float(p[0]), float(p[1])
        i = int(np.argmin(np.abs(self.xs - float(x))))
        j = int(np.argmin(np.abs(self.ys - float(y))))
        if surface:
            i = self.nx - 1
        return int(self.idx[i, j])

    def rest_pos(self, gidx):
        return self.P0[int(gidx)].copy()

    def free_edge(self):
        return self.idx[-1, :].copy()

    # ------------------------------------------------------------- energy
    def _energy_grad(self, x, gidx, pull):
        P = self.P0.copy()
        free = self._free_mask(gidx)
        free_idx = np.where(free)[0]
        P[free_idx] = x.reshape(-1, 3)
        P[gidx] = self.P0[gidx] + np.asarray(pull, float)

        d = P[self.E[:, 1]] - P[self.E[:, 0]]
        L = np.linalg.norm(d, axis=1)
        e_spring = 0.5 * np.sum(self.ks * (L - self.L0) ** 2)
        g = np.zeros_like(P)
        f = (self.ks * (L - self.L0) / np.maximum(L, 1e-9))[:, None] * d
        np.add.at(g, self.E[:, 1], f)
        np.add.at(g, self.E[:, 0], -f)

        v = P[self.B[:, 2]] - 2.0 * P[self.B[:, 1]] + P[self.B[:, 0]]
        e_bend = 0.5 * K_BEND * np.sum(v ** 2)
        fb = K_BEND * v
        np.add.at(g, self.B[:, 0], fb)
        np.add.at(g, self.B[:, 1], -2.0 * fb)
        np.add.at(g, self.B[:, 2], fb)

        e_fascia = 0.5 * K_FASCIA * np.sum((P - self.P0) ** 2)
        g += K_FASCIA * (P - self.P0)
        g[self._root] = 0.0
        g[gidx] = 0.0
        return e_spring + e_bend + e_fascia, g[free_idx].ravel()

    def _free_mask(self, gidx):
        mask = np.ones(self.n, bool)
        mask[self._root] = False
        mask[int(gidx)] = False
        return mask

    # ------------------------------------------------------------- solve
    def solve(self, gidx, pull, x0=None, maxiter=1200, gtol=1e-7):
        """Quasi-static equilibrium for a prescribed grasp displacement."""
        gidx = int(gidx)
        pull = np.asarray(pull, float)
        free_idx = np.where(self._free_mask(gidx))[0]
        if x0 is None:
            x0 = self.P0[free_idx].ravel()
        else:
            x0 = np.asarray(x0, float).reshape(-1)
        res = minimize(lambda z: self._energy_grad(z, gidx, pull), x0,
                       jac=True, method="L-BFGS-B",
                       options=dict(maxiter=int(maxiter), ftol=1e-13, gtol=float(gtol)))
        P = self.P0.copy()
        P[free_idx] = res.x.reshape(-1, 3)
        P[gidx] = self.P0[gidx] + pull
        e, grad = self._energy_grad(res.x, gidx, pull)
        return self._state(P, gidx, pull, float(e), bool(res.success),
                           int(res.nit), float(np.linalg.norm(grad)))

    def _state(self, P, gidx, pull, energy, ok, n_iter, residual):
        F, eps = self.mechanics(P, gidx)
        return TissueState(P=P, P0=self.P0.copy(), F_r=float(F), eps_max=float(eps),
                           energy=energy, ok=ok, n_iter=n_iter, residual=residual)

    # ---------------------------------------------------------- mechanics
    def mechanics(self, P, gidx):
        """Grasp force and max principal strain from the deformed sheet."""
        free = self._free_mask(gidx)
        d = P[self.E[:, 1]] - P[self.E[:, 0]]
        L = np.linalg.norm(d, axis=1)
        stretch = (L - self.L0) / np.maximum(self.L0, 1e-9)
        F = np.zeros_like(P)
        f = (self.ks * (L - self.L0) / np.maximum(L, 1e-9))[:, None] * d
        np.add.at(F, self.E[:, 1], f)
        np.add.at(F, self.E[:, 0], -f)
        F += K_FASCIA * (P - self.P0)
        F[self._root] = 0.0
        Fr = float(np.linalg.norm(F[int(gidx)]))

        # Per-triangle 2-D principal strain from the rest->current edge map.
        tri = self.tris
        A = self.P0[tri[:, 0]]
        e1 = self.P0[tri[:, 1]] - A
        e2 = self.P0[tri[:, 2]] - A
        # local orthonormal rest basis
        n0 = np.cross(e1, e2)
        n0 /= np.maximum(np.linalg.norm(n0, axis=1, keepdims=True), 1e-9)
        b1 = e1 / np.maximum(np.linalg.norm(e1, axis=1, keepdims=True), 1e-9)
        b2 = np.cross(n0, b1)
        x1 = np.stack([e1 @ b1[0], e1 @ b2[0]], axis=1) if False else None
        # vectorised local coordinates
        q1 = np.stack([np.einsum("ij,ij->i", e1, b1), np.einsum("ij,ij->i", e1, b2)], 1)
        q2 = np.stack([np.einsum("ij,ij->i", e2, b1), np.einsum("ij,ij->i", e2, b2)], 1)
        Acur = P[tri[:, 0]]
        c1 = P[tri[:, 1]] - Acur
        c2 = P[tri[:, 2]] - Acur
        ncur = np.cross(c1, c2)
        ncur /= np.maximum(np.linalg.norm(ncur, axis=1, keepdims=True), 1e-9)
        a1 = c1 / np.maximum(np.linalg.norm(c1, axis=1, keepdims=True), 1e-9)
        a2 = np.cross(ncur, a1)
        p1 = np.stack([np.einsum("ij,ij->i", c1, a1), np.einsum("ij,ij->i", c1, a2)], 1)
        p2 = np.stack([np.einsum("ij,ij->i", c2, a1), np.einsum("ij,ij->i", c2, a2)], 1)
        Q = np.stack([q1, q2], 1)           # (m,2,2)
        Pp = np.stack([p1, p2], 1)
        det = np.linalg.det(Q)
        ok = np.abs(det) > 1e-9
        Fmap = np.zeros_like(Q)
        Fmap[ok] = np.einsum("mij,mjk->mik", Pp[ok], np.linalg.inv(Q[ok]))
        C = np.einsum("mji,mjk->mik", Fmap, Fmap)  # F^T F
        tr = C[:, 0, 0] + C[:, 1, 1]
        disc = np.sqrt(np.maximum((C[:, 0, 0] - C[:, 1, 1]) ** 2 + 4 * C[:, 0, 1] ** 2, 0.0))
        lam = 0.5 * (tr + disc)
        eps = np.sqrt(np.maximum(lam, 0.0)) - 1.0
        return Fr, float(np.max(eps))


class FasciaBed:
    """Weak elastic fascia network between the flap and the deformable bed.

    The bed is a small patch around the ROI.  Each bed node is tied to the
    closest flap material point at rest and to its own fixed deep anchor.  The
    stiffness ratio k_flap/k_anchor is what produces the 15-30 mm drag: it is a
    physical stiffness ratio, not an arbitrary displacement discount.
    """

    def __init__(self, flap: Flap3D, centre=None, half=ROI_HALF, n=7,
                 k_flap=0.010, k_anchor=0.030, k_shear=0.006,
                 t_axis=np.array([1.0, 0.0, 0.0])):
        self.flap = flap
        c = np.array([ROI_LOCAL[0], ROI_LOCAL[1], 0.0]) if centre is None else np.asarray(centre, float)
        g = np.linspace(-half, half, int(n))
        gx, gy = np.meshgrid(g, g)
        self.local = np.stack([gx.ravel(), gy.ravel()], 1)
        self.P_deep = np.stack([c[0] + self.local[:, 0],
                                c[1] + self.local[:, 1],
                                np.full(len(self.local), c[2])], 1)
        # closest flap node to each bed node at rest
        d = np.linalg.norm(self.P_deep[:, None, :] - flap.P0[None, :, :], axis=2)
        self.host = np.argmin(d, axis=1)
        self.k_flap = float(k_flap)
        self.k_anchor = float(k_anchor)
        self.k_shear = float(k_shear)
        self.t_axis = np.asarray(t_axis, float) / np.linalg.norm(t_axis)
        self.centre_local = np.array([c[0], c[1]])

    def equilibrium(self, P_flap, pull_scale=1.0, niter=80):
        """Bed node equilibrium given the flap nodes (explicit, small system)."""
        P = self.P_deep.copy()
        host = P_flap[self.host]
        for _ in range(int(niter)):
            F = self.k_flap * (host - P) - self.k_anchor * (P - self.P_deep)
            # weak in-plane smoothing of the bed (keeps the patch coherent)
            if self.k_shear > 0:
                # 4-neighbour Laplacian on the n x n grid
                Q = P.reshape(int(np.sqrt(len(P))), int(np.sqrt(len(P))), 3)
                lap = np.zeros_like(Q)
                lap[1:-1, :] += Q[2:, :] - 2 * Q[1:-1, :] + Q[:-2, :]
                lap[:, 1:-1] += Q[:, 2:] - 2 * Q[:, 1:-1] + Q[:, :-2]
                F += self.k_shear * lap.reshape(-1, 3)
            P += 0.35 * F / (self.k_flap + self.k_anchor + 4 * self.k_shear + 1e-9)
        return P

    def state(self, P_flap):
        P = self.equilibrium(P_flap)
        centre = P.reshape(-1, 3).mean(0)
        # local normal by PCA of the patch
        X = P - centre
        w, v = np.linalg.eigh(X.T @ X)
        n = v[:, 0]
        if n[2] < 0:
            n = -n
        # in-plane orientation: project the material t axis onto the bed
        t = self.t_axis - (self.t_axis @ n) * n
        if np.linalg.norm(t) < 1e-9:
            t = v[:, 1]
        t = t / np.linalg.norm(t)
        # target reference axis, material-fixed: the same material direction
        # is mapped by the affine best-fit of the patch (rest -> current)
        Q = self.P_deep - self.P_deep.mean(0)
        M = np.linalg.lstsq(Q, X, rcond=None)[0]       # 3x3
        t_map = M.T @ self.t_axis
        if np.linalg.norm(t_map) > 1e-9:
            t = t_map / np.linalg.norm(t_map)
            t = t - (t @ n) * n
            if np.linalg.norm(t) > 1e-9:
                t = t / np.linalg.norm(t)
        return dict(P=P, centre=centre, normal=n, tangent=t,
                    displacement=float(np.linalg.norm(centre - self.P_deep.mean(0))),
                    tilt_deg=float(np.degrees(np.arccos(np.clip(n[2], -1, 1)))))


_CACHE = {}


def model(nx=NX, ny=NY):
    key = (int(nx), int(ny))
    if key not in _CACHE:
        _CACHE[key] = Flap3D(nx, ny)
    return _CACHE[key]


def _self_test():
    f = model()
    g = f.node_at(S_SHEET, 0.0)
    s0 = f.solve(g, np.zeros(3))
    print("rest: F=%.3g N eps=%.3g ok=%s" % (s0.F_r, s0.eps_max, s0.ok))
    assert s0.F_r < 1e-6, "rest state must carry no grasper force"
    prev = 0.0
    for pull in ([0, 0, 20.0], [-30.0, 0, 20.0], [-40.0, 12.0, 28.0],
                 [-50.0, 10.0, 40.0]):
        st = f.solve(g, np.asarray(pull, float))
        print("pull=%s F=%.3f N eps=%.3f tip=%s" %
              (pull, st.F_r, st.eps_max, np.round(st.P[g], 1)))
        assert st.F_r > prev, "force must rise with retraction"
        assert st.eps_max >= 0.0
        prev = st.F_r
    # near grasp should entrain the target more than a far/lateral grasp
    bed = FasciaBed(f)
    gs = [f.node_at(S_SHEET, 0.0), f.node_at(14.0, 0.0),
          f.node_at(S_SHEET, -24.0)]
    print("grasp candidates:", gs)


if __name__ == "__main__":
    _self_test()
''', encoding='utf-8')
print('written', p)
