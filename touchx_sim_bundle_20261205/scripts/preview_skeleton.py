#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""画一张参考位姿的骨架图（不需要任何仿真器）。

    python3 scripts/preview_skeleton.py  # -> docs/scene_reference_pose.png

只画运动学骨架 + 内镜/器械轴线，用来看相对位置和尺寸，不是渲染图。
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

# 图里有中文；换台机器如果没有 Noto Sans CJK，matplotlib 会自动退回西文字体
plt.rcParams["font.sans-serif"] = [
    "Noto Sans CJK SC", "Noto Sans CJK TC", "Noto Sans CJK JP",
    "WenQuanYi Zen Hei", "Microsoft YaHei", "SimHei", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from check_scene import reference_q  # noqa: E402
from fk import Urdf  # noqa: E402

KUKA_CHAIN = ["kuka_lbr_link_0"] + [f"kuka_lbr_link_{i}" for i in range(1, 8)] + ["kuka_lbr_link_ee"]
UR_CHAIN = ["ur_base_link", "ur_shoulder_link", "ur_upper_arm_link", "ur_forearm_link",
            "ur_wrist_1_link", "ur_wrist_2_link", "ur_wrist_3_link", "ur_tool0"]

C_KUKA, C_UR, C_SCOPE, C_INSTR = "#2b6cb0", "#dd6b20", "#e53e3e", "#2f855a"


def points(W, names):
    return np.array([W[n][:3, 3] for n in names])


def draw3d(ax, W):
    k = points(W, KUKA_CHAIN)
    u = points(W, UR_CHAIN)
    ax.plot(k[:, 0], k[:, 1], k[:, 2], "-o", color=C_KUKA, lw=2.2, ms=3, label="KUKA iiwa7")
    ax.plot(u[:, 0], u[:, 1], u[:, 2], "-o", color=C_UR, lw=2.2, ms=3, label="UR5")

    ee = W["kuka_lbr_link_ee"][:3, 3]
    tip = W["kuka_scope_tip"][:3, 3]
    rcm = W["kuka_scope_rcm"][:3, 3]
    ax.plot(*np.array([ee, tip]).T, color=C_SCOPE, lw=4, label="内镜杆")
    ax.plot(*rcm, "o", color=C_SCOPE, ms=8, mfc="none", mew=1.6)
    ax.plot(*tip, "o", color=C_SCOPE, ms=5)

    t0 = W["ur_tool0"][:3, 3]
    itip = W["instr_tip"][:3, 3]
    ax.plot(*np.array([t0, itip]).T, color=C_INSTR, lw=3, label="420048 器械")
    ax.plot(*itip, "o", color=C_INSTR, ms=5)

    ax.set_xlabel("X [m]")
    ax.set_ylabel("Y [m]")
    ax.set_zlabel("Z [m]")
    ax.set_xlim(-1.35, 0.45)
    ax.set_ylim(-1.25, 0.25)
    ax.set_zlim(-0.05, 1.45)
    ax.set_box_aspect([1, 1, 0.95])
    ax.view_init(elev=24, azim=-58)
    ax.grid(True, alpha=0.25)
    ax.legend(loc="upper left", fontsize=7, framealpha=0.9)


def draw_plane(ax, W, ix, iy, labels, title):
    k = points(W, KUKA_CHAIN)
    u = points(W, UR_CHAIN)
    ax.plot(k[:, ix], k[:, iy], "-o", color=C_KUKA, lw=2.2, ms=3)
    ax.plot(u[:, ix], u[:, iy], "-o", color=C_UR, lw=2.2, ms=3)

    ee = W["kuka_lbr_link_ee"][:3, 3]
    tip = W["kuka_scope_tip"][:3, 3]
    rcm = W["kuka_scope_rcm"][:3, 3]
    ax.plot([ee[ix], tip[ix]], [ee[iy], tip[iy]], color=C_SCOPE, lw=4)
    ax.plot(rcm[ix], rcm[iy], "o", color=C_SCOPE, ms=8, mfc="none", mew=1.6)
    ax.plot(tip[ix], tip[iy], "o", color=C_SCOPE, ms=5)

    t0 = W["ur_tool0"][:3, 3]
    itip = W["instr_tip"][:3, 3]
    ax.plot([t0[ix], itip[ix]], [t0[iy], itip[iy]], color=C_INSTR, lw=3)
    ax.plot(itip[ix], itip[iy], "o", color=C_INSTR, ms=5)

    # 关键点标注
    for p, name, color, dy in [
        (W["kuka_lbr_link_0"][:3, 3], "KUKA base", C_KUKA, 8),
        (W["ur_base_link"][:3, 3], "UR5 base", C_UR, -14),
        (tip, "内镜尖", C_SCOPE, 8),
        (itip, "器械钳尖", C_INSTR, -14),
    ]:
        ax.annotate(name, (p[ix], p[iy]), textcoords="offset points", xytext=(5, dy),
                    fontsize=7, color=color)

    ax.set_xlabel(labels[0])
    ax.set_ylabel(labels[1])
    ax.set_title(title, fontsize=9)
    ax.set_aspect("equal", adjustable="box")
    ax.grid(True, alpha=0.3)
    ax.set_xlim(-1.35, 0.45)
    if iy == 2:
        ax.set_ylim(-0.05, 1.45)
    else:
        ax.set_ylim(-1.25, 0.25)


def main():
    model = Urdf(ROOT / "scene_dual_arm.urdf")
    W = model.fk(reference_q())

    fig = plt.figure(figsize=(15.5, 5.0), dpi=170)
    ax = fig.add_subplot(1, 3, 1, projection="3d")
    draw3d(ax, W)
    ax.set_title("等轴视图", fontsize=9)

    draw_plane(fig.add_subplot(1, 3, 2), W, 0, 1, ("X [m]", "Y [m]"), "俯视 (X-Y)")
    draw_plane(fig.add_subplot(1, 3, 3), W, 0, 2, ("X [m]", "Z [m]"), "正视 (X-Z)")

    tip = W["instr_tip"][:3, 3]
    rcm = W["kuka_scope_rcm"][:3, 3]
    fig.suptitle(
        "TouchX 双臂 + 内镜 + 器械 · 现场参考位姿（两台臂的关节角不是同一时刻保存的）"
        f"    内镜尖–器械尖 {np.linalg.norm(W['kuka_scope_tip'][:3,3]-tip)*1000:.0f} mm"
        f"    内镜RCM–器械尖 {np.linalg.norm(rcm-tip)*1000:.0f} mm",
        fontsize=9,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    out = ROOT / "docs/scene_reference_pose.png"
    fig.savefig(out)
    print("wrote", out)


if __name__ == "__main__":
    main()