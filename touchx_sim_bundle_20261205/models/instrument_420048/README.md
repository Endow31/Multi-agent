# 420048 Long Tip Forceps（4 DOF）

## 这是什么

`420048_with_adapter.urdf` 是 da Vinci 420048 长尖钳 + 安装转接座的 URDF，
单位 **m / rad**，网格是每个 link 的局部坐标（`meshes/*.stl`）。

关节链：

```
adapter_base（控制盒，root）
  └─ tool_mount  +0.0744 m
       └─ base_link（器械后段壳体）
            └─ roll        +0.4704 m，绕杆轴 ±260°
                 └─ pitch  ±80°
                      └─ yaw ±80°，+0.0091 m
                           └─ jaw −20°…+80°（jaw_left / jaw_right 以 mimic 0.5 跟随）
```

| 项 | 值 |
|---|---|
| 杆长（可见段） | 420 mm |
| roll 轴 → adapter 根 | 470.4 mm |
| 腕（yaw 原点）→ adapter 根 | 553.9 mm |
| 钳尖（闭合）→ adapter 根 | 577.9 mm |
| 钳尖（闭合）→ base_link | 503.5 mm |
| 整机包络 | x −15.8…27.3、y ±34.1、z −56.2…577.9 mm |

## 可信度（重要）

| 部分 | 来源 | 可信度 |
|---|---|---|
| 后段壳体、腕部 pitch/yaw 连杆、钳铰 | dVRK 原厂网格（CISST 许可） | 外形可信，非计量级 |
| 装配关系（9.1 mm 轴向、1.95 mm 钳偏置、pitch/yaw 正交） | dVRK `psm.tool.caudier.urdf.xacro` | 可信 |
| **钳头** | dVRK Cadiere 抓钳改的参数化 Long Tip | **不是官方 420048**；形状对得上，尺寸是估计值 |

**没有 Intuitive 官方的 420048 CAD。** 要做精确干涉/受力分析，先用卡尺量钳长、钳宽、
厚度、锯齿，改 `jaw_ltf.py` 的参数重出网格。

## 这个 URDF 没有的东西

- **没有 `<inertial>`**：原始文件只有 visual，质量/惯量未知。
  组合场景 `scene_dual_arm.urdf` 里由 `scripts/build_scene.py` 按包围盒补了**估计值**
  （adapter 0.35 kg、杆 0.10 kg、钳 0.005 kg…），只保证动力学能跑，不代表真值。
- **没有 `<collision>`**：组合场景里给杆加了 4.2 mm 圆柱碰撞、给钳头加了网格碰撞；
  控制盒仍然只有视觉。

## 关节角：物理值 vs 控制台显示

URDF 的关节角 = **dVRK 关节空间**（= 适配器 `ToolKinematics` 报的 `q`）。
`touchx_console_v2` 的可视化为了好看做了 `−0.5` 倍和 `jaw − 20°` 的映射
（`app.js` 的 `_writeInstrumentModelTo()`），**那个不要带进仿真**。

## 运动学参数

dVRK 的 DH、关节限位、4×4 舵机耦合矩阵在包的
`config/instrument_420048_dvrk.json`。

注意 dVRK DH 的 roll `D = 0.467 m` 用的是另一个原点；本 URDF 按实测 420 mm 杆长重建，
两者差约 2 cm，别混用。