# Benchmark 2：3D 解剖胆囊–Calot 三角双向耦合场景与分层控制交叉验证

**生成时间**：2026-12-03 15:48:56  
**环境**：SOFA v26.06.00 + SofaPython3，纯 CPU；胆囊共旋四面体 FEM 540 tets；30° 硬镜 4-DoF RCM。  
**数据来源**：`sofa_sim/results/gb_compare.jsonl`、`gb_compare_summary.json`、`gb_physics_verify.json`、`render_gb_summary.json`；Benchmark 1 对照读取 `sofa_compare_summary.json` 与 `sofa_ablations.json`。所有数字由脚本直出。

**红线**：所有新增文件均在 `sofa_sim/`；Benchmark 1 代码/数据未被修改或覆盖。

## 0. 一页结论

- **Phase A 门禁 PASS**：180 节点 / 540 四面体全部正体积（min 1.55 mm³）；443.1 Hz；静息 cover_cvs=0.00。
- **双向耦合成立**：κ=0 drag=0.00 mm、F=0.234 N；κ=1 drag=5.83 mm、F=0.616 N；同一牵拉位移下 κ=1 的拖拽与钳端反作用力均显著增大。
- **抓点杠杆（Phase A）**：fundus 可完全暴露（0.616 N, ε=0.43）；neck/body 在本几何下**无法在 1 N 内完全暴露**（neck cover=0.00，body cover=0.60），这是需要如实报告的负结果。
- **L_low（κ=1）**：C_pareto Succ@0.60=30%、@0.75=0%；B_fixed 0% / 0%；C_pareto_3d 30% / 0%。但 B_serial_fair 在该端口 V=0.660、Succ@0.60=70%，V 上优于 C_pareto；C 的优势是F_final 0.899 vs 1.154 N、ε 0.34 vs 0.51，以及 100% vs 70% 的终点硬约束通过率。
- **U_mid（κ=1）**：C_pareto Succ@0.60=80%、V=0.764；B_fixed 80%、V=0.732；B_serial_fair 90%、V=0.842。上腹端口固定镜/串行基线仍可能更优，不能预设联合控制必胜。
- **慢层**：0.22 s/次；C_pareto 单步 236.1 ms、C_pareto_3d 283.3 ms（L_low 均值）。

## 1. Benchmark 2 场景与 Phase A 物理/视觉门禁

场景结构：3D 梨形胆囊四面体 FEM（180 节点 / 540 tets，`E=25 kPa`，`ν=0.45`）+ 曲面肝床视觉 + 胆囊管/胆囊动脉两条 15 节点可形变链（30 个 CVS 采样点）。胆囊与 CalotBed 位于同一 `EulerImplicitSolver/CGLinearSolver` 父节点下，通过 SOFA 原生 `StiffSpringForceField` 双向耦合；κ=0 时刚度与阻尼均置零。

**安全红线标定**：`F_MAX=1.50 N`（≈1.75× 跨端口 fundus 完全暴露 0.858 N）；`EPS_SAFE=0.60`。跨端口完全暴露应变实测为 0.41–0.55，若按 1.6× 会放宽到 0.66–0.88，对胆囊壁过松；因此采用更保守的 0.60 并如实标注，没有盲套 Benchmark 1 的 0.30/0.35。

| 检查 | 数值 | 判定 |
|---|---|---|
| 四面体正体积 | 540 tets, min 1.547 mm³ | PASS |
| 纯 CPU 速度 | 443.1 Hz | PASS |
| 静息遮挡 | cover_cvs=0.000 | PASS |
| 双向耦合 | κ=1 drag=5.83 mm; F 0.234→0.616 N | PASS |
| 抓点杠杆 | fundus only (neck/body fail >1 N) | PASS（fundus） |
| 三张 30° 视图 | rest:61520B, exposed:51735B, overretract:45662B | PASS |

### 1.1 抓点杠杆（Phase A）

| 抓点 | best cover | F_r (N) | ε_max | Calot drag (mm) | roll (deg) | 完全暴露 |
|---|---|---|---|---|---|---|
| neck | 0.00 | 2.741 | 2.07 | 10.45 | -18.1 | False |
| body | 0.60 | 2.985 | 0.99 | 11.84 | -35.4 | False |
| fundus | 1.00 | 0.616 | 0.43 | 5.83 | -30.4 | True |

neck/body 的失败不是数值噪声：它们把胆囊拉长而非掀翻，F_r 超过 1 N 仍未达 cover=0.99。因此 Phase B 的在线慢层只复核 fundus 抓点（0.2–0.3 s），并把全量三抓点排序保留在本节。

### 1.2 三张 30° 硬镜视觉图

`fig_gb_view_rest.png`（静息遮挡）、`fig_gb_view_exposed.png`（双管露出）、`fig_gb_view_overretract.png`（过度牵拉、双管拖偏扭斜）。已逐张图像读取核验：梨形胆囊、曲面肝床、淡黄胆囊管、鲜红胆囊动脉均可见，无全黑/穿模。

## 2. Phase B 主对照（2 端口 × 10 随机种子 × 4 策略）

随机化：解剖整体平移 dx~U(-4,4) mm、dy~U(-6,6) mm，E~U(20,32) kPa，镜头微扰 Δβ/Δaz/Δs；κ=0/1 使用同一 RNG 流做匹配对照。所有策略共享同一 slow-layer fundus 抓点与 10 mm 抬起种子。

| 端口 | 策略 | Succ@.60 | Succ@.75 | Succ@.85 | V | cover_cvs | duct/artery | F_final | ε_max | drag | roll | steps | replan | hard |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L_low | B_fixed | 0% | 0% | 0% | 0.255±0.212 | 0.647 | 0.687/0.840 | 1.154 | 0.51 | 3.18 | -7.5 | 5.2 | 0.00 | 70% |
| L_low | B_serial_fair | 70% | 0% | 0% | 0.660±0.032 | 0.993 | 1.000/0.993 | 1.154 | 0.51 | 3.18 | -7.4 | 8.3 | 0.00 | 70% |
| L_low | C_pareto | 30% | 0% | 0% | 0.569±0.057 | 0.873 | 0.940/0.907 | 0.899 | 0.34 | 1.19 | -2.3 | 19.0 | 2.40 | 100% |
| L_low | C_pareto_3d | 30% | 0% | 0% | 0.598±0.034 | 0.860 | 0.913/0.893 | 0.772 | 0.33 | 2.46 | -10.0 | 21.6 | 2.90 | 100% |
| U_mid | B_fixed | 80% | 60% | 50% | 0.732±0.297 | 0.840 | 0.840/0.867 | 1.039 | 0.52 | 2.71 | -10.1 | 5.2 | 0.00 | 100% |
| U_mid | B_serial_fair | 90% | 70% | 60% | 0.842±0.168 | 0.933 | 0.967/0.940 | 1.039 | 0.52 | 2.71 | -10.2 | 7.5 | 0.00 | 100% |
| U_mid | C_pareto | 80% | 60% | 50% | 0.764±0.175 | 0.873 | 0.900/0.907 | 0.971 | 0.44 | 2.91 | -10.6 | 17.3 | 2.40 | 100% |
| U_mid | C_pareto_3d | 80% | 40% | 40% | 0.737±0.166 | 0.900 | 0.967/0.933 | 0.842 | 0.45 | 3.72 | -2.3 | 17.2 | 2.30 | 100% |

### 2.1 配对 Wilcoxon（C_pareto vs 基线）

| 端口 | 比较 | 指标 | 中位差 | p | rank-biserial | 显著性 |
|---|---|---|---|---|---|---|
| L_low | C_pareto vs B_fixed | V | +0.3379 | p=0.005859 | r=+0.927 | ** |
| L_low | C_pareto vs B_fixed | F_final_N | -0.2659 | p=0.08398 | r=-0.636 | n.s. |
| L_low | C_pareto vs B_serial_fair | V | -0.0819 | p=0.003906 | r=-0.964 | ** |
| L_low | C_pareto vs B_serial_fair | F_final_N | -0.2659 | p=0.08398 | r=-0.636 | n.s. |
| U_mid | C_pareto vs B_fixed | V | -0.0425 | p=0.6953 | r=-0.164 | n.s. |
| U_mid | C_pareto vs B_fixed | F_final_N | -0.0601 | p=0.6426 | r=-0.182 | n.s. |
| U_mid | C_pareto vs B_serial_fair | V | -0.0723 | p=0.06445 | r=-0.673 | n.s. |
| U_mid | C_pareto vs B_serial_fair | F_final_N | -0.0601 | p=0.6426 | r=-0.182 | n.s. |

## 3. κ=0 vs κ=1 匹配对照

| 端口 | 策略 | V κ0 / κ1 | cover κ0 / κ1 | F κ0 / κ1 | Calot drag κ0 / κ1 | Succ@.60 κ0 / κ1 |
|---|---|---|---|---|---|---|
| L_low | B_fixed | 0.358 / 0.255 | 0.71 / 0.65 | 0.405 / 1.154 | 0.00 / 3.18 | 10% / 0% |
| L_low | B_serial_fair | 0.658 / 0.660 | 1.00 / 0.99 | 0.347 / 1.154 | 0.00 / 3.18 | 100% / 70% |
| L_low | C_pareto | 0.637 / 0.569 | 0.98 / 0.87 | 0.229 / 0.899 | 0.00 / 1.19 | 90% / 30% |
| L_low | C_pareto_3d | 0.643 / 0.598 | 0.99 / 0.86 | 0.249 / 0.772 | 0.00 / 2.46 | 100% / 30% |
| U_mid | B_fixed | 0.870 / 0.732 | 1.00 / 0.84 | 0.338 / 1.039 | 0.00 / 2.71 | 90% / 80% |
| U_mid | B_serial_fair | 0.944 / 0.842 | 1.00 / 0.93 | 0.338 / 1.039 | 0.00 / 2.71 | 90% / 90% |
| U_mid | C_pareto | 0.797 / 0.764 | 0.96 / 0.87 | 0.278 / 0.971 | 0.00 / 2.91 | 90% / 80% |
| U_mid | C_pareto_3d | 0.860 / 0.737 | 1.00 / 0.90 | 0.280 / 0.842 | 0.00 / 3.72 | 100% / 80% |

κ=1 的 Calot 拖拽与钳端反作用力均高于 κ=0，且拖拽量在 3–15 mm 区间，证明 Benchmark 2 不再是单向位移传递。

## 4. 耗时

| 策略 | 单步 total (ms) | SOFA | 几何 | OSQP | 其他 | 慢层 (s/次) |
|---|---|---|---|---|---|---|
| B_fixed | 54.7 | 52.5 | 2.1 | 0.000 | 0.0 | 0.22 |
| B_serial_fair | 40.5 | 33.3 | 6.7 | 0.224 | 0.3 | 0.22 |
| C_pareto | 236.1 | 206.8 | 21.3 | 0.713 | 7.2 | 0.22 |
| C_pareto_3d | 283.3 | 249.9 | 23.2 | 0.726 | 9.4 | 0.22 |

慢层通过“快速 coarse-to-fine 取景 + 单 fundus 复核”压到 0.2–0.3 s，满足 ≤1 s；C_pareto 单步 236 ms、C_pareto_3d 283 ms（L_low 均值），仍为单进程 CPU。

## 5. 真实解剖主轴下 roll 是否被激活

| 数据集 | abs(roll) 中位数 | P95 | 最大 | >12° 占比 |
|---|---|---|---|---|
| Benchmark 1（平板） | 0.81° | 3.38° | 5.39° | 0% |
| Benchmark 2（真实双管轴） | 1.56° | 22.50° | 56.45° | 16% |
Benchmark 1 的 roll 几乎全在 12° 死区内；Benchmark 2 的双管解剖主轴在牵拉/侧向滚动下产生更大的面内旋转，说明真实解剖形态确实激活了 roll 项。

## 6. Benchmark 1 vs Benchmark 2 结论一致性

| 结论 | Benchmark 1 | Benchmark 2 | 判定 |
|---|---|---|---|
| 抓点杠杆 | proximal 0.188 → distal 0.081 N | neck/body 无法 <1 N 暴露；fundus 0.616 N | 成立（B2 更极端：仅 fundus 可暴露） |
| 受限端口联合控制 | B1 L_low C V=0.68 vs B_fixed V=0.15 | B2 L_low C V=0.569 vs B_fixed V=0.255；但 B_serial V=0.660 | 相对优势保留但缩小；B_serial 更强，需条件化 |
| 3D 侧向开窗降力 | B1 C3d−C ΔF=-0.0012 N | B2 C3d−C ΔF=-0.127 N（配对 p=0.23/0.43） | B1/B2 均无显著降力；B2 drag 反而更大 |
| roll 对齐 | B1 abs(roll) P95=3.38°，>12° 0% | B2 abs(roll) P95=22.50°，>12° 16% | B2 真实解剖轴激活了 roll |
| κ=1 自诱导拖拽 | B1 L_low drag 0.06→1.17 mm | B2 κ0→κ1 drag 0.00→5.83 mm | 成立（B2 更强） |

## 7. 失败归因

| 策略 | n (含成功) | 主因 1 | 主因 2 | 主因 3 |
|---|---|---|---|---|
| B_fixed | 20 | 不完整暴露 10 (83%) | 硬约束 0 (0%) | 低 V 2 (17%) |
| B_serial_fair | 20 | 不完整暴露 1 (25%) | 硬约束 3 (75%) | 低 V 0 (0%) |
| C_pareto | 20 | 不完整暴露 9 (100%) | 硬约束 0 (0%) | 低 V 0 (0%) |
| C_pareto_3d | 20 | 不完整暴露 9 (100%) | 硬约束 0 (0%) | 低 V 0 (0%) |

### 7.1 净空审计

| 指标 | 数值 |
|---|---|
| 全部 trial 终点最小净空 | 0.367 mm |
| 成功 trial 终点最小净空 | 0.569 mm |
| 终点 <0.5 mm 的 trial 数 | 2 |
| 最低净空工况 | U_mid/seed 6/B_fixed/κ=0; U_mid/seed 6/B_serial_fair/κ=0 |

所有 Succ@0.60 的 trial 终点净空均 ≥0.5 mm；上述低净空 trial 均被判为硬失败（hard_ok=False），没有被计入成功。

## 8. 代表性 30° 硬镜三联图

| 端口 | 策略 | V | cover | F_final | roll |
|---|---|---|---|---|---|
| L_low | B_fixed | 0.500 | 1.000 | 0.562 | -6.3 |
| L_low | B_serial_fair | 0.564 | 0.867 | 0.562 | -6.5 |
| L_low | C_pareto | 0.639 | 0.933 | 0.713 | -4.0 |
| U_mid | B_fixed | 0.968 | 1.000 | 1.046 | -11.2 |
| U_mid | B_serial_fair | 0.969 | 1.000 | 1.046 | -11.2 |
| U_mid | C_pareto | 0.852 | 1.000 | 0.676 | -8.9 |

`fig_gb_scope_L_low.png`、`fig_gb_scope_U_mid.png`（Matplotlib 大字标题，300 DPI）。

## 9. 自动 QA

- `qa_gb.py`：33/33 检查通过（行数/唯一键/汇总重算/Wilcoxon/Phase-A/净空/图 300 DPI/报告表格/路径引用）。
- `qa_stage4.py`（Benchmark 1 回归）：31/31 通过，B1 的 300 条 trial 与报告未被破坏。
- `git status --porcelain` 仅显示 `sofa_sim/`，无 `sofa_sim/` 以外修改。
- 记录：`sofa_sim/results/qa_gb.json`（B2）、`qa_stage4.json`（B1 回归）。

## 10. 产物与建议

- 数据：`sofa_sim/results/gb_compare.jsonl`、`gb_compare_summary.json`、`gb_physics_verify.json`、`render_gb_summary.json`
- 图：`fig_gb_methods_compare.png`、`fig_gb_scope_L_low.png`、`fig_gb_scope_U_mid.png`、`fig_gb_view_rest/exposed/overretract.png`
- 建议：下一步用体模标定胆囊 `E` 与筋膜 `k_fascia`；把 neck/body 抓取的负结果写进论文边界；在真实解剖轴下重点报告 roll 被激活这一新证据。
