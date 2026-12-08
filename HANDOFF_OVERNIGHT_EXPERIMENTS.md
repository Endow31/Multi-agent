# HANDOFF: 过夜批量实验、临床外部指标、Theorem 1 轨迹验证与 TouchX 真实双臂运动学闭环验证

> **项目根目录**：`/home/endow/projects/Multi-agent`
> **Python 解释器**：统一使用 `/home/endow/projects/Multi-agent/sofa_sim/.venv/bin/python`（已内置 SOFA v26.06、NumPy、SciPy、OSQP、Matplotlib、PIL，且已验证可直接运行 `touchx_sim_bundle_20261205/scripts/check_scene.py`）。
> **生成时间**：2026-12-05

---

## 0. 绝对红线与执行纪律（务必严格遵守）

1. **严禁修改以下受保护目录/文件**：
   - `TRO/` 下所有文件（尤其是 `TRO/manuscript.tex`、`TRO/manuscript.pdf`、`TRO/references.bib`、`TRO/figure/Fig1–Fig5.pdf`）——论文主稿与 5 张 Times New Roman 矢量图已定稿，**本次一律不动**；
   - `touchx_sim_bundle_20261205/` 下所有原始模型、配置与脚本——**只读引用**，任何新代码与输出都写到 `sofa_sim/` 下；
   - v6.2 原始目录与文件（`README.md`, `SPEC_v62.md`, `sim/`, `figures/`, `tools/`, `backup/`, `reference/`, `report/TRO_report.{md,html,docx}`）。
2. **不要执行 `git commit` 或 `git push`**，所有结果落盘并写明校验日志，留待第二天人工复核后统一入库。
3. **零编造原则**：所有指标、通过率、关节裕度、碰撞间距必须来自真实代码运行结果并序列化到 JSON；如果某组配置不可达或出现约束违背，**如实记录并分析原因**，严禁偷偷放宽阈值或手改数字。
4. **所有新生成图片风格要求**：统一使用 **Times New Roman** 衬线字体（`font.family="serif"`, `font.serif=["Times New Roman", "Nimbus Roman"]`, `mathtext.fontset="stix"`），导出 300 DPI PNG 与矢量 PDF，并在生成后逐张检查有无文字重叠或截断。

---

## 1. 真实双臂平台素材包解析（`touchx_sim_bundle_20261205/`）

已对 `touchx_sim_bundle_20261205/` 的 `README.md`、`config/scene.json`、`config/reference_poses.json`、`docs/porting_notes.md` 与 `scripts/fk.py`、`scripts/check_scene.py` 完成核验（`check_scene.py` 实测通过，最大偏差 `0.00e+00 m`）。核心事实与**必须避开的坑**如下：

### 1.1 世界坐标系与基座布局（右手系、Z 向上、单位 `m / rad / kg`）
- **KUKA LBR iiwa 7 R800（持镜臂，7 DoF `kuka_lbr_A1..A7`）**：
  - 基座位姿：`x = +0.020 m, y = -0.840 m, z = +0.175 m`（垫高 175 mm），`yaw = +90°`。
  - 关节限位：`A1/A3/A5 ∈ [-2.9496, +2.9496]`，`A2/A4/A6 ∈ [-2.0769, +2.0769]`，`A7 ∈ [-3.0369, +3.0369]` rad。
  - **内镜安装链**：法兰 `kuka_lbr_link_ee` → 沿法兰 `+Z` 偏 `0.030 m` → 杆基座 `kuka_scope_shaft` → **沿法兰 `-Y`（局部 `+Z` of `kuka_scope_shaft`）** 伸出 `tool_length = 0.375 m` 至杆尖 `kuka_scope_tip`（半径 `6 mm`）。标称 RCM 帧 `kuka_scope_rcm` 距杆基座 `0.275 m`（距杆尖 `0.100 m`）。
  - **冗余自由度**：固定世界 RCM 点（2 维横向约束）+ 30° 内镜 4-DoF 位姿（3 维杆尖位置或 2 维轴向 + 1 维插深 + 1 维轴向滚转）= 6 维任务约束，KUKA 7-DoF 保留 **1 维零空间冗余**，可用于避关节限位、提可操作度及增大双臂体外间距。
- **UR5 + dVRK 420048 长尖钳（牵拉臂，6 + 4 = 10 DoF）**：
  - 基座位姿：`x = -0.910 m, y = -0.140 m, z = 0.000 m`，`yaw = +90°`（两臂基座直线距离 **`1.177 m`**，无相对旋转）。
  - 关节：`ur_shoulder_pan_joint`, `ur_shoulder_lift_joint`, `ur_elbow_joint`, `ur_wrist_1/2/3_joint`（限位 `±2π`，`elbow ±π`）+ 器械 4 关节 `instr_roll`（`±260°`）, `instr_pitch`（`±80°`）, `instr_yaw`（`±80°`）, `instr_jaw`（`-20°..+80°`，`jaw_left`/`jaw_right` 为 `mimic 0.5×jaw`，不要单独驱动）。
  - **器械侧向安装**：挂载在 `ur_tool0` 的 `(-0.043594, -0.041419, +0.141000) m`，URDF 固定轴 `rpy = (-43.72°, +90.00°, 0.00°)`（器械杆严格垂直于法兰 `+Z`，杆长 `0.420 m`，闭合钳尖 `instr_tip` 距 `adapter_base` `0.5779 m`）。
- **免仿真器纯 NumPy 运动学引擎**：
  - 直接 `sys.path.insert(0, "touchx_sim_bundle_20261205/scripts"); from fk import Urdf`，加载 `scene_dual_arm.urdf` 即可精确计算全部 36 个 link 的 `4×4` 世界位姿及解析/数值雅可比，无需依赖 ROS2 或 PyBullet（若环境已装 `pybullet`，可选额外导出 PyBullet 可视化帧，但核心验证脚本不得强依赖 GUI）。

### 1.2 四个必须避开的坑
1. **坑 1（TCP 差 39.4 mm）**：UR 端存在 `instr_tip`（真实闭合钳尖，距 `adapter_base` `0.5779 m`）与 `instr_tcp_console`（控制台旧控制点 `0.5385 m`，短 `39.4 mm`）。**所有手术牵拉轨迹跟踪、组织接触与体外防碰撞一律使用 `instr_tip`**（并在报告中注明该 39.4 mm 差异）。
2. **坑 2（参考位姿不同步）**：`config/reference_poses.json` 中 KUKA 与 UR 的关节角相隔 4.3 小时保存，不是同步合作位姿（两杆尖相距 `182 mm`）。因此，**请将 SOFA B2 胆囊术区坐标系配准到两臂共同的舒适可达术区中心**（例如以 `kuka_scope_rcm` 和两臂参考末端中点附近 `p_roi_world ≈ (-0.88, -0.84, 0.36) m` 为基准做刚体配准，并对端口 `L_low` / `U_mid` 分别验证），**切勿把 `reference_poses.json` 当作同步真值**。
3. **坑 3（器械显示角 vs 物理角）**：直接使用物理弧度角，不要乘控制台前端显示的 `-0.5` 缩放系数。
4. **坑 4（`adapter_base` 简化碰撞包络）**：URDF 中 `instr_adapter_base`（器械驱动盒）为省算力去掉了碰撞网格；在体外防碰撞检查时，请按照 README §4.4 给出的真实包络尺寸（`x ∈ [-15.8, +27.3] mm`, `y ∈ [-34.1, +34.1] mm`, `z ∈ [-56.2, +74.4] mm`）为其加上保守胶囊体/OBB 代理，并把 KUKA 7 个连杆 + 内镜杆（半径 `6 mm`）与 UR5 6 个连杆 + 器械驱动盒 + 器械杆（半径 `4.2 mm`）的胶囊体最小间距一并计算。

---

## 2. 四项过夜任务详细规格

请按 **Task 1 → Task 2 → Task 3 → Task 4** 的顺序执行（彼此独立，每完成一项先验证 JSON 与图表落盘）。

---

### Task 1（高优先）：Benchmark 2 外部临床金标准指标后处理评估
**背景与目标**：消除 T-RO 审稿人对“自定可见度指标 $V$ 与控制器目标循环论证（metric circularity）”的质疑，计算**完全未进入控制目标函数**的两项腹腔镜胆囊切除术临床下游指标：
1. **2-D 胆囊管–胆囊动脉像素/角分离度（Duct–Artery Visual Separation）**：在最终 30° 内镜投影成像平面（按真实双目内镜标定参数 $1280\times 720$, $f = 791.1\text{ px}$ 投影，同时记录标准化归一化视场距离与世界 3-D 垂直视线间距 mm）上，计算**所有可见（未被胆囊遮挡且在视场内）的胆囊管中心线点集**与**可见胆囊动脉中心线点集**之间的：
   - 最小 2-D 图像间距 $d_{\text{sep,min}}$（px）与中位 2-D 间距 $d_{\text{sep,med}}$（px）；
   - 是否满足临床可分辨判据（双管各自可见比例 $\ge 80\%$ 且 $d_{\text{sep,med}} \ge 15\text{ px}$，同时报告不同阈值 10 / 15 / 20 px 敏感性）。
2. **$\ge 5\text{ mm}$ 无遮挡连续施夹窗口可行性（Clip-Window Feasibility）**：沿胆囊管和胆囊动脉两条中心线分别检测是否存在**连续长度 $\ge 5.0\text{ mm}$** 的区段，满足：
   - 该区段内全部采样点均从 30° 镜尖无遮挡可见且位于安全视场内；
   - 该区段与胆囊网格、肝床表面及另一条脉管之间留有足够施夹净空（分别统计净空阈值 $\ge 1.5\text{ mm}$ 和 $\ge 2.0\text{ mm}$ 下的通过率）；
   - 双管同时存在合格施夹窗口记为 `dual_clip_feasible = True`。

**实现要求**：
- 新建脚本：`sofa_sim/eval_clinical_metrics.py`。
- 评估范围：Benchmark 2（`kappa=1.0, delta=30.0`），端口 `L_low` 和 `U_mid`，10 个随机种子（`seed=0..9`，与 `v7_adaptive.py` 严格一致），对比 5 种方法：
  - `B_fixed`（Fixed Scope）
  - `B_serial_fair`（Serial Fair）
  - `C_pareto_3d`（Rollback FD-QP）
  - `C_adaptive_nocbf`（Ours w/o DT-CBF）
  - `C_adaptive_cbf`（Ours Full，以及可选加一组 `Ours Robust Thm. 1`：`use_robust_cbf=True`）
- 统计检验：对 `Ours (Full)` vs `B_fixed` / `B_serial_fair` / `C_pareto_3d` 计算配对 Wilcoxon 符号秩检验 $p$ 值。
- **产出文件**：
  - `sofa_sim/results/v7_clinical_metrics.json`（含每 seed 原始值 + 组均值/标准差 + Wilcoxon $p$ 值）；
  - `sofa_sim/results/v7_clinical_metrics_table.md`（可直接贴入论文 Section V 的 IEEE 汇总表）；
  - `sofa_sim/figures/fig_v7_clinical_metrics.png` & `.pdf`（Times New Roman 字体，2 联图展示像素分离度与施夹窗口通过率）。

---

### Task 2（高优先）：Theorem 1 Active-Subspace Robust DT-CBF 全量敏感性扫描与收敛曲线
**背景与目标**：当前 `sofa_sim/controller_adaptive_cbf.py` 与 `sofa_sim/v7_adaptive.py` 已内置 `use_robust_cbf: bool` 与 `robust_beta: float` 参数（请先阅读两文件中 `robust_barrier_margins` 的实际签名与参数名，勿破坏默认行为）。本任务对其进行系统性全量实验记录，并为 Theorem 1 生成可进正文或 rebuttal 的过程收敛图。

**实现要求**：
- 新建脚本：`sofa_sim/exp_v7_robust_cbf_sweep.py`。
- 实验矩阵（全部在**精确物理硬边界**下运行，无人工静态收紧：B1 为 `0.30 N / 0.35 / 0.50 mm`，B2 为 `1.50 N / 0.60 / 0.50 mm`，每组 `seed=0..9` 共 10 seeds）：
  - 场景：B1 `L_low`、B2 `L_low`、B2 `U_mid`；
  - 对比变体：`Nominal (delta=0)`、`Robust (beta=0.5)`、`Robust (beta=1.0)`、`Robust (beta=1.5)`；
  - 另加一组**消融对照**：`Full-P Robust (beta=1.0, 不做活跃子空间投影，直接用 3×3 完整 P_k 最大特征值)`——用实测数据定量验证 Theorem 1 证明末尾的核心论断（“不做活跃子空间投影时，被锁定轴的 $P_{mm}/\lambda$ 膨胀会导致过度保守、显著拉低可见度 $V$”！）。
- 每步日志记录（至少保存 B2 `L_low` 和 `U_mid` 代表性 seed 的完整逐步序列）：
  - 步号 $k$、活跃子空间最大特征值 $\lambda_{\max}(\bm{P}_{\mathcal{A},k})$、全空间 $\lambda_{\max}(\bm{P}_k)$、力/应变/净空通道的自适应收紧余量 $\delta_{i,k}$、真实力 $F_r(k)$、真实应变 $\varepsilon_{\max}(k)$、可见度 $V(k)$ 与覆盖率 $c_{\text{cov}}(k)$。
- **产出文件**：
  - `sofa_sim/results/v7_robust_cbf_sweep.json`；
  - `sofa_sim/results/v7_robust_cbf_table.md`（包含 `Nominal` vs `Robust(β=0.5/1.0/1.5)` vs `Full-P Robust` 的清晰对比表）；
  - `sofa_sim/figures/fig_v7_thm1_convergence.png` & `.pdf`（Times New Roman 字体，1×3 或 2×2 图：展示 (a) $\lambda_{\max}(\bm{P}_{\mathcal{A},k})$ vs $\lambda_{\max}(\bm{P}_k)$ 随步数演化，(b) $\delta_{F,k}, \delta_{\varepsilon,k}$ 自适应收缩曲线，(c) `Nominal` 撞线/越界 vs `Robust (Thm. 1)` 全程严守物理红线的 $F_r(k)$ / $\varepsilon_{\max}(k)$ 轨迹对比）。

---

### Task 3（核心特色）：基于 `touchx_sim_bundle_20261205` 的真实双臂运动学、RCM 逆解与体外防碰撞验证
**背景与目标**：回答审稿人必然追问的“为什么软组织仿真没把 KUKA iiwa 7 + UR5 双臂实体放进去？真实双臂基座布局下，所规划的 7-DoF 牵拉+30°镜轨迹是否全部关节可达、无奇异、且双臂体外连杆无碰撞？”

**实现要求**：
- 新建脚本：`sofa_sim/verify_dual_arm_kinematics.py`（只读加载 `touchx_sim_bundle_20261205/scene_dual_arm.urdf`、`config/scene.json` 和 `scripts/fk.py`）。
- **步骤 1：术区世界坐标系配准**
  - 读取 `config/scene.json` 中的两臂基座、内镜参数（`length=0.375 m`, `rcm_axial=0.275 m`）和 420048 器械参数（使用真实钳尖 `instr_tip`）。
  - 将 SOFA Benchmark 2 的解剖参考系（目标中心 `GB_TARGET_CENTER`、牵拉起点、腹腔镜端口 `L_low` 与 `U_mid`）通过刚体变换 $T_{\text{world}\leftarrow\text{sofa}}$ 配准到真实实验台面的双臂共享可达工作区（例如术区目标放在台面 `z ≈ 0.32–0.38 m`、位于 KUKA 与 UR5 共同舒适区，腹壁戳卡 RCM 位于术区上方并使内镜杆自然朝向术区；请先做一个快速工作区可达性初筛，记录确切的 $T_{\text{world}\leftarrow\text{sofa}}$ 参数以便复现）。
- **步骤 2：双臂整条闭环轨迹逆运动学（IK）重放与验证**
  - 从 `v7_adaptive.py` 导出 B2 `L_low`（10 seeds）与 B2 `U_mid`（10 seeds）上 `Ours (Full)`（`use_cbf=True`）及 `Ours (Robust Thm. 1)` 的完整逐帧轨迹（每帧含：3-D 牵拉目标位移 $\bm{p}_{g,k}$、30° 腹腔镜杆尖 `tip`、杆轴 `axis`、光学 `up` 向量、戳卡 `P_port`）。
  - **KUKA iiwa 7 R800（7-DoF 持镜臂）冗余 RCM-IK**：
    - 硬任务（6 维）：内镜杆通过世界固定戳卡 RCM 点（横向距离误差 $< 0.5\text{ mm}$）、杆尖 `kuka_scope_tip` 跟踪 SOFA 规划杆尖位置（位置误差 $< 0.5\text{ mm}$）、内镜轴向滚转角匹配规划 `up` 向量（误差 $< 0.5^\circ$）。
    - 零空间次任务（1 维冗余）：最大化关节限位中心裕度 + 避免靠近 UR5 臂体（梯度投影阻尼最小二乘 / Scipy SLSQP 或迭代 DLS-IK，从上一帧热启动保证关节轨迹 $C^1$ 连续无跳变）。
  - **UR5 + dVRK 420048（6 + 3 = 9 定位/姿态 DoF 牵拉臂）IK**：
    - 至少验证两种模式中的**真实微创 RCM 模式（推荐主模式）**：为 UR5 器械杆在腹壁侧方配置一个固定器械戳卡 RCM 点 `P_port_ur`（距内镜戳卡合理临床间距 `80–120 mm`），用 UR5 6 轴实现器械杆过 `P_port_ur` 的 4-DoF 杆位姿 + 420048 腕部 `roll/pitch/yaw` 精确跟踪 `instr_tip` 到达牵拉目标 $\bm{p}_{g,k}$（误差 $< 0.5\text{ mm}$），并保持全部关节在 URDF 物理限位内（注意 `instr_pitch/yaw ∈ [-80°, +80°]`, `instr_roll ∈ [-260°, +260°]`）。
    - 若时间充裕，可同时输出“无器械戳卡自由空间模式”作为对照。
- **步骤 3：全指标量化校验**
  - 逐帧统计并输出：
    1. **轨迹 IK 成功率（%）**、KUKA RCM 最大/均方根偏差（mm）、杆尖与钳尖跟踪误差（mm）、UR 器械 RCM 偏差（mm）；
    2. **关节限位裕度**：KUKA 7 轴、UR5 6 轴、420048 3 腕轴距软/硬限位的最小裕度（deg / %）；
    3. **最大关节角速度**（按实际 `20 Hz` 步长换算 `rad/s`，对比 KUKA `1.71–π rad/s` 与 UR5 `π rad/s` 额定速度极限）；
    4. **最小可操作度（Yoshikawa manipulability $\sqrt{\det(JJ^\top)}$）**；
    5. **体外双臂全连杆防碰撞最小净空（mm）**：计算 KUKA 全连杆（`link_0..7` + `scope_shaft` 半径 6 mm）与 UR5 全连杆（`base..wrist3` + `adapter_base` 保守包络盒 + `instr_rod` 半径 4.2 mm）之间的全帧最小欧氏距离，确认全程严格无碰撞（$> 0$，记录最小值及对应连杆对）。
- **产出文件**：
  - `sofa_sim/results/dual_arm_kinematics_check.json`（含配准矩阵 $T_{\text{world}\leftarrow\text{sofa}}$、所有 20 条轨迹统计量及代表性逐帧关节轨迹，后续可直接喂给 PyBullet / 真机回放）；
  - `sofa_sim/results/dual_arm_kinematics_summary.md`；
  - `sofa_sim/figures/fig_v7_dual_arm_kinematics.png` & `.pdf`（Times New Roman 字体，多视角 3-D 双臂骨架叠加术区 + 关键指标随步数演化曲线：RCM 误差、关节限位占比、双臂最小体外净空 mm）。

---

### Task 4（顺手收尾）：修复旧版汇报画廊 `sofa_sim/figures/fig_v7_b2_gallery.png` 的空心管
**背景与目标**：论文 `TRO/figure/Fig3_b2_gallery.pdf` 已经彻底替换为新渲染的 100% 封口管，但 `sofa_sim/make_v7_extra_figures.py` 第 61–62 行仍引用历史未封口图片 `../results/renders/gb_L_low_C_pareto.png` 和 `gb_U_mid_C_pareto.png`，导致旧版汇报图 `sofa_sim/figures/fig_v7_b2_gallery.png` 中仍有空心管。

**实现要求**：
- 修改 `sofa_sim/make_v7_extra_figures.py` 的 `gallery()` 函数，将第 61–62 行改为使用当前已封口场景渲染的 `Ours (Full)`（`C_adaptive_cbf`）在 `L_low` 与 `U_mid` 的 30° 视图（可复用 `TRO/make_figures.py` 中 `fig3()` 的渲染逻辑，保存至 `sofa_sim/results/renders/gb_L_low_ours_v7.png` 与 `gb_U_mid_ours_v7.png`），统一更新标题与 Times New Roman 字体，重新生成 `sofa_sim/figures/fig_v7_b2_gallery.png`。
- 运行验证确保 6 幅子图全部清晰、封口无空心、无越界。

---

## 3. 总验收清单（完成后请汇总写入 `sofa_sim/results/OVERNIGHT_SUMMARY.md`）

完成后请自动生成一份简洁的 `sofa_sim/results/OVERNIGHT_SUMMARY.md`，逐项汇报：
1. **Task 1**：5 种方法在 B2 `L_low` / `U_mid` 上的 2-D 分离度（px / mm）与 $\ge 5\text{ mm}$ 双管施夹窗口通过率（%）+ Wilcoxon $p$ 值；
2. **Task 2**：`Nominal` vs `Robust (β=0.5/1.0/1.5)` vs `Full-P Robust` 的安全率、峰值力/应变、可见度 $V$ 对比表，并给出 `fig_v7_thm1_convergence.png` 视觉检查结论；
3. **Task 3**：`touchx_sim_bundle_20261205` 双臂在 20 条真实闭环轨迹上的 IK 通过率、最大 RCM 误差（mm）、最小关节限位裕度、最大关节速度占比、双臂体外连杆最小间距（mm）及配准位姿说明；
4. **Task 4**：确认 `sofa_sim/figures/fig_v7_b2_gallery.png` 视觉核验全部封口无空心；
5. **红线自检**：运行 `git status` 确认**没有改动** `TRO/`、`touchx_sim_bundle_20261205/` 和任何 v6.2 原文件，且未执行 `git commit`。
