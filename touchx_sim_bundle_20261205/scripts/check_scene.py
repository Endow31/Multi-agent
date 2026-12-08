#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""不开仿真器，直接核对场景：关节树、关节限位、参考位姿下的关键点。

    python3 scripts/check_scene.py                 # 用 config/reference_poses.json
    python3 scripts/check_scene.py --zero          # 全部关节角置 0
    python3 scripts/check_scene.py --pose my.json  # 自己的关节角 {"kuka_lbr_A1": ...}

全部通过时退出码 0；数值和 config/scene.json 里记录的对不上时退出码 1。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from fk import Urdf  # noqa: E402

SCENE = ROOT / "scene_dual_arm.urdf"
SCENE_JSON = ROOT / "config/scene.json"
REF = ROOT / "config/reference_poses.json"

KEY_FRAMES = [
    ("kuka_base", "kuka_lbr_link_0"),
    ("kuka_flange", "kuka_lbr_link_ee"),
    ("kuka_scope_tip", "kuka_scope_tip"),
    ("kuka_scope_rcm", "kuka_scope_rcm"),
    ("ur_base", "ur_base_link"),
    ("ur_tool0", "ur_tool0"),
    ("instr_tip", "instr_tip"),
    ("instr_tcp_console", "instr_tcp_console"),
]


def reference_q(prefix_pose=True):
    ref = json.loads(REF.read_text(encoding="utf-8"))
    q = {}
    p = "kuka_" if prefix_pose else ""
    for n, v in zip(ref["kuka"]["names"], ref["kuka"]["positions"]):
        q[p + n] = v
    p = "ur_" if prefix_pose else ""
    for n, v in zip(ref["ur"]["names"], ref["ur"]["positions"]):
        q[p + n] = v
    p = "instr_" if prefix_pose else ""
    for n, v in zip(ref["instrument"]["names"], ref["instrument"]["joints"]):
        q[p + n] = v
    return q


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zero", action="store_true", help="所有关节角置 0")
    ap.add_argument("--pose", type=Path, help="自定义关节角 JSON")
    args = ap.parse_args()

    if not SCENE.is_file():
        sys.exit(f"找不到 {SCENE}，先运行 scripts/build_scene.py")

    model = Urdf(SCENE)
    meta = json.loads(SCENE_JSON.read_text(encoding="utf-8"))

    if args.zero:
        q = {}
        label = "零位"
    elif args.pose:
        q = {k: float(v) for k, v in json.loads(args.pose.read_text(encoding="utf-8")).items()}
        label = f"{args.pose.name}"
    else:
        q = reference_q()
        label = "现场参考位姿"

    W = model.fk(q)

    print(f"场景: {SCENE.name}   位姿: {label}")
    print(f"link={len(model.links)}  joint={len(model.joints)}  可驱动关节={len(model.actuated)}")
    print()
    print(f"{'frame':20s} {'x [m]':>10s} {'y [m]':>10s} {'z [m]':>10s}")
    print("-" * 54)
    got = {}
    for key, link in KEY_FRAMES:
        p = W[link][:3, 3]
        got[key] = p
        print(f"{key:20s} {p[0]:10.4f} {p[1]:10.4f} {p[2]:10.4f}")

    # 器械轴 / 内镜轴
    instr_axis = W["instr_roll_link"][:3, :3] @ np.array([0.0, 0.0, 1.0])
    instr_axis /= np.linalg.norm(instr_axis)
    scope_axis = W["kuka_scope_shaft"][:3, :3] @ np.array([0.0, 0.0, 1.0])
    scope_axis /= np.linalg.norm(scope_axis)
    print()
    print("内镜轴 (world):", np.round(scope_axis, 4))
    print("器械轴 (world):", np.round(instr_axis, 4))
    print(f"内镜杆尖-器械钳尖距离: {np.linalg.norm(got['kuka_scope_tip'] - got['instr_tip']):.4f} m")
    print(f"内镜 RCM-器械钳尖距离: {np.linalg.norm(got['kuka_scope_rcm'] - got['instr_tip']):.4f} m")

    if args.zero or args.pose:
        return 0

    # 与 config/scene.json 对表
    exp = meta["expected_frames_world"]
    worst = 0.0
    print()
    for key in ("kuka_base", "kuka_flange", "kuka_scope_tip", "kuka_scope_rcm",
                "ur_base", "ur_tool0", "instr_tip", "instr_tcp_console"):
        d = float(np.linalg.norm(got[key] - np.asarray(exp[key], dtype=float)))
        worst = max(worst, d)
        flag = "ok" if d < 1e-6 else "!!"
        print(f"  {key:20s} 与 scene.json 偏差 {d:.2e} m  {flag}")
    print(f"\n最大偏差 {worst:.2e} m")
    return 0 if worst < 1e-6 else 1


if __name__ == "__main__":
    raise SystemExit(main())