# HANDOFF: v7.0 报告方法论章节深化与排版修复任务书

> **执行时机**：在当前 v7.0 数据、视频、图表全部刷新完毕后执行。
> **目标脚本**：`sofa_sim/build_v7_tro_report.py`
> **目标产物**：刷新 `report/TRO_report_v7.md`、`report/TRO_report_v7.html`、`report/TRO_report_v7.docx`（以及 `sofa_sim/qa_v7.py` 全量校验通过）。

---

## 0. 硬性红线（严禁违反）

1. **绝不修改任何 v6.2 原始文件**：包括 `report/TRO_report.md`、`report/TRO_report.html`、`report/TRO_report.docx`、`sim/`、`figures/`、`tools/`、`README.md`、`SPEC_v62.md`。
2. **绝不修改已通过验证的控制律与实验代码**：不要修改 `controller_adaptive_cbf.py`、`v7_adaptive.py`、`make_v7_animations.py`、`exp_v7_adaptive_compare.py`，**不要重跑仿真**。
3. **严禁手抄实验数字**：报告中所有指标（`V`、`cover`、`F_final`、`F_peak`、`eps_max`、`hard_ok`、`step_total_ms`、Wilcoxon `p` 值等）必须由 `build_v7_tro_report.py` 直接从 `sofa_sim/results/*.json` 与 `*.jsonl` 程序化读取填入。
4. **不要执行 `git commit`**。

---

## 1. 背景与待修问题

当前生成的 `report/TRO_report_v7.md` 在第 6 章“核心方法论”被过度压缩为约 30 行提纲（对比 `report/TRO_report.md` 第 6 章的 127 行完整推导），导致读者误以为方法论被大幅简化、丢掉了“慢层—快层—安全层”三层分层架构。此外，第 3 章末尾存在标题重号（`3.4` 重复出现）。

本次升级目标是：**在不改动仿真数据与控制律的前提下，将 `build_v7_tro_report.py` 生成的第 6 章扩充至 T-RO 论文级深度（≥ 150 行）**，清晰呈现 v6.2 → v7.0 在同一“慢层—快层—安全层”框架下的完整演进与数学形式化，并重新生成自包含的 `.md` / `.html` / `.docx`。

---

## 2. 具体修改清单

### 2.1 修复第 3 章重号标题
- 将 `### 3.4 v7.0 SOTA 仿真与体模精细度对标` 改为 **`### 3.9 v7.0 SOTA 仿真与体模精细度对标`**，确保第 3 章小节编号 `3.1 ~ 3.9` 严格递增无重复。

### 2.2 将第 6 章扩充为完整的“慢层—快层—安全层”T-RO 方法论（≥ 150 行）

将第 6 章标题统一为 **`## 6. 核心方法论：慢层抓点 + 快层零回滚在线 RLS + 安全层 7-Barrier DT-CBF`**，严格按以下 7 个子节展开，所有公式与参数必须与 `sofa_sim/controller_adaptive_cbf.py` 和 `sofa_sim/v7_adaptive.py` 源码 100% 一致：

#### `6.1 总体三层分层架构（慢层—快层—安全层）与 v6.2 继承关系`
- 明确阐明：**v7.0 完整保留了 v6.2 确立的“慢层—快层—安全层”三层协同暴露范式**，并未推翻原架构，而是在同一骨架下解决了 v6.2 走向真机体模的两个核心瓶颈：
  1. **快层去仿真化（Route A）**：将依赖仿真器快照回滚的有限差分雅可比，替换为零回滚的 Smooth-Physics Online RLS + 解析链式法则；
  2. **安全层形式化（Route B）**：将软惩罚 + 事后回退（backtracking），升级为事前硬约束的 7-Barrier 离散时间控制障碍函数（DT-CBF-OSQP）与不可伸长圆弧锥。
- 给出清晰的三层架构职责与数据流示意（ASCII 框图或结构化表格），说明三层的更新频率、输入观测量与输出指令。

#### `6.2 慢层（Slow Layer）：离散抓持点优选、胆囊底约束与事件触发重抓`
- 说明慢层负责解决**离散组合与非凸局部极小问题**：
  - 在 Benchmark 1（3D FEM 瓣膜）中评估候选抓点网格的杠杆臂与安全裕度；
  - 在 Benchmark 2（3D 梨形胆囊 + 肝床 + Calot 双管）中遵循临床解剖约束，将候选抓点限定在**胆囊底（fundus-only）**，结合 3D 牵拉方向评估最优抓点与初始 `lift_seed`；
  - 配合 `framing_scope_pose` 完成 30° 4-DoF RCM 镜初始取景（保证初始视距 $\ge 48\text{ mm}$，远离 $D_{\text{lo}}=35\text{ mm}$ 硬边界）；
  - 给出事件触发条件（`should_replan` / `gb_should_replan`）及受控微脉冲救援机制（`pulse_mm = 2.5 mm`），并说明在引入凹残差整形后典型工况（如 `L_low`）下脉冲触发次数已降至 `0`。

#### `6.3 快层（Fast Layer）：7-DoF 双臂联合 Pareto QP 与 Route A 光滑物理在线 RLS`
必须完整写出以下 5 个核心模块与数学表达式：
1. **7 维联合决策变量与 10 维光滑残差向量**：
   - $x = [p_g^\top, s_{\text{ins}}, \text{az}, \text{el}, \text{roll}]^\top \in \mathbb{R}^7$（牵拉臂末端 3-DoF + 30° 腹腔镜 4-DoF RCM）；
   - 10 维光滑残差 $c(x)$：暴露残差、掀开高度残差、**2D 有符号图像居中残差 $(e_x, e_y)$**（取代 v6.2 的 1D 范数 $\sqrt{x_r^2+x_u^2}$，消除原点处不可微 V 型尖点导致的 `az` 摆锤振荡）、视距残差、视线入射角残差、牵拉力/应变/平滑正则残差、双管解剖主轴 `roll` 对齐残差。
2. **凹暴露残差整形（Concave Exposure Residual Shaping）**：
   - 显式写出 $\tilde{r}_{\text{cov}} = \sqrt{1 - c_{\text{cov}}}$（当 $c_{\text{cov}} < 0.99$），解释物理与数学动机：线性残差 $1 - c_{\text{cov}}$ 在接近完全暴露（如 $c_{\text{cov}}=0.93$）时二次梯度衰减约 14 倍，易被力/应变正则项抵消造成“拉起来停顿”；凹整形在 $c_{\text{cov}}=0.93$ 时保留 $3.8\times$ 驱动梯度并在 $c_{\text{cov}}=1.00$ 处平滑归零，实现单调一气呵成的连续牵拉。
3. **Route A：零回滚遗忘因子 RLS 在线辨识**：
   - 明确说明为何只辨识 **$7$ 维 $C^1$ 光滑物理观测量**而非直接辨识不连续的像素覆盖率：
     $$y_{\text{phys}} = [O_x, O_y, O_z, h_{\text{lift}}, F_r, \varepsilon_{\max}, d_{\text{clear}}]^\top \in \mathbb{R}^7$$
   - 写出微探针初始化（`probe_mm = 2.0 mm`，仅需 1 次安全微位移，零仿真回滚）与带遗忘因子 $\lambda = 0.90$ 的递推最小二乘更新公式（$K_k$、$J_{\text{phys},k}$、$P_k$）；
   - 说明 $d_{\text{clear}}$ 在线通道连续跟踪跨器械/镜-组织碰撞间隙 $\min(d_{\text{scope-tissue}}, d_{\text{sight-rod}})$（排除抓持钳杆与被抓胆囊底部的自身接触项 `rod_tissue` 在初始掀开阶段的局部非凸凹陷，同时避免中途切换传感器定义导致的 RLS 阶跃跳变；终态 `hard_ok` 仍严格检验全部三对间隙 $\ge 0.5\text{ mm}$）。
4. **解析链式法则与相机雅可比**：
   - 由 $J_{\text{phys}} \in \mathbb{R}^{7\times 3}$ 通过显式几何偏导（$\partial e_x/\partial O, \partial e_y/\partial O, \partial d/\partial O, \partial \theta/\partial O$）解析合成组织侧残差雅可比 $J_{c,\text{tis}}$ 与障碍雅可比 $J_{h,\text{tis}}$；
   - 镜头侧雅可比 $J_{c,\text{cam}}$ 仅依赖纯运动学前向投影（零 SOFA 步进开销），并显式置零离散二值射线命中行 $J_{c,\text{cam}}[0,:] = 0$，彻底根除镜头高频抖动。
5. **临床暴露保持死区（Clinical Exposure-Hold Deadband）**：
   - 当 $c_{\text{cov}} \ge 0.99$ 且 $F_r \le 0.98 F_{\max}$、$\varepsilon_{\max} \le 0.98 \varepsilon_{\text{safe}}$、$d_{\text{clear}} \ge d_{\text{safe}}$ 时，自动置 `eff_mask[:3] = False` 锁定牵拉臂，消除 `0.93 ↔ 1.00` 边界呼吸微振，仅允许 4-DoF 腹腔镜平滑完成居中与视角收尾。

#### `6.4 安全层（Safety Layer）：Route B 7-Barrier DT-CBF-OSQP 与不可伸长圆弧锥`
- 显式列出全部 **7 个离散时间控制障碍函数（DT-CBF）**：
  1. $h_1(x) = F_{\max} - F_r$（牵拉力安全上限，B1: `0.30 N`，B2 控制内收边界 `1.45 N < 1.50 N`）；
  2. $h_2(x) = \varepsilon_{\text{safe}} - \varepsilon_{\max}$（组织最大主应变上限，B1: `0.35`，B2 控制内收边界 `0.57 < 0.60`）；
  3. $h_3(x) = d_{\text{clear}} - d_{\text{safe}}$（跨器械/镜-组织最小碰撞间隙，B1: `0.80 mm`，B2: `0.55 mm`）；
  4. $h_4(x) = \theta_{\max} - \theta$（视线入射角上限）；
  5. $h_5(x) = d - D_{\text{lo}}$（镜头最小安全视距 `35 mm`）；
  6. $h_6(x) = D_{\text{hi}} - d$（镜头最大有效视距 `120 mm`）；
  7. $h_7(x) = h_{\text{lift}} - h_{\text{floor}}$（暴露防回落单调屏障）。
- 写出带松弛变量 $\xi \ge 0$（高罚权 `CBF_SLACK_WEIGHT`）的完整 OSQP 二次规划标准型：
  - 目标函数：$\min_{\Delta u, \xi} \frac{1}{2} \|W^{1/2}(c_k + J_c \Delta u)\|_2^2 + \frac{1}{2}\Delta u^\top R_{\text{dof}} \Delta u + \sum_i \rho_i \xi_i^2$
  - DT-CBF 线性不等式：$J_{h,i} \Delta u + \xi_i \ge -\gamma_i h_i(x_k)$
  - 信任域与关节/工作空间盒约束：$-\tau \le \Delta u \le \tau$，$x_{\text{lo}} \le x_k + \Delta u \le x_{\text{hi}}$（说明 B2 牵拉单步限速 $\tau_{1:3} = [2.0, 2.0, 2.5]\text{ mm/step}$ 与镜头步长上限 `CAM_TRUST_CAP`）。
- 写出**不可伸长圆弧锥约束（Inextensible-Arc Cone）**：$\Delta x + \alpha_{\text{arc}} \Delta z \le 0$（B1: $\alpha_{\text{arc}}=0.38$，B2: $\alpha_{\text{arc}}=0.50$），说明其物理意义（沿胆囊自然掀开弧线牵拉，禁止沿轴向硬扯组织）。
- 说明**零 SOFA 开销纯运动学 Camera Guard**：对求解出的相机步长做 $(1.0, 0.5, 0.25)$ 回溯校验（要求 `cover >= cov_base - 0.04` 且无新增硬约束违约），保证视角更新永不把目标移出视野。

#### `6.5 三层闭环执行流程与 20+ Hz 实时耗时预算`
- 给出一步完整的闭环执行伪代码（10–14 行，覆盖：抓点/微探针初始化 → 观测提取与凹残差整形 → 链式法则与纯运动学相机雅可比 → Exposure-Hold 判定 → 7-Barrier DT-CBF-OSQP 求解 → 组织执行 + Camera Guard 校验 → RLS 在线更新）。
- 插入由 `v7_adaptive_summary.json` 程序化生成的**分项耗时对比表**（`sofa_ms`、`osqp_ms`、`geom_ms`、`step_total_ms` 及相对 `C_pareto_3d` 的加速倍数）。

#### `6.6 与 v6.2 控制器的逐项演进对照表`
- 用一张清晰的总对照表列出至少 10 个维度的变化：三层架构、慢层抓点、快层雅可比来源、图像居中残差、暴露残差、安全层机制、QP 求解器、单步耗时、物理仿真底座、真机体模可部署性。

#### `6.7 方法论边界与真机体模迁移接口`
- 客观说明当前在线 RLS + DT-CBF 走向体模实机时，7 维观测量 $y_{\text{phys}}$ 各自对应的真实传感器通道（如 6 轴力传感器测 $F_r$、内窥镜分割/点云估计 $O, h_{\text{lift}}$、视觉/运动学估计 $d_{\text{clear}}$、标定刚度或局部应变代理估计 $\varepsilon_{\max}$），以及仿真与真实体模之间的 3 条关键差异（传感噪声、通信延迟、非均匀组织滞后）。

---

## 3. 重新生成与校验步骤

1. 更新 `sofa_sim/build_v7_tro_report.py`（实现上述第 3 章重号修复与第 6 章完整扩充）。
2. 运行 `sofa_sim/.venv/bin/python sofa_sim/build_v7_tro_report.py`，重新生成：
   - `report/TRO_report_v7.md`
   - `report/TRO_report_v7.html`（确认自包含、所有图表正常内嵌、公式/表格排版清晰、无断链）
   - `report/TRO_report_v7.docx`
3. 核查 `report/TRO_report_v7.md`：
   - 第 6 章行数 `>= 150` 行，包含 `6.1 ~ 6.7` 完整小节；
   - 第 3 章无重号标题；
   - 所有数字与 `sofa_sim/results/v7_adaptive_summary.json` 100% 一致；
   - `git status` 确认未修改 `report/TRO_report.*` 或任何 v6.2 文件。
4. 运行 `sofa_sim/.venv/bin/python sofa_sim/qa_v7.py`，确保全部检查项 PASS。
5. 汇报：新版 `TRO_report_v7.md` 总行数与第 6 章行数、`TRO_report_v7.html/.docx` 文件大小、`qa_v7.py` 结果。不要执行 `git commit`。
