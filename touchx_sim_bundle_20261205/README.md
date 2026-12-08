# TouchX 双臂仿真素材包 · KUKA iiwa7（内镜）+ UR5（420048 器械）

把 TouchX3D 里散落在各处的模型、安装偏移、基座布局和关节参数，整理成**同一世界坐标系下**
的一套文件，可以直接丢进 PyBullet / Isaac Sim / MuJoCo / Gazebo 做运动学、RCM 约束、
碰撞和强化学习仿真。

- 生成时间：2026-12-05（Asia/Shanghai）
- 来源工程：`~/TouchX3D`（touchx_console_v2 + kuka_scope_urdf）与
  `~/InstrumentServoControl/420048_model`
- 单位：**米 / 弧度 / 千克**；角度在文档里另外标了度
- 世界系：**右手系，Z 向上**，`布局 = 平移 (x, y, z) 后绕 Z 轴转 yaw`

![参考位姿骨架图](docs/scene_reference_pose.png)

---

## 1. 30 秒上手

```python
import pybullet as p

p.connect(p.GUI)
robot = p.loadURDF("scene_dual_arm.urdf", useFixedBase=True)   # 从本包根目录运行
p.resetDebugVisualizerCamera(2.6, 40, -35, [0.6, 0.0, 0.5])
while True:
    p.stepSimulation()
```

- `scene_dual_arm.urdf` = 世界 + 两台臂 + 内镜 + 器械，**路径都是相对本包根目录的**，
  整个包拷到哪都能用。
- 只想要单台臂：`models/kuka_iiwa7_scope/kuka7_scope.urdf`、
  `models/ur5/ur5.urdf`、`models/instrument_420048/420048_with_adapter.urdf`，
  这三个是各自独立、自包含的。
- MuJoCo / 不支持 DAE 的加载器：用 `scene_dual_arm_stl.urdf`（KUKA 视觉也用 STL）。

---

## 2. 目录

```
.
├── README.md                        ← 本文件
├── manifest.json                    文件清单 + sha256 + 参数来源
├── scene_dual_arm.urdf              组合场景（KUKA visual = DAE）
├── scene_dual_arm_stl.urdf          组合场景（KUKA visual = STL，给 MuJoCo 等）
├── config/
│   ├── scene.json                   ★ 所有尺寸/安装/基座/参考位姿的机器可读版
│   ├── reference_poses.json          现场保存的关节角（单臂参考位姿）
│   └── instrument_420048_dvrk.json   dVRK 的 420048 DH / 限位 / 4×4 耦合矩阵
├── models/
│   ├── kuka_iiwa7_scope/           KUKA iiwa7 + 内镜杆 + 转接件（独立 URDF）
│   │   ├── kuka7_scope.urdf
│   │   └── meshes/
│   ├── ur5/                        UR5（独立 URDF，STL 网格）
│   │   ├── ur5.urdf                视觉+碰撞=STL
│   │   ├── ur5_visual.urdf         视觉=DAE 的版本
│   │   └── meshes/
│   └── instrument_420048/          420048 长尖钳（4 DOF，独立 URDF）
│       ├── 420048_with_adapter.urdf
│       ├── README.md               几何可信度 / 关节链 / 坑
│       └── meshes/
├── scripts/
│   ├── fk.py                       纯 numpy 的 URDF 正运动学
│   ├── check_scene.py              ★ 核对关节树/关键点，和 scene.json 对表
│   ├── build_scene.py              重新生成组合场景（改布局/安装后跑它）
│   ├── preview_skeleton.py         生成上面那张骨架图
│   ├── capture_pose.py             ★ 从运行中的控制台抓「同一时刻」的双臂位姿
│   └── pybullet_view.py            PyBullet 交互查看（带关节滑块）
└── docs/
    ├── scene_reference_pose.png     参考位姿三视图
    └── porting_notes.md            各仿真器导入细节 / 坑
```

---

## 3. 坐标系与两台臂的相对位置

### 3.1 世界系

| 项 | 定义 |
|---|---|
| 类型 | 右手系，**Z 向上** |
| 原点 | 地面 / 光学台面，TouchX 控制台 3D 场景的原点 |
| X | 左右（面向台面时） |
| Y | 前后 |
| 单位 | m |

基座位姿 = 先平移到 `(x, y, z)`，再绕世界 **Z** 轴转 `yaw`。
转换到机器人自己的基座系：`T_world_base = Trans(x,y,z) · Rz(yaw)`。

### 3.2 基座布局（`config/scene.json → bases`）

| 机器人 | x [m] | y [m] | z [m] | yaw [°] | 说明 |
|---|---:|---:|---:|---:|---|
| UR5 | −0.910 | −0.140 | 0.000 | +90 | 器械臂，直接落在 z=0 台面 |
| KUKA iiwa7 | 0.020 | −0.840 | 0.175 | +90 | 内镜臂，基座垫高 **175 mm** |

两台臂的 yaw 相同，所以**相对位姿是纯平移**：

```
T_ur←kuka = [ -0.700, -0.930, +0.175 ]  (m)，无相对旋转
两基座直线距离 = 1.177 m
```

> 这两个数来自 `touchx_console_v2/layout.json`，是现场标定值。换台子/换摆位就改
> `config/scene.json` 的 `bases`，再跑 `python3 scripts/build_scene.py`。

### 3.3 参考位姿下的关键点（world，m）

用 `config/reference_poses.json` 的关节角算出来的，`scripts/check_scene.py` 可复现：

| 点 | x | y | z |
|---|---:|---:|---:|
| KUKA 基座 | 0.020 | −0.840 | 0.175 |
| KUKA 法兰 `lbr_link_ee` | −0.551 | −0.829 | 0.673 |
| 内镜杆尖 | −0.824 | −0.836 | 0.415 |
| 内镜 RCM 点 | −0.752 | −0.826 | 0.483 |
| UR5 基座 | −0.910 | −0.140 | 0.000 |
| UR `tool0` | −0.997 | −0.386 | 0.544 |
| 器械钳尖（闭合位参考框） | −0.993 | −0.886 | 0.367 |
| 控制台 TCP（见 §7.1） | −1.009 | −0.858 | 0.384 |

⚠️ **这两组关节角不是同一时刻保存的**（KUKA 与 UR 的 `saved_at` 相差 4.3 小时），
所以上表只能当作「各自可达的位姿」，不要当成一次真实的双臂配合动作。
参考位姿下两杆轴线夹角 82°、异面距离 104 mm——它们在真实手术里应该汇聚到同一术区，
这里没有，原因就是位姿不同步。

---

## 4. 尺寸

### 4.1 KUKA LBR iiwa 7 R800（内镜臂）

| 项 | 值 |
|---|---|
| 自由度 | 7（`lbr_A1…A7`，全 revolute） |
| 基座 → 法兰 `lbr_link_ee` | **1.266 m**（零位，沿 +Z） |
| 关节限位 | A1/A3/A5 ±2.9496，A2/A4/A6 ±2.0769，A7 ±3.0369 rad |
| 最大关节速度 | 1.71 / 1.71 / 1.745 / 2.269 / 2.443 / π / π rad/s |
| 额定力矩 | 200 N·m（URDF 里统一写的） |
| 连杆质量 | 4.856 / 3.394 / 4.032 / 3.394 / 4.032 / 1.529 / 2.404 / 0.259 kg（link_0…link_7，URDF 自带） |
| 网格 | visual = `.dae`，collision = `.stl` |

### 4.2 内镜（KUKA 末端）

```
法兰 lbr_link_ee
  └─ 沿法兰 +Z 平移 0.030 m        → 杆基座 scope_shaft
       └─ 沿法兰 −Y 方向延伸 0.375 m → 杆尖 scope_tip
            └─ 杆基座起 0.275 m 处 = RCM 点 scope_rcm（距杆尖 0.100 m）
```

| 参数 | 值 | 备注 |
|---|---:|---|
| 杆半径 | 0.006 m | 圆柱基元，无网格依赖 |
| 杆长 `tool_length` | 0.375 m | |
| 安装偏移 `tool_offset` | 0.030 m | 沿法兰 +Z |
| 杆轴方向 | **−法兰 Y** | `lbr_scope_mount` 的 rpy = `(π/2, 0, 0)` |
| RCM 轴向位置 `rcm_axial` | 0.275 m | 从杆基座算 |
| 杆尖 → RCM | 0.100 m | = 375 − 275 |
| 杆质量 | 0.15 kg（估计） | 6 mm 实心钢约 0.33 kg，铝约 0.11 kg |

URDF 帧：`kuka_scope_shaft`（杆基座）、`kuka_scope_tip`、`kuka_scope_rcm`。
`scope_connector` 是法兰上的黑色转接件，**只有 visual，没有碰撞和惯量**。

### 4.3 UR5（器械臂）

| 项 | 值 |
|---|---|
| 自由度 | 6（`shoulder_pan/lift`、`elbow`、`wrist_1/2/3`） |
| 关节限位 | ±2π（elbow ±π） |
| 最大关节速度 | π rad/s |
| 额定力矩 | 肩/肘 150 N·m，腕 28 N·m |
| 连杆质量 | 4.0 / 3.7 / 8.393 / 2.33 / 1.219 / 1.219 / 0.1879 kg |
| 零位 `tool0` 距基座 | 0.839 m |
| 网格 | visual = collision = `.stl`（`meshes/ur5/*.stl`） |

`tool0` 是法兰坐标系：`flange → tool0` 的 rpy 为 `(π/2, 0, π/2)`。

### 4.4 420048 长尖钳（UR 末端，4 DOF）

```
UR tool0
  └─ 安装变换（§4.5）
       └─ adapter_base（控制盒 / 转接座，root）
            └─ +0.0744 m → base_link（器械后段壳体）
                 └─ +0.4704 m → roll_link（腕根，绕杆轴自转）
                      ├─ 杆身挂在 roll_link 上，沿 −Z 往回 0.421 m 到壳体
                      └─ +0.0091 m → yaw_link（腕）
                           └─ 钳尖参考点：沿 +Y 0.0240 m（闭合位）
```

| 参数 | 值 | 备注 |
|---|---:|---|
| 自由度 | 4：roll / pitch / yaw / jaw | jaw 由 `jaw_left`、`jaw_right` 以 `mimic 0.5` 跟随 |
| roll | −260° … +260° | 绕杆轴 |
| pitch | ±80° | |
| yaw | ±80° | |
| jaw | **−20° … +80°** | 默认张开 60° |
| 杆长（可见段） | 0.420 m | 壳体前端 → 腕根，实测规格 |
| roll 轴到 adapter 根 | 0.4704 m | |
| 钳尖（闭合）到 adapter 根 | **0.5779 m** | 与 420048_model 的 503.5 mm（自 base_link）一致 |
| 钳尖到 `tool0`（欧氏） | ≈ 0.537 m | 见 §7.1 |
| 器械包络（adapter 起） | x −15.8…27.3、y ±34.1、z −56.2…577.9 mm | 与器械支架做干涉检查时用 |

> 钳头几何是 dVRK 的 Cadiere 抓钳改的**参数化 Long Tip**，不是 Intuitive 官方 420048 CAD；
> 腕部/壳体来自 dVRK 原厂网格，可信度高。详见 `models/instrument_420048/` 的说明。

### 4.5 UR 末端 → 器械的安装变换

`config/scene.json → instrument` 里有完整数值，这里摘要：

| 表达方式 | 值 |
|---|---|
| 平移（tool0 系） | `(-0.043594, -0.041419, +0.141000)` m |
| 控制台 / scipy 的内旋 XYZ（度） | `(-90.0, 46.28, 90.0)` |
| **URDF 固定轴 rpy（度）** | **`(-43.72, 90.00, 0.00)`** |
| URDF 固定轴 rpy（rad） | `(-0.76304, 1.57080, 0.0)` |

⚠️ 这两个 rpy **不是同一个东西**。控制台（three.js `Euler('XYZ')`）和
`ur_rcm_qp.py`（`scipy Rotation.from_euler("XYZ")`）用的都是**内旋** XYZ
（`R = Rx·Ry·Rz`），而 URDF 的 rpy 是固定轴 XYZ（`R = Rz·Ry·Rx`）。
本包已经换算成 URDF 值；如果你从控制台抄参数，别直接填进 URDF。

一个有用的结论：换算后 **pitch = 90°**，即**器械轴严格垂直于法兰 +Z 轴**，
在 tool0 的 XY 平面内偏 43.72°。也就是说器械不是顺着法兰方向出去的：
安装点先沿法兰 +Z 偏 0.141 m，器械再从那里侧向伸出——仿真里这个力臂别忽略。

---

## 5. 关节与驱动

### 5.1 命名

组合场景统一加了前缀，单臂 URDF 里是原名：

| 场景里的名字 | 单臂 URDF 原名 |
|---|---|
| `kuka_lbr_link_0 … 7`、`kuka_lbr_link_ee` | `lbr_link_0 … 7`、`lbr_link_ee` |
| `kuka_lbr_A1 … A7` | `lbr_A1 … A7` |
| `kuka_scope_shaft / _tip / _rcm / _connector` | 同名 |
| `ur_base_link`、`ur_shoulder_link` … `ur_tool0` | `base_link`、`shoulder_link` … `tool0` |
| `ur_shoulder_pan_joint …` | 同名 |
| `instr_adapter_base`、`instr_base_link`、`instr_roll_link`、`instr_pitch_link`、`instr_yaw_link`、`instr_jaw_frame`、`instr_jaw_left_link`、`instr_jaw_right_link` | 去掉 `instr_` |
| `instr_roll / pitch / yaw / jaw / jaw_left / jaw_right` | 同名 |

### 5.2 关节（17 个驱动 + 2 个 mimic）

```
KUKA : kuka_lbr_A1 … A7
UR5  : ur_shoulder_pan_joint, ur_shoulder_lift_joint, ur_elbow_joint,
       ur_wrist_1_joint, ur_wrist_2_joint, ur_wrist_3_joint
器械 : instr_roll, instr_pitch, instr_yaw, instr_jaw
       instr_jaw_left / instr_jaw_right  ← mimic jaw×0.5，不要单独驱动
```

PyBullet 不实现 `<mimic>`，两种处理：

```python
# 方案 A：只驱动 jaw，再用齿轮约束把两片钳连上
c = p.createConstraint(robot, jaw_idx, robot, jaw_l_idx, p.JOINT_GEAR,
                       [0,0,1], [0,0,1], [0,0,0])
p.changeConstraint(c, gearRatio=-2.0)   # jaw_left = 0.5 * jaw
```

```python
# 方案 B：每步手动 setJointMotorControl2(jaw_left, position=0.5*q_jaw)
```

### 5.3 真实适配器的 4×4 耦合（可选）

如果要模拟「舵机角 → 关节角」这一层（`config/instrument_420048_dvrk.json`）：

```
q = K · a        a = K⁻¹ · q
K = [[-1.5632, 0,       0,       0     ],
     [ 0,      1.0186,  0,       0     ],
     [ 0,     -0.8306,  0.6089,  0.6089],
     [ 0,      0,      -1.2177,  1.2177]]
```

纯运动学仿真**不需要**这一层，直接把 `q`（物理关节角）给 URDF 就行。

---

## 6. 参考位姿怎么用

`config/reference_poses.json`：

```python
kuka  = [1.9553, 0.5742, -0.2686, -1.4501, 1.8135, -1.5629, 1.2489]
ur    = [0.0993, -1.0593, -1.6334, -2.0632, 1.5461, -2.2182]
instr = [0.0739, -0.6338, 0.7331, 1.0472]   # roll, pitch, yaw, jaw (rad)
```

- 这些是**硬件读数**，直接对应 URDF 的物理关节角。
- `instr` 的 jaw = 1.0472 rad = 60°（默认张开）。
- `check_scene.py` 默认就用这组位姿，输出见 §8。

### 6.1 抓一组真正同步的双臂位姿

上面这组是「不同时刻」的。等两台臂摆到真实配合姿态后，在控制台运行的情况下：

```bash
python3 scripts/capture_pose.py        # 需要 http://127.0.0.1:8776 在跑
```

它会依次让控制台保存两台臂的当前位姿（间隔 ~1 s，可 `--wait 0.1` 调小），
写成 `config/reference_poses_synced.json`，并当场打印内镜尖、RCM、器械尖的世界坐标
和两者距离。之后：

```bash
python3 scripts/check_scene.py --pose config/reference_poses_synced.json
```

这是拿到「一次真实双臂动作」的正确方式；用它替换 `reference_poses.json`
就能让所有脚本以真实配合姿态为准。

---

## 7. 已知差异 / 容易踩的坑

### 7.1 控制台 TCP 与几何钳尖差 39.4 mm ⚠️

- 几何钳尖（闭合位）：距 `adapter_base` 根 **0.5779 m**；
- 控制台 / `ur_rcm_qp.py` 的 `TIP_OFFSET`：**0.5385 m**，即控制点落在腕关节
  （roll 轴）后面 6.3 mm，比真实钳尖**短 39.4 mm**。

本包同时给了两个帧：

| 帧 | 位置 | 用途 |
|---|---|---|
| `instr_tip` | 闭合钳尖（真实几何） | 碰撞、可视、手术动作 |
| `instr_tcp_console` | 控制台控制点（0.5385 m） | 复现现有遥操作/RCM 行为 |

做算法对接时先确认对方要哪一个。如果按控制点做 RCM 插入深度，实际钳尖会比预期
多伸出去 39 mm——上台前务必核对。

### 7.2 器械安装的 rpy 是内旋 XYZ

见 §4.5。控制台和 `ur_rcm_qp.py` 都是内旋；URDF 是固定轴。本包已换算。

### 7.3 控制台显示把器械关节角砍了一半

`touchx_console_v2/static/app.js` 的 `_writeInstrumentModelTo()` 为了好看：
`roll/pitch/yaw` 取 **−0.5 倍**，`jaw` 取 `0.5×(q + 20°)`。
**这只是显示**；仿真请用 §6 的物理值。

### 7.4 jaw 的 mimic

见 §5.2。另外 `instr_tip` 是按**闭合位**定义的固定帧，jaw 张开时真实钳尖会略短
（60° 时约短 3 mm），需要精确末端位置就自己在 `jaw_frame` 上按 jaw 角算。

### 7.5 质量/惯量

- KUKA、UR5 的惯量来自 URDF 原文件（可信）。
- 内镜杆 0.15 kg、器械各连杆 0.005–0.35 kg 都是**估计值**，由
  `build_scene.py` 按 STL 包围盒 + 假设质量生成。接触力/力矩类 reward 会受它影响，
  有实测值请直接改 `INSTRUMENT_MASS`。
- 器械各 link 原始 URDF **完全没有惯量**，本包在组合场景里补了，否则 PyBullet
  会把它当无质量刚体。

### 7.6 KUKA 的 DAE 视觉网格

`scene_dual_arm.urdf` 里 KUKA visual 是 `.dae`（PyBullet / Isaac / Gazebo 都认）。
MuJoCo、trimesh、部分轻量加载器只认 STL/OBJ → 用 `scene_dual_arm_stl.urdf`，
它把 visual 换成了同目录的 collision `.stl`（外形一致，面数更低）。

### 7.7 器械的碰撞体是简化过的

- 杆：半径 4.2 mm、长 421 mm 的**圆柱**（不是 8 万面的壳体网格）；
- 钳头：用 STL 网格；
- 控制盒 `adapter_base`：**没有碰撞体**（160k 面的网格，纯视觉）。
需要控制盒碰撞就自己加个 box。

### 7.8 两台臂不是同一时刻的姿态

见 §3.3。

### 7.9 版本差异

`touchx_console_v2` 有多个 `*_backup_*` 目录，`poses.json`/`settings.json` 也在变。
本包取的是 2026-12-05 时工作区里的**当前版本**（`touchx_console_v2/`，非备份）。
`manifest.json` 里记了每个源文件的路径和 sha256。

---

## 8. 自检

```bash
python3 scripts/check_scene.py
```

预期（节选）：

```
link=36  joint=35  可驱动关节=19
kuka_base             0.0200  -0.8400   0.1750
kuka_scope_tip       -0.8242  -0.8363   0.4149
kuka_scope_rcm       -0.7519  -0.8264   0.4832
ur_tool0             -0.9972  -0.3862   0.5437
instr_tip            -0.9930  -0.8860   0.3672
...
最大偏差 0.00e+00 m
```

同时会检查：单一根节点、无悬空 link、所有 mesh 文件存在、关键点和 `config/scene.json`
一致（容差 1e-6 m），不一致就返回非 0。

---

## 9. 各仿真器

细节见 [`docs/porting_notes.md`](docs/porting_notes.md)，这里只列最关键的：

| 仿真器 | 用哪个文件 | 注意 |
|---|---|---|
| PyBullet | `scene_dual_arm.urdf` | `useFixedBase=True`；mimic 要自己接 |
| Isaac Sim / Isaac Lab | `scene_dual_arm.urdf` | 用 URDF Importer；关节名带前缀 |
| MuJoCo | `scene_dual_arm_stl.urdf` → `urdf2mjcf` | 只认 STL/OBJ；mimic 不导 |
| Gazebo | `scene_dual_arm.urdf` | 已去掉 `ros2_control` 插件块 |
| 只做运动学 | `scripts/fk.py` | 纯 numpy，不用装仿真器 |

---

## 10. 来源与许可

| 内容 | 来源 | 许可/可信度 |
|---|---|---|
| KUKA iiwa7 URDF/网格 | `lbr_fri_ros2_stack`（xacro 生成） | 上游开源；DAE 视觉网格 |
| UR5 URDF/网格 | Universal Robots 官方描述 | 上游开源 |
| 内镜杆 | TouchX3D `app.js` 里的 `CylinderGeometry(.006,.006,1,16)` + 现场参数 | 参数化，精确 |
| 黑色转接件 | `connector_model/connector.stl`（mm 单位） | 扫描/建模件 |
| 420048 器械壳体/腕 | dVRK `dvrk_model/meshes`（CISST 许可） | 原厂网格，可信 |
| 420048 钳头 | dVRK Cadiere 钳改的参数化 Long Tip | **不是官方 420048 几何** |
| 420048 运动学/耦合 | dVRK `LONG_TIP_FORCEPS_420048.json` | 官方参数 |
| 基座布局/安装偏移 | TouchX3D 现场标定 | 以现场为准 |

> dVRK 的 CAD（`src/dvrk-ros-main/dvrk_model/cad/**`）版权未定，**没有**放进本包。
> 本包里只有 dVRK 的网格（CISST 许可，分发请保留声明）和参数文件。

---

## 11. 改参数

| 想改什么 | 改哪里 | 然后 |
|---|---|---|
| 基座位置 / yaw | `config/scene.json → bases`（或 `build_scene.py` 的 `LAYOUT`） | `python3 scripts/build_scene.py` |
| 内镜长度 / 插入深度 | `models/kuka_iiwa7_scope/kuka7_scope.urdf` 的 `scope_shaft`/`scope_tip_joint`/`scope_rcm_joint` | 直接生效 |
| 器械安装偏移 | `config/scene.json → instrument.mount_*` | `build_scene.py` |
| 器械质量 | `build_scene.py` 的 `INSTRUMENT_MASS` | `build_scene.py` |
| 关节限位 | 对应单臂 URDF | 重新生成场景 |

`build_scene.py` 只读本包内的文件，不会去动 TouchX3D 原工程。