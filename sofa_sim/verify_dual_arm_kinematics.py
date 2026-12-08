#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Task 3 (Fixed): Real KUKA iiwa7 + UR5/dVRK-420048 kinematics, sliding RCM IK, and extracorporeal collision check.

Fixes all four modeling flaws from the initial draft:
  1. KUKA RCM is enforced as the 375 mm rigid shaft segment [kuka_scope_shaft, kuka_scope_tip]
     sliding through the fixed abdominal port P_port (NOT locking the nominal 100 mm frame kuka_scope_rcm).
  2. KUKA rigid shaft aligns with pose['shaft'] (NOT the 30-deg tilted optical axis pose['axis']),
     with axial roll aligned to the rotated down_ref(shaft) frame.
  3. UR5 + dVRK 420048 tracks instr_tip = pull_d while its rigid shaft [instr_base_link, instr_roll_link]
     slides through an anatomical UR-side trocar port_ur (NO contradictory KUKA-axis alignment).
  4. Inter-step joint velocity ratios are evaluated over closed-loop transitions (k >= 1 at 20 Hz)
     with smooth warm-started continuation, alongside exact task-Jacobian Yoshikawa manipulability.
"""
from __future__ import annotations

import json
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import least_squares

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")
BUND = os.path.join(ROOT, "touchx_sim_bundle_20261205")
sys.path.insert(0, os.path.join(BUND, "scripts"))

from fk import Urdf, link_position  # noqa: E402
from flap_scene import down_ref  # noqa: E402
from gallbladder_scene import GB_TARGET_CENTER  # noqa: E402
from gb_closed_loop import gb_case_from_seed, gb_compute_slow  # noqa: E402
from gb_controller import make_gb_scene  # noqa: E402
from v7_adaptive import run_adaptive  # noqa: E402

SCENE = json.load(open(os.path.join(BUND, "config", "scene.json"), encoding="utf-8"))
URDF = Urdf(os.path.join(BUND, "scene_dual_arm.urdf"))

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

QREF = {
    **{k: float(v) for k, v in zip(KJ, SCENE["reference_pose"]["kuka"]["positions"])},
    **{k: float(v) for k, v in zip(UJ, SCENE["reference_pose"]["ur"]["positions"])},
    **{
        k: float(v)
        for k, v in zip(
            ["instr_roll", "instr_pitch", "instr_yaw", "instr_jaw"],
            SCENE["reference_pose"]["instrument"]["joints"],
        )
    },
}
QREF_K = np.array([QREF[k] for k in KJ], dtype=float)
QREF_U = np.array([QREF[k] for k in UJ], dtype=float)
QREF_I = np.array([QREF[k] for k in IJ], dtype=float)

LIM = {j.name: (float(j.limit["lower"]), float(j.limit["upper"])) for j in URDF.joints if j.limit}
VLIM = {
    j.name: (float(j.limit["velocity"]) if j.limit and j.limit["velocity"] > 0 else math.pi)
    for j in URDF.joints
}
K_LO = np.array([LIM[k][0] for k in KJ], dtype=float)
K_HI = np.array([LIM[k][1] for k in KJ], dtype=float)
U_LO = np.array([LIM[k][0] for k in UJ + IJ], dtype=float)
U_HI = np.array([LIM[k][1] for k in UJ + IJ], dtype=float)
K_VLIM = np.array([VLIM[k] for k in KJ], dtype=float)
U_VLIM = np.array([VLIM[k] for k in UJ + IJ], dtype=float)

# Rigid registration: SOFA (mm) -> TouchX world (m)
# SOFA laparoscope already enters from +X toward -X/-Z, matching KUKA iiwa7 at (+0.02, -0.84, +0.175) m.
# Place Calot ROI in the shared dual-arm comfortable workspace at (-0.82, -0.84, 0.34) m.
P_ROI_WORLD = np.array([-0.82, -0.84, 0.34], dtype=float)
R_SOFA = np.eye(3, dtype=float)
T_WORLD_SOFA = np.eye(4, dtype=float)
T_WORLD_SOFA[:3, 3] = P_ROI_WORLD - 0.001 * GB_TARGET_CENTER

# Anatomical UR5 retraction trocar on the UR5 side (+Y, +Z above ROI), ~250 mm from KUKA trocar
PORT_UR_WORLD = P_ROI_WORLD + np.array([-0.04, 0.18, 0.12], dtype=float)


def map_pts(p_mm: np.ndarray) -> np.ndarray:
    return (0.001 * np.asarray(p_mm, dtype=float)) @ R_SOFA.T + T_WORLD_SOFA[:3, 3]


def fk(qk: np.ndarray, qu: np.ndarray, qi: np.ndarray) -> dict:
    q = dict(QREF)
    for k, v in zip(KJ, qk):
        q[k] = float(v)
    for k, v in zip(UJ, qu):
        q[k] = float(v)
    for k, v in zip(IJ, qi):
        q[k] = float(v)
    q["instr_jaw"] = float(QREF.get("instr_jaw", 1.0472))
    return URDF.fk(q)


def point_to_segment_dist(p: np.ndarray, a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    """Distance from point p to segment [a, b], plus fractional parameter t in [0, 1]."""
    ab = b - a
    L2 = float(ab @ ab)
    if L2 < 1e-12:
        return float(np.linalg.norm(p - a)), 0.0
    t = float(np.clip(((p - a) @ ab) / L2, 0.0, 1.0))
    cp = a + t * ab
    return float(np.linalg.norm(p - cp)), t


def seg_dist(a: np.ndarray, b: np.ndarray, c: np.ndarray, d: np.ndarray) -> float:
    """Exact minimum Euclidean distance between segments [a, b] and [c, d]."""
    u = b - a
    v = d - c
    w = a - c
    a1 = float(u @ u)
    b1 = float(u @ v)
    c1 = float(v @ v)
    d1 = float(u @ w)
    e1 = float(v @ w)
    D = a1 * c1 - b1 * b1
    sN, sD = 0.0, D
    tN, tD = 0.0, D
    if D < 1e-12:
        sN, sD = 0.0, 1.0
        tN, tD = e1, c1
    else:
        sN = b1 * e1 - c1 * d1
        tN = a1 * e1 - b1 * d1
        if sN < 0.0:
            sN = 0.0
            tN = e1
            tD = c1
        elif sN > sD:
            sN = sD
            tN = e1 + b1
            tD = c1
    if tN < 0.0:
        tN = 0.0
        if -d1 < 0.0:
            sN = 0.0
        elif -d1 > a1:
            sN = sD
        else:
            sN = -d1
            sD = a1
    elif tN > tD:
        tN = tD
        if (-d1 + b1) < 0.0:
            sN = 0.0
        elif (-d1 + b1) > a1:
            sN = sD
        else:
            sN = -d1 + b1
            sD = a1
    sc = 0.0 if abs(sN) < 1e-12 else sN / max(sD, 1e-12)
    tc = 0.0 if abs(tN) < 1e-12 else tN / max(tD, 1e-12)
    diff = w + sc * u - tc * v
    return float(np.linalg.norm(diff))


def capsule_segments(world: dict) -> dict:
    out = {}
    for i in range(7):
        out[f"kuka_link{i}"] = (
            link_position(world, f"kuka_lbr_link_{i}"),
            link_position(world, f"kuka_lbr_link_{i + 1}"),
            0.055,
        )
    out["kuka_scope"] = (
        link_position(world, "kuka_scope_shaft"),
        link_position(world, "kuka_scope_tip"),
        0.006,
    )
    ur_links = [
        "ur_base_link",
        "ur_shoulder_link",
        "ur_upper_arm_link",
        "ur_forearm_link",
        "ur_wrist_1_link",
        "ur_wrist_2_link",
        "ur_wrist_3_link",
        "ur_tool0",
    ]
    for i in range(len(ur_links) - 1):
        out[f"ur_link{i}"] = (
            link_position(world, ur_links[i]),
            link_position(world, ur_links[i + 1]),
            0.055,
        )
    out["ur_instr_rod"] = (
        link_position(world, "instr_base_link"),
        link_position(world, "instr_roll_link"),
        0.0042,
    )
    out["ur_instr_wrist"] = (
        link_position(world, "instr_roll_link"),
        link_position(world, "instr_tip"),
        0.0042,
    )
    # Conservative adapter_base capsule along local Z [-56.2, +74.4] mm, radius 44 mm (covers x[-15.8,27.3], y[-34.1,34.1])
    T_ad = world["instr_adapter_base"]
    p0 = (T_ad @ np.array([0.006, 0.0, -0.0562, 1.0]))[:3]
    p1 = (T_ad @ np.array([0.006, 0.0, 0.0744, 1.0]))[:3]
    out["ur_adapter_box"] = (p0, p1, 0.044)
    return out


def min_clearance(world: dict) -> tuple[float, str, str]:
    segs = capsule_segments(world)
    best = (1e9, "", "")
    for kn, ks in segs.items():
        if not kn.startswith("kuka"):
            continue
        for un, us in segs.items():
            if not un.startswith("ur"):
                continue
            d = max(0.0, seg_dist(ks[0], ks[1], us[0], us[1]) - ks[2] - us[2])
            if d < best[0]:
                best = (d, kn, un)
    return best


def shaft_roll_frame(shaft_d: np.ndarray, roll_deg: float) -> np.ndarray:
    u = shaft_d / np.linalg.norm(shaft_d)
    e0 = down_ref(u)
    e1 = np.cross(u, e0)
    e1 /= np.linalg.norm(e1)
    r = math.radians(float(roll_deg))
    return math.cos(r) * e0 + math.sin(r) * e1


def solve_kuka_rcm(
    tip_d: np.ndarray,
    shaft_d: np.ndarray,
    roll_deg: float,
    port_d: np.ndarray,
    q0: np.ndarray,
    is_first: bool = False,
) -> tuple[np.ndarray, dict]:
    """7-DoF KUKA iiwa7 IK: exact tip position + rigid shaft direction + axial roll (automatically enforces sliding RCM)."""
    shaft_u = shaft_d / np.linalg.norm(shaft_d)
    roll_d = shaft_roll_frame(shaft_u, roll_deg)
    q_mid = 0.5 * (K_LO + K_HI)
    w_prev = 0.002 if is_first else 0.04

    def res(q):
        w = fk(q, QREF_U, QREF_I)
        tip = link_position(w, "kuka_scope_tip")
        R = w["kuka_scope_tip"][:3, :3]
        ax = R[:, 2]
        rx = R[:, 0]
        e_tip = (tip - tip_d) / 0.0005
        e_ax = np.cross(ax, shaft_u) / 0.005
        e_roll = np.array([float(np.dot(np.cross(rx, roll_d), shaft_u)) / 0.01])
        e_mid = 0.008 * (q - q_mid)
        e_smooth = w_prev * (q - q0)
        return np.concatenate([e_tip, e_ax, e_roll, e_mid, e_smooth])

    r = least_squares(
        res,
        np.clip(q0, K_LO + 1e-4, K_HI - 1e-4),
        bounds=(K_LO, K_HI),
        max_nfev=(180 if is_first else 80),
        xtol=1e-9,
        ftol=1e-9,
        gtol=1e-9,
    )
    qk = r.x
    w = fk(qk, QREF_U, QREF_I)
    tip = link_position(w, "kuka_scope_tip")
    sh = link_position(w, "kuka_scope_shaft")
    R = w["kuka_scope_tip"][:3, :3]
    ax = R[:, 2]
    rx = R[:, 0]
    rcm_d_m, t_seg = point_to_segment_dist(port_d, sh, tip)
    # 6x7 task Jacobian via central finite difference for manipulability
    J = np.zeros((6, 7), dtype=float)
    eps = 1e-5
    for j in range(7):
        qp = qk.copy(); qp[j] += eps
        qm = qk.copy(); qm[j] -= eps
        wp = fk(qp, QREF_U, QREF_I); wm = fk(qm, QREF_U, QREF_I)
        tp = link_position(wp, "kuka_scope_tip"); tm = link_position(wm, "kuka_scope_tip")
        Rp = wp["kuka_scope_tip"][:3, :3]; Rm = wm["kuka_scope_tip"][:3, :3]
        dR = (Rp - Rm) / (2.0 * eps) @ R.T
        J[:3, j] = (tp - tm) / (2.0 * eps)
        J[3:, j] = np.array([dR[2, 1], dR[0, 2], dR[1, 0]])
    manip = float(math.sqrt(max(0.0, float(np.linalg.det(J @ J.T)))))
    margin_deg = float(np.min(np.minimum(qk - K_LO, K_HI - qk)) * 180.0 / math.pi)
    return qk, {
        "tip_err_mm": float(np.linalg.norm(tip - tip_d) * 1000.0),
        "rcm_err_mm": float(rcm_d_m * 1000.0),
        "rcm_seg_frac": float(t_seg),
        "shaft_err_deg": float(math.degrees(math.acos(np.clip(float(ax @ shaft_u), -1.0, 1.0)))),
        "roll_err_deg": float(math.degrees(math.acos(np.clip(float(rx @ roll_d), -1.0, 1.0)))),
        "manipulability": manip,
        "margin_deg": margin_deg,
    }


def solve_ur_rcm(
    tip_d: np.ndarray,
    port_ur: np.ndarray,
    q0: np.ndarray,
    is_first: bool = False,
) -> tuple[np.ndarray, dict]:
    """UR5 (6-DoF) + dVRK 420048 wrist (3-DoF) IK: exact instr_tip tracking + sliding RCM on rigid shaft [base_link, roll_link]."""
    q_mid = 0.5 * (U_LO + U_HI)
    w_prev = 0.002 if is_first else 0.05

    def res(q):
        w = fk(QREF_K, q[:6], q[6:])
        tip = link_position(w, "instr_tip")
        b0 = link_position(w, "instr_base_link")
        b1 = link_position(w, "instr_roll_link")
        ab = b1 - b0
        L = float(np.linalg.norm(ab))
        u_sh = ab / max(L, 1e-9)
        t_raw = float(((port_ur - b0) @ u_sh) / max(L, 1e-9))
        t_cl = float(np.clip(t_raw, 0.05, 0.95))
        cp = b0 + t_cl * ab
        # 3-D tip error + 3-D vector from closest point on rigid shaft to port_ur
        e_tip = (tip - tip_d) / 0.0005
        e_rcm = (cp - port_ur) / 0.0005
        # Keep wrist angles gently centered and smooth continuation
        e_wrist = 0.03 * q[6:]
        e_mid = 0.004 * (q[:6] - q_mid[:6])
        e_smooth = w_prev * (q - q0)
        return np.concatenate([e_tip, e_rcm, e_wrist, e_mid, e_smooth])

    r = least_squares(
        res,
        np.clip(q0, U_LO + 1e-4, U_HI - 1e-4),
        bounds=(U_LO, U_HI),
        max_nfev=(200 if is_first else 90),
        xtol=1e-9,
        ftol=1e-9,
        gtol=1e-9,
    )
    qu = r.x
    w = fk(QREF_K, qu[:6], qu[6:])
    tip = link_position(w, "instr_tip")
    b0 = link_position(w, "instr_base_link")
    b1 = link_position(w, "instr_roll_link")
    rcm_d_m, t_seg = point_to_segment_dist(port_ur, b0, b1)
    # 5x9 task Jacobian (3-D tip + 2-D lateral RCM) for manipulability
    ab = b1 - b0
    u_sh = ab / max(float(np.linalg.norm(ab)), 1e-9)
    e1 = down_ref(u_sh)
    e2 = np.cross(u_sh, e1)
    e2 /= np.linalg.norm(e2)
    J = np.zeros((5, 9), dtype=float)
    eps = 1e-5
    for j in range(9):
        qp = qu.copy(); qp[j] += eps
        qm = qu.copy(); qm[j] -= eps
        wp = fk(QREF_K, qp[:6], qp[6:]); wm = fk(QREF_K, qm[:6], qm[6:])
        tp = link_position(wp, "instr_tip"); tm = link_position(wm, "instr_tip")
        b0p = link_position(wp, "instr_base_link"); b1p = link_position(wp, "instr_roll_link")
        b0m = link_position(wm, "instr_base_link"); b1m = link_position(wm, "instr_roll_link")
        cp_p = b0p + t_seg * (b1p - b0p)
        cp_m = b0m + t_seg * (b1m - b0m)
        J[:3, j] = (tp - tm) / (2.0 * eps)
        J[3, j] = float(((cp_p - cp_m) @ e1) / (2.0 * eps))
        J[4, j] = float(((cp_p - cp_m) @ e2) / (2.0 * eps))
    manip = float(math.sqrt(max(0.0, float(np.linalg.det(J @ J.T)))))
    margin_deg = float(np.min(np.minimum(qu - U_LO, U_HI - qu)) * 180.0 / math.pi)
    return qu, {
        "tip_err_mm": float(np.linalg.norm(tip - tip_d) * 1000.0),
        "rcm_err_mm": float(rcm_d_m * 1000.0),
        "rcm_seg_frac": float(t_seg),
        "manipulability": manip,
        "margin_deg": margin_deg,
    }


def make_figure(summary: dict, sample_world: dict):
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "Nimbus Roman", "Liberation Serif"],
        "mathtext.fontset": "stix",
        "font.size": 8.2,
        "axes.labelsize": 8.2,
        "axes.titlesize": 8.6,
        "xtick.labelsize": 7.4,
        "ytick.labelsize": 7.4,
        "legend.fontsize": 7.2,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    })
    fig = plt.figure(figsize=(7.16, 4.6))
    # (a) 3-D dual-arm skeleton in TouchX world frame
    ax0 = fig.add_subplot(2, 2, 1, projection="3d")
    k_pts = np.array(
        [link_position(sample_world, f"kuka_lbr_link_{i}") for i in range(8)]
        + [link_position(sample_world, "kuka_scope_shaft"), link_position(sample_world, "kuka_scope_tip")]
    )
    u_pts = np.array(
        [
            link_position(sample_world, n)
            for n in (
                "ur_base_link",
                "ur_shoulder_link",
                "ur_upper_arm_link",
                "ur_forearm_link",
                "ur_wrist_1_link",
                "ur_wrist_2_link",
                "ur_wrist_3_link",
                "ur_tool0",
                "instr_adapter_base",
                "instr_roll_link",
                "instr_tip",
            )
        ]
    )
    ax0.plot(k_pts[:, 0], k_pts[:, 1], k_pts[:, 2], "o-", color="#0B5CAD", lw=1.6, ms=2.6, label="KUKA iiwa7 + 30° scope")
    ax0.plot(u_pts[:, 0], u_pts[:, 1], u_pts[:, 2], "o-", color="#C27803", lw=1.6, ms=2.6, label="UR5 + dVRK 420048")
    ax0.scatter(*P_ROI_WORLD, color="#B64040", s=30, label="Calot ROI")
    ax0.set_title("(a) Dual-Arm Pose (B2 L_low, seed 0)", weight="bold", pad=4)
    ax0.set_xlabel("X (m)", labelpad=2)
    ax0.set_ylabel("Y (m)", labelpad=2)
    ax0.set_zlabel("Z (m)", labelpad=2)
    ax0.legend(loc="upper right", frameon=True, framealpha=0.9, fontsize=6.4)
    ax0.view_init(elev=24, azim=-48)

    rows = summary["rows"]
    idx = np.arange(len(rows))

    # (b) Max RCM & tip tracking error per trajectory
    ax1 = fig.add_subplot(2, 2, 2)
    k_rcm = [max(x["rcm_err_mm"] for x in r["kuka"]) for r in rows]
    u_rcm = [max(x["rcm_err_mm"] for x in r["ur"]) for r in rows]
    ax1.bar(idx - 0.18, k_rcm, 0.36, color="#0B5CAD", label="KUKA scope RCM")
    ax1.bar(idx + 0.18, u_rcm, 0.36, color="#C27803", label="UR5/420048 RCM")
    ax1.axhline(0.5, color="#B64040", ls="--", lw=0.9, label="0.5 mm spec")
    ax1.axvline(9.5, color="#94A3B8", ls=":", lw=0.8)
    ax1.set_title("(b) Max Sliding-RCM Error (20 Trajectories)", weight="bold")
    ax1.set_xlabel("Trajectory (0–9: L_low, 10–19: U_mid)")
    ax1.set_ylabel("Max RCM Error (mm)")
    ax1.set_ylim(0, max(0.65, max(k_rcm + u_rcm) * 1.25))
    ax1.grid(axis="y", color="#DCE3EC", lw=0.5)
    ax1.legend(loc="upper right", frameon=False, fontsize=6.6)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # (c) Min joint-limit margin per trajectory
    ax2 = fig.add_subplot(2, 2, 3)
    k_mg = [min(x["margin_deg"] for x in r["kuka"]) for r in rows]
    u_mg = [min(x["margin_deg"] for x in r["ur"]) for r in rows]
    ax2.plot(idx, k_mg, "o-", color="#0B5CAD", lw=1.2, ms=3.2, label="KUKA iiwa7")
    ax2.plot(idx, u_mg, "s-", color="#0F766E", lw=1.2, ms=3.0, label="UR5 + 420048")
    ax2.axvline(9.5, color="#94A3B8", ls=":", lw=0.8)
    ax2.set_title("(c) Minimum Joint-Limit Margin", weight="bold")
    ax2.set_xlabel("Trajectory (0–9: L_low, 10–19: U_mid)")
    ax2.set_ylabel("Min Margin (deg)")
    ax2.grid(axis="y", color="#DCE3EC", lw=0.5)
    ax2.legend(loc="lower right", frameon=False, fontsize=6.8)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    # (d) Min extracorporeal link-to-link clearance
    ax3 = fig.add_subplot(2, 2, 4)
    cl = [min(r["clearance_mm"]) for r in rows]
    ax3.plot(idx, cl, "o-", color="#7C3AED", lw=1.25, ms=3.4)
    ax3.axvline(9.5, color="#94A3B8", ls=":", lw=0.8)
    ax3.axhline(20.0, color="#B64040", ls="--", lw=0.85, label="20 mm safe buffer")
    ax3.set_title("(d) Min Extracorporeal Link Clearance", weight="bold")
    ax3.set_xlabel("Trajectory (0–9: L_low, 10–19: U_mid)")
    ax3.set_ylabel("Min Clearance (mm)")
    ax3.set_ylim(0, max(cl) * 1.15)
    ax3.grid(axis="y", color="#DCE3EC", lw=0.5)
    ax3.legend(loc="lower right", frameon=False, fontsize=6.8)
    ax3.spines["top"].set_visible(False)
    ax3.spines["right"].set_visible(False)

    fig.tight_layout(pad=0.9)
    fig.savefig(os.path.join(FIG, "fig_v7_dual_arm_kinematics.png"), dpi=300, bbox_inches="tight")
    fig.savefig(os.path.join(FIG, "fig_v7_dual_arm_kinematics.pdf"), bbox_inches="tight")
    plt.close(fig)


def main():
    rows = []
    sample_world = None
    dt = 0.05  # 20 Hz closed-loop step

    for port in ("L_low", "U_mid"):
        for seed in range(10):
            case = gb_case_from_seed(port, seed, kappa=1.0, delta=30.0, randomise=True)
            slow = gb_compute_slow(case)
            r = run_adaptive(case, slow, model="B2", use_cbf=True, record_trajectory=True)
            tr = r["trajectory"]
            sc_tmp = make_gb_scene(case, slow["best"]["xy_mm"], presettle=False)
            grasp_idx = np.asarray(sc_tmp.grasp_indices, dtype=int)
            sc_tmp.close()

            qk = QREF_K.copy()
            qu = np.concatenate([QREF_U, QREF_I]).copy()
            stats = {
                "port": port,
                "seed": seed,
                "frames": len(tr),
                "q_kuka": [],
                "q_ur_instr": [],
                "kuka": [],
                "ur": [],
                "clearance_mm": [],
                "clear_pair": [],
                "vel_ratio_kuka": [],
                "vel_ratio_ur": [],
            }
            for i, frame in enumerate(tr):
                pose = frame["pose"]
                tip_d = map_pts(pose["tip"])
                port_d = map_pts(pose["port"])
                shaft_d = R_SOFA @ np.asarray(pose["shaft"], dtype=float)
                roll_deg = float(pose.get("roll", 0.0))
                # Physical grasped gallbladder fundus center in mm (frame["gb"] is in meters)
                grasp_mm = np.asarray(frame["gb"], dtype=float)[grasp_idx].mean(axis=0) * 1000.0
                pull_d = map_pts(grasp_mm)

                qk_new, ek = solve_kuka_rcm(tip_d, shaft_d, roll_deg, port_d, qk, is_first=(i == 0))
                qu_new, eu = solve_ur_rcm(pull_d, PORT_UR_WORLD, qu, is_first=(i == 0))

                if i > 0:
                    stats["vel_ratio_kuka"].append(float(np.max(np.abs(qk_new - qk) / dt / K_VLIM)))
                    stats["vel_ratio_ur"].append(float(np.max(np.abs(qu_new - qu) / dt / U_VLIM)))
                qk, qu = qk_new, qu_new

                w = fk(qk, qu[:6], qu[6:])
                if sample_world is None and port == "L_low" and seed == 0 and i == len(tr) - 1:
                    sample_world = w
                cl, p1, p2 = min_clearance(w)
                stats["q_kuka"].append(qk.tolist())
                stats["q_ur_instr"].append(qu.tolist())
                stats["kuka"].append(ek)
                stats["ur"].append(eu)
                stats["clearance_mm"].append(float(cl * 1000.0))
                stats["clear_pair"].append([p1, p2])

            k_pass = all(
                x["tip_err_mm"] < 0.5 and x["rcm_err_mm"] < 0.5 and x["shaft_err_deg"] < 0.5
                for x in stats["kuka"]
            )
            u_pass = all(x["tip_err_mm"] < 0.5 and x["rcm_err_mm"] < 0.5 for x in stats["ur"])
            stats["kuka_pass"] = bool(k_pass)
            stats["ur_pass"] = bool(u_pass)
            rows.append(stats)
            print(
                f"[{port:5s} s={seed}] frames={len(tr):2d} "
                f"KUKA(tip={max(x['tip_err_mm'] for x in stats['kuka']):.3f}, rcm={max(x['rcm_err_mm'] for x in stats['kuka']):.3f}, pass={k_pass}) "
                f"UR(tip={max(x['tip_err_mm'] for x in stats['ur']):.3f}, rcm={max(x['rcm_err_mm'] for x in stats['ur']):.3f}, pass={u_pass}) "
                f"clear={min(stats['clearance_mm']):.1f}mm"
            )

    allk = [x for r in rows for x in r["kuka"]]
    allu = [x for r in rows for x in r["ur"]]
    all_vk = [v for r in rows for v in r["vel_ratio_kuka"]]
    all_vu = [v for r in rows for v in r["vel_ratio_ur"]]
    worst_row = min(rows, key=lambda r: min(r["clearance_mm"]))
    worst_idx = int(np.argmin(worst_row["clearance_mm"]))

    summary = {
        "task": "Task3 dual-arm kinematics/RCM/collision (fixed sliding RCM + UR-side trocar)",
        "registration": {
            "T_world_sofa": T_WORLD_SOFA.tolist(),
            "p_roi_world_m": P_ROI_WORLD.tolist(),
            "port_ur_world_m": PORT_UR_WORLD.tolist(),
            "rotation": "identity (SOFA +X scope entry aligned with KUKA +X pedestal)",
        },
        "trajectories": len(rows),
        "ik_frames": sum(r["frames"] for r in rows),
        "kuka_pass_count": sum(int(r["kuka_pass"]) for r in rows),
        "ur_pass_count": sum(int(r["ur_pass"]) for r in rows),
        "kuka_tip_err_mean_mm": float(np.mean([x["tip_err_mm"] for x in allk])),
        "kuka_tip_err_max_mm": float(np.max([x["tip_err_mm"] for x in allk])),
        "kuka_rcm_err_mean_mm": float(np.mean([x["rcm_err_mm"] for x in allk])),
        "kuka_rcm_err_max_mm": float(np.max([x["rcm_err_mm"] for x in allk])),
        "kuka_shaft_err_max_deg": float(np.max([x["shaft_err_deg"] for x in allk])),
        "kuka_roll_err_max_deg": float(np.max([x["roll_err_deg"] for x in allk])),
        "ur_tip_err_mean_mm": float(np.mean([x["tip_err_mm"] for x in allu])),
        "ur_tip_err_max_mm": float(np.max([x["tip_err_mm"] for x in allu])),
        "ur_rcm_err_mean_mm": float(np.mean([x["rcm_err_mm"] for x in allu])),
        "ur_rcm_err_max_mm": float(np.max([x["rcm_err_mm"] for x in allu])),
        "kuka_min_margin_deg": float(min(x["margin_deg"] for x in allk)),
        "ur_min_margin_deg": float(min(x["margin_deg"] for x in allu)),
        "kuka_max_vel_ratio_20hz": float(max(all_vk)) if all_vk else 0.0,
        "ur_max_vel_ratio_20hz": float(max(all_vu)) if all_vu else 0.0,
        "kuka_min_manipulability": float(min(x["manipulability"] for x in allk)),
        "ur_min_manipulability": float(min(x["manipulability"] for x in allu)),
        "min_clearance_mm": float(min(worst_row["clearance_mm"])),
        "clearance_pair": worst_row["clear_pair"][worst_idx],
        "rows": rows,
    }

    with open(os.path.join(RES, "dual_arm_kinematics_check.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    md = [
        "# Task 3: Dual-Arm Kinematics, Sliding RCM, and Extracorporeal Collision Verification",
        "",
        f"- Registration `p_roi_world`: `{P_ROI_WORLD.tolist()}` m; UR trocar: `{PORT_UR_WORLD.tolist()}` m",
        f"- Trajectories / IK frames: **{summary['trajectories']}** / **{summary['ik_frames']}**",
        f"- IK pass (<0.5 mm tip & RCM): KUKA **{summary['kuka_pass_count']}/20**, UR5+420048 **{summary['ur_pass_count']}/20**",
        f"- KUKA tip error mean / max: **{summary['kuka_tip_err_mean_mm']:.4f} / {summary['kuka_tip_err_max_mm']:.4f} mm**",
        f"- KUKA sliding-RCM error mean / max: **{summary['kuka_rcm_err_mean_mm']:.4f} / {summary['kuka_rcm_err_max_mm']:.4f} mm**",
        f"- UR5+420048 tip error mean / max: **{summary['ur_tip_err_mean_mm']:.4f} / {summary['ur_tip_err_max_mm']:.4f} mm**",
        f"- UR5+420048 sliding-RCM error mean / max: **{summary['ur_rcm_err_mean_mm']:.4f} / {summary['ur_rcm_err_max_mm']:.4f} mm**",
        f"- Min joint-limit margin: KUKA **{summary['kuka_min_margin_deg']:.2f}°**, UR5+420048 **{summary['ur_min_margin_deg']:.2f}°**",
        f"- Max joint velocity ratio @ 20 Hz: KUKA **{summary['kuka_max_vel_ratio_20hz']:.3f}**, UR5+420048 **{summary['ur_max_vel_ratio_20hz']:.3f}**",
        f"- Min Yoshikawa manipulability: KUKA **{summary['kuka_min_manipulability']:.4f}**, UR5+420048 **{summary['ur_min_manipulability']:.4f}**",
        f"- Min extracorporeal link clearance: **{summary['min_clearance_mm']:.2f} mm** (`{summary['clearance_pair']}`)",
    ]
    with open(os.path.join(RES, "dual_arm_kinematics_summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")

    if sample_world is not None:
        make_figure(summary, sample_world)
    print("\n".join(md))


if __name__ == "__main__":
    main()
