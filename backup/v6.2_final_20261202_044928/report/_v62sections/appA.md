## 附录 A：仿真复现说明（v6.2）

### A.1 v6.2 主链

```bash
# 环境：Python 3.11+，numpy，scipy，matplotlib，Pillow，imageio-ffmpeg
# 全部命令在仓库根目录执行；结果写入 sim/results/，图写入 figures/

# --- 数据链（按顺序） ---
python -X utf8 sim/exp_v62_compare.py      # e62_v62_compare.json：10 病灶 × 4 端口 × 6 方法
python -X utf8 sim/exp_v62_tradeoff.py     # e62_v62_tradeoff.json：U 型扫描 + 权重前沿
python -X utf8 sim/exp_v62_grasp.py        # e62_v62_grasp.json：5 病灶 × 5 抓点消融
python -X utf8 sim/exp_v62_timing.py       # e62_v62_timing.json：互斥分项耗时
python -X utf8 sim/exp_v62_trajectory.py   # e62_v62_trajectory.json：动图轨迹数据
python -X utf8 sim/exp_v62_scope.py        # e62_v62_scope.json：0/30/70° 镜型 + 沿杆进退
python -X utf8 sim/exp_v62_events.py       # e62_v62_events.json：零梯度陷阱事件救援
```

### A.2 证据图与动图

```bash
python -X utf8 sim/make_fig_v62.py             # 图 31–38
python -X utf8 sim/make_ppt_animations_v62.py  # 动图 1–3 + preview
```

### A.3 历史脚本

旧版 v1–v5 脚本、e60 之前的旧结果、未引用的历史图件已归档到 `backup/legacy_v62_cleanup_<timestamp>/`。本报告正文与当前证据图**不再引用**旧实验编号；它们使用旧直线牵拉、旧端口或旧 QP 口径，只能作为历史对照。

### A.4 数据一致性校验

```bash
python -X utf8 sim/qa_report_v62.py
```

`qa_report_v62.py` 检查：

- 正文/表格/图内数字与 `e62_v62_*.json` 逐项匹配；
- 耗时分项互斥且加和自洽（closure error ≈ 0）；
- 禁用旧版残留符号/旧口径数字及错别字；
- 全部图片与动画文件存在且非空；
- 55 条参考文献引用完整。

### A.5 证据图与数据文件的对应

| 图 | 文件 | 主要数据 |
|---|---|---|
| 31 | `figures/fig31_v62_geometry.png` | U_mid、ψ=72°、ρ=16 mm、30° 镜、κ=1 的真实位姿；figdata 记录 β、δ、θ、α、视距、V |
| 32 | `figures/fig32_v62_coupling.png` | κ=0/1 的 ψ 扫描：拖拽、倾斜、V |
| 33 | `figures/fig33_v62_methods.png` | `e62_v62_compare.json` 的 6 方法成功率、峰值力、戳卡负荷 |
| 34 | `figures/fig34_v62_tradeoff.png` | `e62_v62_tradeoff.json` 的 U 型谷底与权重前沿 |
| 35 | `figures/fig35_v62_grasp.png` | `e62_v62_grasp.json` 的抓点消融 |
| 36 | `figures/fig36_v62_timing.png` | `e62_v62_timing.json` 的互斥分项耗时 |
| 37 | `figures/fig37_v62_scope.png` | `e62_v62_scope.json` 的 0/30/70° 镜型成功率与 30° 沿杆进退扫描 |
| 38 | `figures/fig38_v62_events.png` | `e62_v62_events.json` 的 C-local vs C（事件重规划） |

### A.6 动图与数据文件的对应

| 动图 | 文件 | 数据来源 |
|---|---|---|
| 1 | `figures/animations/anim1_fixed_vs_pareto.mp4/.gif` | `e62_v62_trajectory.json` 的 B_fixed vs C_pareto |
| 2 | `figures/animations/anim2_serial_vs_pareto.mp4/.gif` | `e62_v62_trajectory.json` 的 B_serial vs C_pareto |
| 3 | `figures/animations/anim3_grasp_and_roll.mp4/.gif` | `e62_v62_trajectory.json` 的近端 vs 慢层抓点 |

### A.7 关键超参数

| 参数 | 值 | 说明 |
|---|---|---|
| 网格 | 21×15 = 315 节点 | 560 三角形 |
| 翻片尺寸 | 55×56 mm | x∈[0,80]，y∈[−28,28] |
| κ | 0 / 1 | 固定床面 / 弱筋膜随动 |
| 力上限 | 0.42 N | 硬约束 |
| 应变上限 | 0.22 | 硬约束 |
| 视距 | 35–120 mm | 硬约束 |
| 入射角 | ≤65° | 硬约束 |
| roll 死区 | 12° | 软项 |
| roll 硬上限 | 24° | 硬约束 |
| 杆-组织净空 | ≥0.5 mm | 无接触硬约束；2 mm 仅建议 |
| FOV 半角 | 37.5° | 视场锥 |
| QP 步长 | 中心差分 | 8 维 × 2 = 16 次评估 |
| 回溯次数 | ≤8 | 二分 |

### A.8 硬件与软件

- Windows 11（10.0.26200）
- Python 3.15.1
- NumPy 2.5.4
- 32 核可用；所有计时均为**单进程**
- 无 OSQP/CVXPY；QP 为自写 NumPy Gauss-Newton
