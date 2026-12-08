#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把包里三个独立模型拼成一个「双臂 + 内镜 + 器械」场景 URDF。

    python3 scripts/build_scene.py            # 重新生成 scene_dual_arm*.urdf + config/scene.json

输入（本包内，不会去碰包外的文件）：
    models/kuka_iiwa7_scope/kuka7_scope.urdf   KUKA iiwa7 + 内镜杆 + 转接件
    models/ur5/ur5.urdf                        UR5
    models/instrument_420048/420048_with_adapter.urdf   4 自由度器械
    config/reference_poses.json                现场保存的关节角
    config/scene.json                          基座布局 / 安装偏移（本脚本读旧值，写新值）

坐标约定
    世界系：右手系，Z 向上，单位 m。机器人基座 = 平移 (x, y, z) 后绕 Z 转 yaw。
    URDF rpy：R = Rz(yaw)·Ry(pitch)·Rx(roll)（URDF 标准固定轴 XYZ）。

注意：器械安装 rpy 在 TouchX 控制台 / scipy 里是**内旋 XYZ**（R = Rx·Ry·Rz，
three.js Euler('XYZ') 与之等价），和 URDF 的 rpy 不是一回事。本脚本把
R 算出来后重新分解成 URDF rpy，数值见 config/scene.json 的 tool_mount_urdf_rpy。
"""
from __future__ import annotations

import copy
import json
import math
import struct
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from fk import matrix_to_rpy, make_T, rpy_to_matrix, Urdf  # noqa: E402

# --------------------------------------------------------------------------
# 现场参数（来自 TouchX3D 仓库，勿凭感觉改）
# --------------------------------------------------------------------------
LAYOUT = {
    # touchx_console_v2/layout.json  ★ 两台臂的基座相对位置就靠这两个数
    "ur": {"x": -0.91, "y": -0.14, "z": 0.0, "yaw": 90.0},
    "kuka": {"x": 0.02, "y": -0.84, "z": 0.175, "yaw": 90.0},
}

SCOPE = {  # touchx_console_v2/server.py DEFAULT_KUKA_CONFIG
    "tool_length": 0.375,
    "tool_offset": 0.03,
    "rcm_axial": 0.275,
    "radius": 0.006,
}

TOOL_MOUNT = {
    # touchx_console_v2/settings.json -> tool.ur
    # xyz: m；rpy: 度，内旋 XYZ（= scipy Rotation.from_euler("XYZ") = three.js Euler 'XYZ'）
    "xyz": [-0.043594446769912976, -0.04141888712683169, 0.141],
    "rpy_deg": [-89.99999999999997, 46.28, 89.99999999999994],
}

INSTRUMENT = {
    # 420048 几何（models/instrument_420048，杆长 420 mm 版）
    "console_tip_offset": 0.5385,   # 控制台 / ur_rcm_qp.py TIP_OFFSET，沿器械轴
    "jaw_tip_axial": 0.5779,        # 钳尖（闭合）沿器械轴，自 adapter 根
    "yaw_origin_axial": 0.5539,     # yaw_link 原点沿轴
    "roll_origin_axial": 0.5448,    # roll_link 原点沿轴
}

# 器械各 link 的估计质量（kg）。真实值未知；只影响动力学，不影响运动学。
INSTRUMENT_MASS = {
    "adapter_base": 0.35,
    "base_link": 0.06,
    "roll_link": 0.10,
    "pitch_link": 0.015,
    "yaw_link": 0.006,
    "jaw_left_link": 0.005,
    "jaw_right_link": 0.005,
}

PREFIX = {"kuka": "kuka_", "ur": "ur_", "instr": "instr_"}
MESH_DIR = {
    "kuka": "models/kuka_iiwa7_scope/",
    "ur": "models/ur5/",
    "instr": "models/instrument_420048/",
}


# --------------------------------------------------------------------------
# STL / 工具
# --------------------------------------------------------------------------
def stl_bounds_mm(path):
    """返回 STL 顶点包围盒 (min, max)，单位与文件一致（本包为 m）。"""
    data = Path(path).read_bytes()
    if data[:5].lower() == b"solid" and b"facet" in data[:2000]:
        pts = []
        for line in data.decode("ascii", "ignore").splitlines():
            s = line.strip()
            if s.startswith("vertex"):
                pts.append([float(v) for v in s.split()[1:4]])
        a = np.asarray(pts)
    else:
        n = struct.unpack("<I", data[80:84])[0]
        arr = np.frombuffer(data[84 : 84 + n * 50], dtype=np.uint8).reshape(n, 50)
        a = arr[:, 12:48].copy().view("<f4").reshape(-1, 3)
    return a.min(axis=0), a.max(axis=0)


def box_inertia(mass, size):
    x, y, z = (float(v) for v in size)
    return {
        "ixx": mass * (y * y + z * z) / 12.0,
        "iyy": mass * (x * x + z * z) / 12.0,
        "izz": mass * (x * x + y * y) / 12.0,
    }


# --------------------------------------------------------------------------
# XML 拼装
# --------------------------------------------------------------------------
def namespaced(prefix: str, name: str) -> str:
    return prefix + name


def prefix_tree(root: ET.Element, prefix: str, mesh_prefix: str, skip_links=(), skip_joints=()):
    """给一棵 URDF 子树加前缀、改网格路径、去 gazebo 插件。"""
    # 1) 名称映射
    link_map = {}
    for link in root.findall("link"):
        old = link.get("name")
        if old in skip_links:
            continue
        new = namespaced(prefix, old)
        link_map[old] = new
        link.set("name", new)

    joint_map = {}
    for joint in root.findall("joint"):
        old = joint.get("name")
        if old in skip_joints:
            continue
        new = namespaced(prefix, old)
        joint_map[old] = new
        joint.set("name", new)
        for tag in ("parent", "child"):
            el = joint.find(tag)
            el.set("link", link_map[el.get("link")])
        mimic = joint.find("mimic")
        if mimic is not None and mimic.get("joint") in joint_map:
            mimic.set("joint", joint_map[mimic.get("joint")])
        elif mimic is not None and mimic.get("joint") not in joint_map:
            mimic.set("joint", namespaced(prefix, mimic.get("joint")))

    # 2) 网格路径
    for mesh in root.iter("mesh"):
        fn = mesh.get("filename")
        if fn and not fn.startswith("/"):
            mesh.set("filename", mesh_prefix + fn)

    # 3) gazebo 引用改名；去掉没有 reference 的插件块
    for gz in list(root.findall("gazebo")):
        ref = gz.get("reference")
        if ref is None:
            root.remove(gz)
            continue
        # gazebo 的 reference 既可能是 link 也可能是 joint
        gz.set("reference", link_map.get(ref) or joint_map.get(ref) or ref)

    # 4) 去掉 ros2_control（本机 mock 插件，别的机器没意义）
    for rc in list(root.findall("ros2_control")):
        root.remove(rc)

    return link_map, joint_map


def link_bounds(link: ET.Element):
    """link 下所有 visual mesh 的合并包围盒（m）。没有网格返回 None。"""
    lo_all, hi_all = [], []
    for mesh in link.iter("mesh"):
        path = ROOT / mesh.get("filename")
        if path.is_file():
            lo, hi = stl_bounds_mm(path)
            lo_all.append(lo)
            hi_all.append(hi)
    if not lo_all:
        return None
    return np.min(lo_all, axis=0), np.max(hi_all, axis=0)


def add_inertial(link: ET.Element, mass: float, bounds):
    lo, hi = bounds
    size = np.asarray(hi) - np.asarray(lo)
    com = (np.asarray(hi) + np.asarray(lo)) / 2.0
    inertia = box_inertia(mass, size)
    for old in link.findall("inertial"):
        link.remove(old)
    inertial = ET.SubElement(link, "inertial")
    ET.SubElement(inertial, "origin", {"xyz": " ".join(f"{v:.6f}" for v in com), "rpy": "0 0 0"})
    ET.SubElement(inertial, "mass", {"value": f"{mass:.6f}"})
    ET.SubElement(
        inertial,
        "inertia",
        {
            "ixx": f"{inertia['ixx']:.9f}",
            "ixy": "0",
            "ixz": "0",
            "iyy": f"{inertia['iyy']:.9f}",
            "iyz": "0",
            "izz": f"{inertia['izz']:.9f}",
        },
    )


def add_collision(link: ET.Element, mesh_filename: str):
    col = ET.SubElement(link, "collision")
    ET.SubElement(col, "origin", {"xyz": "0 0 0", "rpy": "0 0 0"})
    geom = ET.SubElement(col, "geometry")
    ET.SubElement(geom, "mesh", {"filename": mesh_filename})


def find_link(root, name):
    for link in root.findall("link"):
        if link.get("name") == name:
            return link
    raise KeyError(name)


def base_matrix(entry):
    return make_T([entry["x"], entry["y"], entry["z"]], [0, 0, math.radians(entry["yaw"])])


def build(stl_visual: bool = False):
    scene = ET.Element("robot", {"name": "touchx_dual_arm"})
    ET.SubElement(scene, "link", {"name": "world"})

    # ---------------- KUKA + 内镜 ----------------
    kuka = ET.parse(ROOT / "models/kuka_iiwa7_scope/kuka7_scope.urdf").getroot()
    kuka.remove(find_link(kuka, "world"))
    for j in list(kuka.findall("joint")):
        if j.get("name") == "lbr_world_joint":
            kuka.remove(j)
    prefix_tree(kuka, PREFIX["kuka"], MESH_DIR["kuka"], skip_links={"world"}, skip_joints={"lbr_world_joint"})
    if stl_visual:
        for mesh in kuka.iter("mesh"):
            fn = mesh.get("filename")
            if "/visual/" in fn:
                mesh.set("filename", fn.replace("/visual/", "/collision/").replace(".dae", ".stl"))
    for el in list(kuka):
        scene.append(copy.deepcopy(el))
    ET.SubElement(
        scene,
        "joint",
        {"name": "kuka_base_joint", "type": "fixed"},
    )
    last = scene[-1]
    ET.SubElement(last, "parent", {"link": "world"})
    ET.SubElement(last, "child", {"link": "kuka_lbr_link_0"})
    ET.SubElement(
        last,
        "origin",
        {
            "xyz": f"{LAYOUT['kuka']['x']:.6f} {LAYOUT['kuka']['y']:.6f} {LAYOUT['kuka']['z']:.6f}",
            "rpy": f"0 0 {math.radians(LAYOUT['kuka']['yaw']):.9f}",
        },
    )

    # ---------------- UR5 ----------------
    ur = ET.parse(ROOT / "models/ur5/ur5.urdf").getroot()
    ur.remove(find_link(ur, "world"))
    for j in list(ur.findall("joint")):
        if j.get("name") == "base_joint":
            ur.remove(j)
    prefix_tree(ur, PREFIX["ur"], MESH_DIR["ur"], skip_links={"world"}, skip_joints={"base_joint"})
    for el in list(ur):
        scene.append(copy.deepcopy(el))
    base = ET.SubElement(scene, "joint", {"name": "ur_base_joint", "type": "fixed"})
    ET.SubElement(base, "parent", {"link": "world"})
    ET.SubElement(base, "child", {"link": "ur_base_link"})
    ET.SubElement(
        base,
        "origin",
        {
            "xyz": f"{LAYOUT['ur']['x']:.6f} {LAYOUT['ur']['y']:.6f} {LAYOUT['ur']['z']:.6f}",
            "rpy": f"0 0 {math.radians(LAYOUT['ur']['yaw']):.9f}",
        },
    )

    # ---------------- 器械 ----------------
    instr = ET.parse(ROOT / "models/instrument_420048/420048_with_adapter.urdf").getroot()
    prefix_tree(instr, PREFIX["instr"], MESH_DIR["instr"])
    for name, mass in INSTRUMENT_MASS.items():
        link_el = find_link(instr, PREFIX["instr"] + name)
        bounds = link_bounds(link_el)
        if bounds is None:
            bounds = (np.zeros(3), np.array([0.01, 0.01, 0.01]))
        add_inertial(link_el, mass, bounds)

    # 杆的碰撞体用圆柱（比 8 万面的壳体网格快几个数量级）
    rod = find_link(instr, "instr_roll_link")
    col = ET.SubElement(rod, "collision")
    ET.SubElement(col, "origin", {"xyz": "0 0 -0.2189", "rpy": "0 0 0"})
    geom = ET.SubElement(col, "geometry")
    ET.SubElement(geom, "cylinder", {"radius": "0.0042", "length": "0.4210"})
    # 钳头用网格碰撞
    add_collision(find_link(instr, "instr_jaw_left_link"), MESH_DIR["instr"] + "meshes/jaw_left_link.stl")
    add_collision(find_link(instr, "instr_jaw_right_link"), MESH_DIR["instr"] + "meshes/jaw_right_link.stl")

    for j in instr.findall("joint"):
        if j.get("name") in ("instr_roll", "instr_pitch", "instr_yaw", "instr_jaw"):
            ET.SubElement(j, "dynamics", {"damping": "0.05", "friction": "0.0"})

    for el in list(instr):
        scene.append(copy.deepcopy(el))

    # 安装：adapter_base 固定在 tool0 上
    R_mount = (
        rpy_to_matrix([math.radians(v) for v in (TOOL_MOUNT["rpy_deg"][0], 0, 0)])
        @ rpy_to_matrix([0, math.radians(TOOL_MOUNT["rpy_deg"][1]), 0])
        @ rpy_to_matrix([0, 0, math.radians(TOOL_MOUNT["rpy_deg"][2])])
    )
    mount_rpy = matrix_to_rpy(R_mount)
    mount = ET.SubElement(scene, "joint", {"name": "instr_mount_joint", "type": "fixed"})
    ET.SubElement(mount, "parent", {"link": "ur_tool0"})
    ET.SubElement(mount, "child", {"link": "instr_adapter_base"})
    ET.SubElement(
        mount,
        "origin",
        {
            "xyz": " ".join(f"{v:.9f}" for v in TOOL_MOUNT["xyz"]),
            "rpy": " ".join(f"{v:.9f}" for v in mount_rpy),
        },
    )

    # ---------------- 辅助坐标系 ----------------
    # 钳尖（闭合位）：yaw_link 的 +Y 方向 24 mm
    tip_dy = INSTRUMENT["jaw_tip_axial"] - INSTRUMENT["yaw_origin_axial"]
    tip = ET.SubElement(scene, "joint", {"name": "instr_tip_joint", "type": "fixed"})
    ET.SubElement(tip, "parent", {"link": "instr_yaw_link"})
    ET.SubElement(tip, "child", {"link": "instr_tip"})
    ET.SubElement(tip, "origin", {"xyz": f"0 {tip_dy:.6f} 0", "rpy": "0 0 0"})
    ET.SubElement(scene, "link", {"name": "instr_tip"})

    # 控制台 / ur_rcm_qp 用的 TCP：adapter 根沿轴 0.5385 m
    tcp_dz = INSTRUMENT["console_tip_offset"] - INSTRUMENT["roll_origin_axial"]
    tcp = ET.SubElement(scene, "joint", {"name": "instr_tcp_joint", "type": "fixed"})
    ET.SubElement(tcp, "parent", {"link": "instr_roll_link"})
    ET.SubElement(tcp, "child", {"link": "instr_tcp_console"})
    ET.SubElement(tcp, "origin", {"xyz": f"0 0 {tcp_dz:.6f}", "rpy": "0 0 0"})
    ET.SubElement(scene, "link", {"name": "instr_tcp_console"})

    # ---------------- 序列化 ----------------
    ET.indent(scene, space="  ")
    return scene, R_mount, mount_rpy


# --------------------------------------------------------------------------
# 参考位姿 / 输出
# --------------------------------------------------------------------------
def load_editable_params():
    """config/scene.json 里的人工可改项（bases / 器械安装）优先于脚本常量。"""
    global LAYOUT, TOOL_MOUNT
    path = ROOT / "config/scene.json"
    if not path.is_file():
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        print(f"警告: 读不了 {path.name}（{exc}），用脚本内默认值")
        return
    for robot in ("kuka", "ur"):
        entry = data.get("bases", {}).get(robot)
        if isinstance(entry, dict):
            for key in ("x", "y", "z", "yaw"):
                if key in entry:
                    LAYOUT[robot][key] = float(entry[key])
    inst = data.get("instrument", {})
    if isinstance(inst.get("mount_xyz"), list) and len(inst["mount_xyz"]) == 3:
        TOOL_MOUNT["xyz"] = [float(v) for v in inst["mount_xyz"]]
    if isinstance(inst.get("mount_rpy_deg_intrinsic_xyz"), list) and len(inst["mount_rpy_deg_intrinsic_xyz"]) == 3:
        TOOL_MOUNT["rpy_deg"] = [float(v) for v in inst["mount_rpy_deg_intrinsic_xyz"]]


def main():
    load_editable_params()
    scene, R_mount, mount_rpy = build(stl_visual=False)
    scene_stl, _, _ = build(stl_visual=True)

    scene_path = ROOT / "scene_dual_arm.urdf"
    scene_stl_path = ROOT / "scene_dual_arm_stl.urdf"
    scene_path.write_text(ET.tostring(scene, encoding="unicode"), encoding="utf-8")
    scene_stl_path.write_text(ET.tostring(scene_stl, encoding="unicode"), encoding="utf-8")

    # 参考位姿
    ref = json.loads((ROOT / "config/reference_poses.json").read_text(encoding="utf-8"))
    model = Urdf(scene_path)
    q = {}
    for name, value in zip(ref["kuka"]["names"], ref["kuka"]["positions"]):
        q[PREFIX["kuka"] + name] = value
    for name, value in zip(ref["ur"]["names"], ref["ur"]["positions"]):
        q[PREFIX["ur"] + name] = value
    for name, value in zip(("roll", "pitch", "yaw", "jaw"), ref["instrument"]["joints"]):
        q[PREFIX["instr"] + name] = value

    W = model.fk(q)

    frames = {}
    for key, link, local in [
        ("kuka_base", "kuka_lbr_link_0", (0, 0, 0)),
        ("kuka_flange", "kuka_lbr_link_ee", (0, 0, 0)),
        ("kuka_scope_tip", "kuka_scope_tip", (0, 0, 0)),
        ("kuka_scope_rcm", "kuka_scope_rcm", (0, 0, 0)),
        ("ur_base", "ur_base_link", (0, 0, 0)),
        ("ur_tool0", "ur_tool0", (0, 0, 0)),
        ("instr_tip", "instr_tip", (0, 0, 0)),
        ("instr_tcp_console", "instr_tcp_console", (0, 0, 0)),
    ]:
        p = W[link] @ np.array([*local, 1.0])
        frames[key] = [float(v) for v in p[:3]]

    # 器械轴向（世界系）
    tip_axis = W["instr_roll_link"][:3, :3] @ np.array([0.0, 0.0, 1.0])
    scope_axis = W["kuka_scope_shaft"][:3, :3] @ np.array([0.0, 0.0, 1.0])
    frames["instr_axis"] = [float(v) for v in tip_axis / np.linalg.norm(tip_axis)]
    frames["scope_axis"] = [float(v) for v in scope_axis / np.linalg.norm(scope_axis)]

    scene_json = {
        "meta": {
            "name": "TouchX 双臂 + 内镜 + 器械 仿真场景",
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "units": {"length": "m", "angle": "rad", "mass": "kg"},
            "world": "右手系 Z 向上；基座 = 平移(x,y,z) 后绕 Z 转 yaw",
            "sources": {
                "layout": "TouchX3D/touchx_console_v2/layout.json",
                "poses": "TouchX3D/touchx_console_v2/poses.json",
                "tool_mount": "TouchX3D/touchx_console_v2/settings.json -> tool.ur",
                "scope": "TouchX3D/kuka_scope_urdf + server.py DEFAULT_KUKA_CONFIG",
                "instrument": "TouchX3D/touchx_console_v2/static/tool + InstrumentServoControl/420048_model",
            },
        },
        "bases": {
            "kuka": {**LAYOUT["kuka"], "yaw_rad": math.radians(LAYOUT["kuka"]["yaw"])},
            "ur": {**LAYOUT["ur"], "yaw_rad": math.radians(LAYOUT["ur"]["yaw"])},
            "relative": {
                "note": "两台臂 yaw 相同，所以只有平移；kuka_base 在 ur 基座系里的坐标",
                "kuka_base_in_ur_frame": [
                    float(v) for v in (
                        base_matrix(LAYOUT["ur"])[:3, :3].T
                        @ (base_matrix(LAYOUT["kuka"])[:3, 3] - base_matrix(LAYOUT["ur"])[:3, 3])
                    )
                ],
                "distance": float(math.dist(
                    (LAYOUT["kuka"]["x"], LAYOUT["kuka"]["y"], LAYOUT["kuka"]["z"]),
                    (LAYOUT["ur"]["x"], LAYOUT["ur"]["y"], LAYOUT["ur"]["z"]),
                )),
            },
        },
        "endoscope": {
            "attached_to": "kuka_lbr_link_ee",
            "mount": {"xyz": [0.0, 0.0, SCOPE["tool_offset"]], "rpy": [math.pi / 2, 0.0, 0.0]},
            "radius": SCOPE["radius"],
            "length": SCOPE["tool_length"],
            "rcm_axial_from_shaft_base": SCOPE["rcm_axial"],
            "tip_to_rcm": SCOPE["tool_length"] - SCOPE["rcm_axial"],
            "tip_frame": "kuka_scope_tip",
            "rcm_frame": "kuka_scope_rcm",
        },
        "instrument": {
            "attached_to": "ur_tool0",
            "dof": 4,
            "mount_xyz": TOOL_MOUNT["xyz"],
            "mount_rpy_deg_intrinsic_xyz": TOOL_MOUNT["rpy_deg"],
            "mount_rpy_urdf_rad": [float(v) for v in mount_rpy],
            "mount_rpy_urdf_deg": [float(math.degrees(v)) for v in mount_rpy],
            "shaft_length": 0.4200,
            "jaw_tip_axial_from_adapter_root": INSTRUMENT["jaw_tip_axial"],
            "console_tcp_axial_from_adapter_root": INSTRUMENT["console_tip_offset"],
            "console_tcp_minus_jaw_tip": INSTRUMENT["console_tip_offset"] - INSTRUMENT["jaw_tip_axial"],
            "tip_frame": "instr_tip",
            "console_tcp_frame": "instr_tcp_console",
        },
        "reference_pose": ref,
        "expected_frames_world": frames,
    }
    (ROOT / "config/scene.json").write_text(
        json.dumps(scene_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(f"wrote {scene_path.name}, {scene_stl_path.name}, config/scene.json")
    print("器械安装 URDF rpy (deg):", [round(math.degrees(v), 4) for v in mount_rpy])
    for k, v in frames.items():
        print(f"  {k:20s}", np.round(v, 4) if len(v) == 3 else v)


if __name__ == "__main__":
    main()