#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage 2 SOFA 3D FEM surgical exposure prototype scene (CPU-only).

Matches v6.2 geometry, ports, 4-DoF RCM 30-deg rigid laparoscope kinematics,
and visibility metrics, while replacing the lightweight mass-spring sheet with
a true 3D corotational tetrahedral FEM flap + elastic fascia-coupled ROI bed
in SOFA + SofaPython3.

External coordinate units: millimetres (mm), forces in Newtons (N), angles in deg.
Internal SOFA physics units: SI (metres, kg, s, N, Pa).
"""
from __future__ import annotations

import os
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


# ---------------------------------------------------------------------------
# v6.2 geometric & optical constants (mm, deg)
# ---------------------------------------------------------------------------
FLAP_XMIN, FLAP_XMAX = 0.0, 60.0
FLAP_YMIN, FLAP_YMAX = -28.0, 28.0
FLAP_ZMIN, FLAP_ZMAX = -5.5, -3.0      # 2.5 mm thick flap draped 2.5 mm above ROI bed (z=-8 mm)

ROI_CENTER_REST = np.array([38.0, 0.0, -8.0], dtype=float)
ROI_HALF = 6.5
ROI_N = 7                               # 7x7 = 49 ROI sample points
ROI0_PORT_REF = np.array([38.0, 0.0, -0.6], dtype=float)

# Retraction trocar / instrument geometry (copied from the v6.2 lightweight
# scene, keep independent of sim/).  P_R is the retraction port; the rod runs
# from P_R to the grasp point.  Distances are computed in mm.
P_R_RETRACTION = np.array([118.0, 62.0, 126.0], dtype=float)
GRASPER_LENGTH = 8.0                    # mm of jaws/tissue not counted as rod shaft
MIN_CLEAR_MM = 0.5                      # hard no-contact clearance for all three pairs

FOV_HALF = 37.5                         # deg (75 deg full FoV)
THETA_MAX = 65.0                        # deg incidence hard gate
DELTA_DEFAULT = 30.0                    # 30-deg oblique rigid laparoscope
D_LO, D_HI = 35.0, 120.0                # mm fine-dissection standoff band
MARGIN = 0.55                           # 55% safe centering margin
ROLL_DEAD = 12.0                        # deg target-axis roll dead zone
T_NOMINAL = np.array([1.0, 0.0, 0.0], dtype=float)

# Named grasp presets along the flap (x_mm, y_mm)
GRASP_PRESETS = {
    "proximal": (32.0, 0.0),
    "mid":      (44.0, 0.0),
    "distal":   (56.0, 0.0),
}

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
# Vector & v6.2 4-DoF RCM 30-deg rigid scope kinematics
# ---------------------------------------------------------------------------
def unit(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=float)
    n = float(np.linalg.norm(v))
    return v / max(n, 1e-12)


def _port_from_roi(beta_deg: float, az_deg: float, shaft_mm: float) -> np.ndarray:
    b = np.deg2rad(beta_deg)
    a = np.deg2rad(az_deg)
    u = np.array([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), -np.sin(b)], dtype=float)
    return ROI0_PORT_REF - float(shaft_mm) * u


PORTS = {
    "U_mid":   (_port_from_roi(28.0, 180.0, 210.0), 28.0, 180.0),
    "U_left":  (_port_from_roi(25.0, 196.0, 215.0), 25.0, 196.0),
    "U_right": (_port_from_roi(30.0, 164.0, 220.0), 30.0, 164.0),
    "L_low":   (_port_from_roi(22.0, 180.0, 190.0), 22.0, 180.0),
}


def down_ref(u: np.ndarray) -> np.ndarray:
    u = unit(u)
    d = np.array([0.0, 0.0, -1.0]) - (np.array([0.0, 0.0, -1.0]) @ u) * u
    if np.linalg.norm(d) < 1e-8:
        a = np.array([0.0, 1.0, 0.0]) if abs(u[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
        d = np.cross(u, a)
    return unit(d)


def roll_axis(u: np.ndarray, delta_deg: float, roll_deg: float) -> np.ndarray:
    """Optical axis of a rigid bevel scope (zero roll looks downward)."""
    u = unit(u)
    e0 = down_ref(u)
    e1 = unit(np.cross(u, e0))
    r = np.deg2rad(float(roll_deg))
    e = np.cos(r) * e0 + np.sin(r) * e1
    d = np.deg2rad(float(delta_deg))
    return unit(np.cos(d) * u + np.sin(d) * e)


def scope_pose(
    port_name: str,
    beta: float,
    az_rel: float,
    s_ins: float,
    roll: float = 0.0,
    delta: float = DELTA_DEFAULT,
) -> dict:
    """Compute 4-DoF RCM scope tip C (mm), shaft u, optical axis n, and derotated frame."""
    port, _b0, a0 = PORTS[port_name]
    az = float(a0) + float(az_rel)
    b_rad = np.deg2rad(float(beta))
    a_rad = np.deg2rad(az)
    u = np.array(
        [np.cos(b_rad) * np.cos(a_rad), np.cos(b_rad) * np.sin(a_rad), -np.sin(b_rad)],
        dtype=float,
    )
    C = np.asarray(port, dtype=float) + float(s_ins) * u
    n = roll_axis(u, delta, roll)

    # Electronically derotated image frame (horizon level: image up = projected world +z)
    pz = np.array([0.0, 0.0, 1.0], dtype=float)
    up = pz - (pz @ n) * n
    if np.linalg.norm(up) < 1e-6:
        up = np.cross(n, np.array([1.0, 0.0, 0.0]))
    up = unit(up)
    right = unit(np.cross(n, up))
    return {
        "port_name": port_name,
        "port": np.asarray(port, dtype=float),
        "tip": C,
        "shaft": u,
        "axis": n,
        "right": right,
        "up": up,
        "beta": float(beta),
        "az_rel": float(az_rel),
        "s_ins": float(s_ins),
        "roll": float(roll),
        "delta": float(delta),
    }


def framing_scope_pose(
    port_name: str,
    target_mm: np.ndarray,
    standoff_mm: float = 75.0,
    delta: float = DELTA_DEFAULT,
    roll: float = 0.0,
) -> dict:
    """Find a clean fixed 4-DoF RCM scope pose aiming its 30-deg optical axis near target_mm."""
    port, b0, a0 = PORTS[port_name]
    target_mm = np.asarray(target_mm, dtype=float)
    best = None
    for beta in np.linspace(20.0, 35.0, 31):
        for az_rel in np.linspace(-20.0, 20.0, 21):
            for s_ins in np.linspace(110.0, 235.0, 51):
                pose = scope_pose(port_name, beta, az_rel, s_ins, roll=roll, delta=delta)
                d = target_mm - pose["tip"]
                dist = float(np.linalg.norm(d))
                z = float(d @ pose["axis"])
                if z < 35.0 or dist < 48.0 or dist > 108.0:
                    continue
                rad = float(np.hypot(d @ pose["right"], d @ pose["up"]) / z / np.tan(np.deg2rad(FOV_HALF)))
                # Strongly center target on optical axis while keeping standoff near desired band
                score = 25.0 * rad ** 2 + 0.5 * ((dist - standoff_mm) / 40.0) ** 2 + 0.01 * ((beta - b0) / 10.0) ** 2
                if best is None or score < best[0]:
                    best = (score, pose)
    return best[1]


# ---------------------------------------------------------------------------
# Vectorised Möller-Trumbore ray-triangle occlusion (mm)
# ---------------------------------------------------------------------------
def ray_hit_triangles(
    origin: np.ndarray,
    dirs: np.ndarray,
    tris: np.ndarray,
    t_max: np.ndarray,
    eps: float = 1e-6,
    chunk: int = 16,
) -> np.ndarray:
    """Test rays (M, 3) from origin (3,) against triangles (T, 3, 3)."""
    v0 = tris[:, 0, :]
    e1 = tris[:, 1, :] - v0
    e2 = tris[:, 2, :] - v0
    s_vec = origin[None, :] - v0  # (T, 3)
    M = len(dirs)
    hit = np.zeros(M, dtype=bool)
    for start in range(0, M, chunk):
        sl = slice(start, min(start + chunk, M))
        d = dirs[sl]              # (C, 3)
        tm = t_max[sl]            # (C,)
        # Broadcast: (C, T, 3)
        h = np.cross(d[:, None, :], e2[None, :, :])
        a = np.sum(e1[None, :, :] * h, axis=2)
        valid = np.abs(a) > eps
        inv_a = np.where(valid, 1.0 / np.where(valid, a, 1.0), 0.0)
        u = inv_a * np.sum(s_vec[None, :, :] * h, axis=2)
        valid &= (u >= 0.0) & (u <= 1.0)
        q = np.cross(s_vec[None, :, :], e1[None, :, :])
        v = inv_a * np.sum(d[:, None, :] * q, axis=2)
        valid &= (v >= 0.0) & (u + v <= 1.0)
        t = inv_a * np.sum(e2[None, :, :] * q, axis=2)
        valid &= (t > 1e-3) & (t < tm[:, None])
        hit[sl] = np.any(valid, axis=1)
    return hit


def segment_triangle_distance(p0, p1, tris, samples: int = 13) -> float:
    """Approximate minimum distance from a 3D segment to a triangle soup (mm).

    Vectorised point-to-triangle distance sampled along the segment; copied
    from the v6.2 rigid-scope geometry so sofa_sim/ stays self-contained.
    """
    s = np.linspace(0.0, 1.0, samples)[:, None, None]
    pts = np.asarray(p0, float) + s * (np.asarray(p1, float) - np.asarray(p0, float))
    v0 = tris[None, :, 0]
    e1 = tris[None, :, 1] - v0
    e2 = tris[None, :, 2] - v0
    d = pts - v0
    a = (e1 * e1).sum(-1)
    b = (e1 * e2).sum(-1)
    c = (e2 * e2).sum(-1)
    dd = (e1 * d).sum(-1)
    ee = (e2 * d).sum(-1)
    det = a * c - b * b
    safe = np.abs(det) > 1e-12
    s1 = np.where(safe, (b * ee - c * dd) / np.where(safe, det, 1.0), 0.0)
    t1 = np.where(safe, (a * ee - b * dd) / np.where(safe, det, 1.0), 0.0)
    s1 = np.clip(s1, 0.0, 1.0)
    t1 = np.clip(t1, 0.0, 1.0)
    proj = v0 + s1[..., None] * e1 + t1[..., None] * e2
    return float(np.linalg.norm(pts - proj, axis=-1).min())


def segment_segment_distance(p0, p1, a, b) -> float:
    """Exact minimum distance between two 3D segments (mm)."""
    d1 = np.asarray(p1, float) - np.asarray(p0, float)
    d2 = np.asarray(b, float) - np.asarray(a, float)
    r = np.asarray(p0, float) - np.asarray(a, float)
    a11 = float(d1 @ d1)
    a22 = float(d2 @ d2)
    a12 = float(d1 @ d2)
    b1 = float(d1 @ r)
    b2 = float(d2 @ r)
    den = a11 * a22 - a12 * a12
    if den < 1e-12:
        s = 0.0
        t = float(np.clip(b2 / max(a22, 1e-12), 0.0, 1.0))
    else:
        s = float(np.clip((a12 * b2 - a22 * b1) / den, 0.0, 1.0))
        t = float(np.clip((a11 * b2 - a12 * b1) / den, 0.0, 1.0))
    return float(np.linalg.norm((np.asarray(p0, float) + s * d1) - (np.asarray(a, float) + t * d2)))


def standoff_score(d: float, lo: float = D_LO, hi: float = D_HI, soft: float = 18.0) -> float:
    below = max(0.0, lo - d) / soft
    above = max(0.0, d - hi) / soft
    return float(np.exp(-(below ** 2 + above ** 2)))


# ---------------------------------------------------------------------------
# 3D tetrahedral FEM strain computation (exact continuum Green-Lagrange)
# ---------------------------------------------------------------------------
def precompute_tet_Dm_inv(pos0_m: np.ndarray, tets: np.ndarray) -> np.ndarray:
    """Precompute inverse reference shape matrices Dm^{-1} for all tetrahedra (T, 3, 3)."""
    p0 = pos0_m[tets[:, 0]]
    Dm = np.stack(
        [pos0_m[tets[:, 1]] - p0, pos0_m[tets[:, 2]] - p0, pos0_m[tets[:, 3]] - p0],
        axis=-1,
    )
    return np.linalg.inv(Dm)


def compute_tet_max_principal_strain(
    pos_m: np.ndarray, tets: np.ndarray, Dm_inv: np.ndarray
) -> tuple[float, float]:
    """Return (max_strain, p99_strain) of principal engineering tensile strain across all tets."""
    p0 = pos_m[tets[:, 0]]
    Ds = np.stack(
        [pos_m[tets[:, 1]] - p0, pos_m[tets[:, 2]] - p0, pos_m[tets[:, 3]] - p0],
        axis=-1,
    )
    F = Ds @ Dm_inv                              # (T, 3, 3)
    C = np.einsum("tki,tkj->tij", F, F)          # Right Cauchy-Green C = F^T F
    eigvals = np.linalg.eigvalsh(C)              # symmetric eigenvalues >= 0
    stretches = np.sqrt(np.maximum(eigvals, 1e-12))
    # Principal engineering strain (max stretch - 1, clipped >= 0 for tensile)
    eps_max_per_tet = np.max(np.abs(stretches - 1.0), axis=1)
    return float(np.max(eps_max_per_tet)), float(np.percentile(eps_max_per_tet, 99.0))


# ---------------------------------------------------------------------------
# Main SOFA 3D FEM surgical exposure prototype scene
# ---------------------------------------------------------------------------
class SofaFlapExposureScene:
    """SOFA CPU-only 3D FEM flap + elastic fascia-coupled ROI bed + 30-deg RCM scope."""

    def __init__(
        self,
        grasp_xy_mm: tuple[float, float] = GRASP_PRESETS["distal"],
        kappa: float = 1.0,
        young_modulus_pa: float = 12000.0,
        poisson_ratio: float = 0.45,
        dt: float = 0.01,
        nx: int = 12,
        ny: int = 9,
        nz: int = 2,
        grasp_radius_mm: float = 6.5,
        k_grasp: float = 180.0,
        rayleigh_stiffness: float = 0.15,
        rayleigh_mass: float = 0.15,
        roi_shift_xy_mm: tuple[float, float] = (0.0, 0.0),
        delta_deg: float = DELTA_DEFAULT,
    ):
        self.grasp_xy_mm = (float(grasp_xy_mm[0]), float(grasp_xy_mm[1]))
        self.kappa = float(kappa)
        self.young_modulus_pa = float(young_modulus_pa)
        self.poisson_ratio = float(poisson_ratio)
        self.roi_shift_xy_mm = (float(roi_shift_xy_mm[0]), float(roi_shift_xy_mm[1]))
        self.roi_center_rest_mm = ROI_CENTER_REST + np.array(
            [self.roi_shift_xy_mm[0], self.roi_shift_xy_mm[1], 0.0], dtype=float
        )
        self.roi_center_rest_m = self.roi_center_rest_mm * 1e-3
        self.delta_deg = float(delta_deg)
        self.dt = float(dt)
        self.nx, self.ny, self.nz = int(nx), int(ny), int(nz)
        self.grasp_radius_mm = float(grasp_radius_mm)
        self.k_grasp = float(k_grasp)
        self.rayleigh_stiffness = float(rayleigh_stiffness)
        self.rayleigh_mass = float(rayleigh_mass)

        self._gl_initialized = False
        self._gl_size = None

        self.root = Sofa.Core.Node("root")
        self._build_scene()

    def _build_scene(self):
        root = self.root
        for idx, plugin in enumerate(REQUIRED_PLUGINS):
            root.addObject("RequiredPlugin", name=f"plugin_{idx}", pluginName=plugin)

        root.dt = self.dt
        root.gravity = [0.0, 0.0, -9.81]
        root.addObject("DefaultAnimationLoop")
        root.addObject("VisualStyle", displayFlags="showVisualModels")

        # Convert mm bounds to meters
        xmin, xmax = FLAP_XMIN * 1e-3, FLAP_XMAX * 1e-3
        ymin, ymax = FLAP_YMIN * 1e-3, FLAP_YMAX * 1e-3
        zmin, zmax = FLAP_ZMIN * 1e-3, FLAP_ZMAX * 1e-3

        xs = np.linspace(xmin, xmax, self.nx)
        ys = np.linspace(ymin, ymax, self.ny)
        zs = np.linspace(zmin, zmax, self.nz)

        # Build analytical rest coordinates matching RegularGridTopology order
        rest_pts = []
        for z in zs:
            for y in ys:
                for x in xs:
                    rest_pts.append([float(x), float(y), float(z)])
        rest_pts = np.asarray(rest_pts, dtype=float)

        # Select grasp patch on the flap near grasp_xy_mm (excluding fixed root x <= 3 mm)
        gx_m, gy_m = self.grasp_xy_mm[0] * 1e-3, self.grasp_xy_mm[1] * 1e-3
        d_xy = np.hypot(rest_pts[:, 0] - gx_m, rest_pts[:, 1] - gy_m)
        cand = np.where((d_xy <= self.grasp_radius_mm * 1e-3) & (rest_pts[:, 0] > 0.004))[0]
        if len(cand) < 2:
            # Fallback: nearest 4 nodes on flap
            order = np.argsort(d_xy)
            cand = np.array([i for i in order if rest_pts[i, 0] > 0.004][:4], dtype=int)
        self.grasp_indices = [int(i) for i in cand]
        self.grasp_init_pts_m = rest_pts[self.grasp_indices].copy()
        self.grasp_center_init_mm = self.grasp_init_pts_m.mean(axis=0) * 1000.0

        # 1. Kinematic grasper target node
        grasper = root.addChild("Grasper")
        self.grasper_mo = grasper.addObject(
            "MechanicalObject",
            name="dofs",
            template="Vec3d",
            position=self.grasp_init_pts_m.tolist(),
            showObject=False,
        )

        # 2. Hexahedral grid -> 3D Tetrahedral FEM flap
        grid_node = root.addChild("Grid")
        grid_node.addObject(
            "RegularGridTopology",
            name="grid",
            nx=self.nx,
            ny=self.ny,
            nz=self.nz,
            xmin=xmin,
            xmax=xmax,
            ymin=ymin,
            ymax=ymax,
            zmin=zmin,
            zmax=zmax,
        )
        grid_node.addObject("MechanicalObject", name="grid_dofs", template="Vec3d")

        tissue = grid_node.addChild("TissueFEM")
        tissue.addObject(
            "EulerImplicitSolver",
            name="ode",
            rayleighStiffness=self.rayleigh_stiffness,
            rayleighMass=self.rayleigh_mass,
        )
        tissue.addObject(
            "CGLinearSolver",
            name="solver",
            iterations=40,
            tolerance=1e-7,
            threshold=1e-15,
        )
        self.tet_container = tissue.addObject("TetrahedronSetTopologyContainer", name="tet_container")
        tissue.addObject("TetrahedronSetTopologyModifier", name="tet_modifier")
        tissue.addObject("TetrahedronSetGeometryAlgorithms", name="tet_geom", template="Vec3d")
        tissue.addObject(
            "Hexa2TetraTopologicalMapping",
            name="hex2tet",
            input="@../grid",
            output="@tet_container",
        )
        self.tissue_mo = tissue.addObject(
            "MechanicalObject",
            name="dofs",
            template="Vec3d",
            position="@../grid.position",
        )
        tissue.addObject("MeshMatrixMass", name="mass", totalMass=0.012)  # 12 g flap
        tissue.addObject(
            "TetrahedronFEMForceField",
            name="fem",
            template="Vec3d",
            method="large",
            youngModulus=self.young_modulus_pa,
            poissonRatio=self.poisson_ratio,
        )

        # Fix root edge (x <= 3.0 mm)
        tissue.addObject(
            "BoxROI",
            name="root_roi",
            box=[-0.002, -0.035, -0.010, 0.003, 0.035, 0.015],
            drawBoxes=False,
        )
        tissue.addObject(
            "FixedProjectiveConstraint",
            name="root_fix",
            indices="@root_roi.indices",
        )

        # Implicit spring tether for local 3D retraction
        tissue.addObject(
            "RestShapeSpringsForceField",
            name="retraction_springs",
            points=self.grasp_indices,
            external_points=list(range(len(self.grasp_indices))),
            external_rest_shape="@../../Grasper/dofs",
            stiffness=[self.k_grasp] * len(self.grasp_indices),
        )

        # Surface triangle mesh for exact ray occlusion + OpenGL visual
        visual = tissue.addChild("Visual")
        self.tri_container = visual.addObject("TriangleSetTopologyContainer", name="tri_container")
        visual.addObject("TriangleSetTopologyModifier", name="tri_modifier")
        visual.addObject(
            "Tetra2TriangleTopologicalMapping",
            name="tet2tri",
            input="@../tet_container",
            output="@tri_container",
        )
        visual.addObject(
            "OglModel",
            name="ogl_mesh",
            color=[0.88, 0.44, 0.40, 1.0],
        )
        visual.addObject("IdentityMapping", input="@../dofs", output="@ogl_mesh")

        # 3. Deformable Target ROI Bed (7x7 = 49 nodes) with elastic fascia coupling (kappa=1)
        g = np.linspace(-ROI_HALF, ROI_HALF, ROI_N)
        gx, gy = np.meshgrid(g, g, indexing="ij")
        self.roi_deep_mm = np.stack(
            [
                self.roi_center_rest_mm[0] + gx.ravel(),
                self.roi_center_rest_mm[1] + gy.ravel(),
                np.full(ROI_N * ROI_N, self.roi_center_rest_mm[2]),
            ],
            axis=1,
        )
        self.roi_deep_m = self.roi_deep_mm * 1e-3

        # Map each ROI node to its nearest bottom-face host node on the flap
        bottom_indices = np.where(rest_pts[:, 2] <= zmin + 1e-5)[0]
        d_host = np.linalg.norm(
            self.roi_deep_m[:, None, :2] - rest_pts[bottom_indices][None, :, :2], axis=2
        )
        self.roi_host_indices = bottom_indices[np.argmin(d_host, axis=1)]

        # Kinematic fascia-anchor mirror node updated every step from flap bottom-face displacement
        # Anisotropic coupling: compliant in-plane (x,y) drag, stiff along z (held by liver fossa)
        fascia_anchor = root.addChild("FasciaAnchor")
        self.fascia_anchor_mo = fascia_anchor.addObject(
            "MechanicalObject",
            name="dofs",
            template="Vec3d",
            position=self.roi_deep_m.tolist(),
            showObject=False,
        )

        bed = root.addChild("TargetBed")
        bed.addObject("EulerImplicitSolver", name="bed_ode", rayleighStiffness=0.2, rayleighMass=0.2)
        bed.addObject(
            "CGLinearSolver",
            name="bed_solver",
            iterations=25,
            tolerance=1e-7,
            threshold=1e-15,
        )
        bed.addObject(
            "RegularGridTopology",
            name="bed_grid",
            nx=ROI_N,
            ny=ROI_N,
            nz=1,
            xmin=(self.roi_center_rest_mm[0] - ROI_HALF) * 1e-3,
            xmax=(self.roi_center_rest_mm[0] + ROI_HALF) * 1e-3,
            ymin=(self.roi_center_rest_mm[1] - ROI_HALF) * 1e-3,
            ymax=(self.roi_center_rest_mm[1] + ROI_HALF) * 1e-3,
            zmin=self.roi_center_rest_mm[2] * 1e-3,
            zmax=self.roi_center_rest_mm[2] * 1e-3,
        )
        self.bed_mo = bed.addObject(
            "MechanicalObject",
            name="dofs",
            template="Vec3d",
            position=self.roi_deep_m.tolist(),
        )
        bed.addObject("UniformMass", name="bed_mass", totalMass=0.005)
        bed.addObject(
            "MeshSpringForceField",
            name="bed_springs",
            stiffness=40.0,
            damping=1.0,
        )
        # Deep liver fossa anchoring spring
        bed.addObject(
            "RestShapeSpringsForceField",
            name="fossa_anchor",
            points=list(range(ROI_N * ROI_N)),
            stiffness=[18.0] * (ROI_N * ROI_N),
        )
        # Elastic fascia coupling spring pulling TargetBed toward FasciaAnchor (kappa=1 active)
        k_fascia_bed = 32.0 * self.kappa
        bed.addObject(
            "RestShapeSpringsForceField",
            name="fascia_coupling",
            points=list(range(ROI_N * ROI_N)),
            external_points=list(range(ROI_N * ROI_N)),
            external_rest_shape="@../FasciaAnchor/dofs",
            stiffness=[k_fascia_bed] * (ROI_N * ROI_N),
        )

        # Visual triangles for the Target ROI patch (green/teal so clearly visible under scope)
        bed_tris = []
        for i in range(ROI_N - 1):
            for j in range(ROI_N - 1):
                a = i * ROI_N + j
                b = (i + 1) * ROI_N + j
                c = (i + 1) * ROI_N + (j + 1)
                d_idx = i * ROI_N + (j + 1)
                bed_tris.append([a, b, c])
                bed_tris.append([a, c, d_idx])
        bed_vis = bed.addChild("Visual")
        bed_vis.addObject(
            "OglModel",
            name="roi_ogl",
            position=self.roi_deep_m.tolist(),
            triangles=bed_tris,
            color=[0.18, 0.78, 0.48, 1.0],
        )
        bed_vis.addObject("IdentityMapping", input="@../dofs", output="@roi_ogl")

        # 4. Static anatomical liver-bed background plane (visual context only)
        bg = root.addChild("LiverBedVisual")
        bg_pts = [
            [-0.025, -0.060, -0.011],
            [0.095, -0.060, -0.011],
            [0.095,  0.060, -0.011],
            [-0.025,  0.060, -0.011],
        ]
        bg.addObject(
            "OglModel",
            name="bg_ogl",
            position=bg_pts,
            triangles=[[0, 1, 2], [0, 2, 3]],
            color=[0.48, 0.22, 0.24, 1.0],
        )

        # Single clean SOFA init
        Sofa.Simulation.initRoot(root)

        self.pos0_m = np.asarray(self.tissue_mo.position.value, dtype=float).copy()
        self.tets = np.asarray(self.tet_container.tetrahedra.value, dtype=int).copy()
        self.surface_tris = np.asarray(self.tri_container.triangles.value, dtype=int).copy()
        self.Dm_inv = precompute_tet_Dm_inv(self.pos0_m, self.tets)

    # ------------------------------------------------------------------ stepping
    def _update_fascia_anchor(self):
        """Transmit anisotropic flap bottom-face displacement to the fascia anchor (kappa=1)."""
        if self.kappa <= 0.0:
            return
        cur_m = np.asarray(self.tissue_mo.position.value, dtype=float)
        host_disp = cur_m[self.roi_host_indices] - self.pos0_m[self.roi_host_indices]
        # Anisotropic fascia transmission: compliant in-plane (x,y), restrained along z
        target_m = self.roi_deep_m.copy()
        target_m[:, 0] += 0.85 * host_disp[:, 0]
        target_m[:, 1] += 0.85 * host_disp[:, 1]
        target_m[:, 2] += 0.16 * host_disp[:, 2]
        with self.fascia_anchor_mo.position.writeable() as p:
            p[:] = target_m

    def set_grasp_displacement(self, disp_mm: np.ndarray):
        """Set 3D grasper target displacement (mm) relative to initial grasp position."""
        disp_m = np.asarray(disp_mm, dtype=float) * 1e-3
        with self.grasper_mo.position.writeable() as p:
            p[:] = self.grasp_init_pts_m + disp_m[None, :]

    def step(self, n_steps: int = 1) -> float:
        """Advance SOFA CPU simulation by n_steps and return wall-clock seconds."""
        t0 = time.perf_counter()
        for _ in range(int(n_steps)):
            self._update_fascia_anchor()
            Sofa.Simulation.animate(self.root, self.dt)
        return time.perf_counter() - t0

    def pull_to(
        self,
        disp_mm: np.ndarray,
        ramp_steps: int = 40,
        settle_steps: int = 40,
    ) -> dict:
        """Smoothly ramp grasper from current target to disp_mm and settle."""
        cur_target_m = np.asarray(self.grasper_mo.position.value, dtype=float).copy()
        end_target_m = self.grasp_init_pts_m + np.asarray(disp_mm, dtype=float)[None, :] * 1e-3
        t0 = time.perf_counter()
        for k in range(1, int(ramp_steps) + 1):
            a = k / float(ramp_steps)
            with self.grasper_mo.position.writeable() as p:
                p[:] = (1.0 - a) * cur_target_m + a * end_target_m
            self._update_fascia_anchor()
            Sofa.Simulation.animate(self.root, self.dt)
        for _ in range(int(settle_steps)):
            self._update_fascia_anchor()
            Sofa.Simulation.animate(self.root, self.dt)
        elapsed = time.perf_counter() - t0
        total_steps = int(ramp_steps) + int(settle_steps)
        return {"elapsed_s": elapsed, "steps": total_steps, "ms_per_step": 1000.0 * elapsed / max(total_steps, 1)}

    def snapshot(self) -> dict:
        """Capture full mechanical state for fast Jacobian / backtracking rollback."""
        return {
            "t_pos": np.asarray(self.tissue_mo.position.value, dtype=float).copy(),
            "t_vel": np.asarray(self.tissue_mo.velocity.value, dtype=float).copy(),
            "b_pos": np.asarray(self.bed_mo.position.value, dtype=float).copy(),
            "b_vel": np.asarray(self.bed_mo.velocity.value, dtype=float).copy(),
            "g_pos": np.asarray(self.grasper_mo.position.value, dtype=float).copy(),
            "f_pos": np.asarray(self.fascia_anchor_mo.position.value, dtype=float).copy(),
        }

    def restore(self, snap: dict):
        """Restore mechanical state captured by snapshot()."""
        with self.tissue_mo.position.writeable() as p:
            p[:] = snap["t_pos"]
        with self.tissue_mo.velocity.writeable() as v:
            v[:] = snap["t_vel"]
        with self.bed_mo.position.writeable() as p:
            p[:] = snap["b_pos"]
        with self.bed_mo.velocity.writeable() as v:
            v[:] = snap["b_vel"]
        with self.grasper_mo.position.writeable() as p:
            p[:] = snap["g_pos"]
        with self.fascia_anchor_mo.position.writeable() as p:
            p[:] = snap["f_pos"]

    def settle_to(
        self,
        disp_mm: np.ndarray,
        max_steps: int = 45,
        min_steps: int = 8,
        f_tol: float = 1.5e-3,
    ) -> dict:
        """Move grasper target to disp_mm and step SOFA until quasi-static equilibrium."""
        self.set_grasp_displacement(disp_mm)
        t0 = time.perf_counter()
        prev_f = -1.0
        steps_run = 0
        for k in range(1, int(max_steps) + 1):
            self._update_fascia_anchor()
            Sofa.Simulation.animate(self.root, self.dt)
            steps_run = k
            if k >= int(min_steps):
                g_pos = np.asarray(self.grasper_mo.position.value, dtype=float)
                t_pos = np.asarray(self.tissue_mo.position.value, dtype=float)
                f_now = float(np.linalg.norm(self.k_grasp * np.sum(g_pos - t_pos[self.grasp_indices], axis=0)))
                if prev_f >= 0.0 and abs(f_now - prev_f) < f_tol:
                    break
                prev_f = f_now
        elapsed = time.perf_counter() - t0
        return {"steps": steps_run, "elapsed_s": elapsed, "ms_per_step": 1000.0 * elapsed / max(steps_run, 1)}

    def sight_proxy(self) -> float:
        """Smooth vertical-lift proxy in [0, 1] so QP has gradient even when cover == 0."""
        flap_mm = np.asarray(self.tissue_mo.position.value, dtype=float) * 1000.0
        bed_mm = np.asarray(self.bed_mo.position.value, dtype=float) * 1000.0
        d2 = ((bed_mm[:, None, :2] - flap_mm[None, :, :2]) ** 2).sum(axis=2)
        near = np.argmin(d2, axis=1)
        roi_lift = float(np.mean(flap_mm[near, 2] - bed_mm[:, 2])) / 24.0
        grasp_lift = float(np.mean(flap_mm[self.grasp_indices, 2] - self.pos0_m[self.grasp_indices, 2] * 1000.0)) / 24.0
        return float(np.clip(0.65 * roi_lift + 0.35 * grasp_lift, 0.0, 1.0))

    # ------------------------------------------------------------------ readouts
    def read_mechanics(self) -> dict:
        """Read current retraction force (N), 3D FEM principal strain, and ROI bed state."""
        g_pos = np.asarray(self.grasper_mo.position.value, dtype=float)
        t_pos = np.asarray(self.tissue_mo.position.value, dtype=float)
        f_vec = self.k_grasp * np.sum(g_pos - t_pos[self.grasp_indices], axis=0)
        f_norm = float(np.linalg.norm(f_vec))

        eps_max, eps_p99 = compute_tet_max_principal_strain(t_pos, self.tets, self.Dm_inv)

        grasp_disp_mm = float(
            np.mean(np.linalg.norm(t_pos[self.grasp_indices] - self.pos0_m[self.grasp_indices], axis=1)) * 1000.0
        )

        # ROI bed positions (mm), center, drag, normal, tilt, tangent
        bed_mm = np.asarray(self.bed_mo.position.value, dtype=float) * 1000.0
        centre = bed_mm.mean(axis=0)
        drag_mm = float(np.linalg.norm(centre - self.roi_deep_mm.mean(axis=0)))

        Q = bed_mm.reshape(ROI_N, ROI_N, 3)
        dx = Q[2:, 1:-1] - Q[:-2, 1:-1]
        dy = Q[1:-1, 2:] - Q[1:-1, :-2]
        nn = np.cross(dx, dy)
        nn /= np.maximum(np.linalg.norm(nn, axis=-1, keepdims=True), 1e-9)
        if nn[..., 2].mean() < 0:
            nn = -nn
        normal = unit(nn.reshape(-1, 3).mean(axis=0))
        if normal[2] < 0:
            normal = -normal
        tilt_deg = float(np.degrees(np.arccos(np.clip(normal[2], -1.0, 1.0))))

        # Best-fit tangent axis
        Qr = self.roi_deep_mm - self.roi_deep_mm.mean(axis=0)
        Qc = bed_mm - centre
        M = np.linalg.lstsq(Qr, Qc, rcond=None)[0]
        tangent = M.T @ T_NOMINAL
        tangent = tangent - (tangent @ normal) * normal
        if np.linalg.norm(tangent) < 1e-9:
            tangent = T_NOMINAL - (T_NOMINAL @ normal) * normal
        tangent = unit(tangent)

        return {
            "F_vec": f_vec,
            "F_r": f_norm,
            "eps_max": eps_max,
            "eps_p99": eps_p99,
            "grasp_disp_mm": grasp_disp_mm,
            "roi_points_mm": bed_mm,
            "roi_centre_mm": centre,
            "roi_drag_mm": drag_mm,
            "roi_normal": normal,
            "roi_tilt_deg": tilt_deg,
            "roi_tangent": tangent,
        }

    def grasp_center_mm(self) -> np.ndarray:
        """Current world position (mm) of the grasp patch centre on the flap."""
        t_pos = np.asarray(self.tissue_mo.position.value, dtype=float)
        return t_pos[self.grasp_indices].mean(axis=0) * 1000.0

    def clearance_terms(self, pose: dict) -> dict:
        """Three physical instrument clearances (mm), all positive when safe.

        scope_tissue : scope shaft (port -> tip) vs. current flap triangle soup
        rod_tissue   : retraction rod (P_R -> B, jaws trimmed) vs. flap
        sight_rod    : line of sight (tip -> ROI centre) vs. retraction rod
        """
        flap_mm = np.asarray(self.tissue_mo.position.value, dtype=float) * 1000.0
        tris_mm = flap_mm[self.surface_tris]
        C = np.asarray(pose["tip"], dtype=float)
        port = np.asarray(pose["port"], dtype=float)
        G = self.grasp_center_mm()
        u = unit(G - P_R_RETRACTION)
        B = G - GRASPER_LENGTH * u
        bed_mm = np.asarray(self.bed_mo.position.value, dtype=float) * 1000.0
        roi_centre = bed_mm.mean(axis=0)
        return {
            "scope_tissue": float(segment_triangle_distance(C, port, tris_mm)),
            "rod_tissue": float(segment_triangle_distance(P_R_RETRACTION, B, tris_mm)),
            "sight_rod": float(segment_segment_distance(C, roi_centre, P_R_RETRACTION, G)),
        }

    def evaluate_scope(self, pose: dict, with_clearance: bool = False) -> dict:
        """Evaluate v6.2 visibility V, cover, theta, centering error from a 4-DoF RCM pose."""
        mech = self.read_mechanics()
        flap_mm = np.asarray(self.tissue_mo.position.value, dtype=float) * 1000.0
        tris_mm = flap_mm[self.surface_tris]

        C = pose["tip"]
        n = pose["axis"]
        right = pose["right"]
        up = pose["up"]

        pos = mech["roi_points_mm"]
        nrm = np.tile(mech["roi_normal"], (len(pos), 1))

        d = pos - C[None, :]
        rng = np.linalg.norm(d, axis=1)
        dirs = d / np.maximum(rng[:, None], 1e-9)
        z = d @ n
        zs = np.maximum(z, 3.0)
        rad = np.hypot(d @ right, d @ up) / zs / np.tan(np.deg2rad(FOV_HALF))
        fov = (z > 3.0) & (rad <= MARGIN)

        theta = np.degrees(np.arccos(np.clip((-dirs * nrm).sum(axis=1), -1.0, 1.0)))
        inc_ok = theta <= THETA_MAX

        occ = ray_hit_triangles(C, dirs, tris_mm, t_max=rng - 0.25)
        vis = fov & ~occ
        usable = vis & inc_ok

        ctr = 1.0 - np.clip(rad / MARGIN, 0.0, 1.0) ** 2
        cover = float(usable.mean())
        vis_frac = float(vis.mean())
        q_ctr = float(ctr[usable].mean()) if usable.any() else 0.0
        depth = float(np.median(rng))
        so = standoff_score(depth, lo=D_LO, hi=D_HI, soft=18.0)

        # Target-axis roll relative to pre-retraction nominal projection (with 12 deg deadzone)
        tt = mech["roi_tangent"] - (mech["roi_tangent"] @ n) * n
        tn = T_NOMINAL - (T_NOMINAL @ n) * n
        if np.linalg.norm(tt) > 1e-9 and np.linalg.norm(tn) > 1e-9:
            e = unit(np.array([tt @ right, tt @ up]))
            en = unit(np.array([tn @ right, tn @ up]))
            dphi = float(np.degrees(np.arctan2(e[0] * en[1] - e[1] * en[0], e[0] * en[0] + e[1] * en[1])))
        else:
            dphi = 0.0
        roll_res = max(0.0, abs(dphi) - ROLL_DEAD)
        roll_pen = (roll_res / 18.0) ** 2

        horizon_weight = 0.45
        V = cover * q_ctr * so * ((1.0 - horizon_weight) + horizon_weight * np.exp(-roll_pen))

        center_idx = len(rad) // 2
        result = {
            "V": float(V),
            "cover": cover,
            "visible": vis_frac,
            "ctr": q_ctr,
            "res_center": float(rad[center_idx]),
            "depth_mm": depth,
            "standoff": so,
            "theta_deg": float(theta[vis].mean()) if vis.any() else float(theta.mean()),
            "roll_deg": dphi,
            **mech,
        }
        if with_clearance:
            result["clearance"] = self.clearance_terms(pose)
        return result

    # ------------------------------------------------------------------ rendering
    def render_scope_rgb(
        self,
        pose: dict,
        out_path: str,
        size: int = 640,
        draw_overlay: bool = True,
        label_text: str | None = None,
    ) -> str:
        """Render the current scene through the 30-deg rigid laparoscope OpenGL camera."""
        if not self._gl_initialized or self._gl_size != size:
            pygame.init()
            flags = pygame.OPENGL | pygame.DOUBLEBUF
            if hasattr(pygame, "HIDDEN"):
                flags |= pygame.HIDDEN
            pygame.display.set_mode((size, size), flags)
            pygame.display.set_caption("SOFA 30-deg Laparoscope View")
            Sofa.SofaGL.glewInit()
            Sofa.Simulation.initVisual(self.root)
            Sofa.Simulation.initTextures(self.root)
            self._gl_initialized = True
            self._gl_size = size

        GL.glViewport(0, 0, size, size)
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

        # Coaxial endoscope light at scope tip
        GL.glLightfv(GL.GL_LIGHT0, GL.GL_POSITION, [float(eye[0]), float(eye[1]), float(eye[2]), 1.0])
        GL.glLightfv(GL.GL_LIGHT0, GL.GL_DIFFUSE, [1.0, 0.98, 0.96, 1.0])
        GL.glLightfv(GL.GL_LIGHT0, GL.GL_AMBIENT, [0.32, 0.32, 0.32, 1.0])

        GL.glMatrixMode(GL.GL_PROJECTION)
        GL.glLoadIdentity()
        GLU.gluPerspective(2.0 * FOV_HALF, 1.0, 0.003, 1.5)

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

        raw = GL.glReadPixels(0, 0, size, size, GL.GL_RGB, GL.GL_UNSIGNED_BYTE)
        img = Image.frombytes("RGB", (size, size), raw).transpose(Image.FLIP_TOP_BOTTOM)

        if draw_overlay:
            # Apply circular laparoscope viewport mask + 55% safe centering circle
            arr = np.asarray(img, dtype=np.uint8).copy()
            yy, xx = np.ogrid[:size, :size]
            cx = cy = (size - 1) / 2.0
            r_px = size * 0.48
            outside = (xx - cx) ** 2 + (yy - cy) ** 2 > r_px ** 2
            arr[outside] = 18
            img = Image.fromarray(arr)

            draw = ImageDraw.Draw(img)
            # Outer scope rim
            draw.ellipse(
                [cx - r_px, cy - r_px, cx + r_px, cy + r_px],
                outline=(180, 185, 195),
                width=2,
            )
            # 55% safe centering circle
            r_safe = r_px * MARGIN
            draw.ellipse(
                [cx - r_safe, cy - r_safe, cx + r_safe, cy + r_safe],
                outline=(255, 220, 90),
                width=2,
            )
            # Center crosshair
            draw.line([cx - 8, cy, cx + 8, cy], fill=(255, 220, 90), width=1)
            draw.line([cx, cy - 8, cx, cy + 8], fill=(255, 220, 90), width=1)
            if label_text:
                draw.rectangle([10, 10, size - 10, 38], fill=(20, 22, 28))
                draw.text((18, 18), label_text, fill=(240, 244, 250))

        img.save(out_path)
        return out_path

    def close(self):
        if self._gl_initialized:
            pygame.quit()
            self._gl_initialized = False
