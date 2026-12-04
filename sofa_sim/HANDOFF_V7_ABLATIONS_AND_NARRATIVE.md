# HANDOFF: v7.0 全栈组件消融实验 + 报告第 7 章叙事逻辑升级任务书

> **目标**：补齐 IEEE T-RO 审稿所需的“慢层—快层—安全层”全栈组件消融与超参敏感性实验，并把 `report/TRO_report_v7.{md,html,docx}` 第 7 章从“实验结果罗列”升级为**逻辑闭环的 Claim-to-Evidence 科学论证**。
> **预计耗时**：B2 消融共 7 变体 × 10 seeds = 70 次轻量化仿真（约 2–4 分钟）+ 出图与报告重建（约 1 分钟）。

---

## 0. 硬性红线（严禁违反）

1. **绝不修改任何 v6.2 原始文件**：包括 `report/TRO_report.{md,html,docx}`、`sim/`、`figures/`、`tools/`、`README.md`、`SPEC_v62.md`。
2. **绝不破坏已验证通过的默认 `C_adaptive_cbf` 行为**：
   - 在 `controller_adaptive_cbf.py` 和 `v7_adaptive.py` 中，**只允许新增带向后兼容默认值的可选开关参数**；
   - 改动后必须立即用 `L_low seed=1` 回归验证：默认参数下输出必须与改动前 **完全一致**（`V=0.701, cover=1.00, rescue_count=0, hard_ok=True`），否则立即回退修复。
3. **不要重跑已有的 120 条主对照实验**（`v7_adaptive_compare.jsonl`）和 3 条视频（`animations/`）。
4. **严禁手抄实验数字**：所有新增表格与正文数字必须由脚本从 JSON/JSONL 程序化读取。
5. **生成 HTML/DOCX 时加 `PYTHONDONTWRITEBYTECODE=1`**，禁止在 `tools/` 下留下 `__pycache__`。
6. **不要执行 `git commit`**。

---

## 1. 任务 1：为消融新增向后兼容开关（不改默认行为）

在 `sofa_sim/controller_adaptive_cbf.py` 与 `sofa_sim/v7_adaptive.py` 中增加以下可选参数（默认值必须严格保持当前主方法逻辑不变）：

1. `use_concave_rcov: bool = True`
   - `True`（默认）：保持 `if c_vec[0] > 0.01: c_vec[0] = np.sqrt(c_vec[0])`。
   - `False`（消融）：跳过开方，退回线性残差 `1 - cover`。
2. `use_2d_center_denoise: bool = True`
   - `True`（默认）：保持平滑 2D 有符号居中 `(e_x, e_y)` + 置零 `J_c_cam[0, :] = 0` + `CAM_TRUST_CAP` + `Camera Guard`。
   - `False`（消融）：在 `_camera_jacobians` 中恢复二值 `J_c_cam[0, :]` 有限差分、用 1D 范数 `hypot(e_x, e_y)` 替代 2D 有符号居中、取消 `CAM_TRUST_CAP` 与 `Camera Guard`（用于量化相机抖动抑制收益）。
3. `use_arc_cone: bool = True`
   - `True`（默认）：保持不可伸长圆弧锥约束 `dx + arc_slope * dz <= 0`。
   - `False`（消融）：在 `solve_cbf_osqp` 中不添加圆弧锥不等式行。
4. `rls_forget: float = 0.90`
   - 传递给 `OnlineSmoothRLSEstimator(forget=rls_forget, ...)`。
5. `override_grasp_xy: tuple[float, float] | None = None` 与 `use_lift_seed: bool | None = None`（在 `v7_adaptive.py` 的 `run_adaptive` 中）
   - 默认 `None`（保持慢层 `slow["best"]["xy_mm"]` 与 `seed_policy`）；
   - 传入固定次优抓点（如胆囊体中段 `body` 坐标，或禁用 `lift_seed`）时，用于“关闭慢层”消融。
6. 在 `run_adaptive` 返回字典中新增 2 个平滑度统计字段（不影响旧字段）：
   - `cam_path_deg`: 整个 episode 中镜头角度步间累计变化量 $\sum_k (|\Delta \beta_k| + |\Delta \text{az}_k| + |\Delta \text{roll}_k|)$（单位：deg）；
   - `tis_backtrack_mm`: 牵拉高度 `dz` 负向回撤累计量 $\sum_k \max(0, -\Delta z_k)$（单位：mm）。

**回归校验（必做）**：改完立刻跑一次 `L_low seed=1` 默认参数测试，确认 `V=0.701, cover=1.00, rescue_count=0, hard_ok=True`。

---

## 2. 任务 2：运行全栈组件消融与超参敏感性（`sofa_sim/exp_v7_ablations.py`）

新建脚本 `sofa_sim/exp_v7_ablations.py`，在 **Benchmark 2（`L_low`, `kappa=1.0`, `delta=30.0`, `seeds=0..9`, 共 10 seeds）** 上运行以下 **8 组变体**（支持断点续跑，结果写入 `sofa_sim/results/v7_ablations.jsonl` 与汇总统计 `sofa_sim/results/v7_ablations_summary.json`）：

| 变体名 | 所属层级 | 配置说明 | 核心观测指标 |
| :--- | :--- | :--- | :--- |
| `Full_v7` | 完整方法 | 全部默认开启（$\lambda=0.90$） | 对照基准 |
| `No_Slow_Layer` | 慢层消融 | 关闭慢层抓点优选与 `lift_seed`（使用胆囊体中段抓点 `body` + 零 `lift_seed`） | 对比 `V`, `cover`, `F_peak`, `hard_ok`, `steps` |
| `No_Concave_Rcov` | 快层消融 | `use_concave_rcov=False` | 对比 `cover`, `rescue_count`, `steps`, `tis_backtrack_mm` |
| `No_2D_Denoise` | 快层消融 | `use_2d_center_denoise=False` | 对比 `cam_path_deg`, `V`, `hard_ok` |
| `No_Arc_Cone` | 安全层消融 | `use_arc_cone=False` | 对比 `eps_max`, `F_peak`, `hard_ok`, `V` |
| `No_CBF` | 安全层消融 | `use_cbf=False` | 对比 `hard_ok`, `F_peak`, `eps_max` |
| `RLS_lam_0.80` | 超参敏感性 | `rls_forget=0.80` | 对比 `V`, `cover`, `hard_ok`, `step_total_ms` |
| `RLS_lam_0.98` | 超参敏感性 | `rls_forget=0.98` | 对比 `V`, `cover`, `hard_ok`, `step_total_ms` |

统计文件 `v7_ablations_summary.json` 需对每个变体汇总：
- `V`（mean/std/median）、`cover`（mean/std）、`F_peak_N`（mean/std）、`eps_max`（mean/std）、`hard_ok`（通过率 %）、`steps`（mean）、`rescue_count`（mean & 触发次数）、`cam_path_deg`（mean/std）、`tis_backtrack_mm`（mean）、`step_total_ms`（mean）；
- 并计算每个消融变体相对 `Full_v7` 的配对 Wilcoxon 检验（至少对 `V`, `F_peak_N`, `cam_path_deg`）。

---

## 3. 任务 3：生成 300 DPI 组件消融汇总图

新建或扩展出图脚本，生成 **`sofa_sim/figures/fig_v7_component_ablations.png`**（300 DPI，清晰完整图例、无遮挡、无重叠）：
- 建议 2×2 或 1×4 多面板：
  1. **面板 A**：`Visibility V` & `CVS Coverage`（展示 `No_Slow_Layer` / `No_Concave_Rcov` / `Full_v7` 等差异）；
  2. **面板 B**：`Hard-Constraint Pass Rate (%)` & `Peak Force F_peak (N)`（突出 `No_CBF` 通过率崩塌与 `No_Arc_Cone` 应变/力变化）；
  3. **面板 C**：`Camera Path Travel cam_path_deg (°)`（突出 `No_2D_Denoise` 镜头剧烈晃动 vs `Full_v7` 平滑稳定）；
  4. **面板 D**：`RLS Forgetting Factor λ ∈ {0.80, 0.90, 0.98}` 敏感性条形/折线图（展示性能与 100% 安全通过率对 $\lambda$ 鲁棒）。

---

## 4. 任务 4：重构 `report/TRO_report_v7.{md,html,docx}` 第 7 章的叙事逻辑

修改 `sofa_sim/build_v7_tro_report.py`，重点把第 7 章从“实验数字罗列”重构为 **T-RO 标准的 Claim-to-Evidence 论证结构**（注意：**所有 Markdown 表格上方必须有空行**，确保 HTML/DOCX 全部正确渲染为 `<table>`）：

### 4.1 在第 7 章最开头新增 `### 7.0 实验设计逻辑、方法对照矩阵与端口几何定义`
必须包含以下 3 张清晰的总览表 + 简短逻辑说明：
1. **实验—假设映射表（Claim-to-Evidence Matrix）**：逐行写清楚 `7.1 ~ 7.6` 每一节实验分别验证哪条科学假设、回答 T-RO 审稿人的哪个核心质疑；
2. **6 方法模块对照表**：列出 `B_fixed`、`B_serial_fair`、`C_pareto`、`C_pareto_3d`、`C_adaptive_nocbf`、`C_adaptive_cbf` 各自开启的层级（慢层 / 并行快层 / 雅可比来源 / DT-CBF 安全层），并明确写出**两两对比的归因含义**（如 `C_adaptive_cbf vs B_serial_fair` = 并行协同价值；`C_adaptive_cbf vs C_pareto_3d` = 零回滚在线 RLS 取代仿真回滚 FD；`C_adaptive_cbf vs C_adaptive_nocbf` = DT-CBF 安全层价值）；
3. **4 戳卡端口几何位置与实验目的表**：从 `sofa_sim/flap_scene.py` 读取 `PORTS` 真实坐标，说明 `U_mid`（标准脐部中线）、`U_left`/`U_right`（侧偏入路）、`L_low`（低位受限困难入路）的临床定位，并**正面回答“为什么不能只测 `L_low`”**——`U_mid/U_left/U_right` 用于验证开阔标准端口下的**无退化与泛化性**，`L_low` 用于验证受限困难端口下的**结构性优势**，共同界定方法的适用边界。

### 4.2 为 `7.1 / 7.2 / 7.3` 每张主结果表补充“模块归因解读（Takeaway）”
在每张结果表紧下方，用 3–4 条精炼的条目明确指出：
- 哪两个方法对比说明了哪一层的贡献；
- 为什么某些端口优势大（`L_low`）、某些端口接近平手（`U_mid`），以及这如何反过来支撑论文的科学边界（而非盲目夸大）。

### 4.3 新增 `### 7.6 全栈组件消融与超参敏感性（慢层 / 快层 / 安全层 / RLS λ）`
- 程序化读取 `sofa_sim/results/v7_ablations_summary.json`，生成完整消融对比表；
- 嵌入 `sofa_sim/figures/fig_v7_component_ablations.png`；
- 将此前已有的 **B1 105 条抓点/重抓消融** 和 **B2 Phase A `fundus vs body/neck` 抓点消融** 与本次 **v7 8 组全栈组件消融** 串联起来，按“慢层贡献 → 快层各组件贡献（RLS、凹残差、2D 去噪）→ 安全层各组件贡献（7-Barrier DT-CBF、圆弧锥）→ 超参 $\lambda$ 鲁棒性”四段给出清晰归因结论（若某个消融项呈现中性/负面差异，必须如实报告，严禁粉饰）。

---

## 5. 重建报告与验收清单

1. 运行 `PYTHONDONTWRITEBYTECODE=1 python3 sofa_sim/build_v7_tro_report.py`，重新生成：
   - `report/TRO_report_v7.md`
   - `report/TRO_report_v7.html`（确认所有图片内嵌、所有 Markdown 表格均正确渲染为 `<table>`、无断链）
   - `report/TRO_report_v7.docx`
2. 用脚本检查 `report/TRO_report_v7.md` 中**零表格缺失上方空行**，检查 `report/TRO_report_v7.html` 包含 `fig_v7_component_ablations.png`（base64 嵌入）。
3. 运行 `sofa_sim/.venv/bin/python sofa_sim/qa_v7.py`，确保所有 v7 检查项 PASS（注：因 `report/TRO_report_v7.*` 已在 git 中，若 B1/B2 回归脚本因临时隐藏该文件报 `D` 属已知环境差异，请明确在汇报中区分说明，但务必确认 `tools/__pycache__` 不存在且 v6.2 文件零改动）。
4. 汇报：
   - 回归验证结果（`L_low seed=1` 默认参数一致）；
   - 8 组消融的完整核心指标表；
   - `report/TRO_report_v7.{md,html,docx}` 更新后的总行数、表格数与文件大小；
   - 不执行 `git commit`。
