#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Benchmark 2: true 3D anatomical gallbladder + Calot triangle SOFA scene.

Anatomy
-------
* Pear-shaped gallbladder solid (180 nodes / 450 positive-volume tetrahedra)
  built by a smooth parametric diffeomorphism of a regular grid.  Neck/root is
  fixed to the liver fossa; the body/fundus is free to be rolled up by a
  kinematic grasper.
* Curved liver bed (visual dark-red surface).
* Calot triangle: a pale-yellow cystic duct chain and a bright-red cystic
  artery chain (15 mechanical nodes each, 30 CVS ROI points), both deformable
  and anchored to the hilum.
* Bidirectional fascia: a SOFA ``SpringForceField`` couples gallbladder
  bottom nodes to Calot-chain nodes under the *same* EulerImplicitSolver /
  CGLinearSolver parent.  There is no one-way 0.85/0.16 displacement mapping.
  ``kappa=0`` sets the coupling stiffness to ~0 for a clean matched control.

The public API mirrors ``SofaFlapExposureScene`` so the Stage-4 hierarchical
controller can be reused with a thin GB-specific adapter.
"""
from __future__ import annotations

import time
import numpy as np
from PIL import Image, ImageDraw

import Sofa
import Sofa.Core
import Sofa.Simulation
import Sofa.SofaGL

import OpenGL.GL as GL
import OpenGL.GLU as GLU
import pygame

from flap_scene import (
    DELTA_DEFAULT,
    D_HI,
    D_LO,
    FOV_HALF,
    GRASPER_LENGTH,
    MARGIN,
    MIN_CLEAR_MM,
    PORTS,
    P_R_RETRACTION,
    ROLL_DEAD,
    THETA_MAX,
    compute_tet_max_principal_strain,
    framing_scope_pose,
    precompute_tet_Dm_inv,
    ray_hit_triangles,
    roll_axis,
    scope_pose,
    segment_segment_distance,
    segment_triangle_distance,
    standoff_score,
    unit,
)

# ---------------------------------------------------------------------------
# Benchmark-2 anatomical & numerical constants (mm, deg, Pa)
# ---------------------------------------------------------------------------
GB_X0, GB_X1 = 5.0, 58.0
GB_NX, GB_NY, GB_NZ = 10, 6, 3          # 180 nodes; 450 tets after 5-tet split
GB_Y_HALF_MAX = 13.5
GB_Z_THICK_MAX = 15.6

GB_TARGET_CENTER = np.array([33.0, 0.0, -8.5], dtype=float)   # Calot / CVS centre
GB_Z_BOTTOM = -8.0
CALOT_Z = -9.0
LIVER_Z = -9.6

GB_E_PA = 25000.0
GB_NU = 0.45
GB_DT = 0.025
GB_RAYLEIGH_K = 0.06
GB_RAYLEIGH_M = 0.08

# Calibration placeholders (final values are set in gb_controller.py after the
# Phase-A lever-arm/force sweep; the scene itself only reports physical values).
GB_F_MAX_N = 1.50
GB_EPS_SAFE = 0.60

# Grasp presets: neck / body / fundus, points on the gallbladder centreline
GB_GRASP_PRESETS = {
    "neck":    (14.0, 0.0),
    "body":    (34.0, 0.0),
    "fundus":  (52.0, 0.0),
}

T_NOMINAL_GB = np.array([-1.0, -0.25, 0.0], dtype=float)  # duct runs toward hilum

REQUIRED_PLUGINS = [
    "Sofa.Component.StateContainer",
    "Sofa.Component.Mass",
    "Sofa.Component.ODESolver.Backward",
    "Sofa.Component.LinearSolver.Iterative",
    "Sofa.Component.Topology.Container.Grid",
    "Sofa.Component.Topology.Container.Dynamic",
    "Sofa.Component.Topology.Mapping",
    "Sofa.Component.SolidMechanics.FEM.Elastic",
    "Sofa.Component.SolidMechanics.Spring",
    "Sofa.Component.Constraint.Projective",
    "Sofa.Component.Engine.Select",
    "Sofa.Component.Mapping.Linear",
    "Sofa.Component.Visual",
    "Sofa.GL.Component.Rendering3D",
    "Sofa.GL.Component.Shader",
]


# ---------------------------------------------------------------------------
# Parametric pear-shaped gallbladder
# ---------------------------------------------------------------------------
def gb_profile(u: float) -> tuple[float, float, float]:
    """Return (x_mm, half_width_y_mm, half_thickness_z_mm) at longitudinal u."""
    u = float(np.clip(u, 0.0, 1.0))
    x = GB_X0 + (GB_X1 - GB_X0) * u
    ry = (3.0 + 10.5 * np.sqrt(u + 0.02)) * (1.0 - 0.22 * u ** 10)
    rz = (1.6 + 6.2 * np.sqrt(u + 0.02)) * (1.0 - 0.18 * u ** 10)
    return x, float(ry), float(rz)


def gb_point_mm(u: float, v: float, w: float) -> np.ndarray:
    """Smooth square-to-rounded-ellipse diffeomorphism (u longitudinal, v,w in [-1,1])."""
    x, ry, rz = gb_profile(u)
    # Rounded cross-section: a smooth, injective squircle map.
    y = ry * v * np.sqrt(max(0.0, 1.0 - 0.5 * w * w))
    z_bottom = GB_Z_BOTTOM + 1.1 * np.sin(np.pi * u) ** 2
    z = z_bottom + rz * (1.0 + w * np.sqrt(max(0.0, 1.0 - 0.5 * v * v)))
    # Rounded fundus dome: the free end bows outward in x instead of a flat cap.
    x = x + 4.0 * max(0.0, 1.0 - (v * v + w * w)) * u ** 4
    # Slight anatomical lateral bow of the whole organ.
    y += 1.2 * np.sin(np.pi * u) * (0.35 + 0.65 * u)
    return np.array([x, y, z], dtype=float)


def build_gb_grid() -> tuple[np.ndarray, np.ndarray]:
    """Build (positions_mm (N,3), tets (T,4)) with all positive tet volumes."""
    us = np.linspace(0.0, 1.0, GB_NX)
    vs = np.linspace(-1.0, 1.0, GB_NY)
    ws = np.linspace(-1.0, 1.0, GB_NZ)
    pts = []
    for w in ws:
        for v in vs:
            for u in us:
                pts.append(gb_point_mm(u, v, w))
    pts = np.asarray(pts, dtype=float)

    def idx(i, j, k):
        return i + GB_NX * (j + GB_NY * k)

    tets = []
    for k in range(GB_NZ - 1):
        for j in range(GB_NY - 1):
            for i in range(GB_NX - 1):
                v0 = idx(i, j, k)
                v1 = idx(i + 1, j, k)
                v2 = idx(i + 1, j + 1, k)
                v3 = idx(i, j + 1, k)
                v4 = idx(i, j, k + 1)
                v5 = idx(i + 1, j, k + 1)
                v6 = idx(i + 1, j + 1, k + 1)
                v7 = idx(i, j + 1, k + 1)
                # Six-tetrahedron split around the 0-6 body diagonal (all
                # positive-volume, shared faces opposite orientation).
                tets += [
                    (v0, v1, v2, v6),
                    (v0, v2, v3, v6),
                    (v0, v3, v7, v6),
                    (v0, v7, v4, v6),
                    (v0, v4, v5, v6),
                    (v0, v5, v1, v6),
                ]
    tets = np.asarray(tets, dtype=int)

    def tet_vol(p, t):
        a, b, c, d = p[t[0]], p[t[1]], p[t[2]], p[t[3]]
        return float(np.dot(np.cross(b - a, c - a), d - a) / 6.0)

    vols = np.array([tet_vol(pts, t) for t in tets])
    for n, t in enumerate(tets):
        if vols[n] < 0.0:
            tets[n, 1], tets[n, 2] = tets[n, 2], tets[n, 1]
    vols = np.array([tet_vol(pts, t) for t in tets])
    if not np.all(vols > 0.0):
        raise RuntimeError(f"negative/zero tetrahedron volume: min={vols.min():.6g}")
    return pts, tets


def calot_chains_mm() -> tuple[np.ndarray, np.ndarray]:
    """Return duct (15,3) and artery (15,3) centreline points at CALOT_Z."""
    t = np.linspace(0.0, 1.0, 15)
    # Cystic duct: gallbladder neck -> hilum, running infero-medially.
    duct = np.stack(
        [
            44.0 - 22.0 * t,
            -2.0 - 6.0 * t + 0.8 * np.sin(np.pi * t),
            np.full_like(t, CALOT_Z + 0.25 * np.sin(np.pi * t)),
        ],
        axis=1,
    )
    # Cystic artery: parallel but supero-lateral, ~30 deg to the duct.
    artery = np.stack(
        [
            44.0 - 20.0 * t,
            2.0 + 6.0 * t - 0.8 * np.sin(np.pi * t),
            np.full_like(t, CALOT_Z + 0.15 * np.sin(np.pi * t)),
        ],
        axis=1,
    )
    return duct, artery


# ---------------------------------------------------------------------------
# Main scene
# ---------------------------------------------------------------------------
class SofaGallbladderScene:
    """True 3D pear-shaped gallbladder + Calot duct/artery + bidirectional fascia."""

    def __init__(
        self,
        grasp_name: str = "fundus",
        grasp_point_mm: tuple[float, float, float] | None = None,
        kappa: float = 1.0,
        young_modulus_pa: float = GB_E_PA,
        poisson_ratio: float = GB_NU,
        dt: float = GB_DT,
        grasp_radius_mm: float = 7.0,
        k_grasp: float = 60.0,
        k_fascia: float = 8.0,
        k_fossa: float = 0.15,
        k_calot_anchor: float = 0.3,
        k_calot_chain: float = 6.0,
        presettle: bool = True,
        rayleigh_stiffness: float = GB_RAYLEIGH_K,
        rayleigh_mass: float = GB_RAYLEIGH_M,
        anatomy_shift_xy_mm: tuple[float, float] = (0.0, 0.0),
        anatomy_yaw_deg: float = 0.0,
        delta_deg: float = DELTA_DEFAULT,
    ):
        if grasp_point_mm is None:
            gx, gy = GB_GRASP_PRESETS[grasp_name]
            _, _, rz = gb_profile((gx - GB_X0) / (GB_X1 - GB_X0))
            z_bottom = GB_Z_BOTTOM + 1.1 * np.sin(np.pi * ((gx - GB_X0) / (GB_X1 - GB_X0))) ** 2
            grasp_point_mm = (gx, gy, z_bottom + rz)
        self.grasp_name = grasp_name
        self.grasp_point_mm = np.asarray(grasp_point_mm, dtype=float)
        self.kappa = float(kappa)
        self.young_modulus_pa = float(young_modulus_pa)
        self.poisson_ratio = float(poisson_ratio)
        self.dt = float(dt)
        self.grasp_radius_mm = float(grasp_radius_mm)
        self.k_grasp = float(k_grasp)
        self.k_fascia = float(k_fascia)
        self.k_fossa = float(k_fossa)
        self.k_calot_anchor = float(k_calot_anchor)
        self.k_calot_chain = float(k_calot_chain)
        self.presettle = bool(presettle)
        self.rayleigh_stiffness = float(rayleigh_stiffness)
        self.rayleigh_mass = float(rayleigh_mass)
        self.anatomy_shift_xy_mm = (float(anatomy_shift_xy_mm[0]), float(anatomy_shift_xy_mm[1]))
        self.anatomy_yaw_deg = float(anatomy_yaw_deg)
        self.delta_deg = float(delta_deg)
        self._gl_initialized = False
        self._gl_size = None

        self.root = Sofa.Core.Node("root")
        self._build_scene()

    # ------------------------------------------------------------------ build
    def _build_scene(self):
        root = self.root
        for idx, plugin in enumerate(REQUIRED_PLUGINS):
            root.addObject("RequiredPlugin", name=f"plugin_{idx}", pluginName=plugin)
        root.dt = self.dt
        root.gravity = [0.0, 0.0, -9.81]
        root.addObject("DefaultAnimationLoop")
        root.addObject("VisualStyle", displayFlags="showVisualModels")

        shift = np.array([self.anatomy_shift_xy_mm[0], self.anatomy_shift_xy_mm[1], 0.0])
        pivot = np.array([float(GB_TARGET_CENTER[0]), float(GB_TARGET_CENTER[1]), 0.0])
        yaw_rad = np.deg2rad(self.anatomy_yaw_deg)
        c_y, s_y = float(np.cos(yaw_rad)), float(np.sin(yaw_rad))

        def _xform(arr_mm: np.ndarray) -> np.ndarray:
            out = np.asarray(arr_mm, dtype=float).copy()
            if abs(self.anatomy_yaw_deg) > 1e-9:
                rel = out - pivot[None, :]
                rx = c_y * rel[:, 0] - s_y * rel[:, 1]
                ry = s_y * rel[:, 0] + c_y * rel[:, 1]
                out[:, 0] = rx + pivot[0]
                out[:, 1] = ry + pivot[1]
            return out + shift

        # ---------------- gallbladder geometry -----------------------------
        pts_local, tets = build_gb_grid()
        # Fossa adhesion & neck cap indices defined in local organ frame before yaw rotation.
        bottom = np.where((pts_local[:, 2] <= GB_Z_BOTTOM + 1.6) & (pts_local[:, 0] > 8.0))[0]
        self.fossa_indices = np.asarray(bottom, dtype=int)
        neck = np.where(pts_local[:, 0] <= GB_X0 + 1.0)[0]
        self.neck_indices = np.asarray(neck, dtype=int)

        pts_mm = _xform(pts_local)
        self.pos0_mm = pts_mm.copy()
        self.tets = tets
        self.pos0_m = pts_mm * 1e-3

        # Grasp patch: nearest surface/volume nodes around the grasp point.
        d = np.linalg.norm(pts_mm - self.grasp_point_mm[None, :], axis=1)
        cand = np.where(d <= self.grasp_radius_mm)[0]
        if len(cand) < 3:
            cand = np.argsort(d)[:6]
        self.grasp_indices = np.asarray(sorted(cand), dtype=int)
        self.grasp_init_pts_m = self.pos0_m[self.grasp_indices].copy()
        self.grasp_center_init_mm = self.grasp_init_pts_m.mean(axis=0) * 1000.0

        # ---------------- coupled anatomy solver ---------------------------
        coupled = root.addChild("CoupledAnatomy")
        coupled.addObject(
            "EulerImplicitSolver",
            name="ode",
            rayleighStiffness=self.rayleigh_stiffness,
            rayleighMass=self.rayleigh_mass,
        )
        coupled.addObject(
            "CGLinearSolver",
            name="solver",
            iterations=40,
            tolerance=1e-7,
            threshold=1e-15,
        )

        gb = coupled.addChild("GallbladderFEM")
        self.gb_mo = gb.addObject(
            "MechanicalObject",
            name="dofs",
            template="Vec3d",
            position=self.pos0_m.tolist(),
        )
        self.tet_container = gb.addObject(
            "TetrahedronSetTopologyContainer", name="tet_container", tetrahedra=tets.tolist()
        )
        gb.addObject("TetrahedronSetTopologyModifier", name="tet_modifier")
        gb.addObject("TetrahedronSetGeometryAlgorithms", name="tet_geom", template="Vec3d")
        gb.addObject("MeshMatrixMass", name="mass", totalMass=0.020)
        gb.addObject(
            "TetrahedronFEMForceField",
            name="fem",
            template="Vec3d",
            method="large",
            youngModulus=self.young_modulus_pa,
            poissonRatio=self.poisson_ratio,
        )
        gb.addObject("FixedProjectiveConstraint", name="neck_fix", indices=self.neck_indices.tolist())
        gb.addObject(
            "RestShapeSpringsForceField",
            name="fossa_anchor",
            points=self.fossa_indices.tolist(),
            stiffness=[self.k_fossa] * len(self.fossa_indices),
        )
        gb.addObject(
            "RestShapeSpringsForceField",
            name="grasp_springs",
            points=self.grasp_indices.tolist(),
            external_points=list(range(len(self.grasp_indices))),
            external_rest_shape="@../../Grasper/dofs",
            stiffness=[self.k_grasp] * len(self.grasp_indices),
        )

        # Gallbladder surface triangles + visual.
        gb_vis = gb.addChild("Visual")
        self.tri_container = gb_vis.addObject("TriangleSetTopologyContainer", name="tri_container")
        gb_vis.addObject("TriangleSetTopologyModifier", name="tri_modifier")
        gb_vis.addObject(
            "Tetra2TriangleTopologicalMapping",
            name="tet2tri",
            input="@../tet_container",
            output="@tri_container",
        )
        gb_vis.addObject(
            "OglModel",
            name="gb_ogl",
            color=[0.42, 0.56, 0.36, 1.0],
        )
        gb_vis.addObject("IdentityMapping", input="@../dofs", output="@gb_ogl")

        # ---------------- Calot bed: duct + artery chains ------------------
        duct_mm, artery_mm = calot_chains_mm()
        duct_mm = _xform(duct_mm)
        artery_mm = _xform(artery_mm)
        self.duct_rest_mm = duct_mm.copy()
        self.artery_rest_mm = artery_mm.copy()
        calot_mm = np.vstack([duct_mm, artery_mm])
        self.calot_rest_mm = calot_mm.copy()
        self.duct_idx = np.arange(0, 15, dtype=int)
        self.artery_idx = np.arange(15, 30, dtype=int)

        calot = coupled.addChild("CalotBed")
        self.calot_mo = calot.addObject(
            "MechanicalObject",
            name="dofs",
            template="Vec3d",
            position=(calot_mm * 1e-3).tolist(),
        )
        calot.addObject("UniformMass", name="mass", totalMass=0.003)
        # Chain continuity is provided by the fascia coupling + per-node
        # fossa anchors.  (MeshSpringForceField's stiffness semantics are
        # per-edge and too stiff for these 1.6 mm chains; omitted deliberately.)
        calot.addObject(
            "RestShapeSpringsForceField",
            name="fossa_anchor",
            points=list(range(30)),
            stiffness=[self.k_calot_anchor] * 30,
        )
        # Hilum ends fixed (duct/artery ends nearest the porta hepatis).
        calot.addObject(
            "FixedProjectiveConstraint", name="hilum_fix", indices=[14, 29]
        )
        # High normal stiffness / compliant in-plane: keep the Calot bed on the
        # liver surface while the fascia drags it laterally under the gallbladder.
        calot.addObject(
            "PartialFixedProjectiveConstraint",
            name="bed_plane",
            indices=list(range(30)),
            fixedDirections=[0, 0, 1],
        )

        # Static tube visuals (updated every step from the mechanical chain).
        self.tube_vis = {}
        for name, chain_idx, radius, color in (
            ("duct", self.duct_idx, 2.2, [0.92, 0.82, 0.32, 1.0]),
            ("artery", self.artery_idx, 1.7, [0.88, 0.18, 0.18, 1.0]),
        ):
            verts, tris = self._build_tube_mesh(calot_mm[chain_idx], radius, n_ring=6)
            self.tube_vis[name] = {
                "indices": chain_idx,
                "radius": radius,
                "n_ring": 6,
                "tris": tris,
                "rest_verts": verts,
                "ogl": calot.addChild(f"{name}_vis").addObject(
                    "OglModel",
                    name=f"{name}_ogl",
                    position=(verts * 1e-3).tolist(),
                    triangles=tris.tolist(),
                    color=color,
                ),
            }

        # ---------------- bidirectional fascia coupling --------------------
        # For each Calot node, connect to the nearest gallbladder bottom node.
        bottom_pool = np.where(np.isin(np.arange(len(pts_mm)), self.fossa_indices))[0]
        if len(bottom_pool) == 0:
            bottom_pool = np.arange(len(pts_mm))
        pairs = []
        springs = []
        for ci in range(30):
            dd = np.linalg.norm(pts_mm[bottom_pool] - calot_mm[ci][None, :], axis=1)
            gi = int(bottom_pool[int(np.argmin(dd))])
            pairs.append((gi, ci))
            rest = float(np.linalg.norm(pts_mm[gi] - calot_mm[ci]) * 1e-3)
            ks = max(0.0, self.k_fascia * self.kappa)
            kd = max(0.0, 0.15 * self.kappa)
            springs.extend([gi, ci, ks, kd, rest])
        self.coupling_pairs = pairs
        coupled.addObject(
            "SpringForceField",
            name="fascia_bidirectional",
            object1="@GallbladderFEM/dofs",
            object2="@CalotBed/dofs",
            spring=springs,
        )

        # ---------------- grasper & liver bed visual -----------------------
        grasper = root.addChild("Grasper")
        self.grasper_mo = grasper.addObject(
            "MechanicalObject",
            name="dofs",
            template="Vec3d",
            position=self.grasp_init_pts_m.tolist(),
            showObject=False,
        )

        liver = root.addChild("LiverBedVisual")
        lx = np.linspace(-2.0, 62.0, 10)
        ly = np.linspace(-30.0, 30.0, 8)
        lverts = []
        for y in ly:
            for x in lx:
                z = LIVER_Z - 1.4 * np.sin(np.pi * (x + 2.0) / 64.0) ** 2 - 0.6 * np.cos(
                    np.pi * y / 60.0
                )
                lverts.append([x + shift[0], y + shift[1], z])
        ltris = []
        for j in range(len(ly) - 1):
            for i in range(len(lx) - 1):
                a = j * len(lx) + i
                b = a + 1
                c = a + len(lx) + 1
                d = a + len(lx)
                ltris += [[a, b, c], [a, c, d]]
        self.liver_verts_mm = np.asarray(lverts, dtype=float)
        self.liver_tris = np.asarray(ltris, dtype=int)
        liver.addObject(
            "OglModel",
            name="liver_ogl",
            position=(self.liver_verts_mm * 1e-3).tolist(),
            triangles=self.liver_tris.tolist(),
            color=[0.45, 0.16, 0.18, 1.0],
        )

        Sofa.Simulation.initRoot(root)

        self.tets = np.asarray(self.tet_container.tetrahedra.value, dtype=int).copy()
        self.surface_tris = np.asarray(self.tri_container.triangles.value, dtype=int).copy()
        self.Dm_inv = precompute_tet_Dm_inv(self.pos0_m, self.tets)
        if self.presettle:
            self._presettle()
        else:
            self.calot_rest_mm = np.asarray(self.calot_mo.position.value, dtype=float) * 1000.0
            self.duct_rest_mm = self.calot_rest_mm[self.duct_idx].copy()
            self.artery_rest_mm = self.calot_rest_mm[self.artery_idx].copy()
            self._sync_visuals()

    @staticmethod
    def _build_tube_mesh(chain_mm: np.ndarray, radius: float, n_ring: int = 6):
        """Build a static tube topology around a centreline."""
        verts = []
        n = len(chain_mm)
        for i in range(n):
            p0 = chain_mm[max(i - 1, 0)]
            p1 = chain_mm[min(i + 1, n - 1)]
            t = unit(p1 - p0)
            ref = np.array([0.0, 0.0, 1.0])
            if abs(float(t @ ref)) > 0.95:
                ref = np.array([0.0, 1.0, 0.0])
            e1 = unit(np.cross(t, ref))
            e2 = unit(np.cross(t, e1))
            for j in range(n_ring):
                a = 2.0 * np.pi * j / n_ring
                verts.append(chain_mm[i] + radius * (np.cos(a) * e1 + np.sin(a) * e2))
        tris = []
        for i in range(n - 1):
            for j in range(n_ring):
                a = i * n_ring + j
                b = i * n_ring + (j + 1) % n_ring
                c = (i + 1) * n_ring + (j + 1) % n_ring
                d = (i + 1) * n_ring + j
                tris += [[a, b, c], [a, c, d]]
        # Circular end caps (v7 Phase-1 visual fix: no hollow tube mouths).
        cap0 = len(verts)
        verts.append(chain_mm[0])
        cap1 = len(verts)
        verts.append(chain_mm[-1])
        for j in range(n_ring):
            j2 = (j + 1) % n_ring
            tris.append([cap0, j2, j])                       # start cap
            base = (n - 1) * n_ring
            tris.append([cap1, base + j, base + j2])         # end cap
        return np.asarray(verts, dtype=float), np.asarray(tris, dtype=int)

    # ------------------------------------------------------------------ stepping
    def _presettle(self):
        """Let gravity settle the organ, then rebase the grasper to remove preload.

        The gallbladder sags a couple of mm under gravity; leaving the kinematic
        grasper at the undeformed position creates a spurious rest force.  After
        settling we move the grasper target onto the current grasp patch and
        freeze that as the new zero-displacement reference.  The Calot drag
        reference is likewise taken from this settled state.
        """
        prev = None
        for k in range(160):
            gb_live = np.asarray(self.gb_mo.position.value, dtype=float)
            # Kinematic follower: no spring force while gravity settles the organ.
            with self.grasper_mo.position.writeable() as p:
                p[:] = gb_live[self.grasp_indices]
            Sofa.Simulation.animate(self.root, self.dt)
            self._sync_visuals()
            if k >= 50 and prev is not None:
                cur = np.asarray(self.gb_mo.position.value, dtype=float)
                if float(np.max(np.abs(cur - prev))) < 1e-7:
                    break
                prev = cur
            elif prev is None:
                prev = np.asarray(self.gb_mo.position.value, dtype=float).copy()
        gb_now = np.asarray(self.gb_mo.position.value, dtype=float)
        self.grasp_init_pts_m = gb_now[self.grasp_indices].copy()
        self.grasp_center_init_mm = self.grasp_init_pts_m.mean(axis=0) * 1000.0
        with self.grasper_mo.position.writeable() as p:
            p[:] = self.grasp_init_pts_m
        with self.gb_mo.velocity.writeable() as v:
            v[:] = 0.0
        with self.calot_mo.velocity.writeable() as v:
            v[:] = 0.0
        # Settled anatomical reference for pull-induced Calot drag.
        self.calot_rest_mm = np.asarray(self.calot_mo.position.value, dtype=float) * 1000.0
        self.duct_rest_mm = self.calot_rest_mm[self.duct_idx].copy()
        self.artery_rest_mm = self.calot_rest_mm[self.artery_idx].copy()
        self._sync_visuals()

    def _sync_visuals(self):
        """Refresh the two tube OglModels from the current Calot DOFs (mm -> m)."""
        pos_mm = np.asarray(self.calot_mo.position.value, dtype=float) * 1000.0
        for name, info in self.tube_vis.items():
            chain = pos_mm[info["indices"]]
            verts, _ = self._build_tube_mesh(chain, info["radius"], info["n_ring"])
            with info["ogl"].position.writeable() as p:
                p[:] = verts * 1e-3

    def set_grasp_displacement(self, disp_mm: np.ndarray):
        disp_m = np.asarray(disp_mm, dtype=float) * 1e-3
        with self.grasper_mo.position.writeable() as p:
            p[:] = self.grasp_init_pts_m + disp_m[None, :]

    def step(self, n_steps: int = 1) -> float:
        t0 = time.perf_counter()
        for _ in range(int(n_steps)):
            Sofa.Simulation.animate(self.root, self.dt)
            self._sync_visuals()
        return time.perf_counter() - t0

    def settle_to(
        self,
        disp_mm: np.ndarray,
        max_steps: int = 30,
        min_steps: int = 8,
        f_tol: float = 2e-3,
    ) -> dict:
        """Move grasper target to disp_mm and step until quasi-static equilibrium."""
        self.set_grasp_displacement(disp_mm)
        t0 = time.perf_counter()
        prev_f = -1.0
        steps_run = 0
        for k in range(1, int(max_steps) + 1):
            Sofa.Simulation.animate(self.root, self.dt)
            self._sync_visuals()
            steps_run = k
            if k >= int(min_steps):
                g_pos = np.asarray(self.grasper_mo.position.value, dtype=float)
                t_pos = np.asarray(self.gb_mo.position.value, dtype=float)
                f_now = float(
                    np.linalg.norm(self.k_grasp * np.sum(g_pos - t_pos[self.grasp_indices], axis=0))
                )
                if prev_f >= 0.0 and abs(f_now - prev_f) < f_tol:
                    break
                prev_f = f_now
        elapsed = time.perf_counter() - t0
        return {
            "steps": steps_run,
            "elapsed_s": elapsed,
            "ms_per_step": 1000.0 * elapsed / max(steps_run, 1),
        }

    # ------------------------------------------------------------------ state
    def snapshot(self) -> dict:
        return {
            "gb_pos": np.asarray(self.gb_mo.position.value, dtype=float).copy(),
            "gb_vel": np.asarray(self.gb_mo.velocity.value, dtype=float).copy(),
            "calot_pos": np.asarray(self.calot_mo.position.value, dtype=float).copy(),
            "calot_vel": np.asarray(self.calot_mo.velocity.value, dtype=float).copy(),
            "g_pos": np.asarray(self.grasper_mo.position.value, dtype=float).copy(),
        }

    def restore(self, snap: dict):
        with self.gb_mo.position.writeable() as p:
            p[:] = snap["gb_pos"]
        with self.gb_mo.velocity.writeable() as v:
            v[:] = snap["gb_vel"]
        with self.calot_mo.position.writeable() as p:
            p[:] = snap["calot_pos"]
        with self.calot_mo.velocity.writeable() as v:
            v[:] = snap["calot_vel"]
        with self.grasper_mo.position.writeable() as p:
            p[:] = snap["g_pos"]
        self._sync_visuals()

    # ------------------------------------------------------------------ readouts
    def sight_proxy(self) -> float:
        """Smooth lift proxy so the QP has a gradient even when cover_cvs == 0."""
        gb_mm = np.asarray(self.gb_mo.position.value, dtype=float) * 1000.0
        grasp_lift = float(
            np.mean(gb_mm[self.grasp_indices, 2] - self.pos0_mm[self.grasp_indices, 2])
        ) / 22.0
        body = gb_mm[:, 2].mean() - self.pos0_mm[:, 2].mean()
        return float(np.clip(0.7 * grasp_lift + 0.3 * body / 22.0, 0.0, 1.0))

    def read_mechanics(self) -> dict:
        g_pos = np.asarray(self.grasper_mo.position.value, dtype=float)
        gb_pos = np.asarray(self.gb_mo.position.value, dtype=float)
        f_vec = self.k_grasp * np.sum(g_pos - gb_pos[self.grasp_indices], axis=0)
        f_norm = float(np.linalg.norm(f_vec))

        eps_max, eps_p99 = compute_tet_max_principal_strain(gb_pos, self.tets, self.Dm_inv)
        gb_mm = gb_pos * 1000.0
        calot_mm = np.asarray(self.calot_mo.position.value, dtype=float) * 1000.0
        calot_centre = calot_mm.mean(axis=0)
        calot_drag = float(np.linalg.norm(calot_centre - self.calot_rest_mm.mean(axis=0)))
        duct_drag = float(np.linalg.norm(calot_mm[self.duct_idx].mean(axis=0) - self.duct_rest_mm.mean(axis=0)))
        artery_drag = float(np.linalg.norm(calot_mm[self.artery_idx].mean(axis=0) - self.artery_rest_mm.mean(axis=0)))
        gb_drag = float(np.linalg.norm(gb_mm.mean(axis=0) - self.pos0_mm.mean(axis=0)))

        # Anatomical duct tangent (3D).
        tangent = unit(calot_mm[self.duct_idx[-1]] - calot_mm[self.duct_idx[0]])
        normal = np.array([0.0, 0.0, 1.0], dtype=float)

        return {
            "F_vec": f_vec,
            "F_r": f_norm,
            "eps_max": eps_max,
            "eps_p99": eps_p99,
            "grasp_disp_mm": float(
                np.mean(np.linalg.norm(gb_pos[self.grasp_indices] - self.pos0_m[self.grasp_indices], axis=1)) * 1000.0
            ),
            "gb_points_mm": gb_mm,
            "gb_centre_mm": gb_mm.mean(axis=0),
            "gb_drag_mm": gb_drag,
            "calot_points_mm": calot_mm,
            "calot_centre_mm": calot_centre,
            "roi_points_mm": calot_mm,
            "roi_centre_mm": calot_centre,
            "roi_drag_mm": calot_drag,
            "duct_drag_mm": duct_drag,
            "artery_drag_mm": artery_drag,
            "roi_normal": normal,
            "roi_tangent": tangent,
        }

    def grasp_center_mm(self) -> np.ndarray:
        t_pos = np.asarray(self.gb_mo.position.value, dtype=float)
        return t_pos[self.grasp_indices].mean(axis=0) * 1000.0

    def clearance_terms(self, pose: dict) -> dict:
        gb_mm = np.asarray(self.gb_mo.position.value, dtype=float) * 1000.0
        tris_mm = gb_mm[self.surface_tris]
        C = np.asarray(pose["tip"], dtype=float)
        port = np.asarray(pose["port"], dtype=float)
        G = self.grasp_center_mm()
        u = unit(G - P_R_RETRACTION)
        B = G - GRASPER_LENGTH * u
        calot_centre = np.asarray(self.calot_mo.position.value, dtype=float).mean(axis=0) * 1000.0
        return {
            "scope_tissue": float(segment_triangle_distance(C, port, tris_mm)),
            "rod_tissue": float(segment_triangle_distance(P_R_RETRACTION, B, tris_mm)),
            "sight_rod": float(segment_segment_distance(C, calot_centre, P_R_RETRACTION, G)),
        }

    # ------------------------------------------------------------------ scope
    def evaluate_scope(self, pose: dict, with_clearance: bool = False) -> dict:
        mech = self.read_mechanics()
        gb_mm = mech["gb_points_mm"]
        tris_mm = gb_mm[self.surface_tris]
        pos = mech["calot_points_mm"]
        C = pose["tip"]
        n = pose["axis"]
        right = pose["right"]
        up = pose["up"]

        d = pos - C[None, :]
        rng = np.linalg.norm(d, axis=1)
        dirs = d / np.maximum(rng[:, None], 1e-9)
        z = d @ n
        zs = np.maximum(z, 3.0)
        rad = np.hypot(d @ right, d @ up) / zs / np.tan(np.deg2rad(FOV_HALF))
        fov = (z > 3.0) & (rad <= MARGIN)
        # Calot structures lie on the bed; their local outward normal is +z.
        nrm = np.tile(np.array([0.0, 0.0, 1.0]), (len(pos), 1))
        theta = np.degrees(np.arccos(np.clip((-dirs * nrm).sum(axis=1), -1.0, 1.0)))
        inc_ok = theta <= THETA_MAX
        occ = ray_hit_triangles(C, dirs, tris_mm, t_max=rng - 0.25)
        vis = fov & ~occ
        usable = vis & inc_ok

        cover_duct = float(usable[self.duct_idx].mean())
        cover_artery = float(usable[self.artery_idx].mean())
        cover_cvs = float(min(cover_duct, cover_artery))
        cover_all = float(usable.mean())

        ctr = 1.0 - np.clip(rad / MARGIN, 0.0, 1.0) ** 2
        q_ctr = float(ctr[usable].mean()) if usable.any() else 0.0
        # Centre error uses the Calot ROI centroid (not the hidden GB).
        cd = mech["calot_centre_mm"] - C
        ctr_z = max(float(cd @ n), 3.0)
        res_center = float(
            np.hypot(float(cd @ right), float(cd @ up)) / ctr_z / np.tan(np.deg2rad(FOV_HALF))
        )
        depth = float(np.median(rng))
        so = standoff_score(depth, lo=D_LO, hi=D_HI, soft=18.0)

        # Duct anatomical axis -> in-plane roll relative to its pre-retraction projection.
        tt = mech["roi_tangent"] - (mech["roi_tangent"] @ n) * n
        tn = T_NOMINAL_GB - (T_NOMINAL_GB @ n) * n
        if np.linalg.norm(tt) > 1e-9 and np.linalg.norm(tn) > 1e-9:
            e = unit(np.array([tt @ right, tt @ up]))
            en = unit(np.array([tn @ right, tn @ up]))
            dphi = float(np.degrees(np.arctan2(e[0] * en[1] - e[1] * en[0], e[0] * en[0] + e[1] * en[1])))
        else:
            dphi = 0.0
        roll_res = max(0.0, abs(dphi) - ROLL_DEAD)
        roll_pen = (roll_res / 18.0) ** 2
        horizon_weight = 0.45
        V = cover_cvs * q_ctr * so * ((1.0 - horizon_weight) + horizon_weight * np.exp(-roll_pen))

        result = {
            "V": float(V),
            "cover": cover_cvs,
            "cover_cvs": cover_cvs,
            "cover_duct": cover_duct,
            "cover_artery": cover_artery,
            "cover_all": cover_all,
            "visible": float(vis.mean()),
            "ctr": q_ctr,
            "res_center": res_center,
            "depth_mm": depth,
            "standoff": so,
            "theta_deg": float(theta[usable].mean()) if usable.any() else float(theta.mean()),
            "roll_deg": dphi,
            **mech,
        }
        if with_clearance:
            result["clearance"] = self.clearance_terms(pose)
        return result

    # ------------------------------------------------------------------ render
    def render_scope_rgb(
        self,
        pose: dict,
        out_path: str,
        size: int | tuple[int, int] = 700,
        draw_overlay: bool = True,
        label_text: str | None = None,
    ) -> str:
        is_rect = isinstance(size, (tuple, list))
        W, H = (int(size[0]), int(size[1])) if is_rect else (int(size), int(size))
        if not self._gl_initialized or self._gl_size != (W, H):
            pygame.init()
            flags = pygame.OPENGL | pygame.DOUBLEBUF
            if hasattr(pygame, "HIDDEN"):
                flags |= pygame.HIDDEN
            pygame.display.set_mode((W, H), flags)
            pygame.display.set_caption("SOFA 30-deg Laparoscope View - GB")
            Sofa.SofaGL.glewInit()
            Sofa.Simulation.initVisual(self.root)
            Sofa.Simulation.initTextures(self.root)
            self._gl_initialized = True
            self._gl_size = (W, H)

        GL.glViewport(0, 0, W, H)
        GL.glClearColor(0.10, 0.11, 0.13, 1.0)
        GL.glEnable(GL.GL_DEPTH_TEST)
        GL.glEnable(GL.GL_LIGHTING)
        GL.glEnable(GL.GL_LIGHT0)
        GL.glDisable(GL.GL_COLOR_MATERIAL)
        GL.glLightModeli(GL.GL_LIGHT_MODEL_TWO_SIDE, GL.GL_TRUE)

        eye = pose["tip"] * 1e-3
        n = pose["axis"]
        up = pose["up"]
        center = eye + 0.06 * n
        GL.glLightfv(GL.GL_LIGHT0, GL.GL_POSITION, [float(eye[0]), float(eye[1]), float(eye[2]), 1.0])
        GL.glLightfv(GL.GL_LIGHT0, GL.GL_DIFFUSE, [1.0, 0.98, 0.96, 1.0])
        GL.glLightfv(GL.GL_LIGHT0, GL.GL_AMBIENT, [0.32, 0.32, 0.32, 1.0])

        GL.glMatrixMode(GL.GL_PROJECTION)
        GL.glLoadIdentity()
        fov_y = 48.9 if is_rect else (2.0 * FOV_HALF)
        GLU.gluPerspective(fov_y, W / float(H), 0.003, 1.5)
        GL.glMatrixMode(GL.GL_MODELVIEW)
        GL.glLoadIdentity()
        GLU.gluLookAt(
            float(eye[0]), float(eye[1]), float(eye[2]),
            float(center[0]), float(center[1]), float(center[2]),
            float(up[0]), float(up[1]), float(up[2]),
        )
        GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
        Sofa.SofaGL.draw(self.root)
        GL.glFinish()

        raw = GL.glReadPixels(0, 0, W, H, GL.GL_RGB, GL.GL_UNSIGNED_BYTE)
        img = Image.frombytes("RGB", (W, H), raw).transpose(Image.FLIP_TOP_BOTTOM)

        if draw_overlay:
            cx, cy = (W - 1) / 2.0, (H - 1) / 2.0
            if is_rect:
                draw = ImageDraw.Draw(img)
                draw.rectangle([1, 1, W - 2, H - 2], outline=(160, 170, 185), width=2)
                hw, hh = 0.5 * W * MARGIN, 0.5 * H * MARGIN
                draw.rectangle([cx - hw, cy - hh, cx + hw, cy + hh], outline=(255, 220, 90), width=2)
                draw.line([cx - 8, cy, cx + 8, cy], fill=(255, 220, 90), width=1)
                draw.line([cx, cy - 8, cx, cy + 8], fill=(255, 220, 90), width=1)
            else:
                arr = np.asarray(img, dtype=np.uint8).copy()
                yy, xx = np.ogrid[:H, :W]
                r_px = W * 0.48
                outside = (xx - cx) ** 2 + (yy - cy) ** 2 > r_px ** 2
                arr[outside] = 18
                img = Image.fromarray(arr)
                draw = ImageDraw.Draw(img)
                draw.ellipse([cx - r_px, cy - r_px, cx + r_px, cy + r_px], outline=(180, 185, 195), width=2)
                r_safe = r_px * MARGIN
                draw.ellipse([cx - r_safe, cy - r_safe, cx + r_safe, cy + r_safe], outline=(255, 220, 90), width=2)
                draw.line([cx - 8, cy, cx + 8, cy], fill=(255, 220, 90), width=1)
                draw.line([cx, cy - 8, cx, cy + 8], fill=(255, 220, 90), width=1)
            if label_text:
                draw.rectangle([10, 10, W - 10, 38], fill=(20, 22, 28))
                draw.text((18, 18), label_text, fill=(240, 244, 250))
        img.save(out_path)
        return out_path

    def close(self):
        if self._gl_initialized:
            pygame.quit()
            self._gl_initialized = False