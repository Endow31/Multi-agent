
## 4. 复现（v6.0）

```powershell
# 环境：Python 3.11+，numpy / scipy / matplotlib / markdown-it-py / pypdf
python sim/check_reference.py            # 文献库校验：55 条 / 48 篇全文 / 7 条仅元数据

# ---- v6.0 数据链（顺序执行）
python -X utf8 sim/exp_v6_grid.py              # e60：4 端口 × 3 镜型 × 2 κ × 5 ρ × 16 ψ
python -X utf8 sim/exp_v6_pure.py              # e61：纯圆弧后翻 + 固定/主动镜
python -X utf8 sim/exp_v6_switch.py            # e62：主动关注点迁移
python -X utf8 sim/exp_v6_insertion_roll.py    # e63：沿杆进退 + 滚转/消旋
python -X utf8 sim/exp_v6_closed_loop.py       # e64：κ=0/1 闭环联合约束 QP
python -X utf8 sim/exp_v6_timing.py            # e65：6 维 QP 单状态分项耗时
python -X utf8 sim/exp_v6_nopose_diag.py       # e66：840 个无姿态首失败门归因
python -X utf8 sim/exp_v6_summary.py           # e67：唯一汇总入口

# ---- 重绘证据图 1–7
python -X utf8 sim/make_fig_v6_scene.py        # 图 1：场景、两根杆、四个真实夹角
python -X utf8 sim/make_fig_v6_panels.py       # 图 2–7

python -X utf8 tools/assemble_v6.py            # 由 report/_v6sections 组装 TRO_report.md
python -X utf8 tools/build_report.py           # 生成 HTML + DOCX
python -X utf8 sim/qa_report_v6.py             # 全篇一致性（JSON ↔ 正文 ↔ 图表 ↔ HTML/DOCX）
```

> 复现性：`timing` / `wall_sec` 是墙钟计时，重跑会有差异；`succ/meanV/rows/grid_counts` 应与 JSON 逐项一致。`qa_report_v6.py` 明确排除墙钟字段。
