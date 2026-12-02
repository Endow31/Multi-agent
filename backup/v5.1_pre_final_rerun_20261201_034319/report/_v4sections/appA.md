## 附录 A：仿真复现说明

### A.1 v4 主链（当前有效结果）

```bash
# 环境：Python 3.11+，numpy，scipy，matplotlib
# 全部命令在仓库根目录执行；结果写入 sim/results/，图写入 figures/

# --- 数据链（按顺序） ---
python sim/build_e22_cache.py         # 若有旧缓存可跳过；生成 _mesh_L_cache.npz
python sim/exp_v4_exposure.py         # e42_exposure.json：12 L × 7 dx 的暴露率/间隙
python sim/exp_v4_grid.py             # e40_grid.json：4 端口 × 3 镜型 × 12 L × 4 dx
python sim/exp_v4_fixed_pose.py       # e43_fixed_pose.json：名义/离线最优/重瞄/换端口
python sim/exp_v4_kappa.py            # e44_kappa.json：κ={0,0.25,0.5,1}
python sim/exp_v4_fixed_per_dx.py     # e45_fixed_per_dx.json：按 dx 冻结姿态
python sim/exp_v4_fixed_sweep.py      # e46_fixed_sweep.json：全局固定姿态的 V(L)
python sim/exp_v4_window.py           # e47_window.json：视觉/力学/联合窗口
python sim/exp_v4_closed_loop.py      # e48_closed_loop.json：B1/B2/C/C-o/C-r
python sim/exp_v4_summary_final.py    # e49_v4_summary.json：唯一汇总入口
```

### A.2 当前证据图

```bash
python sim/make_fig_v4_scene.py            # 图 1：场景与四个角
python sim/make_fig_v4_success_failure.py  # 图 2：成功/失败剖面
python sim/make_fig_v4_sweep.py            # 图 3：固定姿态 V(L)
python sim/make_fig_v4_gallery.py          # 图 4：六格姿态画廊
python sim/make_fig_v4_port_bevel.py       # 图 5：端口×镜型相图
python sim/make_fig_v4_kappa_window.py     # 图 6：κ 与联合窗口
python sim/make_fig_v4_closed_loop.py      # 图 7：闭环对照
python sim/make_fig_v4_fixed_vs_reaim.py   # 图 8：固定 vs 重瞄
```

### A.3 历史脚本（v3.1，仅作对照）

```bash
python sim/feasibility_sim.py        # v3.1 主网格，产出 grid / e1 系列
python sim/exp_regime.py             # v3.1 约束交接：437 状态分区（旧 §7.6、图 9）
python sim/exp_curved_roi.py         # v3.1 曲面/随动 ROI（旧 历史章节 7.16、历史附图 A13）
python sim/exp_e22_qp.py             # v3.1 闭环 QP（旧 历史章节 7.17、历史附图 A14）
```

> **重要**：A.3 的脚本与结果**不是** v4 的证据。它们使用“镜尖自由瞄准”或旧的两层模型；只能作为历史对照/非物理上界。v4 报告正文中的当前数字全部来自 A.1 + `e49_v4_summary.json`。

### A.4 数据一致性校验

```bash
python sim/qa_report.py
```

`qa_report.py` 检查：

- 图号连续、文件存在、正文引用不悬空；
- `e40/e42/e43/e44/e45/e46/e47/e48/e49` 的数值与正文/表格逐项匹配；
- 不允许把 v3.1 的 437/52.4/61.9/88.9 等旧数字当作 v4 当前结论；
- HTML/DOCX 中图片数量、公式残留、编码异常。

### A.5 当前证据图与数据文件的对应

| 图 | 文件 | 主要数据 |
|---|---|---|
| 1 | `figures/fig17_v4_scene_definition.png` | `e46_fixed_sweep.json` 的固定姿态（P_high、δ=30°、C=(68.1,-24.8,45.4)、roll=-142.8°），L=24、dx=0 |
| 2 | `figures/fig18_v4_success_failure.png` | `e46_fixed_sweep.json` 的 dx=0/-16/-24 |
| 3 | `figures/fig19_v4_fixed_sweep.png` | `e46_fixed_sweep.json` 全表 |
| 4 | `figures/fig20_v4_pose_gallery.png` | `e46_fixed_sweep.json` 的 6 个 L/dx |
| 5 | `figures/fig21_v4_port_bevel.png` | `e40_grid.json` + `e43_fixed_pose.json` |
| 6 | `figures/fig22_v4_kappa_window.png` | `e44_kappa.json` + `e47_window.json` |
| 7 | `figures/fig23_v4_closed_loop.png` | `e48_closed_loop.json` |
| 8 | `figures/fig24_v4_fixed_vs_reaim.png` | `e43_fixed_pose.json` |

**旧图说明**：v3.1 的图 1–16 与补充图 S1–S11 是历史材料（自由瞄准/旧场景）。本报告不再内嵌这些图作为当前证据；如需查阅，请见 `backup/v3.1_20261129_113308/figures/`。v2.0 的“替代前沿”图已废弃（量纲不一致、交叉点漂移），保留说明是为了让读者知道为什么不能写“替代前沿”。

