#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从正在运行的 TouchX 控制台抓一组**同一时刻**的双臂关节角。

背景：`config/reference_poses.json` 里的 KUKA / UR 位姿是相隔 4 小时分别保存的，
不能代表一次真实的双臂配合。等两台臂摆到真实手术姿态后，用这个脚本一次抓下来：

    python3 scripts/capture_pose.py                 # 默认 http://127.0.0.1:8776
    python3 scripts/capture_pose.py --url http://127.0.0.1:8776

它做两件事：
  1. 依次 POST /api/pose {robot: kuka}、{robot: ur}（间隔几十毫秒，可认为同步）；
  2. 把结果写成 config/reference_poses.json 同格式的 JSON，并打印关键点世界坐标。

之后就可以：

    python3 scripts/check_scene.py --pose config/reference_poses_synced.json

只用标准库；不依赖 ROS、不依赖 pybullet。
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from fk import Urdf  # noqa: E402


def post(url, payload, timeout=5.0):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def get(url, timeout=5.0):
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8776")
    ap.add_argument("--out", type=Path, default=ROOT / "config/reference_poses_synced.json")
    ap.add_argument("--wait", type=float, default=1.0, help="两次保存之间的等待秒数")
    args = ap.parse_args()

    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    saved = {}
    try:
        for robot in ("kuka", "ur"):
            resp = post(f"{args.url}/api/pose", {"robot": robot, "action": "save"})
            if not resp.get("ok"):
                raise RuntimeError(f"{robot}: {resp}")
            saved[robot] = resp["pose"]
            print(f"  {robot:4s} 已保存，{len(resp['pose']['positions'])} 轴")
            time.sleep(args.wait)
        state = get(f"{args.url}/api/state")
    except (urllib.error.URLError, OSError) as exc:
        sys.exit(f"连不上 {args.url}：{exc}\n先启动 touchx_console_v2（./start.sh）再跑。")

    instr = None
    for robot in ("kuka", "ur"):
        cand = saved[robot].get("instrument") or {}
        if isinstance(cand.get("joints"), list) and len(cand["joints"]) == 4:
            instr = cand["joints"]
            break
    if instr is None:
        cand = (state.get("instrument") or {}).get("joints")
        if isinstance(cand, list) and len(cand) == 4:
            instr = cand
    if instr is None:
        print("⚠ 没拿到器械关节角，写 null；可用 --out 指定别的文件名后再手填")

    out = {
        "note": f"由 scripts/capture_pose.py 于 {stamp} 同步抓取（两臂保存间隔 {args.wait}s）。"
                "硬件读数，直接对应 URDF 物理关节角。",
        "units": "rad",
        "kuka": {
            "model": saved["kuka"].get("model", "iiwa7"),
            "names": saved["kuka"]["names"],
            "positions": saved["kuka"]["positions"],
            "saved_at": saved["kuka"].get("saved_at"),
            "source": saved["kuka"].get("source"),
        },
        "ur": {
            "model": saved["ur"].get("model", "ur5"),
            "names": saved["ur"]["names"],
            "positions": saved["ur"]["positions"],
            "saved_at": saved["ur"].get("saved_at"),
            "source": saved["ur"].get("source"),
        },
        "instrument": {
            "names": ["roll", "pitch", "yaw", "jaw"],
            "joints": instr,
            "note": "器械物理关节角（dVRK 关节空间）。",
        },
    }
    args.out.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n写入 {args.out.relative_to(ROOT) if args.out.is_relative_to(ROOT) else args.out}")

    # 顺手算一下世界坐标，方便当场判断姿态是否合理
    model = Urdf(ROOT / "scene_dual_arm.urdf")
    q = {}
    for n, v in zip(out["kuka"]["names"], out["kuka"]["positions"]):
        q["kuka_" + n] = v
    for n, v in zip(out["ur"]["names"], out["ur"]["positions"]):
        q["ur_" + n] = v
    if instr:
        for n, v in zip(out["instrument"]["names"], instr):
            q["instr_" + n] = v
    W = model.fk(q)
    print("\n关键点（world, m）：")
    for name, link in [
        ("内镜杆尖", "kuka_scope_tip"),
        ("内镜 RCM", "kuka_scope_rcm"),
        ("器械钳尖", "instr_tip"),
        ("UR tool0", "ur_tool0"),
    ]:
        p = W[link][:3, 3]
        print(f"  {name:8s} {p[0]:+.4f} {p[1]:+.4f} {p[2]:+.4f}")
    import numpy as np

    d = float(np.linalg.norm(W["kuka_scope_tip"][:3, 3] - W["instr_tip"][:3, 3]))
    print(f"  内镜尖–器械尖 {d*1000:.1f} mm")


if __name__ == "__main__":
    main()