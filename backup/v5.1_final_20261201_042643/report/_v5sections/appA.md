## 附录 A：仿真复现说明（v5.1）

### A.1 v5.1 主链（当前有效结果）

```bash
# 环境：Python 3.11+，numpy，scipy，matplotlib
# 全部命令在仓库根目录执行；结果写入 sim/results/，图写入 figures/

# --- 数据链（按顺序） ---
python -X utf8 sim/exp_v5_grid.py          # e50_v5_grid.json：4 端口 × 3 镜型 × 2 κ × 10 L
python -X utf8 sim/exp_v5_dx.py            # e51_v5_dx.json：侧移 × 固定/重瞄
python -X utf8 sim/exp_v5_insertion.py     # e52_v5_insertion.json：沿杆进退
python -X utf8 sim/exp_v5_roll.py          # e53_v5_roll.json：滚转/消旋
python -X utf8 sim/exp_v5_bottleneck.py    # e54_v5_bottleneck.json：瓶颈分类
python -X utf8 sim/exp_v5_closed_loop.py   # e55_v5_closed_loop.json：κ=1 闭环
$env:V5_KAPPA="0"; python -X utf8 sim/exp_v5_closed_loop.py  # e55_v5_closed_loop_k0.json
python -X utf8 sim/exp_v5_nopose_diag.py   # e57_v5_nopose_diag.json：159 个无姿态归因
python -X utf8 sim/exp_v5_timing.py         # e58_v5_timing.json：单进程分项耗时
python -X utf8 sim/exp_v5_fascia_sensitivity.py  # e59_v5_fascia_sensitivity.json：λ 敏感性
python -X utf8 sim/exp_v5_summary.py       # e56_v5_summary.json：唯一汇总入口
```

### A.2 当前证据图

```bash
python -X utf8 sim/make_fig_v5_scene.py             # 图 1：场景、两根杆、四个角
python -X utf8 sim/make_fig_v5_success_failure.py   # 图 2：成功/失败剖面
python -X utf8 sim/make_fig_v5_port_kappa.py        # 图 3：端口 × 镜型 × κ
python -X utf8 sim/make_fig_v5_dx.py                # 图 4：侧移 × 固定/重瞄
python -X utf8 sim/make_fig_v5_insertion.py         # 图 5：沿杆进退
python -X utf8 sim/make_fig_v5_roll.py              # 图 6：滚转与消旋
python -X utf8 sim/make_fig_v5_closed_loop.py       # 图 7：闭环对照
```

### A.3 历史脚本（v3.1，仅作对照）

```bash
python sim/feasibility_sim.py        # v3.1 主网格，产出 grid / e1 系列
python sim/exp_regime.py             # v3.1 约束交接：437 状态分区
python sim/exp_curved_roi.py         # v3.1 曲面/随动 ROI
python sim/exp_e22_qp.py             # v3.1 闭环 QP
```

> **重要**：A.3 的脚本与结果**不是** v5.1 的证据。它们使用“镜尖自由瞄准”或旧的两层模型；只能作为历史对照/非物理上界。v5.1 报告正文中的当前数字全部来自 A.1 + `e56_v5_summary.json`。

### A.4 数据一致性校验

```bash
python -X utf8 sim/qa_report.py
```

`qa_report.py` 检查：

- 图号连续（1–7）、文件存在、正文引用不悬空；
- `e50/e51/e52/e53/e54/e55/e56/e57/e58/e59` 的数值与正文/表格逐项匹配；
- 不允许把 v3.1 的 437/52.4/61.9/88.9 等旧数字当作 v5.1 当前结论；
- HTML/DOCX 中图片数量、公式残留、编码异常。

### A.5 当前证据图与数据文件的对应

| 图 | 文件 | 主要数据 |
|---|---|---|
| 1 | `figures/fig17_v5_scene_definition.png` | `e50_v5_grid.json` 的 U_mid、30°、κ=1、L=32 姿态（β=20.0°、θ=60.0°、α=29.8°、V=0.977） |
| 2 | `figures/fig18_v5_success_failure.png` | 同一固定 0° 姿态在 L=20/32/44 的重算（U_mid、κ=1）与 L=32、30° 重瞄；固定姿态来自 L=20 的最佳努力解 |
| 3 | `figures/fig19_v5_port_bevel_kappa.png` | `e50_v5_grid.json` 全表 |
| 4 | `figures/fig23_v5_dx_reaim.png` | `e51_v5_dx.json` |
| 5 | `figures/fig21_v5_insertion.png` | `e52_v5_insertion.json` |
| 6 | `figures/fig20_v5_roll.png` | `e53_v5_roll.json` |
| 7 | `figures/fig22_v5_closed_loop.png` | `e55_v5_closed_loop.json` + `e55_v5_closed_loop_k0.json` |

**旧图说明**：v4 的图 1–8 与 v3.1 的图 1–16、补充图 S1–S11 是历史材料（陡端口/自由瞄准/旧场景）。本报告不再内嵌这些图作为当前证据；如需查阅，请见 `backup/` 下的历史版本目录。v2.0 的“替代前沿”图已废弃（量纲不一致、交叉点漂移），保留说明是为了让读者知道为什么不能写“替代前沿”。

---