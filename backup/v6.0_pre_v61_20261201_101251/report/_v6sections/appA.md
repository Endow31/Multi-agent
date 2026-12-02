## 附录 A：仿真复现说明（v6.0）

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

### A.3 历史脚本（仅作对照）

上一版及更早的结果与图件已整体归档到 `backup/` 下的历史版本目录。本报告正文与当前证据图**不再引用**上一版实验编号或更早的数字；它们使用旧直线牵拉、旧端口或旧 QP 口径，只能作为历史对照/非物理上界。

### A.4 数据一致性校验

```bash
python -X utf8 sim/qa_report_v6.py
```

`qa_report_v6.py` 检查：

- 图号连续（1–7）、文件存在、正文引用不悬空；
- `e60–e67` 的数值与正文/表格逐项匹配；
- 主网格分母必须为 80，不得回退到上一版的单元格分母或旧网格规模；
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

**旧图说明**：上一版及更早的图件是历史材料（陡端口/直线牵拉/旧 QP/旧滚转基准）。本报告不再内嵌这些图作为当前证据；如需查阅，请见 `backup/` 下的历史版本目录。

---
