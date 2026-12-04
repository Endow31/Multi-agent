# v7.0 升级执行手册：SOFA 双基准 + 在线 RLS/CBF 控制 + 双视角对比视频 + v7.0 总报告

> **致接棒 Agent**：从 v6.2（自写轻量质量-弹簧 + 离线快照 QP）到当前（真实 SOFA 3D 共旋四面体 FEM 双基准 + 3D 梨形胆囊/Calot 双管双向耦合 + 免快照在线 Smooth-RLS 与 7-Barrier DT-CBF 控制），跨度已经达到 **v7.0** 大版本级别。请严格按本手册 **Phase 1 → Phase 3** 顺序完成收尾调优、双视角对比动图/视频录制以及 v7.0 总报告与 QA。

---

## 0. 绝对红线（严禁违反）

1. **严禁修改 `sofa_sim/` 以外的任何文件**（根目录 `README.md`、`SPEC_v62.md`、`sim/`、`report/`、`figures/`、`tools/`、`backup/`、`reference/` 全部**只读**）。所有 v7.0 新增代码、数据、图、动画与报告统一放在 `sofa_sim/` 下（`sofa_sim/results/`、`sofa_sim/figures/`、`sofa_sim/animations/`）。
2. **严禁破坏已有 Benchmark 1 / Benchmark 2 成果**：不要删除或覆盖 `results/sofa_compare.*`、`results/STAGE4_REPORT.md`、`results/gb_compare.*`、`results/BENCHMARK2_REPORT.md`；v7.0 新数据统一以 `v7_*` 命名。
3. **纯 CPU 求解 + 复用现有环境**：每次运行先 `source /home/endow/projects/Multi-agent/sofa_sim/activate_sofa.sh`，禁止 `sudo`、禁止重装包、禁止启用 SofaCUDA。
4. **学术诚实红线**：所有数值必须由脚本从 JSON/JSONL 自动生成，禁止手抄；如实报告任何条件化结论或负结果，严禁调偏基线或放宽己方门槛。
5. **批跑与渲染分离**：大批量数值实验绝对不初始化 OpenGL/pygame；仅在独立渲染脚本中针对代表性案例做离屏渲染与视频合成。

---

## 1. 现有资产速览（先只读了解）

- **Benchmark 1（规范化 3D FEM 平板基准）**：`flap_scene.py`, `controller_sofa.py`, `closed_loop_methods.py`, `results/STAGE4_REPORT.md`（300 主对照 + 105 消融，QA 31/31）。
- **Benchmark 2（3D 梨形胆囊 + 曲面肝床 + 双向筋膜耦合 Calot 双管）**：`gallbladder_scene.py`, `gb_controller.py`, `gb_closed_loop.py`, `results/BENCHMARK2_REPORT.md`（160 主对照，QA 33/33；真实双管主轴成功激活 `roll`，`P95 = 22.5°`，`>12°` 占 `16%`）。
- **Route A + B（v7.0 核心算法创新）**：
  - [controller_adaptive_cbf.py](file:///home/endow/projects/Multi-agent/sofa_sim/controller_adaptive_cbf.py)：**光滑物理量在线 RLS（只辨识 7 个 $C^1$ 光滑量 $O, h_{\text{lift}}, F_r, \varepsilon_{\max}, d_{\text{clear}}$，零仿真器快照回滚）+ 解析链式法则合成 + 7-Barrier 离散时间 CBF-OSQP（含暴露维持 CBF 与不可伸长弧面锥）**。
  - 首轮验证数据：`results/verify_adaptive_cbf.json`（B1 上 `U_mid` 达 $V=0.937$ 反超 FD-QP、提速 2.0–2.9×；`L_low` 达 $V=0.717$、单步 `38.8 ms`）、`results/verify_gb_adaptive_cbf.json`（B2 上提速 **4.9–5.2×** 压至 `47–52 ms/步`，但 `cover_cvs` 仅 `0.66`，需在 Phase 1 调优）。

---

## 2. Phase 1：B2 视觉微修 + `Smooth-RLS + DT-CBF` 在 B2 调优与全量统一对照

### 2.1 Benchmark 2 微修（不改物理力学，仅修视觉与弃用警告）
1. 在 `sofa_sim/gallbladder_scene.py` 中：
   - 给淡黄胆囊管与鲜红胆囊动脉的视觉圆柱网格**两端加上圆形封盖**（消除目前 `fig_gb_view_exposed.png` 中管口空心的瑕疵）；
   - 将 `StiffSpringForceField` 替换为 SOFA v24.06+ 规范组件名 `SpringForceField`（消除终端弃用警告，物理完全等价；修改后重跑 `verify_gb_physics.py` 确认数值无回归）。

### 2.2 调优 `Smooth-RLS + DT-CBF` 在 Benchmark 2 上的暴露收敛
- **当前问题**：直接套用 B1 参数跑 B2 时，3D 梨形胆囊翻转非线性更强、所需抬起幅度更大，导致 `cover_cvs` 均值为 `0.65–0.67`（过于保守）。
- **调优方向（仅在 B2 调用侧/专用配置中调整，不要破坏 B1 已验证的 `verify_adaptive_cbf.py` 表现！）**：
  1. 针对 3D 胆囊翻转，适当增大 B2 的在线步长 `trust_tis`（如 `[4.5, 4.5, 5.5]`）、增大 `r_cov` 链式法则耦合系数（如 `1.8–2.2`）并调顺 `arc_slope`（约 `0.48–0.55`，贴合 `GB_PULL_DIR = (-0.50, 0, 0.866)`）；
  2. 检查 B2 的 `sight_proxy()` 定义，确保其随胆囊底掀翻单调上升直到双管完全暴露（`cover_cvs >= 0.95`），避免提前饱和导致 `r_lift` 梯度过早归零；
  3. 仅在 `cover_cvs >= 0.95` 时才锁定 `lift_floor`，并保留公平的前向事件脱困脉冲（无回滚）。
- **Phase 1 验收门禁**：
  - 在 B2 `L_low` 与 `U_mid`（seeds `0..4`, $\kappa=1$）上重跑 `verify_gb_adaptive_cbf.py`：
    - `U_mid`: `cover_cvs >= 0.88`, `V >= 0.72`, `hard_ok >= 90%`, 单步耗时 `<= 65 ms`；
    - `L_low`: `cover_cvs >= 0.82`, `V >= 0.56`, `F_final < B_serial_fair`, `hard_ok >= 90%`, 单步耗时 `<= 65 ms`。

### 2.3 跑齐 v7.0 统一对照数据（`.jsonl` 断点续跑）
新建 `sofa_sim/exp_v7_adaptive_compare.py`，输出 `sofa_sim/results/v7_adaptive_compare.jsonl` 与汇总 `sofa_sim/results/v7_adaptive_summary.json`：
- **Benchmark 1（4 端口 `L_low, U_mid, U_left, U_right` × 10 种子 `0..9`, $\kappa=1$）**：补跑 `C_adaptive_cbf`（零回滚 Smooth-RLS + DT-CBF）与 `C_adaptive_nocbf`（消融：去掉 DT-CBF 约束，检验 CBF 对净空与硬约束通过率的独立贡献！），与已有 B1 的 `B_fixed / B_serial_fair / C_pareto`（同种子 `0..9`）合并做配对 Wilcoxon 检验。
- **Benchmark 2（2 端口 `L_low, U_mid` × 10 种子 `0..9`, $\kappa=1$）**：补跑 `C_adaptive_cbf` 与 `C_adaptive_nocbf`，与已有 B2 的 `B_fixed / B_serial_fair / C_pareto`（同种子 `0..9`）合并做配对 Wilcoxon 检验与耗时拆解（SOFA / 几何 / OSQP / 总耗时）。

---

## 3. Phase 2：SOFA 真实 3D 双视角高清对比动图 / 视频（`sofa_sim/animations/`）

目标：让用户和审稿人**肉眼一眼看清**在真实 SOFA 3D FEM 胆囊场景下，目标双管是怎么被胆囊拉动的、以及我们的控制器怎么协同牵拉与调整 30° 镜头。

新建 `sofa_sim/make_v7_animations.py`，输出至 `sofa_sim/animations/`：

### 3.1 画面规格与视觉铁律
- 分辨率 **1920×1080（16:9，干净白底或深灰专业手术监视器配色）**，帧率 **12–15 fps**，单支时长 **6–9 秒**（首尾各驻留 1 秒便于 PPT 讲解）。
- 每支同时导出：
  1. PowerPoint 兼容 **H.264 / `yuv420p` MP4**（使用已装的 `imageio-ffmpeg`）；
  2. 循环 **GIF**；
  3. 首 / 中 / 尾 3 关键帧拼接验收图 **`preview_*.png`**。
- **视觉铁律**：严禁出现“曝光”（统一写 **暴露 / Exposure**）；标题、图例、底部条形仪表留足边距，**100% 零重叠、零截断**。

### 3.2 双视角同步排版（每支动图均为左右对比或 2×2 四宫格）
- **3D 全局视角（Matplotlib 3D 实时绘制 SOFA 真实节点网格）**：
  - 渲染 3D 梨形胆囊表面网格（橄榄绿半透明）、曲面肝床、淡黄胆囊管 + 鲜红胆囊动脉（带目标中心运动拖尾轨迹）、橙色牵拉杆 + 实时牵拉力矢量箭头、蓝色 30° 硬镜杆 + 半透明 37.5° 视场锥；
- **30° 硬镜真实透视视角（SOFA `render_scope_rgb()` 逐帧离屏导出）**：
  - 同步展示真实 30° 圆形内窥镜画面 + 55% 黄色安全居中环 + 中心十字 + 实时读数条（`F_r (N)`、`ε_max`、`cover_cvs`、`V`、`roll (°)`、单步耗时 `ms`）。

### 3.3 输出 3 支核心对比视频
1. **`v7_anim1_gb_fixed_vs_adaptive_L_low`**（`L_low` 受限端口）：左列 `B_fixed`（固定镜渐进拉，目标偏出/偏高、力高）vs 右列 `C_adaptive_cbf`（3D 胆囊柔和掀开 + 30° 硬镜同步微调居中、低力、高安全）。
2. **`v7_anim2_gb_serial_vs_adaptive_L_low`**（`L_low` 受限端口）：左列 `B_serial_fair`（先硬拉暴露致高力/高应变/强拖拽，再补追镜头）vs 右列 `C_adaptive_cbf`（同步协同省力降拖拽，底部附同步实时 $F_r(t)$ 与 $V(t)$ 曲线对比）。
3. **`v7_anim3_gb_kappa0_vs_kappa1`**（物理机理直观演示）：同一牵拉轨迹下，左列 $\kappa=0$（无筋膜耦合，双管纹丝不动）vs 右列 $\kappa=1$（真实双向筋膜耦合，直观展示胆囊掀翻如何把淡黄胆囊管与鲜红胆囊动脉真实拉动 5–10 mm 并产生明显面内 `roll` 扭转）。

- **强制视觉验收**：跑完后务必逐张读取 `preview_v7_anim1.png`、`preview_v7_anim2.png`、`preview_v7_anim3.png`，确认画面清晰、管口已封口、零黑屏/零重叠/零截断！

---

## 4. Phase 3：整理 v7.0 总报告与自动化 QA

新建 `sofa_sim/make_v7_report.py` 与 `sofa_sim/qa_v7.py`，生成：
- **v7.0 总报告（Markdown + 自包含 HTML）**：`sofa_sim/results/V7_REPORT.md` 与 `sofa_sim/results/V7_REPORT.html`
- **v7.0 核心综合图（300 DPI，保存至 `sofa_sim/figures/`）**：
  - `fig_v7_adaptive_vs_fd.png`：Benchmark 1 + Benchmark 2 上 `C_adaptive_cbf`（零回滚）vs `C_adaptive_nocbf` vs `C_pareto_FD` vs `B_serial_fair` vs `B_fixed` 的 $V$、$F_{\text{final}}$、硬约束通过率与单步耗时（展示 2–5× 提速与 CBF 保护贡献）。

### `V7_REPORT.md` 必须包含的 7 个核心章节（所有数字由脚本从 JSON 直出）
1. **一页执行摘要 & v6.2 → v7.0 演进总表**：对比物理引擎、几何形态、耦合机制、控制器（离线快照 FD-QP → 在线光滑 RLS + 7-Barrier DT-CBF）、实时性与结论演进。
2. **双基准体系（Benchmark 1 规范化平板 + Benchmark 2 3D 解剖胆囊–Calot 双管）**：含 B2 双管封口后的 30° 视图、双向耦合验证（$\kappa=0$ vs $\kappa=1$ 拖拽与反作用力跃升）、抓点杠杆（`fundus` 唯一可行）。
3. **方法论升级（Route A + B）**：光滑物理量在线 RLS + 解析链式法则公式、7-Barrier DT-CBF-OSQP 数学形式与不可伸长弧面锥、CBF 消融（`with CBF` vs `no CBF`）。
4. **全量定量对照与实时性拆解**：B1（4 端口）与 B2（2 端口）的统一对照表、配对 Wilcoxon 检验 $p$ 值与效应量、单步耗时拆解（证实在真 3D 胆囊 FEM 上达 ~20 Hz，比快照 FD-QP 快 4–5×）。
5. **诚实边界与负结果汇总**：逐条对比 v6.2 / B1 / B2 的一致性与反转（重点强调：B2 真实双管轴**激活了 `roll`**；3D 侧向开窗不降力在双基准均被复核；`B_serial_fair` 修复协议后在部分端口竞争力很强；必须条件化陈述联合控制收益）。
6. **SOTA 文献场景与体模对标（引用 `reference/` 调研结论）**：
   - 仿真对标表：对比 `LapGym (Scheikl 2023)`、`Scheikl 2023 RA-L`、`Liu 2026 RSS`、`Iyama 2025`、`Ho 2026 IROS`、`Pore 2021` — 论证我们的 B2（3D 胆囊 + 肝床 + 胆囊管/动脉双管 + 真双向耦合）已达到或超越顶刊仿真精细度；
   - 后续物理体模/实机路线图：先硅胶/PVA 双管体模做定量力-视标定，再上离体猪肝-胆囊（参考 `Kim 2025 SRT-H` / `Liu 2026`），并说明轻量视觉闭环（路线 C）如何零改动对接当前控制接口。
7. **T-RO 论文 Abstract & Introduction 聚焦草稿**（中文 + 英文骨架）与 **3 支双视角对比视频产物清单**。

### `qa_v7.py` 自动验收清单（全部通过才算完工）
- [ ] `git status --short` 确认 `sofa_sim/` 以外**零修改**
- [ ] B1（`qa_stage4.py`）与 B2（`qa_gb.py`）回归检查依然全部 PASS
- [ ] `v7_adaptive_compare.jsonl` 行数完整、键唯一、无 NaN/Inf、耗时分项闭合
- [ ] 3 支视频的 `.mp4`、`.gif`、`preview_*.png` 全部存在非空，且经图像读取确认无黑屏/重叠/错字
- [ ] `V7_REPORT.md` 与 `V7_REPORT.html` 存在、表格列数一致、禁用词（“曝光”/“TODO”/“FIXME”/“nan%”）为 0、所有引用路径均存在
