from pathlib import Path
base = Path("report/_v6sections")

appA = r'''## 附录 A：仿真复现说明（v6.0）

### A.1 v6.0 主链（当前有效结果）

```bash
# 环境：Python 3.11+，numpy，scipy，matplotlib
# 全部命令在仓库根目录执行；结果写入 sim/results/，图写入 figures/

# --- 数据链（按顺序） ---
python -X utf8 sim/exp_v6_grid.py              # e60_v6_grid.json：4 端口 × 3 镜型 × 2 κ × 5 ρ × 16 ψ
python -X utf8 sim/exp_v6_pure.py              # e61_v6_pure_retraction.json：纯圆弧后翻 + 固定/主动镜
python -X utf8 sim/exp_v6_switch.py            # e62_v6_active_switch.json：主动注意力迁移 dx
python -X utf8 sim/exp_v6_insertion_roll.py    # e63_v6_insertion_roll.json：沿杆进退 + 滚转/消旋
python -X utf8 sim/exp_v6_closed_loop.py       # e64_v6_closed_loop.json：κ=0/1 闭环联合约束 QP
python -X utf8 sim/exp_v6_timing.py            # e65_v6_timing.json：6 维 QP 单状态分项耗时
python -X utf8 sim/exp_v6_nopose_diag.py       # e66_v6_nopose_diag.json：840 个无姿态首失败门归因
python -X utf8 sim/exp_v6_summary.py           # e67_v6_summary.json：唯一汇总入口
```

### A.2 当前证据图

```bash
python -X utf8 sim/make_fig_v6_scene.py        # 图 1：场景定义、四个真实夹角、两根杆
python -X utf8 sim/make_fig_v6_panels.py       # 图 2–7：耦合、端口网格、成功失败、进退、滚转、闭环
```

### A.3 历史脚本（v5.1 及更早，仅作对照）

v5.1 的结果与图件已整体归档到 `backup/v5.1_final_*` 与 `backup/v6_pre_*`。本报告正文与当前证据图**不再引用** `exp_v5_*`、`e50–e59` 或更早的 `e1–e48` 数字；它们使用旧直线牵拉、旧端口或旧 QP 口径，只能作为历史对照/非物理上界。

### A.4 数据一致性校验

```bash
python -X utf8 sim/qa_report_v6.py
```

`qa_report_v6.py` 检查：

- 图号连续（1–7）、文件存在、正文引用不悬空；
- `e60–e67` 的数值与正文/表格逐项匹配；
- 主网格分母必须为 80，不得出现旧口径 `/25` 或“每格 25”；
- 闭环表、纯牵拉表、滚转表与 JSON 一致；
- 55 条参考文献全部被正文引用；
- 禁用旧版本号、旧实验编号、旧术语与旧数字；
- HTML/DOCX 中公式残留、编码异常与内嵌图片数量。

### A.5 当前证据图与数据文件的对应

| 图 | 文件 | 主要数据 |
|---|---|---|
| 1 | `figures/fig24_v6_scene_definition.png` | `e60_v6_grid.json` 的 U_mid、30° 镜、κ=1、ψ=80°、ρ=16 mm 姿态；figdata 同时记录 θ、α、δ、β、P、C、u、n、O、n_O、P_r、G 与净空 |
| 2 | `figures/fig25_v6_retraction_coupling.png` | `e61_v6_pure_retraction.json` 的纯牵拉：首次暴露、目标位移/倾斜/抬升、κ=0/1 对照 |
| 3 | `figures/fig26_v6_grid_port_scope_kappa.png` | `e60_v6_grid.json` 全表（4 端口 × 3 镜型 × 2 κ，每格 80 状态） |
| 4 | `figures/fig27_v6_success_failure.png` | `e60_v6_grid.json` 的 U_mid/U_right/U_left/L_low 代表姿态（ψ=80°、ρ=16 mm、κ=1、30°） |
| 5 | `figures/fig28_v6_insertion.png` | `e63_v6_insertion_roll.json` 的沿杆进退 |
| 6 | `figures/fig29_v6_roll.png` | `e63_v6_insertion_roll.json` 的滚转/消旋 |
| 7 | `figures/fig30_v6_closed_loop.png` | `e64_v6_closed_loop.json` + `e62_v6_active_switch.json` + `e67_v6_summary.json` |

**旧图说明**：v5.1 及更早的图件（v5 的图 1–7、v4 的图 1–8、v3.1 的图 1–16 与补充图 S1–S11）是历史材料（陡端口/直线牵拉/旧 QP/旧滚转基准）。本报告不再内嵌这些图作为当前证据；如需查阅，请见 `backup/` 下的历史版本目录。

---
'''
(base / "appA.md").write_text(appA, encoding="utf-8", newline="\n")
print("wrote appA", len(appA))

appC = r'''## 附录 C：与原报告及上一版的差异总表（v6.0）

| 维度 | 原报告 | 本报告（v6.0） |
|---|---|---|
| 核心方法 | CTDE-MAPPO 双智能体 | 分层约束控制 + 联合可观测性 |
| 相机角色 | 跟随者 | 共同决策者 |
| 牵拉角色 | 主执行器 | 只在遮挡受限区有效的“可观测性预算” |
| 牵拉几何 | 未建模 | 绕固定根部的圆弧后翻 $(\psi,\rho)$，翻片保持弧长、向 $-x$ 平整掀开 |
| 牵拉支点 | 未建模/陡直线 | $P_r=(120,70,120)$ mm，牵拉杆与翻片/视线净空作为硬门限 |
| 硬镜几何 | 未建模/陡端口 | 斜向平进镜，镜杆仰角 20–35°，斜视镜光轴相对镜杆真实下偏 $\delta$，并检查 $n_z<u_z$ |
| ROI 耦合 | 无/线性插值 | κ=0 深层固定床面；κ=1 弱筋膜弹性耦合床面（$k_f/k_b=1/4$，$\lambda=0.20$），目标随动由弹簧平衡涌现 |
| 视野质量 | 目标在画面内（0/1） | 连续居中 + 55–130 mm 视距 + 滚转代价 |
| 滚转 | 未处理 | 电子消旋为前提；不消旋时 30° 为 0/5，消旋后 5/5；70° 仅消旋仍 0/5 |
| 控制器 | 两臂 MARL | 真实硬镜 4-DoF RCM + $(\Delta\psi,\Delta\rho)$ 的 6 维联合约束 QP + 安全硬投影 |
| 奖励 | 手工设计多模块 | 显式目标 + 硬约束 |
| 核心新概念 | — | 场景依赖的约束交接 / 最小充分后翻 $\psi^{*}(\rho)$ / 端口–镜型条件化优势 |
| 验证 | 以仿真为主 | 仿真 + 体模 + 离体 + 人机 |
| 科学命题 | “两臂协同能提升” | “安全预算下的瓶颈分区（覆盖 vs 入射角 vs 构图 vs 滚转）” |
| 风险认知 | 较低 | 主动报告“κ=0 时固定镜 B0 已有 65%”“κ=1 时 C=C-local”“慢层 28–33 s”“主动注意力迁移 0/9” |

**与上一版相比的四个实质变化**：

1. **牵拉从“沿固定陡直线拉升”改为“绕固定根部的圆弧后翻”**：目标不再被硬拽到一条直线上，翻片可以平整地向后掀开；首次暴露角随 $\rho$ 推迟，κ=1、ρ=30 时最大暴露只有 0.857。
2. **ROI 随动从“人为折扣 + 固定高度”改为“弱筋膜弹簧”**：目标位移、抬升与法向倾斜由刚度比自然涌现；κ=1、ρ=16、ψ=150° 时目标位移 7.78 mm、倾斜 11.94°，法向仍朝上（$n_z=0.978$）。
3. **“向下俯视”从世界系符号检查改为杆–光轴真实下偏**：30° 镜的光轴相对镜杆下偏 30°，并显式要求 $n_z<u_z$；0° 镜的零滚转基准已校正，不再出现异常残余倾角。
4. **闭环结果全部重跑**：不再沿用历史 QP 结果；在真实硬镜 + 耦合场景上，κ=1 的 C=75% vs B0=10%/B2=0%/B3=0%，κ=0 的 C=100% vs B0=65%/B3=40%。在线 12.8–18.7 ms/步，但慢层一次 28–33 s；C=C-local（κ=1），不能夸大分层增益。

---

*本报告的所有定量结果均来自 `sim/` 下的可复现脚本。若需重新生成，请按附录 A 执行。*
'''
(base / "appC.md").write_text(appC, encoding="utf-8", newline="\n")
print("wrote appC", len(appC))
