## 12. 交付物清单（v6.2）

### 12.1 学术产出

- [ ] T-RO 主论文（12–14 页）
- [ ] 补充材料（视频、失败案例、额外实验）
- [ ] 1–2 篇会议论文（ICRA/IROS 短文）
- [ ] 1 篇综述/展望（可选）

### 12.2 开源产出

- [ ] 仿真环境（3D 翻片 + 硬镜 RCM + 筋膜耦合）
- [ ] 控制器代码（8 维 Pareto QP + 安全回溯）
- [ ] 慢层抓点规划器
- [ ] 端口/镜型/耦合边界的完整计算脚本
- [ ] 标定脚本与参数
- [ ] 原始实验数据与标注
- [ ] Docker 镜像（一键复现）

### 12.3 本报告已交付

- [x] 完整调研报告（本文件，MD/HTML/DOCX）
- [x] 55 条文献目录（含 48 篇唯一全文 PDF）
- [x] 可复现仿真：
  - `sim/tissue_3d_v62.py`（3D 三角网格）
  - `sim/scene_v62.py`（硬镜 + 耦合 + 视野评价 + 三条净空硬约束）
  - `sim/controller_v62.py`（慢层 + 8 维 QP + 事件重规划）
  - `sim/protocol_v62.py`（公平协议）
  - `sim/exp_v62_compare.py`、`exp_v62_tradeoff.py`、`exp_v62_grasp.py`、`exp_v62_timing.py`、`exp_v62_trajectory.py`、`exp_v62_scope.py`、`exp_v62_events.py`
- [x] 8 张证据图（图 31–38，含 `.figdata.json`）
- [x] 3 支双视角动图（MP4 + GIF + preview）
- [x] 数据一致性校验脚本（`sim/qa_report_v62.py`）
- [x] 时间表（24 个月版本）

### 12.4 与 v6.1 交付物的差异

| 交付物 | v6.1 | v6.2 |
|---|---|---|
| 组织模型 | 2.5D 圆弧条带 | 3D 三角网格（315 节点） |
| 控制器 | 6 维 | 8 维 |
| 慢层 | $(\psi,\rho)$ 种子 | 离散抓点 + 事件重规划 |
| 净空 | 软检查 | 并入 `usable_hard` 的 0.5 mm 硬约束 |
| 证据图 | 图 1–7（v6） | 图 31–38（v6.2） |
| 动图 | 3 支（v6） | 3 支（v6.2） |
| 校验脚本 | `qa_report_v6.py` | `qa_report_v62.py` |
| 数据 | v6.1 的 e60–e68 | e62_v62_* |

### 12.5 归档说明

旧版 v1–v5 脚本、e60 之前的旧结果、未引用的历史图件已归档到 `backup/legacy_v62_cleanup_<timestamp>/`。归档保留原始相对路径，便于追溯；`reference/`、v6.2 最终报告、v6.2 源码、e60–e68 数据、v6.2 证据图与 `figures/animations/` 保留在活跃区。
