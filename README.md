# 软组织牵拉 + 持镜异构双臂协同暴露（v6.2）

面向 IEEE T-RO 的立项 / 选题论证工程：真 3D 可形变翻片 + 硬镜 4-DoF RCM +
弱筋膜自诱导耦合下的“抓点—牵拉—镜头”联合暴露控制。

## 快速入口

| 内容 | 路径 |
|---|---|
| v6.2 报告（Markdown） | `report/TRO_report.md` |
| v6.2 报告（HTML，自包含） | `report/TRO_report.html` |
| v6.2 报告（Word） | `report/TRO_report.docx` |
| 升级规格 | `SPEC_v62.md` |
| 证据图 31–38 | `figures/fig31_v62_geometry.png` … `figures/fig38_v62_events.png` |
| PPT 动图 | `figures/animations/` |
| 原始实验数据 | `sim/results/e62_v62_*.json` |
| 文献库（55 条） | `reference/` |

## 目录结构

```text
.
├── README.md
├── SPEC_v62.md
├── reference/                      55 条文献、48 篇唯一全文 PDF、BibTeX
├── report/
│   ├── TRO_report.md / .html / .docx      v6.2 最终报告
│   ├── _v62sections/                      v6.2 章节源文件
│   ├── _v6sections/                       v6.1 章节（第 2、9、11 章沿用）
│   ├── _v4sections/                       v4.0 章节（第 3 章、参考文献、附录 B）
│   └── _v61_frozen/                       v6.1 三件套只读副本
├── figures/
│   ├── fig31_v62_geometry.png             平进镜 + 30° 下俯的真实 3D 位姿
│   ├── fig32_v62_coupling.png             κ=0/1 筋膜耦合对照
│   ├── fig33_v62_methods.png              6 方法成功率 / 峰值力 / 戳卡负荷
│   ├── fig34_v62_tradeoff.png             U 型谷底 + 权重前沿
│   ├── fig35_v62_grasp.png                抓点与 3D 牵拉方向消融
│   ├── fig36_v62_timing.png               互斥分项耗时
│   ├── fig37_v62_scope.png                0/30/70° 镜型 + 沿杆进退
│   ├── fig38_v62_events.png               零梯度陷阱事件救援
│   ├── fig31…fig38 的 .figdata.json       图内数字的机器可读副本
│   └── animations/
│       ├── anim1_fixed_vs_pareto.mp4/.gif + preview
│       ├── anim2_serial_vs_pareto.mp4/.gif + preview
│       ├── anim3_grasp_and_roll.mp4/.gif + preview
│       └── animations_manifest.json
├── sim/
│   ├── tissue_3d_v62.py                   3D 三角网格 + 折叠力学
│   ├── scene_v62.py                       硬镜 RCM + 耦合 + 视野评价 + 三条净空
│   ├── controller_v62.py                  慢层抓点 + 8 维 Pareto QP + 事件重规划
│   ├── protocol_v62.py                    公平实验协议
│   ├── exp_v62_compare.py                 e62_v62_compare.json
│   ├── exp_v62_tradeoff.py                e62_v62_tradeoff.json
│   ├── exp_v62_grasp.py                   e62_v62_grasp.json
│   ├── exp_v62_timing.py                  e62_v62_timing.json
│   ├── exp_v62_trajectory.py              e62_v62_trajectory.json
│   ├── exp_v62_scope.py                   e62_v62_scope.json
│   ├── exp_v62_events.py                  e62_v62_events.json
│   ├── make_fig_v62.py                    图 31–38
│   ├── make_ppt_animations_v62.py         动图 1–3
│   ├── qa_report_v62.py                   330 项一致性校验
│   ├── figstyle_v4.py / scene_v5.py / flap_v5.py / metrics_v5.py / rigid_scope.py
│   │                                      跨版本共享模块（勿删）
│   ├── flap_v6.py / scene_v6.py            v6.1 封版模型（只读，e60–e68 复现用）
│   └── results/
│       ├── e62_v62_*.json                  v6.2 数据
│       ├── e60–e68 *.json                  v6.1 封版数据（只读）
│       └── _mesh_L_cache.npz               scene_v5 运行时缓存（勿删）
├── tools/
│   ├── assemble_v62.py                    拼装 report/TRO_report.md
│   ├── build_report.py                    生成 HTML + DOCX
│   ├── _build_html.py / _build_docx.py
│   └── docx_writer.py / math_to_html.py / math_to_text.py
└── backup/                                历史版本与归档（只读，勿在脚本中写入）
```

## 复现命令

```bash
# 1) 数据链（单进程 Python）
python -X utf8 sim/exp_v62_compare.py
python -X utf8 sim/exp_v62_tradeoff.py
python -X utf8 sim/exp_v62_grasp.py
python -X utf8 sim/exp_v62_timing.py
python -X utf8 sim/exp_v62_trajectory.py
python -X utf8 sim/exp_v62_scope.py
python -X utf8 sim/exp_v62_events.py

# 2) 图与动图
python -X utf8 sim/make_fig_v62.py
python -X utf8 sim/make_ppt_animations_v62.py

# 3) 报告与校验
python -X utf8 tools/assemble_v62.py
python -X utf8 tools/build_report.py
python -X utf8 sim/qa_report_v62.py
```

## 关键结果（v6.2）

- 抓点杠杆：近端 0.5813 N → 远端 0.2575 N；慢层选点 0.3003 N。
- 联合控制收益集中在 L_low：C_pareto 70% vs B_fixed 30%；U_mid/U_right/U_left 的 B_fixed 均为 100%。
- 快层 58.282 ms/步（约 17 Hz），慢层 0.436 s/次（≤1 s 达标）。
- 镜型：30° 在 U_left（67%→100%）与 L_low（0%→67%）提升可用性；上腹 U_mid/U_right 三镜型均 100%。
- 沿杆进退：Δs=±12 mm 同时改变入射角约 4°、视距约 21 mm。
- 事件救援：仅零梯度陷阱 trap_Uleft 由 V=0 恢复到 0.9888；其余三工况无增益。
- 四条负结果：roll 在可行域内未激活、3D 侧向开窗不降力、固定镜在上腹端口已够用、慢层不是普遍成功率来源。

## 约束

- `sim/flap_v6.py`、`sim/scene_v6.py`、`sim/metrics_v5.py` 与 `sim/results/e60–e68*.json` 为 v6.1 封版，只读；
- `backup/` 下历史备份不得修改或删除；
- `sim/results/_mesh_L_cache.npz` 是 `scene_v5` 的必需缓存，不是临时文件。
