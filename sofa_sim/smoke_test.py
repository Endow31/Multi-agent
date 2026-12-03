#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Minimal SOFA + SofaPython3 CPU-only FEM smoke test.

Validates:
1. 3D tetrahedral FEM soft-tissue flap (55 x 56 x 4 mm, corotational FEM, pure CPU)
   with root-edge fixation and local spring-tethered retraction.
2. Node displacement (mm) and retraction force ||F_r|| (N) readout.
3. Offscreen OpenGL rendering via Sofa.SofaGL + pygame/PyOpenGL -> single PNG export.
4. 100-step CPU physics benchmark (mean step time in ms and mean frame rate in Hz).
"""
from __future__ import annotations

import os
import time
import numpy as np
from PIL import Image

import Sofa
import Sofa.Core
import Sofa.Simulation
import Sofa.SofaGL

import OpenGL.GL as GL
import OpenGL.GLU as GLU
import pygame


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


def build_scene(root: Sofa.Core.Node, dt: float = 0.01):
    """Build a 3D tetrahedral FEM soft-tissue flap (SI units: meters, kg, s, N)."""
    for idx, plugin in enumerate(REQUIRED_PLUGINS):
        root.addObject("RequiredPlugin", name=f"plugin_{idx}", pluginName=plugin)

    root.dt = dt
    root.gravity = [0.0, 0.0, -9.81]
    root.addObject("DefaultAnimationLoop")
    root.addObject("VisualStyle", displayFlags="showVisualModels showForceFields")

    # Tissue dimensions match v6.2 scale: x in [0, 0.055] m, y in [-0.028, 0.028] m, z in [0, 0.004] m
    nx, ny, nz = 11, 9, 2
    xmin, xmax = 0.0, 0.055
    ymin, ymax = -0.028, 0.028
    zmin, zmax = 0.0, 0.004

    # RegularGridTopology vertex ordering: ix + nx * (iy + ny * iz)
    xs = np.linspace(xmin, xmax, nx)
    ys = np.linspace(ymin, ymax, ny)
    zs = np.linspace(zmin, zmax, nz)
    grasp_indices = []
    grasp_init_pts = []
    for iz, z in enumerate(zs):
        for iy, y in enumerate(ys):
            for ix, x in enumerate(xs):
                vid = ix + nx * (iy + ny * iz)
                if x >= 0.048 and abs(y) <= 0.008:
                    grasp_indices.append(vid)
                    grasp_init_pts.append([float(x), float(y), float(z)])
    grasp_init_pts = np.asarray(grasp_init_pts, dtype=float)

    # 1. Kinematic grasper target points (1-to-1 with grasped tissue nodes)
    grasper = root.addChild("Grasper")
    grasper_mo = grasper.addObject(
        "MechanicalObject",
        name="dofs",
        template="Vec3d",
        position=grasp_init_pts.tolist(),
        showObject=True,
        showObjectScale=0.003,
    )

    # 2. Hexahedral source grid -> Tetrahedral 3D FEM soft tissue
    grid_node = root.addChild("Grid")
    grid_node.addObject(
        "RegularGridTopology",
        name="grid",
        nx=nx,
        ny=ny,
        nz=nz,
        xmin=xmin,
        xmax=xmax,
        ymin=ymin,
        ymax=ymax,
        zmin=zmin,
        zmax=zmax,
    )
    grid_node.addObject("MechanicalObject", name="grid_dofs", template="Vec3d")

    tissue = grid_node.addChild("TissueFEM")
    tissue.addObject("EulerImplicitSolver", name="ode", rayleighStiffness=0.1, rayleighMass=0.1)
    tissue.addObject(
        "CGLinearSolver",
        name="solver",
        iterations=35,
        tolerance=1e-7,
        threshold=1e-15,
    )
    tissue.addObject("TetrahedronSetTopologyContainer", name="tet_container")
    tissue.addObject("TetrahedronSetTopologyModifier", name="tet_modifier")
    tissue.addObject("TetrahedronSetGeometryAlgorithms", name="tet_geom", template="Vec3d")
    tissue.addObject(
        "Hexa2TetraTopologicalMapping",
        name="hex2tet",
        input="@../grid",
        output="@tet_container",
    )

    tissue_mo = tissue.addObject(
        "MechanicalObject",
        name="dofs",
        template="Vec3d",
        position="@../grid.position",
    )
    tissue.addObject("MeshMatrixMass", name="mass", totalMass=0.015)  # 15 g soft flap
    tissue.addObject(
        "TetrahedronFEMForceField",
        name="fem",
        template="Vec3d",
        method="large",
        youngModulus=50000.0,  # 50 kPa soft abdominal tissue
        poissonRatio=0.45,
    )

    # Fix root edge (x <= 0.002 m)
    tissue.addObject(
        "BoxROI",
        name="root_roi",
        box=[-0.002, -0.035, -0.005, 0.002, 0.035, 0.010],
        drawBoxes=False,
    )
    tissue.addObject(
        "FixedProjectiveConstraint",
        name="root_fix",
        indices="@root_roi.indices",
    )

    # Implicit spring tether pulling grasped tissue nodes toward Grasper/dofs
    k_spring = 250.0  # N/m per grasped node
    tissue.addObject(
        "RestShapeSpringsForceField",
        name="retraction_springs",
        points=grasp_indices,
        external_points=list(range(len(grasp_indices))),
        external_rest_shape="@../../Grasper/dofs",
        stiffness=[k_spring] * len(grasp_indices),
    )

    # Triangle surface visual model mapped from tetrahedra
    visual = tissue.addChild("Visual")
    visual.addObject("TriangleSetTopologyContainer", name="tri_container")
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
        color=[0.85, 0.42, 0.38, 1.0],
    )
    visual.addObject("IdentityMapping", input="@../dofs", output="@ogl_mesh")

    # Single clean initialization
    Sofa.Simulation.initRoot(root)
    pos0 = np.asarray(tissue_mo.position.value, dtype=float).copy()

    return {
        "grasper_mo": grasper_mo,
        "tissue_mo": tissue_mo,
        "grasp_indices": grasp_indices,
        "grasp_init_pts": grasp_init_pts,
        "pos0": pos0,
        "k_spring": k_spring,
    }


def compute_retraction_force(state: dict) -> tuple[np.ndarray, float]:
    """Compute exact spring-tether retraction force vector (N) and magnitude ||F_r|| (N)."""
    g_pos = np.asarray(state["grasper_mo"].position.value, dtype=float)
    t_pos = np.asarray(state["tissue_mo"].position.value, dtype=float)[state["grasp_indices"]]
    f_total = state["k_spring"] * np.sum(g_pos - t_pos, axis=0)
    return f_total, float(np.linalg.norm(f_total))


def render_offscreen_png(root: Sofa.Core.Node, out_path: str, width: int = 800, height: int = 600) -> str:
    """Render the current SOFA scene via OpenGL (hidden pygame window) and save PNG."""
    pygame.init()
    flags = pygame.OPENGL | pygame.DOUBLEBUF
    if hasattr(pygame, "HIDDEN"):
        flags |= pygame.HIDDEN
    pygame.display.set_mode((width, height), flags)
    pygame.display.set_caption("SOFA Smoke Test Offscreen")

    Sofa.SofaGL.glewInit()
    Sofa.Simulation.initVisual(root)
    Sofa.Simulation.initTextures(root)

    GL.glViewport(0, 0, width, height)
    GL.glClearColor(0.95, 0.96, 0.98, 1.0)
    GL.glEnable(GL.GL_DEPTH_TEST)
    GL.glEnable(GL.GL_LIGHTING)
    GL.glEnable(GL.GL_LIGHT0)
    GL.glEnable(GL.GL_COLOR_MATERIAL)
    GL.glLightfv(GL.GL_LIGHT0, GL.GL_POSITION, [0.15, -0.10, 0.25, 1.0])
    GL.glLightfv(GL.GL_LIGHT0, GL.GL_DIFFUSE, [1.0, 1.0, 1.0, 1.0])
    GL.glLightfv(GL.GL_LIGHT0, GL.GL_AMBIENT, [0.35, 0.35, 0.35, 1.0])

    GL.glMatrixMode(GL.GL_PROJECTION)
    GL.glLoadIdentity()
    GLU.gluPerspective(42.0, float(width) / float(height), 0.005, 2.0)

    GL.glMatrixMode(GL.GL_MODELVIEW)
    GL.glLoadIdentity()
    # Oblique 3/4 view looking at the deformed 55x56 mm flap
    GLU.gluLookAt(
        0.095, -0.075, 0.075,   # eye
        0.028,  0.000, 0.012,   # center
        0.0,    0.0,   1.0,     # up
    )

    GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
    Sofa.SofaGL.draw(root)
    GL.glFinish()

    raw = GL.glReadPixels(0, 0, width, height, GL.GL_RGB, GL.GL_UNSIGNED_BYTE)
    img = Image.frombytes("RGB", (width, height), raw).transpose(Image.FLIP_TOP_BOTTOM)
    img.save(out_path)
    pygame.quit()
    return out_path


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    png_path = os.path.join(out_dir, "smoke_test_render.png")

    root = Sofa.Core.Node("root")
    dt = 0.01
    state = build_scene(root, dt=dt)

    n_nodes = state["pos0"].shape[0]
    n_tets = len(root.Grid.TissueFEM.tet_container.tetrahedra.value)
    print(f"[SOFA Smoke Test] Mesh: {n_nodes} nodes, {n_tets} tetrahedra, "
          f"{len(state['grasp_indices'])} grasped nodes (CPU-only FEM)")

    # Retraction target: pull free edge upward (+28 mm in z) and backward (-18 mm in x)
    pull_delta = np.array([-0.018, 0.004, 0.028], dtype=float)
    n_steps = 100

    t0 = time.perf_counter()
    for step in range(1, n_steps + 1):
        alpha = min(1.0, step / 80.0)
        target_pts = state["grasp_init_pts"] + alpha * pull_delta
        with state["grasper_mo"].position.writeable() as p:
            p[:] = target_pts
        Sofa.Simulation.animate(root, dt)

        if step in (1, 25, 50, 75, 100):
            cur = np.asarray(state["tissue_mo"].position.value, dtype=float)
            disp_mm = np.linalg.norm(cur - state["pos0"], axis=1) * 1000.0
            grasp_disp_mm = float(np.mean(disp_mm[state["grasp_indices"]]))
            max_disp_mm = float(np.max(disp_mm))
            f_vec, f_norm = compute_retraction_force(state)
            print(
                f"  step={step:3d} | grasp_disp={grasp_disp_mm:6.2f} mm | "
                f"max_disp={max_disp_mm:6.2f} mm | "
                f"F_r={f_norm:6.4f} N ({f_vec[0]:+.3f}, {f_vec[1]:+.3f}, {f_vec[2]:+.3f})"
            )
    elapsed = time.perf_counter() - t0
    avg_ms = (elapsed / n_steps) * 1000.0
    fps = n_steps / elapsed
    print(f"[Benchmark] {n_steps} steps in {elapsed:.4f} s -> {avg_ms:.3f} ms/step ({fps:.1f} Hz)")

    saved = render_offscreen_png(root, png_path, width=800, height=600)
    img_arr = np.asarray(Image.open(saved))
    non_bg = int(np.sum(np.any(img_arr < 235, axis=-1)))
    print(f"[Render] Saved PNG: {saved} | shape={img_arr.shape} | non-bg pixels={non_bg}")


if __name__ == "__main__":
    main()
