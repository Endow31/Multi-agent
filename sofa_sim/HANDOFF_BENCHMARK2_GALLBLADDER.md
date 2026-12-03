# Benchmark 2（3D 解剖胆囊–Calot 三角双向耦合场景）交接执行手册

> **致接棒 Agent**：你在 Stage 4 的规范化平板基准（Benchmark 1）完成得非常扎实。现在进入 **Benchmark 2**：在 `sofa_sim/` 下新建一个**真实三维解剖形态 + 双向力学耦合**的腹腔镜胆囊切除（Calot 三角暴露）SOFA 3D FEM 场景，并将现有分层控制器接入做交叉验证。

---

## 0. 绝对红线（严禁违反）

1. **严禁修改 `sofa_sim/` 以外的任何文件**（v6.2 全部只读）；同时**严禁破坏已完成的 Benchmark 1 文件**（`flap_scene.py`、`controller_sofa.py`、`closed_loop_methods.py`、`results/sofa_compare.*`、`results/STAGE4_REPORT.md` 保持可用，新代码统一以 `gb_*` / `gallbladder_*` 命名放在 `sofa_sim/` 下）。
2. **纯 CPU 求解**：继续使用 `source sofa_sim/activate_sofa.sh`（SOFA v26.06.00 + `.venv`），不要装新系统包、不要用 `sudo`、不要启用 SofaCUDA。
3. **先过视觉+物理单样本门禁，再跑批跑对照**：先渲染 30° 硬镜多状态视角（静息遮挡 / 适度暴露 / 过度牵拉）肉眼核验解剖观感与双向力学数值，全部达标后再跑多随机样本对照。
4. **学术诚实红线**：所有结果与负结果如实记录，数字由脚本从 JSON 直出，禁止手抄。

---

## 1. 为什么建 Benchmark 2（核心设计目标）

Benchmark 1 是“长方体平板盖绿色方块 + 单向位移传递”，非常适合机理归因，但面向 IEEE T-RO 还缺真实解剖形态与双向力学耦合。Benchmark 2 必须在保持 **纯 CPU 实时可解（~100–300 Hz，总四面体 ~450–900）** 的前提下，补齐 **3 个真正改变力学与视觉的 3D 解剖要素**：

1. **3D 梨形胆囊实体（Gallbladder FEM）**：带三维曲面与真实体积厚度（胆囊底 Fundus → 体部 Body → 颈部/漏斗部 Infundibulum），静息态自然垂覆在肝床与 Calot 三角上方。
2. **曲面肝床基底（Curved Liver Bed）+ Calot 三角双管结构（Cystic Duct & Cystic Artery）**：
   - 肝床为带凹窝起伏的 3D 曲面（暗红配色）；
   - 目标 ROI 不再是平面绿方块，而是 **两条带真实 3D 半径与解剖主轴的可形变管状/条带结构**：**胆囊管（Cystic Duct，淡黄色）**与**胆囊动脉（Cystic Artery，鲜红色）**，汇向胆囊颈部与肝门方向，直接对应临床 **CVS（Critical View of Safety）** 暴露判据。
3. **真正的双向连续体/弹簧筋膜耦合（去掉单向 `0.85/0.16` 投影）**：
   - **SOFA 架构关键防坑**：必须把 `GallbladderFEM` 与 `CalotStructures` 放在**同一个 `EulerImplicitSolver` + `CGLinearSolver` 父节点下**（或同一耦合求解节点下），并在二者节点之间直接挂接 SOFA 原生 **`StiffSpringForceField`**（双向弹性筋膜纤维）！
   - 这样提拉胆囊时：胆囊体发生 3D 翻转与滚动 → 通过双向筋膜真实拉动并展平下方的胆囊管/胆囊动脉 → **同时筋膜张力的反作用力真实传回胆囊体与牵拉钳**，彻底消除人为单向系数！

---

## 2. 推荐建模方案（防四面体翻转 & 零外部网格软件依赖）

为避免依赖 `gmsh` 或出现负体积四面体导致 SOFA FEM 崩溃，请采用以下 **100% 纯 Python 稳定构造方案**：

### 2.1 3D 梨形胆囊四面体网格（参数化保体积映射）
- 在标准规则网格 `nx=11, ny=7, nz=4`（308 节点，每个六面体拆 5 个四面体 → 约 1,000 个四面体；或 `nx=10, ny=6, nz=3` → 180 节点 / 450 个四面体，推荐先用 `10×6×3` 保证速度 >200 Hz）上，对归一化坐标 $(u, v, w) \in [0, 1] \times [-1, 1] \times [-1, 1]$ 施加平滑单射（diffeomorphism）映射成**梨形胆囊**：
  - 纵向 $x \in [5, 58]\text{ mm}$：`u=0` 为胆囊颈/根部（靠近肝门，窄径约 7 mm），`u=0.7–1.0` 为胆囊体/底部（饱满梨形，宽径约 24–28 mm，厚约 12–16 mm，截面呈平滑椭圆形）；
  - 沿 $z$ 方向微微下拱贴合肝床曲面，使静息态下胆囊体与胆囊底自然遮挡下方位于 $x \in [24, 46]\text{ mm}, y \in [-8, 8]\text{ mm}, z \approx -8\text{ mm}$ 的 Calot 三角双管；
- **强制体积自检**：写入 `TetrahedronSetTopologyContainer` 前，用 NumPy 计算全部四面体有向体积 $V_t = \frac{1}{6}\det(p_1-p_0, p_2-p_0, p_3-p_0)$，若出现负值则统一翻转节点序并断言 $\min(V_t) > 0$！
- **材料与约束**：`TetrahedronFEMForceField(method="large", youngModulus=25000 Pa, poissonRatio=0.45)`；胆囊颈部根端与贴肝床背侧局部节点用软弹簧/固定约束锚定（模拟胆囊床附着，保留自由底/体部可被 3D 掀翻）。

### 2.2 Calot 三角双管（胆囊管 + 胆囊动脉）与双向筋膜耦合
- 在同一个隐式求解节点（`CoupledAnatomy`）下创建两个机械对象或合并拓扑：
  - `GallbladderFEM`（3D 梨形四面体）
  - `CalotBed`（包含**胆囊管** 15 节点链/细长条带 + **胆囊动脉** 15 节点链/细长条带，两者呈约 25–35° 夹角在 Calot 三角内并行延伸，各自用 `OglModel` 渲染为淡黄管状与鲜红管状，总计 30–60 个 ROI 采样点！）
- **双向耦合**：
  - 在 `CoupledAnatomy` 节点下直接添加 `StiffSpringForceField(object1="@GallbladderFEM/dofs", object2="@CalotBed/dofs", spring=...)`：
    - 将胆囊体/颈部底面邻近节点与下方胆囊管/胆囊动脉节点用双向弹簧连接（$\kappa=1$ 启用、$\kappa=0$ 置零，天然保留干净的 $\kappa=0/1$ 对照开关！）；
    - `CalotBed` 自身通过 `RestShapeSpringsForceField` 锚定到深层肝门/肝床（法向刚度高、面内柔顺），并在两端固定于肝门侧。
  - **视觉对象**：
    - 曲面肝床 `LiverBedVisual`（深暗红 `[0.45, 0.16, 0.18]`，带自然曲面起伏）；
    - 胆囊 `GallbladderFEM/Visual`（灰绿/淡橄榄绿 `[0.42, 0.56, 0.36]`，符合腹腔镜下真实胆囊色泽）；
    - 胆囊管 `CysticDuctVisual`（淡黄 `[0.92, 0.82, 0.32]`）；
    - 胆囊动脉 `CysticArteryVisual`（鲜红 `[0.88, 0.18, 0.18]`）。

### 2.3 CVS（安全关键视野）暴露与几何指标接口
- 复用与 Benchmark 1 完全一致的 4-DoF 30° 硬镜 RCM 端口坐标（`L_low`, `U_mid`, `U_left`, `U_right`）、精确射线-三角遮挡（针对胆囊 3D 外表面三角网格）和三条净空（`scope_tissue`, `rod_tissue`, `sight_rod` $\ge 0.5\text{ mm}$）；
- 目标 ROI 点集由**胆囊管采样点 + 胆囊动脉采样点**联合构成：
  - `cover_duct`：胆囊管可见且满足入射角 $\le 65^\circ$ 的比例；
  - `cover_artery`：胆囊动脉可见且满足入射角 $\le 65^\circ$ 的比例；
  - `cover_cvs = min(cover_duct, cover_artery)`（或加权均值，同时报告两者！两条管子都看清才算真正达成 CVS 暴露）；
  - 目标解剖主轴 $\mathbf{t}_O$：取胆囊管主方向向量（天然 3D 解剖方向，用于检验真实解剖下 `roll` 是否会被激活！）。

---

## 3. 分阶段执行与验收门禁

### Phase A：搭建 `sofa_sim/gallbladder_scene.py` 与物理+视觉验收
1. 实现 `SofaGallbladderScene` 类（接口尽量与 `SofaFlapExposureScene` 对齐：`snapshot()`, `restore()`, `settle_to()`, `read_mechanics()`, `evaluate_scope()`, `render_scope_rgb()`, `close()`）。
2. 新建 `sofa_sim/verify_gb_physics.py`，跑完以下 4 项验收：
   - **网格与速度**：断言全部四面体体积 $>0$；100 步纯 CPU 平均帧率 $\ge 100\text{ Hz}$；
   - **双向耦合验证**：证实静息态 `cover_cvs <= 0.10`（被 3D 胆囊遮挡）；对比 $\kappa=0$ vs $\kappa=1$ 牵拉胆囊，确认 $\kappa=1$ 下胆囊管/动脉产生真实拖拽（3–15 mm）且**牵拉钳测得的反作用力 $F_r(\kappa=1) > F_r(\kappa=0)$**（证明是真双向力学耦合，不再是单向传递！）；
   - **抓点杠杆验证**：对比抓持胆囊**颈部/近端** vs **体部/中端** vs **胆囊底/远端**，记录各自达到暴露所需的稳态力 $F_r$（目标合理量级 `0.05–1.0 N`）与最大主应变；
   - **30° 硬镜多视角渲染验收**：导出 3 张图至 `sofa_sim/figures/`：
     - `fig_gb_view_rest.png`（静息态，3D 胆囊遮挡 Calot 双管）
     - `fig_gb_view_exposed.png`（适度提拉胆囊底，清晰露出淡黄胆囊管 + 鲜红胆囊动脉）
     - `fig_gb_view_overretract.png`（过度牵拉，双管被明显拖偏/扭斜）
   - **务必用图像读取检查这 3 张图**，确认 3D 梨形胆囊、曲面肝床、淡黄胆囊管、鲜红胆囊动脉均清晰可见、无穿模/全黑/遮挡异常后，再进入 Phase B！

### Phase B：接入分层 OSQP 控制器并跑随机化对照（`sofa_sim/exp_gb_compare.py`）
1. 标定 Benchmark 2 的安全红线（按远端抓点完全暴露稳态力的 ~1.6–1.8 倍设 $F_{\max}$ 与 $\varepsilon_{\text{safe}}$，不要盲套 Benchmark 1 数值）。
2. 复用分层控制逻辑（慢层选抓点 + 并行加速尝试压至 $\le 1\text{ s}$ + 快层 6-DoF / 7-DoF OSQP + 事件救援 + 安全回溯）。
3. 在 `L_low` 与 `U_mid` 两个代表性端口上各跑 **10 组随机种子**（随机化：胆囊/ROI 位置偏移、组织模量 $E$、$\kappa=0/1$ 对照），对比 4 策略：`B_fixed`、`B_serial_fair`、`C_pareto`、`C_pareto_3d`。
4. 全程 `.jsonl` 断点续跑落盘至 `sofa_sim/results/gb_compare.jsonl`，批跑时不初始化 OpenGL；跑完后单独渲染 `L_low` 与 `U_mid` 的 30° 硬镜三联对比图（使用 Matplotlib 放大子图标题字号，避免字太小）。

### Phase C：自动出图、QA 与对比报告
1. 生成 `sofa_sim/figures/fig_gb_methods_compare.png` 与 `sofa_sim/figures/fig_gb_scope_L_low.png`、`fig_gb_scope_U_mid.png`（300 DPI）。
2. 生成 `sofa_sim/results/BENCHMARK2_REPORT.md`，包含：
   - Benchmark 2 全量定量对照表 + 配对 Wilcoxon 检验；
   - 双向耦合验证数据（$\kappa=0$ vs $\kappa=1$ 拖拽量与反作用力差）；
   - **Benchmark 1（规范化平板）vs Benchmark 2（3D 解剖胆囊–Calot 双管）结论一致性对照表**（重点检验：抓点杠杆、受限端口联合控制优势、3D 侧向开窗、以及真实双管解剖主轴下 `roll` 是否被激活！）；
   - 自动 QA 检查（数字一致、净空安全、无修改 `sofa_sim/` 以外文件）。
