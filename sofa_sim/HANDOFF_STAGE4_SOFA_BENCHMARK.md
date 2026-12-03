# SOFA 3D FEM 双臂协同暴露：Stage 4 长程实验交接手册（Agent 执行指南）

> **致接棒 Agent**：你此前未参与本项目。请严格按本手册从上到下顺序执行：**先只读了解项目 → 验证现有环境 → 完成 3 项前置修复并通过单样本门禁 → 再启动长程大样本统计实验与出图**。

---

## 0. 绝对红线（严禁违反）

1. **严禁修改任何 v6.2 现有文件**：根目录 `README.md`、`SPEC_v62.md`、`sim/`、`report/`、`figures/`、`tools/`、`backup/`、`reference/` 全部**只读**。你的所有新建/修改文件必须严格放在 `sofa_sim/` 目录下（实验数据放 `sofa_sim/results/`，图表放 `sofa_sim/figures/`）。
2. **严禁重装环境或启用 SofaCUDA**：`sofa_sim/SOFA` 与 `sofa_sim/.venv` 已完全配好（纯 CPU 求解，约 590–846 Hz），不要运行 `sudo`、不要重新编译 SOFA、不要加载任何 CUDA 插件。
3. **学术诚实红线**：本工作面向 IEEE T-RO。若真实 3D FEM 统计结果出现负结果或条件化结果（例如：`B_serial_fair` 修复 75° 协议偏差后在部分端口与 `C_pareto` 接近、`C_pareto_3d` 侧向开窗不降力、上腹端口固定镜已足够等），**必须如实记录并报告**，严禁靠调偏基线或放宽己方判定门槛制造伪优势。
4. **先过单样本门禁，再跑长程批跑**：在 Phase 1 的 3 项修复未全部通过自动化单样本自检前，**禁止**启动 Phase 2 的数小时大样本批跑。

---

## 1. 必读清单（开始写代码前先只读浏览）

请按以下顺序快速阅读（只读，不要改）：

1. [README.md](file:///home/endow/projects/Multi-agent/README.md) — 了解整个项目目录与 v6.2 核心结论（113 行）。
2. [SPEC_v62.md](file:///home/endow/projects/Multi-agent/SPEC_v62.md) — 了解研究定位、力-视 Pareto 权衡与实验设计规范（108 行）。
3. [TRO_report.md](file:///home/endow/projects/Multi-agent/report/TRO_report.md) — **重点读第 0 章（L13–50，一页结论与四条负结果）、第 4 章（L298–355，形式化与硬约束）、第 6 章（L457–583，分层控制器）**。
4. `sofa_sim/` 下已完成的 Stage 1–3 核心代码与结果：
   - [flap_scene.py](file:///home/endow/projects/Multi-agent/sofa_sim/flap_scene.py) — SOFA 3D 共旋四面体 FEM 翻片 + $\kappa=1$ 弹性筋膜耦合床 + 30° 硬镜 4-DoF RCM 与 OpenGL 离屏渲染。
   - [controller_sofa.py](file:///home/endow/projects/Multi-agent/sofa_sim/controller_sofa.py) — 慢层抓点选择 + 事件检测 + 快层 9×7 满秩解耦有限差分雅可比 + OSQP + 真 SOFA 二分回溯。
   - [run_closed_loop_demo.py](file:///home/endow/projects/Multi-agent/sofa_sim/run_closed_loop_demo.py) — 首次单样本四策略对照脚本。
   - [closed_loop_demo_results.json](file:///home/endow/projects/Multi-agent/sofa_sim/closed_loop_demo_results.json) 与对比图 [closed_loop_L_low_compare.png](file:///home/endow/projects/Multi-agent/sofa_sim/closed_loop_L_low_compare.png)。

---

## 2. 环境启动与基线自检

每次运行 Python 前必须先激活隔离环境：

```bash
cd /home/endow/projects/Multi-agent
source sofa_sim/activate_sofa.sh
python sofa_sim/smoke_test.py
```

**已验证环境规格**：
- OS：Ubuntu 24.04.3 LTS (x86_64)，Python 3.12.3
- SOFA：`sofa_sim/SOFA`（`SOFA v26.06.00 Linux Python 3.12`，纯 CPU）
- Python 虚拟环境：`sofa_sim/.venv`（已装 `numpy`, `scipy`, `osqp`, `matplotlib`, `pillow`, `imageio-ffmpeg`, `PyOpenGL`, `pygame`, `gymnasium`）
- 已标定 SOFA 3D FEM 物理与安全参数（见 `controller_sofa.py`）：
  - `E = 30000 Pa`，`nu = 0.45`，`dt = 0.025 s`，`rayleighStiffness = 0.04`，`rayleighMass = 0.08`
  - 力硬约束 `F_MAX_N = 0.30 N`，应变硬约束 `EPS_SAFE = 0.35`（四面体最大主应变），视距 `[35, 120] mm`，入射角 `<= 65 deg`，戳卡负荷 `<= 60`

---

## 3. 当前基线状态与必须先修的 3 个前置问题（Phase 1）

当前 `L_low` 上 `B_fixed`（$V=0.540$）、`B_serial_fair`（$V=0.763, F_{\text{final}}=0.1167\text{ N}$）与 `C_pareto`（$V=0.757, F_{\text{final}}=0.1014\text{ N}$，单步 `60.3 ms`，OSQP `0.64 ms`）视觉与数值已完全对齐。

**但扩样本量跑长程正式统计前，必须先完成以下 3 项修复（预计 20–40 分钟）**：

### 修复 1：彻底解决全遮挡零梯度陷阱（接通慢层初始抬起种子 + 事件触发自动重规划）
- **现状问题**：在 `U_mid` 下 `C_pareto`（以及 `L_low` 下 `C_pareto_3d`）从完全遮挡的平直状态出发时，`cover=0` 导致局部有限差分卡在浅层零梯度盆地，虽然 `should_replan()` 正确检测到了 `zero_gradient`，但 `run_closed_loop_demo.py` 目前只记录事件、未实际执行救援。
- **修复方案**：
  1. 在 `controller_sofa.py` 中，让慢层不仅返回最优抓点 `best_g`，同时返回轻度初始抬起种子（例如沿 `(-0.35, 0, 0.94)` 抬起使 `sight_proxy >= 0.35` 或刚好开始露边，且严格满足 `F_r < 0.7 * F_MAX_N`）；
  2. 在闭环循环中，当 `should_replan()` 触发 `zero_gradient` 或 `stall` 时，**真正执行事件救援**：先尝试小幅垂向脱困脉冲（或切换至慢层排第 2 的抓点候选）并继续快层闭环，记录 `replan_count` 与救援前后 $V$ 变化。
- **验收门禁**：重跑单样本 `L_low` 与 `U_mid`，要求 `C_pareto` 在两个端口均稳定达到 `cover >= 0.99`、`V >= 0.75`（`U_mid` 达 `V >= 0.90`），且零硬约束违反。

### 修复 2：补齐随机化场景接口与几何净空硬约束
- **现状问题**：`SofaFlapExposureScene` 目前 ROI 中心写死为 `(38.0, 0.0, -8.0)`，且未做杆-组织/视线-牵拉杆净空检查。
- **修复方案**（在 `sofa_sim/flap_scene.py` 中以向后兼容的可选参数形式添加）：
  1. 支持随机化参数：`roi_shift_xy_mm=(dx_roi, dy_roi)`（如 $dx \in [-5, +5]\text{ mm}, dy \in [-8, +8]\text{ mm}$）、`young_modulus_pa` 扰动（如 `22–40 kPa`）、`kappa` 开关（`0.0` 固定深床 vs `1.0` 弱筋膜耦合）以及 `delta_deg`（`0° / 30° / 70°` 镜型）；
  2. 复用 `sim/rigid_scope.py` 中的 `segment_triangle_distance` 与 `segment_segment_distance` 公式（复制到 `flap_scene.py` 保持独立，勿改 `sim/`），计算三条净空（`scope_tissue`, `rod_tissue`, `sight_rod`，硬约束 $\ge 0.5\text{ mm}$）并接入 `hard_violation()` 与最终成功率判定 `usable_hard`。

### 修复 3：长程批跑防泄漏与断点续跑机制
- **关键工程注意**：
  - 批跑纯数值实验时**绝对不要调用 `render_scope_rgb()` 或初始化 `pygame`/OpenGL**（防止数小时运行后 X11/OpenGL 上下文句柄泄漏）；仅在实验全部结束后，针对代表性成功/失败案例单独渲染 PNG。
  - 每个 trial 跑完立即以 JSON Lines（`.jsonl`）追加落盘，启动时自动读取已有 `(port, seed, method, kappa)` 键跳过已完成项，支持随时中断与断点续跑。
  - 每个 SOFA 场景结束必须调用 `scene.close()` 并 `del scene; gc.collect()` 释放内存。

---

## 4. 长程正式实验执行计划（Phase 2 → Phase 4，适合挂机 2–5 小时）

所有脚本新建在 `sofa_sim/`，数据输出至 `sofa_sim/results/`，图表输出至 `sofa_sim/figures/`。

### Phase 2：多端口 × 多随机样本主对照（核心实验）
新建 `sofa_sim/exp_sofa_compare.py`，输出 `sofa_sim/results/sofa_compare.jsonl` 与汇总 `sofa_sim/results/sofa_compare_summary.json`：
- **端口**：4 个临床端口 `L_low`, `U_mid`, `U_left`, `U_right`
- **随机样本**：每端口 **15 组固定种子**（`seed = 0..14`），随机采样：
  - `roi_shift_xy_mm`: $dx \sim \mathcal{U}(-4, 4)\text{ mm}$, $dy \sim \mathcal{U}(-7, 7)\text{ mm}$
  - `young_modulus_pa`: $E \sim \mathcal{U}(22000, 38000)\text{ Pa}$
  - 初始镜头微扰（在合理初始框内）
- **对比策略（4 种）**：
  1. `B_fixed`（固定镜 + 渐进牵拉）
  2. `B_serial_fair`（公平因果串行：拉到 `cover >= 0.95` 即停手，再释放 4-DoF 镜头）
  3. `C_pareto`（慢层选点 + 快层 6-DoF OSQP + 事件重规划 + 安全回溯）
  4. `C_pareto_3d`（放开 3D 侧向 `dy` 的 7-DoF OSQP）
- **耦合对照**：另在 `L_low` 上补跑一组 `kappa = 0.0`（15 种子）作为 $\kappa=0$ vs $\kappa=1$ 匹配对照。
- **统计指标**：
  - 成功率（`usable_hard`: $V \ge 0.85$ 或按各端口报告 $V \ge 0.75$ 与 $V \ge 0.85$ 两档、且零硬约束违反）
  - 均值 ± 标准差 & 中位数 [IQR]：`V`, `cover`, `theta_deg`, `res_center`, `F_final_N`, `F_peak_N`, `eps_max`, `roi_drag_mm`, `L_trocar`, `steps`, `replan_count`
  - 互斥分项耗时：`slow_layer_s`, `step_total_ms`, `sofa_ms`, `osqp_ms`, `geom_raycast_ms`
  - 统计显著性检验：对 `C_pareto` vs `B_fixed`、`C_pareto` vs `B_serial_fair` 做配对 Wilcoxon 符号秩检验（`scipy.stats.wilcoxon`），报告 $p$ 值与效应量。

### Phase 3：Pareto 前沿扫描、抓点消融与镜型对比
新建 `sofa_sim/exp_sofa_ablations.py`，输出 `sofa_sim/results/sofa_ablations.json`：
1. **双臂 Pareto 前沿（`L_low`, $\kappa=1$, 5 种子均值）**：固定其他权重，扫描组织力权重 $w_F \in \{0.3, 0.8, 1.8, 3.5, 6.0, 10.0\}$，绘制 `(F_final_N, L_trocar)` 与 `(F_final_N, V)` 前沿曲线，并与 `B_serial_fair` 对比支配关系。
2. **抓点消融（`L_low` & `U_mid`, 5 种子）**：固定使用 `proximal_c` vs `mid_c` vs `distal_c` vs `slow_layer_auto`，验证真实 3D FEM 下抓点杠杆的统计稳定性。
3. **镜型对照（`0° / 30° / 70°`）**：在 `L_low` 与 `U_mid` 上各跑 5 种子，验证 30° 硬镜在受限端口的不可替代性。

### Phase 4：论文级可视化、30° 硬镜验证图与总结报告
新建 `sofa_sim/make_stage4_report.py`：
1. 生成清晰高分辨率统计图（300 DPI，保存至 `sofa_sim/figures/`）：
   - `fig_sofa_methods_compare.png`：4 端口 × 4 策略的成功率、$V$、峰值/稳态力 $F_r$、最大主应变 $\varepsilon_{\max}$ 对比（含误差棒与显著性标注）
   - `fig_sofa_pareto_frontier.png`：真实 3D FEM 下的双臂力-视 / 力-戳卡 Pareto 前沿 vs `B_serial_fair`
   - `fig_sofa_ablations.png`：抓点消融 + 镜型（0°/30°/70°）+ $\kappa=0/1$ 耦合对照
   - `fig_sofa_timing_breakdown.png`：闭环单步耗时堆叠柱状图（SOFA 求解 vs 几何射线 vs OSQP）
2. 选取 `L_low` 与 `U_mid` 代表性案例，使用 `render_scope_rgb()` 导出 30° 硬镜终态三策略对比拼图（`fig_sofa_scope_L_low.png`, `fig_sofa_scope_U_mid.png`）。
3. 自动生成汇总报告 `sofa_sim/results/STAGE4_REPORT.md`，包含：
   - 所有定量汇总表（数字直接从 JSON 读取，禁止手抄防不一致）；
   - **与 v6.2 轻量模型的结论对照表**（哪些结论在真实 3D FEM 下依然成立、哪些优势扩大/缩小、哪些负结果被独立复核）；
   - 失败案例归因分析（统计每类失败原因占比）与下一步硬件/Sim-to-Real 建议。

---

## 5. 给执行 Agent 的实用检查清单（完成前逐项核对）

- [ ] `git status --short` 确认 `sofa_sim/` 以外**零修改**
- [ ] Phase 1 单样本门禁通过后才运行的 Phase 2–3
- [ ] 所有长程实验均有固定随机种子与 `.jsonl` 原始逐条记录
- [ ] 统计表内所有数值与 `sofa_sim/results/*.json` 逐项一致，包含 $p$ 值与负结果如实记录
- [ ] `sofa_sim/figures/` 下所有图片非空且经肉眼/图像读取确认无重叠、无黑屏、无文字截断
- [ ] 最终向用户汇报：核心统计表、与 v6.2 的异同结论、耗时拆解、以及所有图表与报告路径
