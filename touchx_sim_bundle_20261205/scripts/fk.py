#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""极简 URDF 正运动学（只依赖 numpy）。

用途：在另一台机器上不装 PyBullet / Isaac，也能核对
    - 各 link 的世界位姿
    - 内镜杆尖 / RCM 点、器械钳尖 / 控制点的世界坐标

约定：URDF 标准，长度 m，角度 rad，rpy 为固定轴 X-Y-Z
（R = Rz(yaw) @ Ry(pitch) @ Rx(roll)），与 URDF 规范一致。
"""
from __future__ import annotations

import math
import xml.etree.ElementTree as ET

import numpy as np


# --------------------------------------------------------------------------
# 基础旋转
# --------------------------------------------------------------------------
def rpy_to_matrix(rpy) -> np.ndarray:
    """URDF fixed-axis rpy -> 3x3 rotation (R = Rz @ Ry @ Rx)."""
    r, p, y = (float(v) for v in rpy)
    cr, sr = math.cos(r), math.sin(r)
    cp, sp = math.cos(p), math.sin(p)
    cy, sy = math.cos(y), math.sin(y)
    return np.array(
        [
            [cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
            [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
            [-sp, cp * sr, cp * cr],
        ]
    )


def matrix_to_rpy(m: np.ndarray):
    """3x3 rotation -> URDF rpy (rad)."""
    sp = max(-1.0, min(1.0, -m[2, 0]))
    p = math.asin(sp)
    if abs(sp) < 0.999999:
        r = math.atan2(m[2, 1], m[2, 2])
        y = math.atan2(m[1, 0], m[0, 0])
    else:  # gimbal lock
        r = math.atan2(-m[1, 2], m[1, 1])
        y = 0.0
    return r, p, y


def axis_angle(axis, theta) -> np.ndarray:
    """Rodrigues -> 3x3."""
    a = np.asarray(axis, dtype=float)
    n = np.linalg.norm(a)
    if n == 0.0:
        return np.eye(3)
    a = a / n
    c, s = math.cos(theta), math.sin(theta)
    k = np.array([[0.0, -a[2], a[1]], [a[2], 0.0, -a[0]], [-a[1], a[0], 0.0]])
    return np.eye(3) + s * k + (1.0 - c) * (k @ k)


def make_T(xyz=(0.0, 0.0, 0.0), rpy=(0.0, 0.0, 0.0)) -> np.ndarray:
    t = np.eye(4)
    t[:3, :3] = rpy_to_matrix(rpy)
    t[:3, 3] = np.asarray(xyz, dtype=float)
    return t


# --------------------------------------------------------------------------
# URDF
# --------------------------------------------------------------------------
class Joint:
    __slots__ = ("name", "type", "parent", "child", "xyz", "rpy", "axis", "mimic", "limit")

    def __init__(self, name, jtype, parent, child, xyz, rpy, axis, mimic, limit):
        self.name = name
        self.type = jtype
        self.parent = parent
        self.child = child
        self.xyz = xyz
        self.rpy = rpy
        self.axis = axis
        self.mimic = mimic
        self.limit = limit

    @property
    def is_actuated(self) -> bool:
        return self.type in ("revolute", "continuous", "prismatic")


class Urdf:
    """只解析 FK 需要的字段；mesh/material 等一概不碰。"""

    def __init__(self, path):
        self.path = str(path)
        root = ET.parse(self.path).getroot()
        self.name = root.get("name", "")
        self.links = [link.get("name") for link in root.findall("link")]
        self.joints = []
        for j in root.findall("joint"):
            origin = j.find("origin")
            a = origin.attrib if origin is not None else {}
            axis_el = j.find("axis")
            mimic_el = j.find("mimic")
            limit_el = j.find("limit")
            self.joints.append(
                Joint(
                    j.get("name"),
                    j.get("type"),
                    j.find("parent").get("link"),
                    j.find("child").get("link"),
                    [float(v) for v in a.get("xyz", "0 0 0").split()],
                    [float(v) for v in a.get("rpy", "0 0 0").split()],
                    [float(v) for v in axis_el.attrib["xyz"].split()] if axis_el is not None else [0.0, 0.0, 1.0],
                    (
                        (
                            mimic_el.get("joint"),
                            float(mimic_el.get("multiplier", 1.0)),
                            float(mimic_el.get("offset", 0.0)),
                        )
                        if mimic_el is not None
                        else None
                    ),
                    (
                        {
                            "lower": float(limit_el.get("lower", 0.0)),
                            "upper": float(limit_el.get("upper", 0.0)),
                            "effort": float(limit_el.get("effort", 0.0)),
                            "velocity": float(limit_el.get("velocity", 0.0)),
                        }
                        if limit_el is not None
                        else None
                    ),
                )
            )
        self.by_child = {j.child: j for j in self.joints}
        self.actuated = [j.name for j in self.joints if j.is_actuated]

    # -- 单关节变换（不含 q） -------------------------------------------
    def joint_origin(self, joint: Joint) -> np.ndarray:
        return make_T(joint.xyz, joint.rpy)

    def joint_motion(self, joint: Joint, q: float) -> np.ndarray:
        m = np.eye(4)
        if joint.type == "prismatic":
            m[:3, 3] = np.asarray(joint.axis, dtype=float) * q
        elif joint.type in ("revolute", "continuous"):
            m[:3, :3] = axis_angle(joint.axis, q)
        return m

    # -- FK --------------------------------------------------------------
    def fk(self, q: dict, base=None) -> dict:
        """返回 {link: 4x4 世界变换}。q 里缺的关节按 0 处理。"""
        base = np.eye(4) if base is None else np.asarray(base, dtype=float)
        world = {}

        def walk(link, T):
            world[link] = T
            for j in self.joints:
                if j.parent != link:
                    continue
                val = float(q.get(j.name, 0.0))
                if j.mimic is not None:
                    val = float(q.get(j.mimic[0], 0.0)) * j.mimic[1] + j.mimic[2]
                walk(j.child, T @ self.joint_origin(j) @ self.joint_motion(j, val))

        roots = {j.parent for j in self.joints} - {j.child for j in self.joints}
        for r in roots:
            walk(r, base)
        return world

    def root_links(self):
        return sorted({j.parent for j in self.joints} - {j.child for j in self.joints})

    def joint_of(self, link):
        return self.by_child.get(link)


# --------------------------------------------------------------------------
# 小工具
# --------------------------------------------------------------------------
def link_position(world, link):
    return world[link][:3, 3].copy()


def point_in(world, link, local_point):
    p = np.ones(4)
    p[:3] = local_point
    return (world[link] @ p)[:3]


def axis_in(world, link, local_axis=(0.0, 0.0, 1.0)):
    a = np.asarray(world[link][:3, :3]) @ np.asarray(local_axis, dtype=float)
    return a / np.linalg.norm(a)