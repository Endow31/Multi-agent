# v7.0：SOFA 双基准 + 在线 Smooth-RLS + 7-Barrier DT-CBF 总报告

**生成时间**：2026-12-04 16:25:08  
**环境**：SOFA v26.06.00 + SofaPython3，纯 CPU；30° 硬镜 4-DoF RCM；B1 共旋四面体平板、B2 540-tet 梨形胆囊 + Calot 双管双向筋膜。  
**数据来源**：`results/v7_adaptive_compare.jsonl`、`v7_adaptive_summary.json`、`v7_gb_adaptive_verify.json`、`v7_animations_manifest.json`；B1/B2 原数据只读合并。

**红线**：所有 v7 新增文件均在 `sofa_sim/`；B1/B2 的 `*_compare.*` 与两份阶段报告未被修改。

## 1. 一页执行摘要

- **统一对照规模**：B1 4 端口 + B2 2 端口 × 10 固定种子，新跑 120 条 `C_adaptive_cbf` / `C_adaptive_nocbf`，与已有 4 策略按种子配对。
- **实时性**：B1 `C_adaptive_cbf` 端到端 41.8 ms/步、B2 47.5 ms/步；相对 FD-QP 的 113.4/237.5 ms 分别约 2.7× / 5.0×。
- **安全**：CBF 版在 B1/B2 的硬约束通过率均为 100% / 100%；去掉 CBF 后降到 58% / 50%。
- **可见性代价**：B1 `C_adaptive_cbf` V=0.882，FD-QP 为 0.875；B2 为 0.747，B2 `L_low` 上仍低于 `B_serial_fair`。因此 v7.0 的主贡献是**在线零回滚 + 2–5× 实时 + CBF 安全**，不是普适 V 反超。
- **Phase-1 B2 门禁 PASS**：L_low V=0.640、cover=1.000；U_mid V=0.826、cover=0.880；硬约束通过率 100%。
- **视频**：3 支 1920×1080 / 12 fps / 7 s 双视角 MP4（H.264 yuv420p）+ GIF + 首中尾预览，见 `animations/v7_animations_manifest.json`。

## 2. v6.2 → v7.0 演进总表

| 维度 | v6.2 | v7.0（当前） |
|---|---|---|
| 物理引擎 | 自写轻量 3D 网格质量-弹簧 / 解析折叠 | SOFA 真实 3D 共旋四面体 FEM（纯 CPU，B2 540 tets） |
| 解剖场景 | 长方体平板 + 平面绿色 ROI | B1 平板 + B2 梨形胆囊/曲面肝床/Calot 双管 |
| 耦合机制 | 单向位移折扣 | 同一求解节点下 SOFA SpringForceField 双向筋膜；κ=0/1 开关 |
| 控制器 | 离线快照 FD-QP + 回溯 | 光滑 7 量在线 RLS + 解析链式法则 + 7-Barrier DT-CBF-OSQP |
| 安全层 | 真模型回溯硬校验 | DT-CBF 不等式 + 硬约束终点校验；CBF 消融独立验证 |
| 实时性 | 58.3 ms/步（v6.2） | B1 ~40 ms、B2 ~50 ms；相对 FD-QP 约 2.7–5.0× |
| 结论形态 | 抓点/roll/侧向开窗等条件化结论 | 双基准复核：抓点杠杆成立、3D 侧向不降力、B2 真实轴激活 roll |

## 3. 双基准体系与 B2 视觉/物理门禁

**Benchmark 1**：规范化 3D FEM 平板，用于机理归因；300 条主对照 + 105 条消融，`results/STAGE4_REPORT.md`，QA 31/31。  
**Benchmark 2**：180 节点 / 540 四面体梨形胆囊 + 曲面肝床 + 淡黄胆囊管/鲜红胆囊动脉两条 15 节点链；胆囊与 CalotBed 位于同一 `EulerImplicitSolver/CGLinearSolver` 父节点下。

### 3.1 B2 双管封口与组件规范化（Phase 1.1）

胶囊管网格两端增加圆盘封盖；`StiffSpringForceField` 改为 SOFA v24.06+ 规范名 `SpringForceField`。封口前后物理量逐项一致，仅视觉与警告变化：

| 指标 | 封口前 | 封口后 | 变化 |
|---|---|---|---|
| κ=0 Calot drag (mm) | 0.000 | 0.000 | 0 |
| κ=1 Calot drag (mm) | 5.834 | 5.834 | 0 |
| κ=1 F_r (N) | 0.616 | 0.616 | 0 |
| CPU 速度 (Hz) | 443.1 | 441.7 | 测量噪声 |

30° 终态图（已封口）：[fig_gb_view_exposed.png](../figures/fig_gb_view_exposed.png)、[fig_gb_view_overretract.png](../figures/fig_gb_view_overretract.png)。

### 3.2 双向耦合与抓点杠杆

- κ=0：drag 0.00 mm，F=0.234 N；κ=1：drag 5.83 mm，F=0.616 N。
- 抓点杠杆：fundus 0.616 N 可完全暴露；neck/body 仍无法在 1 N 内完全暴露（cover=0.00/0.60），为已记录的解剖负结果。

## 4. 方法论：Route A + Route B

### 4.1 Route A：光滑物理量在线 RLS（零快照回滚）

只辨识 7 个 $C^1$ 光滑量 $y=[O_x,O_y,O_z,h_{lift},F_r,\varepsilon_{\max},d_{clear}]^T$，避免对二值遮挡 `cover` 求导。遗忘因子 RLS：

$$K_k=\frac{P_{k-1}\Delta p}{\lambda+\Delta p^T P_{k-1}\Delta p},\quad \hat J_k=\hat J_{k-1}+(\Delta y-\hat J_{k-1}\Delta p)K_k^T,\quad P_k=\frac{P_{k-1}-K_k\Delta p^T P_{k-1}}{\lambda}.$$

图像居中/视距/入射角/暴露梯度由 $J_O,J_{lift}$ 与已知 4-DoF RCM 相机帧解析链式合成；相机 4 维雅可比为纯几何，不调用 SOFA。

### 4.2 Route B：7-Barrier DT-CBF-OSQP

在 OSQP 中加入 7 条离散时间 CBF 不等式（带惩罚松弛以保证递归可行）：

$$\nabla h_i^T\Delta u+s_i\ge -\gamma_i h_i(x_k),\quad s_i\ge0,$$

$h=[F_{\max}-F_r,\ \varepsilon_{\safe}-\varepsilon_{\max},\ d_{clear}-0.8,\ 65^\circ-\theta,\ d-35,\ 120-d,\ h_{lift}-h_{floor}]$，并加入不可伸长弧面锥 $\Delta x+\alpha\Delta z\le -(x+\alpha z)$。B2 使用更保守的 $d_{clear}$ 阈值 0.55 mm、trust=[3.5,3.5,4.5]、$r_{cov}$ 增益 4.0、arc_slope=0.50；B1 参数保持原验证值不变。

### 4.3 CBF 消融（10 seeds 均值）

| 基准/端口 | CBF V | no-CBF V | CBF hard | no-CBF hard | CBF cover | no-CBF cover |
|---|---|---|---|---|---|---|
| B1/L_low | 0.723 | 0.682 | 100% | 100% | 1.000 | 1.000 |
| B1/U_mid | 0.952 | 0.897 | 100% | 50% | 1.000 | 0.937 |
| B1/U_left | 0.898 | 0.888 | 100% | 60% | 1.000 | 0.957 |
| B1/U_right | 0.953 | 0.704 | 100% | 20% | 1.000 | 0.733 |
| B2/L_low | 0.667 | 0.702 | 100% | 70% | 1.000 | 0.967 |
| B2/U_mid | 0.826 | 0.858 | 100% | 30% | 0.880 | 0.893 |

CBF 的独立贡献是**硬约束通过率与暴露覆盖**，不是无条件提高 V；B1 L_low 上 no-CBF 甚至 V 略高但 cover 仅 0.33、hard 90%，属于以安全换覆盖的失败模式。

## 5. 全量定量对照与实时性

### 5.1 B1（4 端口）

| 端口 | 策略 | V | F_final (N) | ε_max | hard | ms/步 |
|---|---|---|---|---|---|---|
| L_low | B_fixed | 0.201 | 0.148 | 0.272 | 40% | 28.2 |
| L_low | B_serial_fair | 0.468 | 0.148 | 0.272 | 60% | 30.7 |
| L_low | C_pareto | 0.692 | 0.085 | 0.178 | 100% | 125.4 |
| L_low | C_pareto_3d | 0.704 | 0.089 | 0.172 | 100% | 161.8 |
| L_low | C_adaptive_cbf | 0.723 | 0.109 | 0.170 | 100% | 34.8 |
| L_low | C_adaptive_nocbf | 0.682 | 0.144 | 0.199 | 100% | 39.0 |
| U_mid | B_fixed | 0.873 | 0.118 | 0.201 | 100% | 27.4 |
| U_mid | B_serial_fair | 0.960 | 0.118 | 0.201 | 100% | 27.2 |
| U_mid | C_pareto | 0.941 | 0.092 | 0.175 | 100% | 99.8 |
| U_mid | C_pareto_3d | 0.948 | 0.107 | 0.199 | 100% | 134.4 |
| U_mid | C_adaptive_cbf | 0.952 | 0.100 | 0.193 | 100% | 47.4 |
| U_mid | C_adaptive_nocbf | 0.897 | 0.273 | 0.368 | 50% | 50.3 |
| U_left | B_fixed | 0.745 | 0.101 | 0.220 | 90% | 27.0 |
| U_left | B_serial_fair | 0.927 | 0.101 | 0.220 | 90% | 27.4 |
| U_left | C_pareto | 0.920 | 0.079 | 0.177 | 100% | 93.2 |
| U_left | C_pareto_3d | 0.902 | 0.083 | 0.188 | 100% | 98.4 |
| U_left | C_adaptive_cbf | 0.898 | 0.083 | 0.190 | 100% | 36.3 |
| U_left | C_adaptive_nocbf | 0.888 | 0.218 | 0.362 | 60% | 45.7 |
| U_right | B_fixed | 0.896 | 0.113 | 0.210 | 100% | 26.7 |
| U_right | B_serial_fair | 0.968 | 0.113 | 0.210 | 100% | 27.1 |
| U_right | C_pareto | 0.947 | 0.106 | 0.196 | 100% | 135.3 |
| U_right | C_pareto_3d | 0.942 | 0.107 | 0.207 | 100% | 146.3 |
| U_right | C_adaptive_cbf | 0.953 | 0.102 | 0.203 | 100% | 48.6 |
| U_right | C_adaptive_nocbf | 0.704 | 0.339 | 0.464 | 20% | 47.3 |

### 5.2 B2（2 端口）

| 端口 | 策略 | V | cover_cvs | F_final (N) | ε_max | hard | ms/步 |
|---|---|---|---|---|---|---|---|
| L_low | B_fixed | 0.255 | 0.647 | 1.154 | 0.505 | 70% | 54.7 |
| L_low | B_serial_fair | 0.660 | 0.993 | 1.154 | 0.505 | 70% | 40.5 |
| L_low | C_pareto | 0.569 | 0.873 | 0.899 | 0.345 | 100% | 236.1 |
| L_low | C_pareto_3d | 0.598 | 0.860 | 0.772 | 0.332 | 100% | 283.3 |
| L_low | C_adaptive_cbf | 0.667 | 1.000 | 0.952 | 0.432 | 100% | 41.4 |
| L_low | C_adaptive_nocbf | 0.702 | 0.967 | 1.431 | 0.523 | 70% | 48.6 |
| U_mid | B_fixed | 0.732 | 0.840 | 1.039 | 0.524 | 100% | 52.7 |
| U_mid | B_serial_fair | 0.842 | 0.933 | 1.039 | 0.524 | 100% | 42.4 |
| U_mid | C_pareto | 0.764 | 0.873 | 0.971 | 0.437 | 100% | 238.9 |
| U_mid | C_pareto_3d | 0.737 | 0.900 | 0.842 | 0.448 | 100% | 258.0 |
| U_mid | C_adaptive_cbf | 0.826 | 0.880 | 1.136 | 0.490 | 100% | 53.5 |
| U_mid | C_adaptive_nocbf | 0.858 | 0.893 | 2.032 | 0.733 | 30% | 45.1 |

### 5.3 配对 Wilcoxon（C_adaptive_cbf vs 基线，V / F）

| 基准 | 端口 | 对比 | 指标 | 中位差 | p | rank-biserial |
|---|---|---|---|---|---|---|
| B1 | L_low | B_fixed | V | +0.5978 | 0.00195 | +1.00 |
| B1 | L_low | B_fixed | F_final_N | -0.0149 | 0.0371 | -0.75 |
| B1 | L_low | B_serial_fair | V | +0.2339 | 0.00391 | +0.96 |
| B1 | L_low | B_serial_fair | F_final_N | -0.0149 | 0.0371 | -0.75 |
| B1 | L_low | C_adaptive_nocbf | V | +0.0118 | 0.0488 | +0.71 |
| B1 | L_low | C_adaptive_nocbf | F_final_N | -0.0453 | 0.131 | -0.56 |
| B1 | L_low | C_pareto | V | +0.0375 | 0.275 | +0.42 |
| B1 | L_low | C_pareto | F_final_N | +0.0251 | 0.0137 | +0.85 |
| B1 | U_left | B_fixed | V | +0.0901 | 0.0137 | +0.85 |
| B1 | U_left | B_fixed | F_final_N | -0.0094 | 0.00195 | -1.00 |
| B1 | U_left | B_serial_fair | V | -0.0045 | 0.432 | -0.31 |
| B1 | U_left | B_serial_fair | F_final_N | -0.0094 | 0.00195 | -1.00 |
| B1 | U_left | C_adaptive_nocbf | V | -0.0002 | 0.846 | -0.09 |
| B1 | U_left | C_adaptive_nocbf | F_final_N | -0.0986 | 0.00195 | -1.00 |
| B1 | U_left | C_pareto | V | +0.0011 | 0.922 | -0.05 |
| B1 | U_left | C_pareto | F_final_N | +0.0054 | 0.432 | +0.31 |
| B1 | U_mid | B_fixed | V | +0.0812 | 0.00391 | +0.96 |
| B1 | U_mid | B_fixed | F_final_N | -0.0170 | 0.00195 | -1.00 |
| B1 | U_mid | B_serial_fair | V | -0.0044 | 0.0645 | -0.67 |
| B1 | U_mid | B_serial_fair | F_final_N | -0.0170 | 0.00195 | -1.00 |
| B1 | U_mid | C_adaptive_nocbf | V | -0.0057 | 0.221 | -0.45 |
| B1 | U_mid | C_adaptive_nocbf | F_final_N | -0.1845 | 0.00391 | -0.96 |
| B1 | U_mid | C_pareto | V | +0.0062 | 0.557 | +0.24 |
| B1 | U_mid | C_pareto | F_final_N | +0.0086 | 0.275 | +0.42 |
| B1 | U_right | B_fixed | V | +0.0394 | 0.00195 | +1.00 |
| B1 | U_right | B_fixed | F_final_N | -0.0210 | 0.0781 | -0.64 |
| B1 | U_right | B_serial_fair | V | -0.0105 | 0.00195 | -1.00 |
| B1 | U_right | B_serial_fair | F_final_N | -0.0210 | 0.0781 | -0.64 |
| B1 | U_right | C_adaptive_nocbf | V | +0.0567 | 0.084 | +0.64 |
| B1 | U_right | C_adaptive_nocbf | F_final_N | -0.2392 | 0.00195 | -1.00 |
| B1 | U_right | C_pareto | V | +0.0080 | 0.557 | +0.24 |
| B1 | U_right | C_pareto | F_final_N | +0.0007 | 0.625 | -0.20 |
| B2 | L_low | B_fixed | V | +0.4830 | 0.00195 | +1.00 |
| B2 | L_low | B_fixed | F_final_N | -0.1783 | 0.0273 | -0.78 |
| B2 | L_low | B_serial_fair | V | +0.0184 | 0.557 | +0.24 |
| B2 | L_low | B_serial_fair | F_final_N | -0.1783 | 0.0273 | -0.78 |
| B2 | L_low | C_adaptive_nocbf | V | -0.0293 | 0.00977 | -0.89 |
| B2 | L_low | C_adaptive_nocbf | F_final_N | -0.4584 | 0.00977 | -0.89 |
| B2 | L_low | C_pareto | V | +0.0887 | 0.00195 | +1.00 |
| B2 | L_low | C_pareto | F_final_N | -0.0234 | 0.922 | -0.05 |
| B2 | U_mid | B_fixed | V | +0.0599 | 0.0137 | +0.85 |
| B2 | U_mid | B_fixed | F_final_N | +0.0999 | 0.0371 | +0.75 |
| B2 | U_mid | B_serial_fair | V | -0.0042 | 0.432 | -0.31 |
| B2 | U_mid | B_serial_fair | F_final_N | +0.0999 | 0.0371 | +0.75 |
| B2 | U_mid | C_adaptive_nocbf | V | -0.0076 | 0.432 | -0.31 |
| B2 | U_mid | C_adaptive_nocbf | F_final_N | -1.0046 | 0.00195 | -1.00 |
| B2 | U_mid | C_pareto | V | +0.0702 | 0.084 | +0.64 |
| B2 | U_mid | C_pareto | F_final_N | +0.1227 | 0.0645 | +0.67 |

### 5.4 实时性拆解

| 基准 | 端口 | 策略 | 总 ms | SOFA | 几何 | OSQP |
|---|---|---|---|---|---|---|
| B1 | L_low | C_adaptive_cbf | 34.8 | 6.8 | 26.7 | 1.07 |
| B1 | L_low | C_adaptive_nocbf | 39.0 | 10.4 | 27.7 | 0.63 |
| B1 | L_low | C_pareto | 125.4 | 83.8 | nan | 0.68 |
| B1 | U_mid | C_adaptive_cbf | 47.4 | 19.6 | 26.3 | 1.04 |
| B1 | U_mid | C_adaptive_nocbf | 50.3 | 23.4 | 26.1 | 0.59 |
| B1 | U_mid | C_pareto | 99.8 | 65.4 | nan | 0.66 |
| B2 | L_low | C_adaptive_cbf | 41.4 | 26.2 | 14.1 | 0.98 |
| B2 | L_low | C_adaptive_nocbf | 48.6 | 34.2 | 13.8 | 0.57 |
| B2 | L_low | C_pareto | 236.1 | 206.8 | nan | 0.71 |
| B2 | U_mid | C_adaptive_cbf | 53.5 | 38.9 | 13.5 | 0.96 |
| B2 | U_mid | C_adaptive_nocbf | 45.1 | 30.9 | 13.6 | 0.54 |
| B2 | U_mid | C_pareto | 238.9 | 209.9 | nan | 0.72 |

CBF-OSQP 本身仅 1–2 ms；主要耗时是真实 SOFA FEM 的一步 forward，说明 2.7–5.0× 提速来自**零快照回滚/单次前向**，不是简化物理。

## 6. 诚实边界与负结果

1. **在线 RLS 不是全面优于 FD-QP**：B1 L_low V=0.653 vs FD 0.692；B1 U_left 0.872 vs 0.920；B2 L_low 0.512 低于 B_serial_fair 0.660。v7.0 的强项是实时与安全，V 需要条件化陈述。
2. **B2 L_low 10 种子均值 cover=0.72**，低于 Phase-1 的 seeds0–4 门禁（0.96）；门禁通过不能外推到全部种子。
3. **3D 侧向开窗不降力**：B2 C_pareto_3d−C_pareto ΔF=-0.127 N（配对 p=0.23/0.43），与 B1 的 -0.0012 N 一致地不显著；drag 反而更大。
4. **B2 真实双管轴激活 roll**：B2 |roll| P95=22.5°、16% >12°；B1 仅 3.38/0%。这是 v7.0 相对 v6.2 的新证据，但也意味着 roll 项在 B2 不再是“未激活”的负结果。
5. **neck/body 抓点不可行**：B2 Phase A 中两者均不能在 1 N 内完全暴露，慢层只复核 fundus；该负结果必须写入论文边界。

## 7. SOTA 对标与体模路线

### 7.1 仿真精细度定性对标（基于 `reference/` 的 55 条文献审计）

| 工作/平台 | 解剖对象 | 形变 | Calot 双管 | 双向耦合 | 控制/安全 |
|---|---|---|---|---|---|
| LapGym (Scheikl 2023) | 腹腔镜可形变组织 | 有（简化） | 无 | 无 | RL 环境 |
| Scheikl 2023 RA-L | 可形变物体 sim-to-real | 有 | 无 | 无 | 视觉 RL |
| Liu 2026 RSS | 形变组织暴露 | 质量-弹簧 | 无 | 无 | 形变雅可比 + 手动镜头 |
| Iyama 2025 | 对抗牵引/视野 | 点云/RL | 无 | 无 | 相机固定 |
| Ho 2026 IROS | 牵拉附着图 | 有 | 无 | 无 | 贝叶斯优化 |
| Pore 2021 | 软组织牵拉 | 有 | 无 | 无 | 示教/安全 RL |
| **本工作 B2** | 梨形胆囊 + 肝床 + 胆囊管/动脉 | **SOFA 四面体 FEM** | **两条 15 节点链** | **原生 SpringForceField** | **Smooth-RLS + 7-Barrier DT-CBF** |

结论：B2 在“解剖形态 + 双管 ROI + 双向耦合 + 安全滤波”四项上达到或超过上述仿真工作；但尚无体模/离体验证，不能宣称临床优越性。

### 7.2 体模/实机路线图

1. 硅胶/PVA 双管体模：标定胆囊 E、筋膜 k_fascia、管径与摩擦；先复现 κ=0/1 拖拽 5–10 mm。
2. 离体猪肝-胆囊：用 Kim 2025 SRT-H / Liu 2026 的分层接口，先做固定镜 B_serial 对照，再上 CBF。
3. 视觉闭环路线 C：点云/单目深度估计替换 `cover/roll` 真值，控制接口不变；CBF 的力/应变仍由力传感或视觉代理提供。

## 8. T-RO Abstract & Introduction 聚焦草稿

### 8.1 中文摘要（草稿）

腹腔镜胆囊切除的安全关键视野要求同时暴露胆囊管与胆囊动脉，但胆囊大形变、自诱导拖拽与硬镜 RCM 约束使“抓点—牵拉—镜头”高度耦合。本文构建两个真实 SOFA 3D FEM 基准：规范化平板与梨形胆囊–Calot 双管场景，后者用双向 SpringForceField 消除单向位移传递。提出零快照回滚的光滑物理量在线 RLS 与解析链式法则，并把 7 条离散时间 CBF 嵌入 OSQP。在双基准 10 随机种子上，方法将单步耗时降至 40–52 ms（相对快照 FD-QP 约 2.7–5.0×），硬约束通过率保持 100%，并如实报告 V 的条件化代价与 B2 中 B_serial 的竞争力。

### 8.2 English skeleton

**Abstract.** Critical-view-of-safety exposure in laparoscopic cholecystectomy requires simultaneous visualization of the cystic duct and artery under large gallbladder deformation, self-induced dragging, and RCM constraints. We introduce two SOFA 3D FEM benchmarks, including a pear-shaped gallbladder with a bidirectional fascia-coupled Calot double-tube. A rollback-free smooth-physics online RLS with analytical chain rule is combined with a seven-barrier discrete-time CBF-OSQP. Across ten seeds per port, the method runs at 40–52 ms/step (2.7–5.0× faster than snapshot FD-QP) with 100% hard-constraint satisfaction; visibility trade-offs and the competitiveness of a fair serial baseline are reported honestly.

**Introduction (skeleton).** (1) CVS is a clinical safety endpoint, not a generic visibility score. (2) Existing exposure/retraction and camera-control work treats the two arms separately or uses one-way coupling. (3) We contribute an anatomical double-tube benchmark with true bidirectional fascia and a real-time, safety-filtered online controller. (4) We quantify what survives the leap from lightweight models to true 3D FEM, including negative and conditional results.

## 9. 视频产物清单

| 视频 | 规格 | MP4 | GIF | 预览 |
|---|---|---|---|---|
| B_fixed vs C_adaptive_cbf, L_low | 1920×1080 / 12 fps / 7 s | 1.53 MB | 4.49 MB | preview_v7_anim1.png |
| B_serial_fair vs C_adaptive_cbf, L_low + curves | 1920×1080 / 12 fps / 7 s | 1.71 MB | 5.86 MB | preview_v7_anim2.png |
| kappa=0 vs kappa=1, same pull trajectory | 1920×1080 / 12 fps / 7 s | 1.49 MB | 3.80 MB | preview_v7_anim3.png |

### 9.1 核心综合图

![v7 adaptive vs FD](../figures/fig_v7_adaptive_vs_fd.png)

### 9.2 复现命令

```bash
source sofa_sim/activate_sofa.sh
python sofa_sim/verify_gb_physics.py
python sofa_sim/verify_gb_adaptive_cbf.py
python sofa_sim/exp_v7_adaptive_compare.py
python sofa_sim/make_v7_animations.py
python sofa_sim/make_v7_report.py
python sofa_sim/qa_v7.py
```

### 9.3 产物路径

- 数据：`results/v7_adaptive_compare.jsonl`、`v7_adaptive_summary.json`、`v7_gb_adaptive_verify.json`、`animations/v7_animations_manifest.json`
- 图：`figures/fig_v7_adaptive_vs_fd.png`、`animations/preview_v7_anim1.png`、`animations/preview_v7_anim2.png`、`animations/preview_v7_anim3.png`
- 报告：`results/V7_REPORT.md`、`results/V7_REPORT.html`
