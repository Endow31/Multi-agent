#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test & visualize orientation-agnostic autonomous retraction across random gallbladder angles.

Demonstrates that WITHOUT reading ground-truth yaw_deg, the controller:
  1. Estimates the gallbladder's local principal axis (neck -> fundus) via PCA on the observed
     gallbladder surface point cloud (disambiguating fundus vs neck by cross-sectional width).
  2. Automatically samples 5 candidate grasp sites (neck, body, fundus_c, fundus_L, fundus_R)
     and 3 candidate 3-D pull directions per site, picking the best (grasp, pull_dir) via
     slow-layer scoring.
  3. Runs the full 7-DoF Adaptive RLS + 4-DoF 30-deg Oblique Scope + Active-Subspace Robust
     DT-CBF controller with all 3 retraction axes unlocked and the arc cone aligned to the
     discovered local organ axis.
  4. Renders a 2x2 synchronized 1920x1080 20 fps MP4 comparing 4 randomized orientations,
     plus saves full quantitative metrics to sofa_sim/results/v7_random_orientations.json.
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys

import numpy as np
import pygame
from OpenGL import GL, GLU
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
VID = os.path.join(HERE, "videos")
sys.path.insert(0, HERE)

import render_dual_arm_setup as R  # noqa: E402
from flap_scene import FOV_HALF, MARGIN, scope_pose, unit  # noqa: E402
from gb_closed_loop import gb_case_from_seed  # noqa: E402
from gb_controller import (  # noqa: E402
    GB_F_MAX_N,
    GB_X_HI,
    GB_X_LO,
    case_pose0,
    gb_cost_vector,
    make_gb_scene,
)
from v7_adaptive import run_adaptive  # noqa: E402

FONT_BOLD = "/usr/share/fonts/truetype/msttcorefonts/Times_New_Roman_Bold.ttf"


def load_font(size: int):
    try:
        return ImageFont.truetype(FONT_BOLD, size)
    except OSError:
        return ImageFont.load_default()


def interp_angle_deg(a0: float, a1: float, alpha: float) -> float:
    diff = (float(a1) - float(a0) + 180.0) % 360.0 - 180.0
    return float(a0) + alpha * diff


def interp_pose(p0: dict, p1: dict, alpha: float) -> dict:
    return scope_pose(
        p0["port_name"],
        beta=(1.0 - alpha) * float(p0["beta"]) + alpha * float(p1["beta"]),
        az_rel=(1.0 - alpha) * float(p0["az_rel"]) + alpha * float(p1["az_rel"]),
        s_ins=(1.0 - alpha) * float(p0["s_ins"]) + alpha * float(p1["s_ins"]),
        roll=interp_angle_deg(p0["roll"], p1["roll"], alpha),
        delta=float(p0["delta"]),
    )


def estimate_organ_frame_from_cloud(pts_mm: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict]:
    """Orientation-agnostic PCA on observed gallbladder points -> (centroid_xy, a_hat_xy, b_hat_xy, candidates)."""
    xy = pts_mm[:, :2]
    c_xy = xy.mean(axis=0)
    rel = xy - c_xy[None, :]
    cov = np.cov(rel.T)
    eigvals, eigvecs = np.linalg.eigh(cov)
    a_hat = eigvecs[:, int(np.argmax(eigvals))]
    a_hat = a_hat / max(float(np.linalg.norm(a_hat)), 1e-9)
    b_hat = np.array([-a_hat[1], a_hat[0]], dtype=float)

    proj_a = rel @ a_hat
    proj_b = rel @ b_hat
    q25, q75 = np.percentile(proj_a, [25.0, 75.0])
    w_lo = float(np.std(proj_b[proj_a <= q25]))
    w_hi = float(np.std(proj_b[proj_a >= q75]))
    # Pear-shaped fundus is wider than the tapered neck -> orient +a_hat toward fundus
    if w_lo > w_hi:
        a_hat = -a_hat
        b_hat = -b_hat
        proj_a = -proj_a
        proj_b = -proj_b

    a_min, a_max = float(proj_a.min()), float(proj_a.max())
    L = max(a_max - a_min, 1e-6)
    b_std = max(float(np.std(proj_b)), 1.0)

    def pick_surface_pt(frac_a: float, off_b: float) -> np.ndarray:
        ta = a_min + frac_a * L
        tb = off_b * b_std
        # Prefer top-surface nodes close to (ta, tb)
        dist2 = (proj_a - ta) ** 2 + (proj_b - tb) ** 2
        z_bonus = -0.35 * pts_mm[:, 2]
        idx = int(np.argmin(dist2 + z_bonus))
        return pts_mm[idx].copy()

    candidates = {
        "neck": pick_surface_pt(0.22, 0.0),
        "body": pick_surface_pt(0.55, 0.0),
        "fundus_c": pick_surface_pt(0.86, 0.0),
        "fundus_L": pick_surface_pt(0.82, 0.85),
        "fundus_R": pick_surface_pt(0.82, -0.85),
    }
    return c_xy, a_hat, b_hat, candidates


def orientation_agnostic_slow_layer(case: dict, probe_amp: float = 26.0) -> dict:
    """Discover organ axis, best grasp point, and best 3-D pull direction without reading yaw_deg."""
    pose0 = case_pose0(case)
    # Observe rest gallbladder mesh (zero knowledge of yaw_deg)
    sc0 = make_gb_scene(case, (52.0, 0.0), presettle=False)
    pts0 = sc0.pos0_mm.copy()
    sc0.close()

    _c_xy, a_hat, b_hat, candidates = estimate_organ_frame_from_cloud(pts0)
    est_yaw_deg = float(math.degrees(math.atan2(a_hat[1], a_hat[0])))

    # Candidate pull directions in 3-D: roll-back along -a_hat + upward +Z, with +/-45 deg fan
    pull_dirs = []
    for tag, d_ang in (("center", 0.0), ("lat+25", 25.0), ("lat-25", -25.0), ("lat+45", 45.0), ("lat-45", -45.0)):
        rad = math.radians(d_ang)
        dir_xy = -(math.cos(rad) * a_hat + math.sin(rad) * b_hat)
        d3 = unit(np.array([0.55 * dir_xy[0], 0.55 * dir_xy[1], 0.835], dtype=float))
        pull_dirs.append((tag, d_ang, d3))

    best = None
    scored = []
    for gname, g_pt in candidates.items():
        case_try = dict(case)
        case_try["grasp_point_3d_mm"] = g_pt.tolist()
        for dtag, d_ang, pdir in pull_dirs:
            # Only probe lateral pull variants on fundus sites to keep search fast
            if gname in ("neck", "body") and dtag != "center":
                continue
            sc = make_gb_scene(case_try, (52.0, 0.0), presettle=False)
            sc.settle_to(probe_amp * pdir, max_steps=24, min_steps=7, f_tol=2e-3)
            ev = sc.evaluate_scope(pose0)
            sc.close()
            f_r = max(float(ev["F_r"]), 0.05)
            score = (
                1.6 * float(ev["cover"])
                + 0.15 * (float(ev["cover"]) / f_r)
                - 0.08 * float(ev["roi_drag_mm"])
                - 1.5 * float(ev["eps_max"])
                - 2.5 * max(0.0, float(ev["F_r"]) - GB_F_MAX_N)
            )
            row = {
                "grasp_name": gname,
                "grasp_3d_mm": g_pt.tolist(),
                "dir_tag": dtag,
                "dir_offset_deg": d_ang,
                "pull_dir": pdir.tolist(),
                "score": round(float(score), 4),
                "cover": round(float(ev["cover"]), 4),
                "F_r_N": round(float(ev["F_r"]), 4),
                "eps_max": round(float(ev["eps_max"]), 4),
            }
            scored.append(row)
            if best is None or score > best["score"]:
                best = row

    assert best is not None
    # Compute lift seed along the discovered best pull direction
    case_best = dict(case)
    case_best["grasp_point_3d_mm"] = best["grasp_3d_mm"]
    lift_dir = unit(np.asarray(best["pull_dir"], dtype=float))
    sc = make_gb_scene(case_best, (52.0, 0.0), presettle=True)
    f_budget = 0.70 * GB_F_MAX_N
    seed_info = {
        "amp_mm": 0.0,
        "disp_mm": [0.0, 0.0, 0.0],
        "sight_proxy": float(sc.sight_proxy()),
        "F_r_N": float(sc.evaluate_scope(pose0)["F_r"]),
        "cover": 0.0,
        "reached": False,
    }
    for amp in np.arange(3.0, 28.1, 3.0):
        disp = float(amp) * lift_dir
        sc.settle_to(disp, max_steps=18, min_steps=5, f_tol=2e-3)
        ev = sc.evaluate_scope(pose0)
        sp = float(sc.sight_proxy())
        f_r = float(ev["F_r"])
        if f_r >= f_budget:
            break
        seed_info = {
            "amp_mm": float(amp),
            "disp_mm": [float(v) for v in disp],
            "sight_proxy": sp,
            "F_r_N": f_r,
            "cover": float(ev["cover"]),
            "reached": bool(sp >= 0.35 or ev["cover"] >= 0.02),
        }
        if seed_info["reached"]:
            break
    sc.close()

    return {
        "est_yaw_deg": round(est_yaw_deg, 2),
        "a_hat_xy": [float(a_hat[0]), float(a_hat[1])],
        "best": {
            "name": best["grasp_name"],
            "xy_mm": [float(best["grasp_3d_mm"][0]), float(best["grasp_3d_mm"][1])],
            "grasp_3d_mm": best["grasp_3d_mm"],
            "dir_tag": best["dir_tag"],
            "pull_dir": best["pull_dir"],
            "score": best["score"],
        },
        "lift_seed": seed_info,
        "scored": scored,
    }


def draw_cylinder_between(p0: np.ndarray, p1: np.ndarray, radius: float, color):
    v = p1 - p0
    L = float(np.linalg.norm(v))
    if L < 1e-6:
        return
    u = v / L
    z = np.array([0.0, 0.0, 1.0])
    cr = np.cross(z, u)
    s = float(np.linalg.norm(cr))
    c = float(np.dot(z, u))
    mid = 0.5 * (p0 + p1)
    GL.glPushMatrix()
    GL.glTranslatef(float(mid[0]), float(mid[1]), float(mid[2]))
    if s > 1e-6:
        GL.glRotatef(math.degrees(math.atan2(s, c)), float(cr[0]), float(cr[1]), float(cr[2]))
    elif c < 0.0:
        GL.glRotatef(180.0, 1.0, 0.0, 0.0)
    R.draw_cylinder_local(radius, L, color)
    GL.glPopMatrix()


def render_workspace_3d(size: tuple[int, int] | int, anat: dict, scope_port: np.ndarray, scope_tip: np.ndarray, scope_axis: np.ndarray, pull_dir_vec: np.ndarray) -> Image.Image:
    """Clean 3-D workspace view in SOFA meters showing rotated anatomy, forceps gripping fundus, and 30-deg scope."""
    w, h = (size, size) if isinstance(size, int) else (int(size[0]), int(size[1]))
    GL.glViewport(0, 0, w, h)
    GL.glClearColor(0.96, 0.975, 0.99, 1.0)
    GL.glEnable(GL.GL_DEPTH_TEST)
    GL.glEnable(GL.GL_LIGHTING)
    GL.glEnable(GL.GL_LIGHT0)
    GL.glEnable(GL.GL_LIGHT1)
    GL.glEnable(GL.GL_NORMALIZE)
    GL.glEnable(GL.GL_BLEND)
    GL.glBlendFunc(GL.GL_SRC_ALPHA, GL.GL_ONE_MINUS_SRC_ALPHA)
    GL.glLightModeli(GL.GL_LIGHT_MODEL_TWO_SIDE, GL.GL_TRUE)

    GL.glLightfv(GL.GL_LIGHT0, GL.GL_POSITION, [0.18, -0.20, 0.30, 1.0])
    GL.glLightfv(GL.GL_LIGHT0, GL.GL_DIFFUSE, [0.95, 0.95, 0.96, 1.0])
    GL.glLightfv(GL.GL_LIGHT0, GL.GL_AMBIENT, [0.30, 0.30, 0.32, 1.0])
    GL.glLightfv(GL.GL_LIGHT1, GL.GL_POSITION, [-0.20, 0.22, 0.20, 1.0])
    GL.glLightfv(GL.GL_LIGHT1, GL.GL_DIFFUSE, [0.42, 0.44, 0.48, 1.0])

    GL.glMatrixMode(GL.GL_PROJECTION)
    GL.glLoadIdentity()
    GLU.gluPerspective(36.0, float(w) / float(h), 0.005, 2.0)
    GL.glMatrixMode(GL.GL_MODELVIEW)
    GL.glLoadIdentity()
    GLU.gluLookAt(0.03, -0.175, 0.145, 0.032, 0.0, 0.006, 0.0, 0.0, 1.0)
    GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)

    # Subtle reference grid at z = -0.014 m
    GL.glDisable(GL.GL_LIGHTING)
    GL.glColor4f(0.82, 0.86, 0.90, 1.0)
    GL.glLineWidth(1.0)
    GL.glBegin(GL.GL_LINES)
    for gx in np.linspace(-0.06, 0.12, 10):
        GL.glVertex3f(float(gx), -0.08, -0.014)
        GL.glVertex3f(float(gx), 0.08, -0.014)
    for gy in np.linspace(-0.08, 0.08, 9):
        GL.glVertex3f(-0.06, float(gy), -0.014)
        GL.glVertex3f(0.12, float(gy), -0.014)
    GL.glEnd()
    GL.glEnable(GL.GL_LIGHTING)

    # Deformed SOFA B2 anatomy
    R.draw_mesh_indexed(anat["liver_v"], anat["liver_t"], (0.58, 0.22, 0.22, 1.0))
    R.draw_mesh_indexed(anat["gb_v"], anat["gb_t"], (0.34, 0.64, 0.30, 1.0))
    R.draw_mesh_indexed(anat["duct_v"], anat["duct_t"], (0.94, 0.76, 0.14, 1.0))
    R.draw_mesh_indexed(anat["art_v"], anat["art_t"], (0.88, 0.18, 0.18, 1.0))

    # Forceps shaft gripping exact fundus patch center (entering from upper-left trocar)
    grasp_pt = anat["grasp_tip"]
    port_f = np.array([-0.02, 0.11, 0.13], dtype=float)
    draw_cylinder_between(port_f, grasp_pt, 0.0024, (0.52, 0.56, 0.62, 1.0))
    # Forceps tip sphere highlight on tissue contact
    q = GLU.gluNewQuadric()
    GL.glPushMatrix()
    GL.glTranslatef(float(grasp_pt[0]), float(grasp_pt[1]), float(grasp_pt[2]))
    GL.glMaterialfv(GL.GL_FRONT_AND_BACK, GL.GL_AMBIENT_AND_DIFFUSE, [0.95, 0.55, 0.10, 1.0])
    GLU.gluSphere(q, 0.0042, 16, 12)
    GL.glPopMatrix()
    GLU.gluDeleteQuadric(q)

    # 30-deg laparoscope shaft
    draw_cylinder_between(scope_port, scope_tip, 0.0042, (0.16, 0.44, 0.78, 1.0))

    # Translucent 30-deg optical FoV cone
    GL.glDisable(GL.GL_LIGHTING)
    GL.glDepthMask(GL.GL_FALSE)
    GL.glColor4f(0.10, 0.44, 0.84, 0.15)
    ax_u = scope_axis / max(float(np.linalg.norm(scope_axis)), 1e-8)
    ref = np.array([0.0, 0.0, 1.0]) if abs(ax_u[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = np.cross(ax_u, ref); e1 /= np.linalg.norm(e1)
    e2 = np.cross(ax_u, e1)
    L_c, R_c = 0.075, 0.036
    GL.glBegin(GL.GL_TRIANGLE_FAN)
    GL.glVertex3f(*scope_tip)
    for k in range(25):
        ang = 2.0 * math.pi * k / 24.0
        pt = scope_tip + L_c * ax_u + R_c * (math.cos(ang) * e1 + math.sin(ang) * e2)
        GL.glVertex3f(*pt)
    GL.glEnd()
    # Orange pull-direction arrow from grasp point
    GL.glColor4f(0.92, 0.45, 0.05, 0.95)
    GL.glLineWidth(2.5)
    p_end = grasp_pt + 0.025 * pull_dir_vec
    GL.glBegin(GL.GL_LINES)
    GL.glVertex3f(*grasp_pt)
    GL.glVertex3f(*p_end)
    GL.glEnd()
    GL.glDepthMask(GL.GL_TRUE)
    GL.glEnable(GL.GL_LIGHTING)

    GL.glFinish()
    raw = GL.glReadPixels(0, 0, w, h, GL.GL_RGB, GL.GL_UNSIGNED_BYTE)
    return Image.frombytes("RGB", (w, h), raw).transpose(Image.FLIP_TOP_BOTTOM)


def render_scope_view(size: tuple[int, int] | int, anat: dict, eye: np.ndarray, axis: np.ndarray, up: np.ndarray) -> Image.Image:
    w, h = (size, size) if isinstance(size, int) else (int(size[0]), int(size[1]))
    GL.glViewport(0, 0, w, h)
    GL.glClearColor(0.10, 0.11, 0.13, 1.0)
    GL.glEnable(GL.GL_DEPTH_TEST)
    GL.glEnable(GL.GL_LIGHTING)
    GL.glEnable(GL.GL_LIGHT0)
    GL.glDisable(GL.GL_LIGHT1)
    GL.glEnable(GL.GL_NORMALIZE)
    GL.glDisable(GL.GL_BLEND)
    GL.glLightModeli(GL.GL_LIGHT_MODEL_TWO_SIDE, GL.GL_TRUE)

    GL.glMatrixMode(GL.GL_PROJECTION)
    GL.glLoadIdentity()
    aspect = float(w) / float(h)
    fov_y = 48.9 if abs(aspect - 16.0 / 9.0) < 0.05 else 2.0 * float(FOV_HALF)
    GLU.gluPerspective(fov_y, aspect, 0.003, 1.5)
    GL.glMatrixMode(GL.GL_MODELVIEW)
    GL.glLoadIdentity()
    center = eye + 0.06 * axis
    GLU.gluLookAt(
        float(eye[0]), float(eye[1]), float(eye[2]),
        float(center[0]), float(center[1]), float(center[2]),
        float(up[0]), float(up[1]), float(up[2]),
    )
    GL.glLightfv(GL.GL_LIGHT0, GL.GL_POSITION, [float(eye[0]), float(eye[1]), float(eye[2]), 1.0])
    GL.glLightfv(GL.GL_LIGHT0, GL.GL_DIFFUSE, [1.0, 0.98, 0.96, 1.0])
    GL.glLightfv(GL.GL_LIGHT0, GL.GL_AMBIENT, [0.34, 0.34, 0.34, 1.0])
    GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)

    R.draw_mesh_indexed(anat["liver_v"], anat["liver_t"], (0.58, 0.20, 0.20, 1.0))
    R.draw_mesh_indexed(anat["gb_v"], anat["gb_t"], (0.36, 0.64, 0.30, 1.0))
    R.draw_mesh_indexed(anat["duct_v"], anat["duct_t"], (0.94, 0.76, 0.14, 1.0))
    R.draw_mesh_indexed(anat["art_v"], anat["art_t"], (0.88, 0.18, 0.18, 1.0))

    # Forceps shaft gripping fundus inside scope view
    port_f = np.array([-0.02, 0.11, 0.13], dtype=float)
    draw_cylinder_between(port_f, anat["grasp_tip"], 0.0022, (0.68, 0.72, 0.78, 1.0))

    GL.glFinish()
    raw = GL.glReadPixels(0, 0, w, h, GL.GL_RGB, GL.GL_UNSIGNED_BYTE)
    img = Image.frombytes("RGB", (w, h), raw).transpose(Image.FLIP_TOP_BOTTOM)

    d = ImageDraw.Draw(img)
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    d.rectangle([1, 1, w - 2, h - 2], outline=(180, 185, 195), width=2)
    sw, sh = 0.5 * w * float(MARGIN), 0.5 * h * float(MARGIN)
    d.rectangle([cx - sw, cy - sh, cx + sw, cy + sh], outline=(255, 220, 90), width=2)
    d.line([cx - 8, cy, cx + 8, cy], fill=(255, 220, 90), width=1)
    d.line([cx, cy - 8, cx, cy + 8], fill=(255, 220, 90), width=1)
    return img


def main():
    os.makedirs(RES, exist_ok=True)
    os.makedirs(VID, exist_ok=True)

    # 4 randomized gallbladder orientations across [-60 deg, +60 deg] on U_mid (plus random shift & E)
    rng = np.random.default_rng(20261207)
    bins = [(-60.0, -35.0), (-28.0, -10.0), (12.0, 32.0), (38.0, 62.0)]
    trials = []

    for idx, (lo_a, hi_a) in enumerate(bins):
        yaw = float(rng.uniform(lo_a, hi_a))
        case = gb_case_from_seed("U_mid", seed=idx + 10, kappa=1.0, delta=30.0, randomise=True)
        case["yaw_deg"] = round(yaw, 1)
        case["allow_lateral"] = True

        slow = orientation_agnostic_slow_layer(case)
        case["grasp_point_3d_mm"] = slow["best"]["grasp_3d_mm"]
        case["arc_axis_xy"] = tuple(slow["a_hat_xy"])

        # Symmetric XY retraction bounds + organ-frame skew cost so controller pulls freely at any yaw
        x_lo = GB_X_LO.copy(); x_hi = GB_X_HI.copy()
        x_lo[0], x_hi[0] = -36.0, 36.0
        x_lo[1], x_hi[1] = -36.0, 36.0
        lift_dir = unit(np.asarray(slow["best"]["pull_dir"], dtype=float))
        a_h = np.asarray(slow["a_hat_xy"], dtype=float)
        b_h = np.array([-a_h[1], a_h[0]], dtype=float)

        def _local_cost(ev, pose, x_vec, sp, _bh=b_h):
            c = gb_cost_vector(ev, pose, x_vec, sp)
            lat_mm = abs(float(x_vec[0]) * float(_bh[0]) + float(x_vec[1]) * float(_bh[1]))
            c[-1] = 0.20 * (abs(float(x_vec[6])) / 40.0) + 0.08 * (lat_mm / 25.0)
            return c

        res = run_adaptive(
            case, slow, model="B2", use_cbf=True, use_robust_cbf=True, robust_beta=1.0,
            record_trajectory=True,
            config_overrides={"x_lo": x_lo, "x_hi": x_hi, "lift_dir": lift_dir, "cost_fn": _local_cost},
        )
        tr = res["trajectory"]
        sc = make_gb_scene(case, slow["best"]["xy_mm"], presettle=False)
        meta = {
            "liver_v": sc.liver_verts_mm * 1e-3,
            "liver_t": np.asarray(sc.liver_tris, dtype=int),
            "gb_t": np.asarray(sc.surface_tris, dtype=int),
            "grasp_idx": np.asarray(sc.grasp_indices, dtype=int),
            "duct_idx": np.asarray(sc.duct_idx, dtype=int),
            "art_idx": np.asarray(sc.artery_idx, dtype=int),
            "duct_r": sc.tube_vis["duct"]["radius"],
            "duct_n": max(20, int(sc.tube_vis["duct"]["n_ring"])),
            "art_r": sc.tube_vis["artery"]["radius"],
            "art_n": max(20, int(sc.tube_vis["artery"]["n_ring"])),
            "build_tube": sc._build_tube_mesh,
        }
        sc.close()

        disp_fin = np.asarray(tr[-1]["x"][:3], dtype=float)
        pull_az = float(math.degrees(math.atan2(disp_fin[1], disp_fin[0])))
        summary = {
            "idx": idx,
            "true_yaw_deg": case["yaw_deg"],
            "pca_est_yaw_deg": slow["est_yaw_deg"],
            "selected_grasp": slow["best"]["name"],
            "selected_dir_tag": slow["best"]["dir_tag"],
            "final_pull_az_deg": round(pull_az, 1),
            "final_disp_mm": [round(float(v), 2) for v in disp_fin],
            "V_start": round(float(tr[0]["ev"]["V"]), 3),
            "V_final": round(float(res["V"]), 3),
            "cover_final": round(float(res["cover"]), 3),
            "F_peak_N": round(float(res["F_peak_N"]), 3),
            "eps_max": round(float(res["eps_max"]), 3),
            "hard_ok": bool(res["hard_ok"]),
            "steps": int(res["steps"]),
        }
        print(
            f"[Trial {idx+1}] true_yaw={summary['true_yaw_deg']:+5.1f}deg (PCA={summary['pca_est_yaw_deg']:+5.1f}deg) | "
            f"auto_grasp={summary['selected_grasp']:8s} ({summary['selected_dir_tag']}) | "
            f"pull_az={summary['final_pull_az_deg']:+6.1f}deg | "
            f"V={summary['V_start']:.2f}->{summary['V_final']:.2f}, Cov={100*summary['cover_final']:.0f}%, "
            f"F_pk={summary['F_peak_N']:.2f}N, hard_ok={summary['hard_ok']}"
        )
        trials.append({"summary": summary, "tr": tr, "meta": meta, "pull_dir": lift_dir})

    out_json = os.path.join(RES, "v7_random_orientations.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump([t["summary"] for t in trials], f, indent=2)

    # Render synchronized 2x2 1920x1080 20 fps video
    fps = 20
    n_motion = 140  # 7.0 s smooth motion
    hold_s, hold_e = 15, 25  # +2.0 s hold -> 9.0 s total
    panel_h = 468
    ws_w, ws_h = 384, panel_h
    sc_w, sc_h = 544, 306  # exact 16:9 HD!
    hdr_h, bot_h = 36, 36
    quad_w, quad_h = 960, 540  # 36 + 468 + 36 = 540! 2x2 = 1920x1080!

    fonts = {"hdr": load_font(17), "bot": load_font(16), "badge": load_font(14)}
    pygame.init()
    flags = pygame.OPENGL | pygame.DOUBLEBUF
    if hasattr(pygame, "HIDDEN"):
        flags |= pygame.HIDDEN
    pygame.display.set_mode((max(ws_w, sc_w), max(ws_h, sc_h)), flags)

    out_mp4 = os.path.join(VID, "v7_random_orientations_2x2.mp4")
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-profile:v", "baseline", "-level", "4.0",
        "-pix_fmt", "yuv420p", "-crf", "19", "-movflags", "+faststart",
        out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        for fi in range(n_motion + 1):
            u = fi / float(n_motion)
            canvas = Image.new("RGB", (1920, 1080), (20, 25, 35))
            d = ImageDraw.Draw(canvas)

            for ti, tinfo in enumerate(trials):
                qx = (ti % 2) * quad_w
                qy = (ti // 2) * quad_h
                tr = tinfo["tr"]
                meta = tinfo["meta"]
                sm = tinfo["summary"]
                n_k = len(tr)
                pos_f = u * (n_k - 1)
                k = min(int(math.floor(pos_f)), n_k - 2)
                alpha = max(0.0, min(1.0, pos_f - k))
                k1 = min(k + 1, n_k - 1)

                gb_m = (1.0 - alpha) * np.asarray(tr[k]["gb"], float) + alpha * np.asarray(tr[k1]["gb"], float)
                cal_mm = ((1.0 - alpha) * np.asarray(tr[k]["calot"], float) + alpha * np.asarray(tr[k1]["calot"], float)) * 1000.0
                pose_f = interp_pose(tr[k]["pose"], tr[k1]["pose"], alpha) if alpha > 0.0 else tr[k]["pose"]

                duct_v, duct_t = meta["build_tube"](cal_mm[meta["duct_idx"]], meta["duct_r"], meta["duct_n"])
                art_v, art_t = meta["build_tube"](cal_mm[meta["art_idx"]], meta["art_r"], meta["art_n"])
                anat = {
                    "liver_v": meta["liver_v"],
                    "liver_t": meta["liver_t"],
                    "gb_v": gb_m,
                    "gb_t": meta["gb_t"],
                    "duct_v": duct_v * 1e-3,
                    "duct_t": np.asarray(duct_t, dtype=int),
                    "art_v": art_v * 1e-3,
                    "art_t": np.asarray(art_t, dtype=int),
                    "grasp_tip": gb_m[meta["grasp_idx"]].mean(axis=0),
                }

                w_img = render_workspace_3d(
                    (ws_w, ws_h), anat,
                    scope_port=np.asarray(pose_f["port"], float) * 1e-3,
                    scope_tip=np.asarray(pose_f["tip"], float) * 1e-3,
                    scope_axis=np.asarray(pose_f["axis"], float),
                    pull_dir_vec=tinfo["pull_dir"],
                )
                s_img = render_scope_view(
                    (sc_w, sc_h), anat,
                    eye=np.asarray(pose_f["tip"], float) * 1e-3,
                    axis=np.asarray(pose_f["axis"], float),
                    up=np.asarray(pose_f["up"], float),
                )

                canvas.paste(w_img, (qx + 10, qy + hdr_h))
                sc_x = qx + 10 + ws_w + 12
                sc_y = qy + hdr_h + (panel_h - sc_h) // 2
                canvas.paste(s_img, (sc_x, sc_y))
                d.text((sc_x + 4, sc_y - 24), "Live 30\u00b0 Laparoscope (16:9 HD)", fill=(185, 198, 218), font=fonts["badge"])

                # Header & bottom telemetry for this quadrant
                hdr_txt = (
                    f"({chr(97+ti)}) Random Yaw = {sm['true_yaw_deg']:+.1f}\u00b0  "
                    f"(PCA {sm['pca_est_yaw_deg']:+.1f}\u00b0)  |  "
                    f"Auto Grasp: {sm['selected_grasp']}  |  Pull Az: {sm['final_pull_az_deg']:+.0f}\u00b0"
                )
                d.text((qx + 16, qy + 8), hdr_txt, fill=(238, 243, 250), font=fonts["hdr"])

                ev0, ev1 = tr[k]["ev"], tr[k1]["ev"]
                v_now = (1.0 - alpha) * float(ev0["V"]) + alpha * float(ev1["V"])
                cov_now = (1.0 - alpha) * float(ev0["cover"]) + alpha * float(ev1["cover"])
                f_now = (1.0 - alpha) * float(ev0["F_r"]) + alpha * float(ev1["F_r"])
                bot_txt = (
                    f"Step {int(round(pos_f)):2d}/{n_k-1:2d}  |  "
                    f"V = {v_now:.2f}  |  Cov = {100*cov_now:3.0f}%  |  F_r = {f_now:.2f} / 1.50 N"
                )
                d.text((qx + 16, qy + hdr_h + panel_h + 8), bot_txt, fill=(232, 238, 246), font=fonts["bot"])

                ok = f_now <= 1.505 and sm["hard_ok"]
                bcol = (34, 153, 84) if ok else (192, 57, 43)
                btxt = "SAFE" if ok else "LIMIT"
                bx0, by0, bx1, by1 = qx + quad_w - 92, qy + hdr_h + panel_h + 6, qx + quad_w - 16, qy + quad_h - 6
                d.rounded_rectangle([bx0, by0, bx1, by1], radius=5, fill=bcol)
                d.text((bx0 + 18, by0 + 4), btxt, fill=(255, 255, 255), font=fonts["badge"])

            # Crosshair dividers between the 4 quadrants
            d.line([(960, 0), (960, 1080)], fill=(90, 102, 122), width=3)
            d.line([(0, 540), (1920, 540)], fill=(90, 102, 122), width=3)

            raw = np.asarray(canvas, dtype=np.uint8).tobytes()
            reps = hold_s if fi == 0 else (hold_e if fi == n_motion else 1)
            for _ in range(reps):
                proc.stdin.write(raw)
    finally:
        proc.stdin.close()
        ret = proc.wait()
        pygame.quit()
        if ret != 0:
            raise RuntimeError(f"ffmpeg failed with exit code {ret}")

    print(f"[VIDEO SAVED] {out_mp4} (1920x1080 @ {fps}fps)")


if __name__ == "__main__":
    main()
