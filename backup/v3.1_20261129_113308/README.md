# 面向 T-RO 的“软组织牵拉 + 持镜”异构双臂协同暴露研究

> 一句话结论：**牵拉买“遮挡”，镜头买“入射角”。** 机器人该做的不是“一直拉”或“一直动镜头”，而是**先判断瓶颈在遮挡还是在入射角**：$V=\min\{O,I\}$，$I<0.9$ 时牵拉是无效投入，$O<0.9\le I$ 时动镜头也无效。

本仓库是一份完整的选题论证 + 可行性仿真 + 文献库，目标期刊 **IEEE Transactions on Robotics (T-RO)**。

## 1. 一分钟摘要

- **任务**：腹腔镜胆囊切除术中的安全关键视野（CVS）暴露——一臂牵拉组织、一臂持镜，共同让目标“看得见、看得清”。
- **科学问题**：可见性是（组织构型, 镜头位姿）的联合函数；**在什么条件下二者可互相替代，在什么条件下其中一方完全无效？**
- **核心结论（可证明）**：对固定镜头与 ROI，入射角合格率 $I$ 与牵拉量 $L$ 无关（$\partial I/\partial L\equiv0$），故 $V=\min\{O(L),I\}$；437 个状态上该式**逐点精确成立**（偏差 0.000）。
- **推论**：牵拉只能解“挡不挡”，镜头才能解“斜不斜”。这把“何时动镜头”从调参问题变成**可判定的分区问题**。
- **诚实结论**：牵拉充足时固定镜头也够用（45 状态成功率同为 53.3%）；但即使给固定镜头“开卷考试”（离线挑最优位姿），主动镜头仍多 **9.5 个百分点**成功率，优势全部来自入射角受限区。
- **新边界（回应“真实组织是曲面”）**：曲率本身不破坏判据（$R=12$ mm 时 $\partial I/\partial L\equiv0$）；破坏它的是 **ROI 随组织运动**（$\kappa=1$ 时 $\max|\Delta I|=1.00$）。过度牵拉会把目标“转斜”，存在上界 $L^{\max}$。
- **工程后果（闭环实测）**：把“消除遮挡”当目标的控制器成功率 **0%**（它把 $O$ 推到 1.00，$I$ 停在 0.75）；用可用率 $V$ 的是 **88.9%**。门控的收益主要是**抑制抖动**（牵拉抖动 2.32 → 0.79 mm），不是提精度。
- **控制层已实现**：自写 ADMM QP（40 个随机 QP 对 SLSQP 验证，目标误差 $6.5\times10^{-5}$），单次 1.3 ms；**RCM 必须做硬投影**，写成软惩罚会出现越界（已修正，864 步零违反）。

## 2. 文件导航

| 路径 | 内容 |
|---|---|
| `report/TRO_report.md` | **主报告**（唯一真源）：13 章 + 3 附录，55 条文献，16 张编号图 + 11 张补充图（S1–S11） |
| `report/TRO_report.html` | 自包含 HTML（图片 base64 内嵌、公式为 HTML/CSS，可直接浏览器打开/打印） |
| `report/TRO_report.docx` | Word 版（含全部图与表） |
| `figures/fig01–fig16*.png` | 16 张编号图 + 11 张补充图（S1 位姿参数、S2 六格画廊、S3 三条杠杆、S4 关节镜模型、S5 两种抬镜、S6 θ 的定义与双杆俯视、S7 同场景三时刻、S8 端口可行性、S9 关节镜姿态、S10 姿态总览、S11 三张姿态卡片）；`fig01c_pose_rotate.gif` 为失败工况旋转动画 |
| `sim/` | 可复现仿真：`feasibility_sim.py`（模型）+ 29 个 `exp_*.py` 实验脚本 + 14 个 `make_fig*.py` 绘图脚本 + `results/*.json` |
| `sim/check_reference.py` | 文献库一致性校验（55 条 / 48 篇全文 / 7 条仅元数据） |
| `reference/` | `catalog.json` / `catalog.csv` / `references.bib` / `README.md` / 48 篇 PDF |
| `tools/` | 报告构建脚本（Markdown → HTML / DOCX、数学渲染、BibTeX 生成） |

## 3. 关键结果速查

| 结果 | 数值 | 出处 |
|---|---|---|
| $V=\min\{O,I\}$ 恒等式 | 437 状态，最大偏差 0.000 | 报告 §7.6，`sim/results/e20_regime.json` |
| 机制分区 | 可用 190（43.5%）/ 遮挡受限 135（30.9%）/ 入射角受限 112（25.6%） | 同上 |
| 标称 / 离线最优 / 主动镜头 | 45.2% / 52.4% / 61.9% 成功率（42 状态） | §7.8.1，`e19_mechanism.json` |
| 闭环 B1 / B2 / C | 50.0% / 54.2% / 100%（单条脚本轨迹） | §7.7，`e12_closed_loop.json` |
| 牵拉饱和后 | $L=32$：固定 77.8%，主动 100% | §7.11，`e16_post_saturation.json` |
| 曲率 vs 随动 | 曲率 $R=12$ mm：$\Delta I\equiv0$；随动 $\kappa=1$：$\max|\Delta I|=1.00$ | §7.16，`e21_curved_roi.json` |
| 闭环 QP：只追遮挡 vs 用 V | **0%** vs **88.9%** 成功率（72 条轨迹） | §7.17，`e22_qp.json` |
| QP 求解 / 校验层 | 1.3 ms / 4.2 ms（50 Hz 预算 20 ms） | §7.17.5，`sim/qp_admm.py` |

## 4. 复现

```powershell
# 环境：Python 3.11+，numpy / scipy / matplotlib / markdown-it-py / pypdf
python sim/check_reference.py          # 文献库校验：应输出 55 / 48 / 7
python sim/feasibility_sim.py          # 主网格扫描（约 10 分钟）
python sim/exp_regime.py               # 437 状态分区（图 7）
python sim/exp_mechanism.py            # N/O/A 三策略（图 8d）
python sim/exp_curved_roi.py           # 曲面 / 随动（图 11）
python sim/exp_three_roi.py            # 三目标 CVS 场景（§7.13）
python sim/make_fig07_regime.py        # 重画图 7
python sim/make_fig11.py               # 重画图 11
python sim/make_figures.py             # 重画图 1–6, 9, 10, 12, 13
python sim/make_new_figures.py         # 重画图 8

python sim/build_e22_cache.py          # 牵拉网格缓存（约 3 分钟，仅首次）
python sim/qp_admm.py                  # QP 求解器自检（对 SLSQP：目标误差 6.5e-5）
python sim/exp_e22_qp.py               # 闭环 QP 实验（约 90 s，产出图 14）
python sim/make_fig_pose.py            # 图 1–2（位姿 / 入射角）
python sim/make_fig_atlas.py           # 补充图 S1（el/az/r 与镜杆方向的定义）
python sim/exp_pose_gallery.py         # 补充图 S2–S4 的数值（e25_pose_gallery.json）
python sim/make_fig_atlas2.py          # 补充图 S2–S4
python sim/make_fig_atlas3.py          # 补充图 S5
python sim/exp_pose_atlas.py           # S6/S7 数值（e27_pose_atlas.json）
python sim/exp_closeup.py              # 近景与杆间净空（e28_closeup.json）
python sim/make_fig_angle.py           # 补充图 S6（θ 定义 + 双杆俯视）
python sim/make_fig_scene3d.py         # 补充图 S7（同场景三时刻）
python sim/make_fig_scene_readable.py  # 补充图 S10（姿态总览：杆/镜尖/θ/β/el）
python sim/make_fig_pose_cards.py    # 补充图 S11（三张姿态卡片：标称/只牵拉/只重瞄）
python sim/exp_port_map.py             # S8 端口可行图（e29_port_map.json）
python sim/make_fig_port.py            # 补充图 S8
python sim/exp_joint_pose.py           # S9 关节姿态（e31_joint_pose.json）
python sim/make_fig_joint.py           # 补充图 S9
python sim/exp_continuous_L.py         # 连续 L 复核（e30_continuous_L.json）
python sim/exp_threshold_sensitivity.py  # 65 度阈值的敏感性（e32_threshold_sensitivity.json）
python sim/make_fig16.py               # 图 14（闭环 QP）

python sim/qa_report.py                # 全篇一致性检查（图号/引用/公式/编码/数据）
python tools/build_report.py           # 重新生成 HTML + DOCX
```

## 5. 写作红线（投稿前必须遵守）

1. **不得**再写“牵拉与视角可互换 / 边际替代率曲线 / 替代前沿”——该图量纲不一致，已废弃（报告 §0.3、§7.6）。
2. **不得**写“固定镜头不够用”——必须写“固定镜头在遮挡主导时够用，在入射角受限时不够用”，并披露 §7.8。
2b. **不得**写“控制器已满足 50 Hz”——只有 QP（1.3 ms）与校验层（4.2 ms）达标；梯度估计仍是 ~70 ms（§7.17.5）。
2c. **不得**把 RCM 写成 QP 软约束并宣称零违反——必须做硬投影（§7.17.2）。
3. **不得**把 §7.7 的“100% vs 50%”当成性能主张——它来自单条脚本轨迹，只能作**存在性反例**。
4. **不得**写“对曲面组织仍成立”——必须写“判据依赖 ROI 与组织的材料耦合 $\kappa$”，并给出 $\epsilon$ 与 $L^{\max}$（§7.16）。
5. **不得**宣称实时性已达标——`<50 ms` 是设计目标，需在真实硬件上实测 p50/p99（§6.8.2）。

## 6. 下一步（最值得做的三件事）

1. **体模上的“入射角受限区”验证**：用可倾斜平面/曲面硅胶体模，人为把镜头摆到 $I<0.9$，验证“多拉无用、动镜有效”。这是全文命门。**先跑“同高度横移”与“抬高”两条修复**：前者证明最省的修复只是把镜尖对正目标，后者证明抬高并非必需。
2. **标定 $\kappa$**：在离体胆囊上测 ROI 随牵拉的位移/转角，确定 $L^{\max}$ 是否低于临床常用牵拉量。
3. **与 MEDiC 式固定镜头基线正面对比**：同安全预算下比 $L^*$、成功率、接管次数，证明“分别最优 ≠ 联合最优”。

## 7. 许可与致谢

仿真代码与图表可自由用于学术研究；文献 PDF 版权归原作者/出版方所有，仅作本地阅读使用。
