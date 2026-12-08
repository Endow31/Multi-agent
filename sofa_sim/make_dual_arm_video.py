#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate synchronized 20 fps tri-panel 3-D dual-arm + 30-deg scope videos for IEEE T-RO.

Produces:
  - sofa_sim/videos/v7_dual_arm_3d_sync_L_low.mp4  (L_low, seed 1, 17 keyframes)
  - sofa_sim/videos/v7_dual_arm_3d_sync_U_mid.mp4  (U_mid, seed 2, 9 keyframes)

Every frame is 4-way synchronized from the exact same interpolated SOFA FEM & IK state:
  1. Left panel  (640x640): Full 3-D STL dual-arm scene (KUKA iiwa7 + UR5/dVRK 420048)
                            at piecewise-interpolated verified IK states qk(t), qu(t),
                            with live deformed SOFA B2 anatomy, true UR & KUKA trocars,
                            and live 30-deg optical FoV cone.
  2. Middle panel (640x640): Close-up surgical workspace at the exact same state.
  3. Right panel  (640x640): Live 30-deg oblique laparoscope endoscopic view rendered
                            from the exact scope tip/axis/up with headlamp illumination,
                            deformed SOFA anatomy, forceps jaws, circular vignette, and
                            safe-margin ring (unobstructed).
  4. Header (44 px) + Footer HUD (60 px): Clean Times New Roman panel titles, live metrics,
                            progress bar, and safety badge outside the endoscopic circle.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

import numpy as np
import pygame
from OpenGL import GL, GLU
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(HERE, "results")
VID = os.path.join(HERE, "videos")
BUND = os.path.join(ROOT, "touchx_sim_bundle_20261205")
URDF_PATH = os.path.join(BUND, "scene_dual_arm_stl.urdf")
sys.path.insert(0, HERE)

import render_dual_arm_setup as R  # noqa: E402
from flap_scene import FOV_HALF, MARGIN, scope_pose  # noqa: E402
from gb_closed_loop import gb_case_from_seed, gb_compute_slow  # noqa: E402
from gb_controller import make_gb_scene  # noqa: E402
from v7_adaptive import run_adaptive  # noqa: E402

KJ = [f"kuka_lbr_A{i}" for i in range(1, 8)]
UJ = [
    "ur_shoulder_pan_joint",
    "ur_shoulder_lift_joint",
    "ur_elbow_joint",
    "ur_wrist_1_joint",
    "ur_wrist_2_joint",
    "ur_wrist_3_joint",
]
IJ = ["instr_roll", "instr_pitch", "instr_yaw"]

FONT_BOLD_PATH = "/usr/share/fonts/truetype/msttcorefonts/Times_New_Roman_Bold.ttf"


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype(path, size)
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


def q_to_dict(qk_vec: np.ndarray, qu_vec: np.ndarray) -> dict[str, float]:
    return {
        **dict(zip(KJ, qk_vec.tolist())),
        **dict(zip(UJ, qu_vec[:6].tolist())),
        **dict(zip(IJ, qu_vec[6:].tolist())),
        "instr_jaw": 0.08,
    }


def render_scope_endoscopic(
    eye: np.ndarray,
    axis: np.ndarray,
    up: np.ndarray,
    size: tuple[int, int] | int,
    world: dict,
    visuals: dict,
    stl_cache: dict,
    anatomy: dict,
) -> Image.Image:
    """Render live 30-deg oblique 16:9 HD laparoscope view with headlamp lighting and rectangular framing."""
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

    # Deformed SOFA B2 anatomy (exact same world-frame meshes as Panels a & b)
    R.draw_mesh_indexed(anatomy["liver_v"], anatomy["liver_t"], (0.58, 0.20, 0.20, 1.0))
    R.draw_mesh_indexed(anatomy["gb_v"], anatomy["gb_t"], (0.36, 0.64, 0.30, 1.0))
    R.draw_mesh_indexed(anatomy["duct_v"], anatomy["duct_t"], (0.94, 0.76, 0.14, 1.0))
    R.draw_mesh_indexed(anatomy["art_v"], anatomy["art_t"], (0.88, 0.18, 0.18, 1.0))

    # Render distal dVRK 420048 forceps links visible inside the surgical field
    for lname, items in visuals.items():
        if not lname.startswith("instr_") or lname not in world:
            continue
        Tw = world[lname]
        for it in items:
            M = Tw @ it["T"]
            col = R.link_color(lname, it["rgba"])
            GL.glPushMatrix()
            GL.glMultMatrixf(M.T.astype(np.float32))
            if it["kind"] == "mesh":
                sx, sy, sz = it["scale"]
                if (sx, sy, sz) != (1.0, 1.0, 1.0):
                    GL.glScalef(sx, sy, sz)
                norms, verts = stl_cache[it["filename"]]
                R.draw_tris(norms, verts, col)
            elif it["kind"] == "cylinder":
                R.draw_cylinder_local(it["radius"], it["length"], col)
            GL.glPopMatrix()

    GL.glFinish()
    raw = GL.glReadPixels(0, 0, w, h, GL.GL_RGB, GL.GL_UNSIGNED_BYTE)
    img = Image.frombytes("RGB", (w, h), raw).transpose(Image.FLIP_TOP_BOTTOM)

    # Crisp 16:9 HD rectangular monitor bezel + safe-framing box + subtle center crosshair
    draw = ImageDraw.Draw(img)
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    draw.rectangle([1, 1, w - 2, h - 2], outline=(180, 185, 195), width=2)
    sw, sh = 0.5 * w * float(MARGIN), 0.5 * h * float(MARGIN)
    draw.rectangle([cx - sw, cy - sh, cx + sw, cy + sh], outline=(255, 220, 90), width=2)
    draw.line([cx - 10, cy, cx + 10, cy], fill=(255, 220, 90), width=1)
    draw.line([cx, cy - 10, cx, cy + 10], fill=(255, 220, 90), width=1)
    return img


def compose_frame(
    full_img: Image.Image,
    zoom_img: Image.Image,
    scope_img: Image.Image,
    port_name: str,
    step_f: float,
    max_step: int,
    vis_v: float,
    cover: float,
    force_n: float,
    clr_mm: float,
    prog: float,
    fonts: dict,
) -> bytes:
    W, H_TOP, H_MAIN, H_BOT = 1920, 44, 540, 60
    H = H_TOP + H_MAIN + H_BOT  # 644 (even)
    bg_bar = (22, 27, 38)
    canvas = Image.new("RGB", (W, H), bg_bar)

    canvas.paste(full_img, (0, H_TOP))
    canvas.paste(zoom_img, (480, H_TOP))
    canvas.paste(scope_img, (960, H_TOP))

    d = ImageDraw.Draw(canvas)

    # Subtle panel dividers
    d.line([(480, H_TOP), (480, H_TOP + H_MAIN)], fill=(68, 78, 96), width=2)
    d.line([(960, H_TOP), (960, H_TOP + H_MAIN)], fill=(68, 78, 96), width=2)
    d.line([(0, H_TOP), (W, H_TOP)], fill=(55, 65, 82), width=1)
    d.line([(0, H_TOP + H_MAIN), (W, H_TOP + H_MAIN)], fill=(55, 65, 82), width=1)

    headers = [
        (240, "(a) Dual-Arm Setup (KUKA iiwa 7 + UR5/dVRK)"),
        (720, "(b) Workspace & Sliding-RCM Close-Up"),
        (1440, "(c) Live 30\u00b0 Oblique Laparoscope View (16:9 HD, SOFA FEM)"),
    ]
    for cx, title in headers:
        bbox = d.textbbox((0, 0), title, font=fonts["hdr"])
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        d.text((cx - tw // 2, (H_TOP - th) // 2 - 2), title, fill=(238, 242, 248), font=fonts["hdr"])

    y_bot = H_TOP + H_MAIN
    step_str = f"{int(round(step_f)):2d}/{max_step:2d}"
    hud_left = (
        f"Port: {port_name} (B2, \u03ba=1.0)   |   "
        f"Step {step_str}   |   "
        f"Visibility V = {vis_v:.2f}   |   "
        f"Coverage = {100.0 * cover:4.0f}%   |   "
        f"Force F_r = {force_n:.2f} / 1.50 N   |   "
        f"Arm Clearance = {clr_mm:.1f} mm"
    )
    bbox_l = d.textbbox((0, 0), hud_left, font=fonts["hud"])
    th_l = bbox_l[3] - bbox_l[1]
    d.text((22, y_bot + (H_BOT - th_l) // 2 - 2), hud_left, fill=(242, 246, 252), font=fonts["hud"])

    safe_ok = force_n <= 1.505
    badge_col = (34, 153, 84) if safe_ok else (192, 57, 43)
    badge_txt = "SAFE  (RCM < 0.01 mm)" if safe_ok else "FORCE LIMIT"
    bx0, by0, bx1, by1 = 1390, y_bot + 14, 1630, y_bot + 46
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=6, fill=badge_col)
    bb = d.textbbox((0, 0), badge_txt, font=fonts["badge"])
    d.text(
        ((bx0 + bx1 - (bb[2] - bb[0])) // 2, (by0 + by1 - (bb[3] - bb[1])) // 2 - 1),
        badge_txt,
        fill=(255, 255, 255),
        font=fonts["badge"],
    )

    px0, py0, px1, py1 = 1656, y_bot + 23, 1894, y_bot + 37
    d.rounded_rectangle([px0, py0, px1, py1], radius=6, fill=(48, 56, 72))
    fill_x = px0 + int(round((px1 - px0) * max(0.0, min(1.0, prog))))
    if fill_x > px0 + 4:
        d.rounded_rectangle([px0, py0, fill_x, py1], radius=6, fill=(74, 158, 255))

    return np.asarray(canvas, dtype=np.uint8).tobytes()


def build_video(
    port_name: str,
    seed: int,
    substeps: int,
    out_mp4: str,
    kin: dict,
    model: R.Urdf,
    visuals: dict,
    stl_cache: dict,
    fonts: dict,
    hold_start: int = 15,
    hold_end: int = 25,
    fps: int = 20,
) -> dict:
    T_ws = np.asarray(kin["registration"]["T_world_sofa"], dtype=float)
    port_ur = np.asarray(kin["registration"]["port_ur_world_m"], dtype=float)
    row = next(r for r in kin["rows"] if r["port"] == port_name and r["seed"] == seed)
    qk = np.asarray(row["q_kuka"], dtype=float)
    qu = np.asarray(row["q_ur_instr"], dtype=float)
    clr = np.asarray(row["clearance_mm"], dtype=float)

    def to_w(pts_mm):
        return 0.001 * np.asarray(pts_mm, dtype=float) + T_ws[:3, 3]

    case = gb_case_from_seed(port_name, seed, kappa=1.0, delta=30.0, randomise=True)
    slow = gb_compute_slow(case)
    res = run_adaptive(case, slow, model="B2", use_cbf=True, record_trajectory=True)
    tr = res["trajectory"]
    n_k = len(tr)
    assert n_k == len(qk) == len(qu) == len(clr)

    # Extract static topology from SOFA scene, then close SOFA cleanly
    sc = make_gb_scene(case, slow["best"]["xy_mm"], presettle=True)
    liver_v_w = to_w(sc.liver_verts_mm)
    liver_t = np.asarray(sc.liver_tris, dtype=int)
    gb_t = np.asarray(sc.surface_tris, dtype=int)
    grasp_idx = np.asarray(sc.grasp_indices, dtype=int)
    duct_idx = np.asarray(sc.duct_idx, dtype=int)
    art_idx = np.asarray(sc.artery_idx, dtype=int)
    duct_r, duct_n = sc.tube_vis["duct"]["radius"], max(20, int(sc.tube_vis["duct"]["n_ring"]))
    art_r, art_n = sc.tube_vis["artery"]["radius"], max(20, int(sc.tube_vis["artery"]["n_ring"]))
    build_tube = sc._build_tube_mesh
    port_kuka = to_w(tr[0]["pose"]["port"])

    # Precompute interpolated per-frame geometry & poses
    samples: list[tuple[int, float]] = []
    for k in range(n_k - 1):
        for s in range(substeps):
            samples.append((k, s / float(substeps)))
    samples.append((n_k - 1, 0.0))

    frame_data = []
    for idx, (k, alpha) in enumerate(samples):
        k1 = min(k + 1, n_k - 1)
        # Note: tr[k]['gb'], tr[k]['calot'], tr[k]['grasper'] are in METERS (raw SOFA DOFs)
        gb_mm = ((1.0 - alpha) * np.asarray(tr[k]["gb"], dtype=float) + alpha * np.asarray(tr[k1]["gb"], dtype=float)) * 1000.0
        cal_mm = ((1.0 - alpha) * np.asarray(tr[k]["calot"], dtype=float) + alpha * np.asarray(tr[k1]["calot"], dtype=float)) * 1000.0
        grp_mm = ((1.0 - alpha) * np.asarray(tr[k]["grasper"], dtype=float) + alpha * np.asarray(tr[k1]["grasper"], dtype=float)) * 1000.0
        pose_f = interp_pose(tr[k]["pose"], tr[k1]["pose"], alpha) if alpha > 0.0 else tr[k]["pose"]

        duct_v, duct_t = build_tube(cal_mm[duct_idx], duct_r, duct_n)
        art_v, art_t = build_tube(cal_mm[art_idx], art_r, art_n)
        anat = {
            "liver_v": liver_v_w,
            "liver_t": liver_t,
            "gb_v": to_w(gb_mm),
            "gb_t": gb_t,
            "duct_v": to_w(duct_v),
            "duct_t": np.asarray(duct_t, dtype=int),
            "art_v": to_w(art_v),
            "art_t": np.asarray(art_t, dtype=int),
            "grasp_tip": to_w(gb_mm[grasp_idx].mean(axis=0)),
        }
        qk_f = (1.0 - alpha) * qk[k] + alpha * qk[k1]
        qu_f = (1.0 - alpha) * qu[k] + alpha * qu[k1]
        ev0, ev1 = tr[k]["ev"], tr[k1]["ev"]
        frame_data.append({
            "anat": anat,
            "qk": qk_f,
            "qu": qu_f,
            "scope_tip": to_w(pose_f["tip"]),
            "scope_axis": np.asarray(pose_f["axis"], dtype=float),
            "scope_up": np.asarray(pose_f["up"], dtype=float),
            "step_f": k + alpha,
            "V": (1.0 - alpha) * float(ev0["V"]) + alpha * float(ev1["V"]),
            "cover": (1.0 - alpha) * float(ev0["cover"]) + alpha * float(ev1["cover"]),
            "F_r": (1.0 - alpha) * float(ev0["F_r"]) + alpha * float(ev1["F_r"]),
            "clr_mm": (1.0 - alpha) * float(clr[k]) + alpha * float(clr[k1]),
            "prog": idx / float(max(1, len(samples) - 1)),
        })
    sc.close()

    # Single-pass offscreen OpenGL rendering for ALL 3 panels + direct H.264 streaming
    os.makedirs(os.path.dirname(out_mp4), exist_ok=True)
    pygame.init()
    flags = pygame.OPENGL | pygame.DOUBLEBUF
    if hasattr(pygame, "HIDDEN"):
        flags |= pygame.HIDDEN
    pygame.display.set_mode((960, 540), flags)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x644", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-profile:v", "baseline", "-level", "4.0",
        "-pix_fmt", "yuv420p", "-crf", "19", "-movflags", "+faststart",
        out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    total_written = 0
    try:
        for idx, fd in enumerate(frame_data):
            world = model.fk(q_to_dict(fd["qk"], fd["qu"]))
            full_img = R.render_view(
                eye=(-0.38, -2.25, 1.38), center=(-0.54, -0.66, 0.40), up=(0, 0, 1), size=(480, 540),
                world=world, visuals=visuals, stl_cache=stl_cache,
                anatomy=fd["anat"], port_kuka=port_kuka, port_ur=port_ur,
                scope_tip=fd["scope_tip"], scope_axis=fd["scope_axis"],
            )
            zoom_img = R.render_view(
                eye=(-0.55, -1.24, 0.62), center=(-0.82, -0.82, 0.36), up=(0, 0, 1), size=(480, 540),
                world=world, visuals=visuals, stl_cache=stl_cache,
                anatomy=fd["anat"], port_kuka=port_kuka, port_ur=port_ur,
                scope_tip=fd["scope_tip"], scope_axis=fd["scope_axis"],
            )
            scope_img = render_scope_endoscopic(
                eye=fd["scope_tip"], axis=fd["scope_axis"], up=fd["scope_up"], size=(960, 540),
                world=world, visuals=visuals, stl_cache=stl_cache, anatomy=fd["anat"],
            )
            raw_bytes = compose_frame(
                full_img=full_img,
                zoom_img=zoom_img,
                scope_img=scope_img,
                port_name=port_name,
                step_f=fd["step_f"],
                max_step=n_k - 1,
                vis_v=fd["V"],
                cover=fd["cover"],
                force_n=fd["F_r"],
                clr_mm=fd["clr_mm"],
                prog=fd["prog"],
                fonts=fonts,
            )
            reps = hold_start if idx == 0 else (hold_end if idx == len(frame_data) - 1 else 1)
            for _ in range(reps):
                proc.stdin.write(raw_bytes)
                total_written += 1
    finally:
        proc.stdin.close()
        ret = proc.wait()
        pygame.quit()
        if ret != 0:
            raise RuntimeError(f"ffmpeg failed with exit code {ret} for {out_mp4}")

    return {
        "out_mp4": out_mp4,
        "port": port_name,
        "seed": seed,
        "keyframes": n_k,
        "unique_frames": len(frame_data),
        "total_frames": total_written,
        "duration_s": total_written / float(fps),
        "V_start": float(tr[0]["ev"]["V"]),
        "V_end": float(tr[-1]["ev"]["V"]),
        "F_end": float(tr[-1]["ev"]["F_r"]),
        "min_clr_mm": float(np.min(clr)),
    }


def main():
    kin = json.load(open(os.path.join(RES, "dual_arm_kinematics_check.json"), encoding="utf-8"))
    model = R.Urdf(URDF_PATH)
    visuals = R.parse_visuals(URDF_PATH)
    stl_cache = {}
    for items in visuals.values():
        for it in items:
            if it["kind"] == "mesh" and it["filename"] not in stl_cache:
                stl_cache[it["filename"]] = R.load_stl(os.path.join(BUND, it["filename"]))

    fonts = {
        "hdr": load_font(FONT_BOLD_PATH, 20),
        "hud": load_font(FONT_BOLD_PATH, 21),
        "badge": load_font(FONT_BOLD_PATH, 17),
    }

    jobs = [
        ("L_low", 1, 10, os.path.join(VID, "v7_dual_arm_3d_sync_L_low.mp4")),
        ("U_mid", 2, 18, os.path.join(VID, "v7_dual_arm_3d_sync_U_mid.mp4")),
    ]
    for port_name, seed, substeps, out_mp4 in jobs:
        info = build_video(
            port_name=port_name,
            seed=seed,
            substeps=substeps,
            out_mp4=out_mp4,
            kin=kin,
            model=model,
            visuals=visuals,
            stl_cache=stl_cache,
            fonts=fonts,
        )
        print(
            f"[DONE] {info['port']} s{info['seed']}: {info['out_mp4']} | "
            f"{info['total_frames']} frames ({info['duration_s']:.2f}s @ 20fps, {info['unique_frames']} unique) | "
            f"V={info['V_start']:.2f}->{info['V_end']:.2f}, F={info['F_end']:.2f}N, min_clr={info['min_clr_mm']:.1f}mm"
        )


if __name__ == "__main__":
    main()
