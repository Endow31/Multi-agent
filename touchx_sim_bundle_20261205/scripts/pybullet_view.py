#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PyBullet 里打开组合场景，给每个可驱动关节挂一个滑块。

    python3 scripts/pybullet_view.py            # GUI
    python3 scripts/pybullet_view.py --direct   # 无窗口，只打印关节表

注意：只在装了 pybullet 的机器上能跑；本包里其余脚本都不需要它。
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCENE = ROOT / "scene_dual_arm.urdf"


def load_reference():
    ref = json.loads((ROOT / "config/reference_poses.json").read_text(encoding="utf-8"))
    out = {}
    for name, value in zip(ref["kuka"]["names"], ref["kuka"]["positions"]):
        out["kuka_" + name] = value
    for name, value in zip(ref["ur"]["names"], ref["ur"]["positions"]):
        out["ur_" + name] = value
    for name, value in zip(ref["instrument"]["names"], ref["instrument"]["joints"]):
        out["instr_" + name] = value
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--direct", action="store_true")
    args = ap.parse_args()

    import pybullet as p  # noqa: WPS433

    p.connect(p.DIRECT if args.direct else p.GUI)
    robot = p.loadURDF(str(SCENE), useFixedBase=True)
    p.setGravity(0, 0, -9.81)

    ref = load_reference()
    joints = []
    for i in range(p.getNumJoints(robot)):
        info = p.getJointInfo(robot, i)
        name = info[1].decode()
        if info[2] not in (p.JOINT_REVOLUTE, p.JOINT_PRISMATIC):
            continue
        if name in ("instr_jaw_left", "instr_jaw_right"):
            continue
        joints.append((i, name, info[8], info[9]))
        if name in ref:
            p.resetJointState(robot, i, ref[name])

    print(f"{len(joints)} 个可驱动关节：")
    for i, name, lo, hi in joints:
        print(f"  [{i:2d}] {name:32s} [{lo:+.3f}, {hi:+.3f}] rad")

    if args.direct:
        p.disconnect()
        return

    p.resetDebugVisualizerCamera(2.8, 40, -30, [0.6, 0.0, 0.5])
    sliders = []
    for idx, (i, name, lo, hi) in enumerate(joints):
        lo = max(lo, -math.pi)
        hi = min(hi, math.pi)
        s = p.addUserDebugParameter(name, lo, hi, ref.get(name, 0.0))
        sliders.append((i, name, s))

    print("\n拖动右侧滑块；Ctrl+C 退出。")
    while True:
        for i, name, s in sliders:
            q = p.readUserDebugParameter(s)
            p.setJointMotorControl2(robot, i, p.POSITION_CONTROL, targetPosition=q, force=200)
            if name == "instr_jaw":
                for side in ("instr_jaw_left", "instr_jaw_right"):
                    j = next((x for x in range(p.getNumJoints(robot))
                              if p.getJointInfo(robot, x)[1].decode() == side), None)
                    if j is not None:
                        p.setJointMotorControl2(robot, j, p.POSITION_CONTROL,
                                                targetPosition=0.5 * q, force=5)
        p.stepSimulation()


if __name__ == "__main__":
    main()