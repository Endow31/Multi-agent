#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render publication-grade 3-D dual-arm simulation setup (KUKA iiwa7 + 30-deg scope + UR5 + dVRK 420048 + SOFA B2 anatomy).

Uses pure-NumPy STL parsing + PyOpenGL + pygame (already installed in sofa_sim/.venv)
with the exact calibrated URDF (`touchx_sim_bundle_20261205/scene_dual_arm_stl.urdf`)
and closed-loop verified joint angles (`sofa_sim/results/dual_arm_kinematics_check.json`).
"""
from __future__ import annotations

import json
import math
import os
import struct
import sys
import xml.etree.ElementTree as ET

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pygame
from OpenGL import GL, GLU
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")
BUND = os.path.join(ROOT, "touchx_sim_bundle_20261205")
sys.path.insert(0, os.path.join(BUND, "scripts"))

from fk import Urdf, make_T  # noqa: E402
from gb_closed_loop import gb_case_from_seed, gb_compute_slow  # noqa: E402
from make_v7_animations import make_gb_scene, set_scene  # noqa: E402
from v7_adaptive import run_adaptive  # noqa: E402


def _smooth_stl_normals(verts: np.ndarray, crease_deg: float = 38.0) -> np.ndarray:
    """Compute crease-aware smooth per-vertex normals [N, 3, 3] for STL triangle soups."""
    n_tri = int(verts.shape[0])
    if n_tri == 0:
        return np.zeros((0, 3, 3), dtype=np.float32)
    e1 = verts[:, 1] - verts[:, 0]
    e2 = verts[:, 2] - verts[:, 0]
    cr = np.cross(e1, e2).astype(np.float64)
    fn_len = np.linalg.norm(cr, axis=1, keepdims=True)
    fn = cr / np.maximum(fn_len, 1e-12)

    pts = verts.reshape(-1, 3)
    q = np.round(pts * 1e5).astype(np.int64)
    _, inv = np.unique(q, axis=0, return_inverse=True)
    n_u = int(inv.max()) + 1
    cr_rep = np.repeat(cr, 3, axis=0)
    v_sum = np.zeros((n_u, 3), dtype=np.float64)
    np.add.at(v_sum, inv, cr_rep)
    v_avg = v_sum / np.maximum(np.linalg.norm(v_sum, axis=1, keepdims=True), 1e-12)

    fn_rep = np.repeat(fn, 3, axis=0)
    cand = v_avg[inv]
    cos_thr = math.cos(math.radians(crease_deg))
    dots = np.sum(fn_rep * cand, axis=1, keepdims=True)
    out = np.where(dots >= cos_thr, cand, fn_rep)
    return out.reshape(n_tri, 3, 3).astype(np.float32)


def load_stl(path: str) -> tuple[np.ndarray, np.ndarray]:
    """Load binary or ASCII STL -> (smooth_normals [N,3,3], verts [N,3,3])."""
    with open(path, "rb") as f:
        data = f.read()
    # Binary STL check: 80 header + 4 count + 50 * count
    if len(data) >= 84:
        n_tri = struct.unpack_from("<I", data, 80)[0]
        if 84 + n_tri * 50 == len(data) and n_tri > 0:
            dt = np.dtype([
                ("n", "<f4", 3),
                ("v", "<f4", (3, 3)),
                ("attr", "<u2"),
            ])
            arr = np.frombuffer(data, dtype=dt, offset=84, count=n_tri)
            verts = arr["v"].astype(np.float32)
            norms = _smooth_stl_normals(verts)
            return norms, verts
    # ASCII STL fallback
    verts_l = []
    cur_v = []
    for line in data.decode("utf-8", errors="ignore").splitlines():
        parts = line.strip().split()
        if not parts:
            continue
        if parts[0] == "facet" and len(parts) >= 5:
            cur_v = []
        elif parts[0] == "vertex" and len(parts) >= 4:
            cur_v.append([float(parts[1]), float(parts[2]), float(parts[3])])
        elif parts[0] == "endfacet" and len(cur_v) == 3:
            verts_l.append(cur_v)
    verts = np.asarray(verts_l, dtype=np.float32)
    return _smooth_stl_normals(verts), verts


def parse_visuals(urdf_path: str) -> dict[str, list[dict]]:
    """Extract visual geometries (mesh/cylinder/box) per link from scene_dual_arm_stl.urdf."""
    root = ET.parse(urdf_path).getroot()
    out: dict[str, list[dict]] = {}
    for link in root.findall("link"):
        lname = link.get("name")
        items = []
        for vis in link.findall("visual"):
            orig = vis.find("origin")
            a = orig.attrib if orig is not None else {}
            xyz = [float(v) for v in a.get("xyz", "0 0 0").split()]
            rpy = [float(v) for v in a.get("rpy", "0 0 0").split()]
            geom = vis.find("geometry")
            if geom is None:
                continue
            mat = vis.find("material")
            rgba = None
            if mat is not None:
                c = mat.find("color")
                if c is not None and "rgba" in c.attrib:
                    rgba = [float(v) for v in c.attrib["rgba"].split()]
            mesh = geom.find("mesh")
            cyl = geom.find("cylinder")
            box = geom.find("box")
            if mesh is not None:
                sc = [float(v) for v in mesh.attrib.get("scale", "1 1 1").split()]
                items.append({"kind": "mesh", "filename": mesh.attrib["filename"], "scale": sc, "T": make_T(xyz, rpy), "rgba": rgba})
            elif cyl is not None:
                items.append({"kind": "cylinder", "radius": float(cyl.attrib["radius"]), "length": float(cyl.attrib["length"]), "T": make_T(xyz, rpy), "rgba": rgba})
            elif box is not None:
                sz = [float(v) for v in box.attrib["size"].split()]
                items.append({"kind": "box", "size": sz, "T": make_T(xyz, rpy), "rgba": rgba})
        if items:
            out[lname] = items
    return out


def link_color(lname: str, rgba) -> tuple[float, float, float, float]:
    if lname.startswith("kuka_lbr_link_"):
        idx = int(lname.split("_")[-1])
        return (0.95, 0.48, 0.12, 1.0) if idx in (1, 3, 5) else (0.86, 0.88, 0.91, 1.0)
    if "scope_connector" in lname:
        return (0.18, 0.20, 0.24, 1.0)
    if "scope" in lname:
        return (0.20, 0.45, 0.78, 1.0)
    if lname.startswith("ur_"):
        if "shoulder" in lname or "wrist_1" in lname or "wrist_3" in lname:
            return (0.24, 0.46, 0.72, 1.0)
        return (0.76, 0.79, 0.83, 1.0)
    if "adapter" in lname or "base_link" in lname:
        return (0.26, 0.29, 0.34, 1.0)
    if lname.startswith("instr_"):
        return (0.62, 0.66, 0.72, 1.0)
    if rgba is not None:
        return tuple(rgba)
    return (0.7, 0.72, 0.76, 1.0)


def draw_tris(norms: np.ndarray, verts: np.ndarray, color: tuple[float, float, float, float]):
    GL.glShadeModel(GL.GL_SMOOTH)
    GL.glMaterialfv(GL.GL_FRONT_AND_BACK, GL.GL_AMBIENT_AND_DIFFUSE, list(color))
    GL.glMaterialfv(GL.GL_FRONT_AND_BACK, GL.GL_SPECULAR, [0.22, 0.22, 0.22, 1.0])
    GL.glMaterialf(GL.GL_FRONT_AND_BACK, GL.GL_SHININESS, 28.0)
    n_tri = int(verts.shape[0])
    if n_tri == 0:
        return
    v_arr = np.ascontiguousarray(verts.reshape(-1, 3), dtype=np.float32)
    if norms.ndim == 3:
        n_arr = np.ascontiguousarray(norms.reshape(-1, 3), dtype=np.float32)
    else:
        n_arr = np.ascontiguousarray(np.repeat(norms, 3, axis=0), dtype=np.float32)
    GL.glEnableClientState(GL.GL_VERTEX_ARRAY)
    GL.glEnableClientState(GL.GL_NORMAL_ARRAY)
    GL.glVertexPointer(3, GL.GL_FLOAT, 0, v_arr)
    GL.glNormalPointer(GL.GL_FLOAT, 0, n_arr)
    GL.glDrawArrays(GL.GL_TRIANGLES, 0, n_tri * 3)
    GL.glDisableClientState(GL.GL_NORMAL_ARRAY)
    GL.glDisableClientState(GL.GL_VERTEX_ARRAY)


def draw_cylinder_local(radius: float, length: float, color):
    GL.glMaterialfv(GL.GL_FRONT_AND_BACK, GL.GL_AMBIENT_AND_DIFFUSE, list(color))
    q = GLU.gluNewQuadric()
    GL.glPushMatrix()
    GL.glTranslatef(0.0, 0.0, -0.5 * length)
    GLU.gluCylinder(q, radius, radius, length, 24, 1)
    GLU.gluDisk(q, 0.0, radius, 24, 1)
    GL.glTranslatef(0.0, 0.0, length)
    GLU.gluDisk(q, 0.0, radius, 24, 1)
    GL.glPopMatrix()
    GLU.gluDeleteQuadric(q)


def draw_ring(center: np.ndarray, axis: np.ndarray, radius: float, color):
    axis = axis / max(float(np.linalg.norm(axis)), 1e-8)
    z = np.array([0.0, 0.0, 1.0])
    v = np.cross(z, axis)
    s = float(np.linalg.norm(v))
    c = float(np.dot(z, axis))
    GL.glPushMatrix()
    GL.glTranslatef(float(center[0]), float(center[1]), float(center[2]))
    if s > 1e-6:
        GL.glRotatef(math.degrees(math.atan2(s, c)), float(v[0]), float(v[1]), float(v[2]))
    elif c < 0:
        GL.glRotatef(180.0, 1.0, 0.0, 0.0)
    draw_cylinder_local(radius, 0.014, color)
    GL.glPopMatrix()


def draw_mesh_indexed(verts_m: np.ndarray, tris: np.ndarray, color):
    """Render indexed triangle mesh with area-weighted smooth per-vertex normals."""
    v0 = verts_m[tris[:, 0]]
    v1 = verts_m[tris[:, 1]]
    v2 = verts_m[tris[:, 2]]
    cr = np.cross(v1 - v0, v2 - v0)
    v_norms = np.zeros_like(verts_m, dtype=np.float64)
    np.add.at(v_norms, tris[:, 0], cr)
    np.add.at(v_norms, tris[:, 1], cr)
    np.add.at(v_norms, tris[:, 2], cr)
    ln = np.linalg.norm(v_norms, axis=1, keepdims=True)
    v_norms = (v_norms / np.maximum(ln, 1e-8)).astype(np.float32)
    tri_norms = v_norms[tris]
    tri_verts = verts_m[tris].astype(np.float32)
    draw_tris(tri_norms, tri_verts, color)


def render_view(
    eye, center, up, size,
    world, visuals, stl_cache,
    anatomy, port_kuka, port_ur, scope_tip, scope_axis,
):
    W, H = size
    GL.glViewport(0, 0, W, H)
    GL.glClearColor(0.97, 0.98, 0.995, 1.0)
    GL.glEnable(GL.GL_DEPTH_TEST)
    GL.glEnable(GL.GL_LIGHTING)
    GL.glEnable(GL.GL_LIGHT0)
    GL.glEnable(GL.GL_LIGHT1)
    GL.glEnable(GL.GL_NORMALIZE)
    GL.glEnable(GL.GL_BLEND)
    GL.glBlendFunc(GL.GL_SRC_ALPHA, GL.GL_ONE_MINUS_SRC_ALPHA)
    GL.glLightModeli(GL.GL_LIGHT_MODEL_TWO_SIDE, GL.GL_TRUE)

    GL.glLightfv(GL.GL_LIGHT0, GL.GL_POSITION, [1.2, 1.2, 2.2, 1.0])
    GL.glLightfv(GL.GL_LIGHT0, GL.GL_DIFFUSE, [0.92, 0.92, 0.94, 1.0])
    GL.glLightfv(GL.GL_LIGHT0, GL.GL_AMBIENT, [0.28, 0.28, 0.30, 1.0])
    GL.glLightfv(GL.GL_LIGHT1, GL.GL_POSITION, [-2.0, -1.8, 1.4, 1.0])
    GL.glLightfv(GL.GL_LIGHT1, GL.GL_DIFFUSE, [0.45, 0.47, 0.52, 1.0])

    GL.glMatrixMode(GL.GL_PROJECTION)
    GL.glLoadIdentity()
    GLU.gluPerspective(34.0, W / float(H), 0.02, 10.0)
    GL.glMatrixMode(GL.GL_MODELVIEW)
    GL.glLoadIdentity()
    GLU.gluLookAt(*eye, *center, *up)
    GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)

    # 1. Optical table floor & subtle grid at z = 0
    GL.glDisable(GL.GL_LIGHTING)
    GL.glColor4f(0.92, 0.94, 0.96, 1.0)
    GL.glBegin(GL.GL_QUADS)
    GL.glVertex3f(-1.6, -1.5, -0.002)
    GL.glVertex3f(0.6, -1.5, -0.002)
    GL.glVertex3f(0.6, 0.4, -0.002)
    GL.glVertex3f(-1.6, 0.4, -0.002)
    GL.glEnd()
    GL.glColor4f(0.80, 0.84, 0.89, 1.0)
    GL.glLineWidth(1.0)
    GL.glBegin(GL.GL_LINES)
    for gx in np.arange(-1.5, 0.65, 0.15):
        GL.glVertex3f(float(gx), -1.5, 0.0)
        GL.glVertex3f(float(gx), 0.4, 0.0)
    for gy in np.arange(-1.5, 0.45, 0.15):
        GL.glVertex3f(-1.5, float(gy), 0.0)
        GL.glVertex3f(0.6, float(gy), 0.0)
    GL.glEnd()
    GL.glEnable(GL.GL_LIGHTING)

    # 2. KUKA 175 mm pedestal cylinder under kuka_base (0.02, -0.84, 0..0.175)
    GL.glPushMatrix()
    GL.glTranslatef(0.02, -0.84, 0.0875)
    draw_cylinder_local(0.105, 0.175, (0.30, 0.34, 0.40, 1.0))
    GL.glPopMatrix()

    # 3. Surgical phantom platform box beneath Calot ROI (z = 0..0.30)
    GL.glPushMatrix()
    GL.glTranslatef(-0.84, -0.84, 0.145)
    GL.glMaterialfv(GL.GL_FRONT_AND_BACK, GL.GL_AMBIENT_AND_DIFFUSE, [0.85, 0.88, 0.91, 1.0])
    sx, sy, sz = 0.24, 0.22, 0.29
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    box_faces = [
        ((0, 0, 1), [(-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]),
        ((0, 0, -1), [(-hx, hy, -hz), (hx, hy, -hz), (hx, -hy, -hz), (-hx, -hy, -hz)]),
        ((1, 0, 0), [(hx, -hy, -hz), (hx, hy, -hz), (hx, hy, hz), (hx, -hy, hz)]),
        ((-1, 0, 0), [(-hx, hy, -hz), (-hx, -hy, -hz), (-hx, -hy, hz), (-hx, hy, hz)]),
        ((0, 1, 0), [(hx, hy, -hz), (-hx, hy, -hz), (-hx, hy, hz), (hx, hy, hz)]),
        ((0, -1, 0), [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz)]),
    ]
    GL.glBegin(GL.GL_QUADS)
    for n, qs in box_faces:
        GL.glNormal3f(*n)
        for q in qs:
            GL.glVertex3f(*q)
    GL.glEnd()
    GL.glPopMatrix()

    # 4. Draw all real STL meshes & cylinders of KUKA iiwa7 + scope + UR5 + dVRK 420048
    for lname, items in visuals.items():
        if lname not in world:
            continue
        Tw = world[lname]
        for it in items:
            M = Tw @ it["T"]
            col = link_color(lname, it["rgba"])
            GL.glPushMatrix()
            GL.glMultMatrixf(M.T.astype(np.float32))
            if it["kind"] == "mesh":
                sx, sy, sz = it["scale"]
                if (sx, sy, sz) != (1.0, 1.0, 1.0):
                    GL.glScalef(sx, sy, sz)
                norms, verts = stl_cache[it["filename"]]
                draw_tris(norms, verts, col)
            elif it["kind"] == "cylinder":
                draw_cylinder_local(it["radius"], it["length"], col)
            GL.glPopMatrix()

    # 5. Draw real deformed SOFA B2 anatomy (liver, gallbladder, capped cystic duct & artery)
    draw_mesh_indexed(anatomy["liver_v"], anatomy["liver_t"], (0.58, 0.22, 0.22, 1.0))
    draw_mesh_indexed(anatomy["gb_v"], anatomy["gb_t"], (0.36, 0.64, 0.30, 1.0))
    draw_mesh_indexed(anatomy["duct_v"], anatomy["duct_t"], (0.92, 0.74, 0.12, 1.0))
    draw_mesh_indexed(anatomy["art_v"], anatomy["art_t"], (0.85, 0.18, 0.18, 1.0))

    # 6. Trocar RCM rings & subtle 30-deg optical FoV cone
    sh_dir = scope_tip - port_kuka
    draw_ring(port_kuka, sh_dir, 0.015, (0.08, 0.36, 0.72, 0.95))
    draw_ring(port_ur, anatomy["grasp_tip"] - port_ur, 0.015, (0.76, 0.47, 0.02, 0.95))

    # Translucent 30-deg optical FoV cone from scope tip
    GL.glDisable(GL.GL_LIGHTING)
    GL.glDepthMask(GL.GL_FALSE)
    GL.glColor4f(0.08, 0.42, 0.82, 0.16)
    ax_u = scope_axis / np.linalg.norm(scope_axis)
    ref = np.array([0.0, 0.0, 1.0]) if abs(ax_u[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = np.cross(ax_u, ref); e1 /= np.linalg.norm(e1)
    e2 = np.cross(ax_u, e1)
    L_cone, R_cone = 0.095, 0.048
    GL.glBegin(GL.GL_TRIANGLE_FAN)
    GL.glVertex3f(*scope_tip)
    for k in range(25):
        ang = 2.0 * math.pi * k / 24.0
        pt = scope_tip + L_cone * ax_u + R_cone * (math.cos(ang) * e1 + math.sin(ang) * e2)
        GL.glVertex3f(*pt)
    GL.glEnd()
    GL.glDepthMask(GL.GL_TRUE)
    GL.glEnable(GL.GL_LIGHTING)

    GL.glFinish()
    raw = GL.glReadPixels(0, 0, W, H, GL.GL_RGB, GL.GL_UNSIGNED_BYTE)
    return Image.frombytes("RGB", (W, H), raw).transpose(Image.FLIP_TOP_BOTTOM)


def main():
    # 1. Load verified closed-loop dual-arm pose (L_low seed 0 final frame)
    kin = json.load(open(os.path.join(RES, "dual_arm_kinematics_check.json"), encoding="utf-8"))
    T_ws = np.asarray(kin["registration"]["T_world_sofa"], dtype=float)
    port_ur = np.asarray(kin["registration"]["port_ur_world_m"], dtype=float)
    row0 = kin["rows"][0]
    qk = row0["q_kuka"][-1]
    qu = row0["q_ur_instr"][-1]

    urdf_path = os.path.join(BUND, "scene_dual_arm_stl.urdf")
    model = Urdf(urdf_path)
    visuals = parse_visuals(urdf_path)
    stl_cache = {}
    for items in visuals.values():
        for it in items:
            if it["kind"] == "mesh" and it["filename"] not in stl_cache:
                stl_cache[it["filename"]] = load_stl(os.path.join(BUND, it["filename"]))

    KJ = [f"kuka_lbr_A{i}" for i in range(1, 8)]
    UJ = [
        "ur_shoulder_pan_joint", "ur_shoulder_lift_joint", "ur_elbow_joint",
        "ur_wrist_1_joint", "ur_wrist_2_joint", "ur_wrist_3_joint",
    ]
    IJ = ["instr_roll", "instr_pitch", "instr_yaw"]
    q_dict = {**dict(zip(KJ, qk)), **dict(zip(UJ, qu[:6])), **dict(zip(IJ, qu[6:])), "instr_jaw": 0.08}
    world = model.fk(q_dict)

    # 2. Reconstruct deformed SOFA B2 anatomy (L_low seed 0 final frame) in TouchX world frame
    case = gb_case_from_seed("L_low", 0, kappa=1.0, delta=30.0, randomise=True)
    slow = gb_compute_slow(case)
    r = run_adaptive(case, slow, model="B2", use_cbf=True, record_trajectory=True)
    last = r["trajectory"][-1]
    sc = make_gb_scene(case, slow["best"]["xy_mm"], presettle=True)
    set_scene(sc, last["gb"], last["calot"], last["grasper"])

    def to_w(pts_mm):
        return 0.001 * np.asarray(pts_mm, dtype=float) + T_ws[:3, 3]

    calot_mm = np.asarray(sc.calot_mo.position.value, dtype=float) * 1000.0
    gb_mm = np.asarray(sc.gb_mo.position.value, dtype=float) * 1000.0
    duct_v, duct_t = sc._build_tube_mesh(calot_mm[sc.duct_idx], sc.tube_vis["duct"]["radius"], sc.tube_vis["duct"]["n_ring"])
    art_v, art_t = sc._build_tube_mesh(calot_mm[sc.artery_idx], sc.tube_vis["artery"]["radius"], sc.tube_vis["artery"]["n_ring"])
    anatomy = {
        "liver_v": to_w(sc.liver_verts_mm),
        "liver_t": np.asarray(sc.liver_tris, dtype=int),
        "gb_v": to_w(gb_mm),
        "gb_t": np.asarray(sc.surface_tris, dtype=int),
        "duct_v": to_w(duct_v),
        "duct_t": np.asarray(duct_t, dtype=int),
        "art_v": to_w(art_v),
        "art_t": np.asarray(art_t, dtype=int),
        "grasp_tip": to_w(gb_mm[sc.grasp_indices].mean(axis=0)),
    }
    port_kuka = to_w(last["pose"]["port"])
    scope_tip = to_w(last["pose"]["tip"])
    scope_axis = np.asarray(last["pose"]["axis"], dtype=float)
    sc.close()

    # 3. Offscreen OpenGL render of (a) Full Dual-Arm Setup & (b) Close-up Surgical Workspace
    pygame.init()
    flags = pygame.OPENGL | pygame.DOUBLEBUF
    if hasattr(pygame, "HIDDEN"):
        flags |= pygame.HIDDEN
    W, H = 1000, 760
    pygame.display.set_mode((W, H), flags)

    img_full = render_view(
        eye=(-0.38, -2.25, 1.38), center=(-0.54, -0.66, 0.40), up=(0, 0, 1), size=(W, H),
        world=world, visuals=visuals, stl_cache=stl_cache,
        anatomy=anatomy, port_kuka=port_kuka, port_ur=port_ur, scope_tip=scope_tip, scope_axis=scope_axis,
    )
    img_zoom = render_view(
        eye=(-0.55, -1.24, 0.62), center=(-0.82, -0.82, 0.36), up=(0, 0, 1), size=(W, H),
        world=world, visuals=visuals, stl_cache=stl_cache,
        anatomy=anatomy, port_kuka=port_kuka, port_ur=port_ur, scope_tip=scope_tip, scope_axis=scope_axis,
    )
    pygame.quit()

    # 4. Compose annotated publication figure (Times New Roman)
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "Nimbus Roman"],
        "mathtext.fontset": "stix",
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
    })
    fig, axes = plt.subplots(1, 2, figsize=(7.16, 2.95), gridspec_kw={"wspace": 0.04})

    axes[0].imshow(img_full)
    axes[0].set_title("(a) Calibrated Dual-Arm Simulation Setup (1.177 m Inter-Base)", fontsize=8.4, weight="bold", pad=4)
    axes[0].text(0.75, 0.16, "KUKA LBR iiwa 7 R800\n(175 mm pedestal)", transform=axes[0].transAxes,
                 fontsize=7.0, weight="bold", color="#0B5CAD", ha="center",
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#0B5CAD", lw=0.6, alpha=0.92))
    axes[0].text(0.24, 0.88, "UR5 + dVRK 420048\nLong-Tip Forceps", transform=axes[0].transAxes,
                 fontsize=7.0, weight="bold", color="#B45309", ha="center",
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#B45309", lw=0.6, alpha=0.92))
    axes[0].text(0.28, 0.24, "SOFA 3-D FEM\nGallbladder & Calot", transform=axes[0].transAxes,
                 fontsize=6.8, weight="bold", color="#15803D", ha="center",
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#15803D", lw=0.6, alpha=0.92))

    axes[1].imshow(img_zoom)
    axes[1].set_title("(b) Close-Up: Sliding RCM Trocars, 30° Scope FoV & Retraction", fontsize=8.4, weight="bold", pad=4)
    axes[1].text(0.79, 0.80, "30° Rigid Scope\n& RCM Trocar", transform=axes[1].transAxes,
                 fontsize=7.0, weight="bold", color="#0B5CAD", ha="center",
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#0B5CAD", lw=0.6, alpha=0.92))
    axes[1].text(0.23, 0.84, "420048 Forceps\n& UR Trocar", transform=axes[1].transAxes,
                 fontsize=7.0, weight="bold", color="#B45309", ha="center",
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#B45309", lw=0.6, alpha=0.92))
    axes[1].text(0.22, 0.14, "Min clearance: 48.6 mm\nIK pass: 20/20 (100%)", transform=axes[1].transAxes,
                 fontsize=6.9, color="#172033", ha="left",
                 bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#64748B", lw=0.6, alpha=0.93))

    for ax in axes:
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_color("#CBD5E1")
            sp.set_linewidth(0.8)

    fig.subplots_adjust(left=0.006, right=0.994, top=0.90, bottom=0.02)
    out_png = os.path.join(FIG, "fig_dual_arm_setup_3d.png")
    out_pdf = os.path.join(FIG, "fig_dual_arm_setup_3d.pdf")
    fig.savefig(out_png, dpi=300, bbox_inches="tight", pad_inches=0.03)
    fig.savefig(out_pdf, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    print(f"[OK] {out_png} ({os.path.getsize(out_png):,} bytes)")
    print(f"[OK] {out_pdf} ({os.path.getsize(out_pdf):,} bytes)")


if __name__ == "__main__":
    main()
