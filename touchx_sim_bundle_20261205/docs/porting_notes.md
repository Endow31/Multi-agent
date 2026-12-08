# 各仿真器导入说明

本包里的 URDF 都是**标准 URDF**：米 / 弧度，relative mesh 路径，单一根节点 `world`。
下面只写和本包具体相关的东西，通用的 URDF 导入流程不重复。

所有命令都假设当前目录是本包根目录。

---

## 1. PyBullet

```python
import pybullet as p
import pybullet_data

p.connect(p.GUI)
p.setAdditionalSearchPath(pybullet_data.getDataPath())

robot = p.loadURDF("scene_dual_arm.urdf", useFixedBase=True)
p.setGravity(0, 0, -9.81)
```

### 1.1 关节索引

PyBullet 的 joint index 是**按 URDF 里 joint 出现顺序**排的，而且固定关节也算一个（`jointType == p.JOINT_FIXED`）。
按名字找最稳：

```python
name2idx = {}
for i in range(p.getNumJoints(robot)):
    info = p.getJointInfo(robot, i)
    name2idx[info[1].decode()] = i

kuka_joints  = [name2idx[f"kuka_lbr_A{i}"] for i in range(1, 8)]
ur_joints    = [name2idx[n] for n in (
    "ur_shoulder_pan_joint", "ur_shoulder_lift_joint", "ur_elbow_joint",
    "ur_wrist_1_joint", "ur_wrist_2_joint", "ur_wrist_3_joint")]
instr_joints = [name2idx[n] for n in ("instr_roll", "instr_pitch", "instr_yaw", "instr_jaw")]
```

### 1.2 mimic（钳的两片）

PyBullet 不读 `<mimic>`。只驱动 `instr_jaw`，然后：

```python
jl = name2idx["instr_jaw_left"]
jr = name2idx["instr_jaw_right"]
cj = name2idx["instr_jaw"]

# 齿轮约束：jaw_left = 0.5 * jaw，jaw_right = 0.5 * jaw
c1 = p.createConstraint(robot, cj, robot, jl, p.JOINT_GEAR, [0, 0, 1], [0, 0, 1], [0, 0, 0])
p.changeConstraint(c1, gearRatio=-2.0, maxForce=1.0)
c2 = p.createConstraint(robot, cj, robot, jr, p.JOINT_GEAR, [0, 0, 1], [0, 0, 1], [0, 0, 0])
p.changeConstraint(c2, gearRatio=-2.0, maxForce=1.0)
```

注意 `jaw_right` 在 URDF 里相对 `jaw_left` 多转了 180°（`rpy="3.1415927 0 0"`），
齿轮比按你实际看到的开合方向再调符号。懒人做法：每步 `resetJointState` 直接写
`q_jaw*0.5`。

### 1.3 无质量 link

组合场景里器械每个 link 都补了估计惯量，PyBullet 不会再把它们当静态体。
如果你把 `<inertial>` 删了，记得给 `p.URDF_USE_INERTIA_FROM_FILE` 之外的兜底质量，
否则接触求解会异常。

### 1.4 固定基座

`useFixedBase=True` 会把根 link `world` 固定。两台臂的基座是 fixed joint 连到 `world`，
所以一起被固定——这正是我们想要的。

### 1.5 可视化的快速检查

`python3 scripts/pybullet_view.py` 会打开 GUI 并生成 7+6+4 个关节滑块，方便手拨。

---

## 2. Isaac Sim / Isaac Lab

1. `File > Import > URDF`，选 `scene_dual_arm.urdf`；
2. **不要**勾选 "Fix Base Link" 之外的东西；本场景根节点已经是固定的 `world`；
3. 导入选项里保持 "Merge Fixed Joints" **关闭**，否则 `kuka_scope_rcm`、
   `instr_tip` 这些参考帧会被合并掉；
4. 关节名会带前缀（`kuka_lbr_A1`、`ur_shoulder_pan_joint`、`instr_roll`…），
   在 Articulation 的 DOF 列表里按这个找；
5. 器械的 mimic 需要自己加 `MimicJoint` 或者用两个 drive 同步。

Isaac Lab 里通常再用 USD 重新组织；这个 URDF 只作为几何/惯性来源。

> DAE 在 Isaac 里能读，但首次导入会慢（KUKA 的 8 个 dae 共 ~10 MB）。

---

## 3. MuJoCo

MuJoCo 只认 OBJ/STL，所以用 **`scene_dual_arm_stl.urdf`**：

```bash
pip install mujoco
python -m mujoco.urdf2mjcf scene_dual_arm_stl.urdf -o scene_dual_arm.xml
```

已知会出问题的地方：

| 现象 | 原因 | 处理 |
|---|---|---|
| `mesh ... not found` | 相对路径基准不对 | 在包根目录跑转换，或把 `<mesh filename>` 改成绝对路径 |
| 关节名里的 `:` / 空格 | URDF 合法、MJCF 不合法 | 本包没用特殊字符，正常 |
| mimic 丢失 | MuJoCo 不支持 URDF mimic | 用 `<equality><joint joint1=... joint2=... polycoef="0 0.5 0 0 0"/>` |
| 惯量报错 | 某些 link 惯量为 0 | 本包已补；若你删了 inertial 会复现 |
| DAE 报错 | 用了非 `_stl` 版本 | 换 `scene_dual_arm_stl.urdf` |

手写 MJCF 的话，世界系同样是 Z-up，不需要额外旋转。

---

## 4. Gazebo（gz sim / classic）

- `scene_dual_arm.urdf` 已经去掉了 `ros2_control` 插件块（原文件里指向
  `/home/at3d/catkin_ws/...` 的绝对路径，换机器必炸）。
- 保留的 `<gazebo reference="...">` 只有摩擦系数和 `implicitSpringDamper`，无害。
- 需要 ros2_control 就自己在场景里加，别用原 KUKA 文件里的那份。

---

## 5. 只做运动学（不装仿真器）

```bash
python3 scripts/check_scene.py                 # 参考位姿
python3 scripts/check_scene.py --zero          # 零位
python3 scripts/check_scene.py --pose my.json  # {"kuka_lbr_A1": 0.1, ...}
```

`scripts/fk.py` 只有 ~200 行、只依赖 numpy，可以直接 import：

```python
from fk import Urdf
m = Urdf("scene_dual_arm.urdf")
W = m.fk({"kuka_lbr_A1": 0.2, "instr_jaw": 0.5})
print(W["instr_tip"][:3, 3])       # 钳尖世界坐标
```

---

## 6. 常见坐标问题

### 6.1 世界系是 Z-up

不是 three.js 的 Y-up。控制台里 `group.position.set(x, z, -y)` 做的就是
Z-up → Y-up 的映射；本包直接给 Z-up，别再做一次。

### 6.2 基座 yaw

`T_world_base = Trans(x, y, z) · Rz(yaw)`，绕**世界 Z**。两台臂都是 +90°，
所以它们的局部 X 轴指向世界 +Y。

### 6.3 器械安装 rpy

控制台给的是**内旋** XYZ，URDF 要**固定轴**，本包已换算成
`(-43.72°, 90°, 0°)`。自己重算时：

```python
from scipy.spatial.transform import Rotation
R = Rotation.from_euler("XYZ", [-90.0, 46.28, 90.0], degrees=True).as_matrix()
rpy = Rotation.from_matrix(R).as_euler("xyz", degrees=True)   # 注意是小写 xyz
# -> [-43.72, 90.0, 0.0]，正好是 URDF 的固定轴 rpy
```

### 6.4 内镜轴方向

杆轴是**法兰 −Y**，不是 +Z。URDF 里靠 `lbr_scope_mount` 的 rpy `(π/2,0,0)` 实现。
自己算 `scope_tip` 时别默认沿法兰 +Z。

---

## 7. 性能

| 场景 | 网格量级 | 建议 |
|---|---|---|
| 纯运动学 / RL 观测 | 不需要网格 | 用 `scripts/fk.py` 或 PyBullet 的 `p.DIRECT` |
| 碰撞检测 | 器械控制盒 16 万面 | 已去掉其碰撞；杆用圆柱 |
| 渲染 | KUKA dae ~10 MB | 训练时用 `scene_dual_arm_stl.urdf` 或直接隐藏 visual |
| 多环境并行 | — | 每个 env 复制 URDF 时把 mesh 路径缓存好，别每个 env 重读 DAE |