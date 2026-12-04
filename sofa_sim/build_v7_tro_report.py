#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Assemble the complete v7.0 T-RO research report (MD + self-contained HTML + DOCX).

Only new report files are written under report/: TRO_report_v7.md/.html/.docx.
All figures/data are read from sofa_sim/; existing v6.2 report files are read-only.
"""
from __future__ import annotations

import ast
import base64
import json
import os
import re
import shutil
import sys
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np

from exp_common import read_jsonl, timestamp
from make_v7_report import METHODS, COLORS, fig_compare, gl as gl_lookup

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")
ANIM = os.path.join(HERE, "animations")
REPORT = os.path.join(ROOT, "report")
V62 = os.path.join(REPORT, "TRO_report.md")
V62_ORIGINALS = ("TRO_report.md", "TRO_report.html", "TRO_report.docx")

METHODS6 = ("B_fixed", "B_serial_fair", "C_pareto", "C_pareto_3d", "C_adaptive_cbf", "C_adaptive_nocbf")
COLORS6 = {"B_fixed": "#7f8c8d", "B_serial_fair": "#e67e22", "C_pareto": "#8e44ad",
           "C_pareto_3d": "#2c7a4b", "C_adaptive_cbf": "#2563eb", "C_adaptive_nocbf": "#16a085"}


def load(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def fmt(x, nd=3):
    return f"{x:.{nd}f}"


def md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    # Every Markdown table is preceded by a blank line so MarkdownIt/python-docx
    # reliably emit a <table>/real table rather than a paragraph.
    return "\n" + "\n".join(out)


def section(text, start, end):
    i = text.index(start)
    j = text.index(end, i)
    return text[i:j].strip()


def group_rows(rows, method, port=None, benchmark=None):
    return [r for r in rows
            if r.get("method") == method
            and (port is None or r.get("port") == port)
            and (benchmark is None or r.get("benchmark") == benchmark)]


def mean_std(rows, key):
    vals = [float(r[key]) for r in rows if r.get(key) is not None]
    return (float(np.mean(vals)), float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0) if vals else (float("nan"), 0.0)


def hard_rate(rows):
    return float(np.mean([bool(r.get("hard_ok")) for r in rows])) if rows else float("nan")


def get_group(g, bench, port, method):
    return g.get((bench, port, method))


def pct(rows):
    return f"{hard_rate(rows)*100:.0f}%"


def b2_combined_figure():
    b2rows = read_jsonl(os.path.join(RES, "gb_compare.jsonl"))
    v7rows = read_jsonl(os.path.join(RES, "v7_adaptive_compare.jsonl"))
    data = {m: {} for m in METHODS6}
    for m in ("B_fixed", "B_serial_fair", "C_pareto", "C_pareto_3d"):
        for p in ("L_low", "U_mid"):
            data[m][p] = [r for r in b2rows if r.get("method") == m and r.get("port") == p
                          and r.get("kappa") == 1.0 and r.get("delta_deg") == 30.0 and r.get("seed") <= 9]
    for m in ("C_adaptive_cbf", "C_adaptive_nocbf"):
        for p in ("L_low", "U_mid"):
            data[m][p] = [r for r in v7rows if r.get("benchmark") == "B2" and r.get("method") == m
                          and r.get("port") == p and r.get("seed") <= 9]
    panels = [("V", "Visibility V", "mean"), ("cover", "CVS cover", "mean"),
              ("F_final_N", "Steady force $F_{final}$ (N)", "mean"),
              ("eps_max", "Max principal strain $\\varepsilon_{max}$", "mean"),
              ("roi_drag_mm", "Calot drag (mm)", "mean"),
              ("success_060", "Success @ V>=0.60", "rate")]
    fig, axes = plt.subplots(2, 3, figsize=(17.0, 8.8))
    width = 0.8 / len(METHODS6)
    for ax, (metric, title, kind) in zip(axes.ravel(), panels):
        for i, m in enumerate(METHODS6):
            xs, vals, errs = [], [], []
            for j, p in enumerate(("L_low", "U_mid")):
                rr = data[m][p]
                val = (np.mean([bool(r.get("success_060", (float(r.get("V", 0)) >= 0.60 and r.get("hard_ok")))) for r in rr]) * 100.0
                       if kind == "rate" else mean_std(rr, metric)[0])
                xs.append(j + (i - (len(METHODS6) - 1) / 2) * width)
                vals.append(val)
                errs.append(0.0 if kind == "rate" else mean_std(rr, metric)[1])
            ax.bar(xs, vals, width, yerr=errs, capsize=1.8, color=COLORS6[m],
                   edgecolor="white", linewidth=0.4)
        ax.set_xticks([0, 1]); ax.set_xticklabels(["L_low", "U_mid"])
        ax.set_title(title)
        if kind == "rate":
            ax.set_ylim(0, 112); ax.set_ylabel("%")
        if metric in ("V", "cover"):
            ax.set_ylim(0, 1.08)
        if metric in ("F_final_N", "eps_max", "roi_drag_mm"):
            ax.set_ylim(bottom=0)
    handles = [Patch(facecolor=COLORS6[m], edgecolor="white", label=m) for m in METHODS6]
    fig.legend(handles=handles, loc="lower center", ncol=6, bbox_to_anchor=(0.5, 0.005),
               frameon=True, edgecolor="#9aa5b1", fontsize=9, title="Global strategy colors")
    fig.suptitle("Benchmark 2: anatomical gallbladder + Calot double-tube | 6 strategies | "
                 "10 seeds, kappa=1, 30-deg scope", fontsize=12)
    fig.tight_layout(rect=(0, 0.09, 1, 0.94))
    out = os.path.join(FIG, "fig_gb_methods_compare.png")
    fig.savefig(out, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    return out


def v62_text():
    s = open(V62, "r", encoding="utf-8").read()
    ch13 = section(s, "## 1.", "## 4.")
    # Drop the single v6.2 geometry image; v7 has its own SOFA figures.
    ch13 = "\n".join(ln for ln in ch13.splitlines() if not ln.strip().startswith("!["))
    ch13 = ch13.split("\n", 1)[1] if ch13.startswith("## 1.") else ch13
    ch5 = section(s, "## 5.", "## 6.")
    ch5 = ch5.split("\n", 1)[1] if ch5.startswith("## 5.") else ch5
    refs = section(s, "## 参考文献", "## 附录 A")
    refs = refs.split("\n", 1)[1] if refs.startswith("## 参考文献") else refs
    return ch13, ch5, refs


def build():
    v7 = load(os.path.join(RES, "v7_adaptive_summary.json"), {})
    gate = load(os.path.join(RES, "v7_gb_adaptive_verify.json"), {})
    phys = load(os.path.join(RES, "gb_physics_verify.json"), {})
    b1s = load(os.path.join(RES, "sofa_compare_summary.json"), {})
    b2s = load(os.path.join(RES, "gb_compare_summary.json"), {})
    b1rows = read_jsonl(os.path.join(RES, "sofa_compare.jsonl"))
    b2rows = read_jsonl(os.path.join(RES, "gb_compare.jsonl"))
    v7rows = read_jsonl(os.path.join(RES, "v7_adaptive_compare.jsonl"))
    abl = load(os.path.join(RES, "sofa_ablations.json"), {})
    v7abl = load(os.path.join(RES, "v7_ablations_summary.json"), {})
    man = load(os.path.join(ANIM, "v7_animations_manifest.json"), {})
    series = load(os.path.join(RES, "v7_animation_series.json"), {})
    g = gl_lookup(v7)
    ch13, ch5, refs = v62_text()
    fig_main = fig_compare(g)
    fig_b2 = b2_combined_figure()

    def m(bench, port, method, metric):
        st = g.get((bench, port, method))
        return float(st[metric]["mean"]) if st else float("nan")

    def hard(bench, port, method):
        st = g.get((bench, port, method))
        return float(st["hard_ok"]) if st else float("nan")

    def overall(bench, method, metric):
        ports = ("L_low", "U_mid", "U_left", "U_right") if bench == "B1" else ("L_low", "U_mid")
        vals = [m(bench, p, method, metric) for p in ports if (bench, p, method) in g]
        return float(np.mean(vals)) if vals else float("nan")

    def overall_hard(bench, method):
        ports = ("L_low", "U_mid", "U_left", "U_right") if bench == "B1" else ("L_low", "U_mid")
        vals = [hard(bench, p, method) for p in ports if (bench, p, method) in g]
        return float(np.mean(vals)) if vals else float("nan")

    b1v = overall("B1", "C_adaptive_cbf", "V")
    b1fdv = overall("B1", "C_pareto", "V")
    b1ms = overall("B1", "C_adaptive_cbf", "step_total_ms")
    b1fdms = overall("B1", "C_pareto", "step_total_ms")
    b2v = overall("B2", "C_adaptive_cbf", "V")
    b2fdv = overall("B2", "C_pareto", "V")
    b2ms = overall("B2", "C_adaptive_cbf", "step_total_ms")
    b2fdms = overall("B2", "C_pareto", "step_total_ms")
    _b1c = [r for r in v7rows if r.get("benchmark") == "B1" and r.get("method") == "C_adaptive_cbf"]
    _b2l = [r for r in v7rows if r.get("benchmark") == "B2" and r.get("port") == "L_low" and r.get("method") == "C_adaptive_cbf"]
    _b1_zero = sum(1 for r in _b1c if int(r.get("rescue_count", 0)) == 0)
    _b2l_zero = sum(1 for r in _b2l if int(r.get("rescue_count", 0)) == 0)
    _b2l_nonzero = sorted({int(r.get("rescue_count", 0)) for r in _b2l if int(r.get("rescue_count", 0)) > 0})

    A = []
    A.append("# 面向 T-RO 的“软组织牵拉 + 持镜”异构双臂协同暴露研究：v7.0 调研–仿真总报告\n")
    A.append("**文档性质**：立项 / 选题论证 + 双基准真实 SOFA 3D FEM 仿真 + 在线 RLS/CBF 控制 + 视频与验证路线  ")
    A.append("**目标期刊**：IEEE Transactions on Robotics (T-RO)  ")
    A.append(f"**版本**：v7.0　**生成时间**：{timestamp()}  ")
    A.append("**配套材料**：`sofa_sim/`（B1/B2 代码与数据、3 支双视角视频）、`reference/`（55 条文献，48 篇唯一全文 PDF）。")
    A.append("**红线**：本报告为新建 `report/TRO_report_v7.*`；未修改 `report/TRO_report.md/.html/.docx`，"
      "未修改 `sim/`、`figures/`、`tools/`、`backup/`、`reference/` 的任何既有文件。\n")
    A.append("> **一句话**：v7.0 把 v6.2 的轻量 3D 模型推进为 **真实 SOFA 双基准**（规范平板 + 梨形胆囊/Calot 双管双向耦合），"
      "把控制器从离线快照 FD-QP 推进为 **零回滚 Smooth-RLS + 7-Barrier DT-CBF-OSQP**；实时性提升 2.7–5.0×，"
      "硬约束通过率 100%，同时如实保留“V 不是普适反超、B_serial 在部分端口更强”的条件化结论。\n")

    A.append("## 0. 一页执行摘要与 v6.2 → v7.0 演进\n")
    A.append("### 0.1 本版交付\n")
    A.append(f"- **双基准**：Benchmark 1 规范化平板（300 主对照 + 105 消融）与 Benchmark 2 梨形胆囊/Calot 双管"
      f"（160 主对照 + 双向耦合/抓点验证）。")
    A.append(f"- **在线控制**：`C_adaptive_cbf` / `C_adaptive_nocbf` 共 120 条新 trial，"
      f"与已有 4 策略按同种子配对；B1 4 端口 + B2 2 端口 × 10 种子。")
    A.append(f"- **实时性**：B1 CBF {b1ms:.1f} ms/步 vs FD-QP {b1fdms:.1f} ms（{b1fdms/b1ms:.1f}×）；"
      f"B2 CBF {b2ms:.1f} ms vs FD-QP {b2fdms:.1f} ms（{b2fdms/b2ms:.1f}×）。")
    A.append(f"- **安全**：CBF 版 B1/B2 硬约束通过率 {overall_hard('B1','C_adaptive_cbf')*100:.0f}% / "
      f"{overall_hard('B2','C_adaptive_cbf')*100:.0f}%；no-CBF "
      f"{overall_hard('B1','C_adaptive_nocbf')*100:.0f}% / {overall_hard('B2','C_adaptive_nocbf')*100:.0f}%。")
    A.append(f"- **可见性**：B1 CBF V={b1v:.3f}（FD {b1fdv:.3f}）；B2 CBF V={b2v:.3f}（FD {b2fdv:.3f}）。"
      "v7.0 的主贡献是实时/安全/零回滚，不是普适 V 反超。")
    A.append("- **视频**：3 支 1920×1080 / 12 fps / 7 s 双视角 MP4 + 全分辨率 GIF + 首中尾预览；全部逐张读图核验。")
    A.append("- **报告**：本文件 + `TRO_report_v7.html`（图片 Base64 内嵌，可单文件打开）+ `TRO_report_v7.docx`。\n")

    A.append("### 0.2 v6.2 → v7.0 演进总表\n")
    A.append(md_table(
        ["维度", "v6.2", "v7.0（本报告）"],
        [
            ["物理引擎", "自写 3D 网格质量-弹簧 / 解析折叠", "真实 SOFA 3D 共旋四面体 FEM（CPU；B2 180 节点/540 tets）"],
            ["解剖形态", "长方体平板 + 平面绿色 ROI", "B1 平板；B2 梨形胆囊 + 曲面肝床 + 胆囊管/动脉双管"],
            ["耦合", "单向位移折扣", "同一求解节点下 SOFA SpringForceField 双向筋膜；κ=0/1 开关"],
            ["控制器", "离线快照 FD-QP + 回溯", "慢层抓点 + 光滑 7 量在线 RLS + 解析链式法则 + 7-Barrier DT-CBF-OSQP"],
            ["实时性", "58.3 ms/步（v6.2）",
             f"B1 {b1ms:.0f} ms、B2 {b2ms:.0f} ms；相对 FD-QP {b1fdms/b1ms:.1f}–{b2fdms/b2ms:.1f}×"],
            ["安全", "真模型回溯硬校验", "DT-CBF + 相机零物理防遮挡保护 + 终点硬校验；CBF 消融独立验证"],
            ["结论", "抓点/roll/侧向开窗等条件化结论", "双基准复核；B2 真实双管轴激活 roll；B_serial 仍具竞争力"],
        ],
    ))
    A.append("")

    A.append("### 0.3 关键结果速览（10 seeds 均值）\n")
    rows = []
    for bench in ("B1", "B2"):
        for method in ("B_fixed", "B_serial_fair", "C_pareto", "C_adaptive_cbf", "C_adaptive_nocbf"):
            rows.append([bench, method, f"{overall(bench,method,'V'):.3f}",
                         f"{overall(bench,method,'F_final_N'):.3f}",
                         f"{overall(bench,method,'step_total_ms'):.1f}",
                         f"{overall_hard(bench,method)*100:.0f}%"])
    A.append(md_table(["基准", "策略", "V", "F_final (N)", "ms/步", "hard"], rows))
    A.append("")

    A.append("## 1. 任务与临床背景\n")
    A.append("> 本章沿用 v6.2 已核验的第 1–3 章内容；所有文献编号与本报告末尾的 55 条参考文献一致。\n")
    A.append(ch13)
    A.append("")

    A.append("### 3.9 v7.0 SOTA 仿真与体模精细度对标\n")
    A.append(md_table(
        ["工作/平台", "解剖对象", "形变", "Calot 双管", "双向耦合", "控制/安全"],
        [
            ["LapGym (Scheikl 2023)", "腹腔镜可形变组织", "有（简化）", "无", "无", "RL 环境"],
            ["Scheikl 2023 RA-L", "可形变物体 sim-to-real", "有", "无", "无", "视觉 RL"],
            ["Liu 2026 RSS", "形变组织暴露", "质量-弹簧", "无", "无", "形变雅可比 + 手动镜头"],
            ["Iyama 2025", "对抗牵引/视野", "点云/RL", "无", "无", "相机固定"],
            ["Ho 2026 IROS", "牵拉附着图", "有", "无", "无", "贝叶斯优化"],
            ["Pore 2021", "软组织牵拉", "有", "无", "无", "示教 / 安全 RL"],
            ["**本工作 B2**", "梨形胆囊 + 肝床 + 胆囊管/动脉", "**SOFA 四面体 FEM**",
             "**两条 15 节点链**", "**原生 SpringForceField**", "**Smooth-RLS + 7-Barrier DT-CBF**"],
        ],
    ))
    A.append("\n结论：B2 在“解剖形态 + 双管 ROI + 双向耦合 + 在线安全滤波”四项上达到或超过上述仿真工作；"
      "但尚无体模/离体验证，不能宣称临床优越性。\n")

    A.append("## 4. 科学问题与形式化\n")
    A.append("### 4.1 核心科学问题\n")
    A.append("> 在 RCM 约束与软组织安全红线内，**抓持点 g、3D 牵拉 (dx,dy,dz) 与 4-DoF 硬镜位姿** 如何联合决定"
      "“胆囊管 + 胆囊动脉同时可见、居中、正视、画面端正”的概率？当三者不可分解耦合时，哪些自由度真正值得花预算？\n")
    A.append("### 4.2 决策变量\n")
    A.append("离散抓点 $g$ 由慢层在候选集中选择；连续决策向量为 7 维：")
    A.append("$$x=[\\Delta x,\\Delta y,\\Delta z,\\beta,a,s,r]^T\\in\\mathbb{R}^7,$$")
    A.append("其中前 3 维为牵拉末端位移（mm），后 4 维为 30° 硬镜 RCM 的仰角、方位、插入深度与机械滚转。\n")
    A.append("### 4.3 光滑残差与 Pareto 代价\n")
    A.append("将二值遮挡 `cover` 排除在 RLS 之外，只辨识 7 个 $C^1$ 光滑量 "
      "$y=[O_x,O_y,O_z,h_{lift},F_r,\\varepsilon_{\\max},d_{clear}]^T$。控制残差向量为 10 维：")
    A.append("$$c=[1-\\text{cover},\\ r_{lift},\\ e_x,\\ e_y,\\ r_{dep},\\ r_{inc},\\ F_r/F_{\\max},\\ "
      "\\varepsilon_{\\max}/\\varepsilon_{\\mathrm{safe}},\\ r_{tro},\\ r_{skew}]^T,$$")
    A.append("其中 $e_x,e_y$ 为**有符号二维像平面居中误差**（消除原点处的 V 型折点），"
      "$r_{lift}$ 为抬起代理，$r_{dep},r_{inc}$ 为视距/入射角软项，$r_{tro}$ 为戳卡负荷代理，"
      "$r_{skew}$ 为反无谓扭斜正则。目标为 $\\min_x c^T W c$。\n")
    A.append("### 4.4 硬约束\n")
    A.append(md_table(
        ["约束", "阈值（B1 / B2）"],
        [
            ["抓持力", "$F_r\\le0.30$ N / $1.50$ N"],
            ["最大主应变", "$\\varepsilon_{\\max}\\le0.35$ / $0.60$"],
            ["视距", "$35\\le d\\le120$ mm"],
            ["入射角", "$\\theta\\le65^\\circ$"],
            ["戳卡负荷", "$L_{trocar}\\le60$"],
            ["三条净空", "$\\ge0.5$ mm（杆-组织 / 镜-组织 / 视线-杆）"],
            ["RCM", "每步硬投影"],
        ],
    ))
    A.append("\n### 4.5 可证伪假设（v7.0 结果）\n")
    A.append(md_table(
        ["假设", "判据", "v7.0 结果"],
        [
            ["H1：远端/底部抓点更省力", "fundus 显著低于 neck/body", "成立；B2 neck/body 甚至无法 <1 N 完全暴露"],
            ["H2：3D 侧向开窗在同拉力下增暴露", "lateral 增大→cover↑且 F↓", "不成立；B2 ΔF 不显著、drag 增大"],
            ["H3：roll 对齐在真实解剖轴下被激活", "abs(roll) 超过 12° 死区", "成立（B2 P95=22.5°，16% >12°）"],
            ["H4：CBF 对安全有独立贡献", "CBF vs no-CBF 硬通过率", "成立；B1/B2 均显著更高"],
            ["H5：在线 RLS 全面优于 FD-QP", "V 与实时性同时更优", "仅实时/安全更优；V 条件化"],
        ],
    ))
    A.append("")

    A.append("## 5. 候选技术路线与可行性比选\n")
    A.append("> 以下沿用 v6.2 的路线 A–F 比选；v7.0 选择并落地路线 C（分层约束控制）的在线化版本。\n")
    A.append(ch5)
    A.append("")

    A.append("## 6. 核心方法论：慢层抓点 + 快层零回滚在线 RLS + 安全层 7-Barrier DT-CBF\n")
    A.append("### 6.1 总体三层分层架构（慢层—快层—安全层）与 v6.2 继承关系\n")
    A.append("v7.0 **完整保留** v6.2 确立的“慢层—快层—安全层”三层协同暴露范式，没有推翻原架构；"
             "它只是在同一骨架上解决了 v6.2 走向真机体模的两个核心瓶颈：")
    A.append("1. **快层去仿真化（Route A）**：把依赖仿真器 snapshot/restore 的有限差分雅可比，替换为"
             "零回滚的 Smooth-Physics Online RLS + 解析链式法则；每步只做一次真实 SOFA 前向。")
    A.append("2. **安全层形式化（Route B）**：把“软惩罚 + 事后 backtracking”升级为事前硬约束的"
             "7-Barrier 离散时间控制障碍函数（DT-CBF-OSQP）与不可伸长圆弧锥。\n")
    A.append("| 层级 | 更新频率 | 输入 | 输出 | 在 v7.0 中的实现 |")
    A.append("|---|---|---|---|---|")
    A.append("| 慢层 Slow | 会话开始 / 事件触发（≥6 步后） | case、端口、候选抓点、粗取景 | 抓点 $g$、`lift_seed`、初始 4-DoF 镜位姿 | `gb_compute_slow` / `_find_lift_seed` / `gb_framing_pose` |")
    A.append("| 快层 Fast | 每个控制步（20–30 Hz） | $y_{phys}$、相机帧、当前 $x$ | $\\Delta u\\in\\mathbb{R}^7$ | 在线 RLS + 解析链式法则 + Pareto QP |")
    A.append("| 安全层 Safety | 每个控制步（与快层同频） | $c_k,h_k,J_c,J_h$ | 带松弛的 OSQP 可行步、Camera Guard 修正 | 7 条 DT-CBF + 圆弧锥 + 纯运动学 guard |")
    A.append("")
    A.append("```text")
    A.append("[慢层] 候选抓点/解剖约束 → 抓点 g + lift_seed + 初始取景")
    A.append("        │  (只在会话开始或 zero_gradient / force_limit / stall 事件触发)")
    A.append("        ▼")
    A.append("[快层] 7 维 x_k + 7 维光滑 y_phys → 在线 RLS J_phys")
    A.append("        → 解析链式法则 J_c_tis,J_h_tis + 纯运动学 J_c_cam,J_h_cam")
    A.append("        → 10 维残差 c_k + 凹暴露整形 + Exposure-Hold 掩码")
    A.append("        ▼")
    A.append("[安全层] 7-Barrier DT-CBF + 不可伸长圆弧锥 → OSQP Δu,ξ")
    A.append("        → 组织执行 + Camera Guard (1.0/0.5/0.25 回溯) → 一次 SOFA 前向")
    A.append("        → y_phys 更新 RLS → 下一步")
    A.append("```")
    A.append("")
    A.append("三层共享同一个 7 维决策向量与同一套安全阈值；慢层只决定离散抓点与初始/救援位姿，"
             "快层负责连续 7-DoF 的 Pareto 下降，安全层在每一步把“下一步”投影到硬约束可行域。"
             "这种职责分离使 v6.2 的临床可解释性得以保留，同时把 v7.0 的单步代价压到 20+ Hz。\n")

    A.append("### 6.2 慢层：离散抓持点优选、胆囊底约束与事件触发重抓\n")
    A.append("慢层解决的是**离散组合与非凸局部极小**，而不是连续控制。它只在会话开始或明确的失败事件时运行，"
             "因此可以把预算花在候选评估上，而不拖慢快层。")
    A.append("- **Benchmark 1（3D FEM 瓣膜）**：在 7 个候选抓点（近端/中部/远端 × 左右）上评估杠杆臂、"
             "初始抬升所需力与安全裕度，选择使 $F_r$ 与 $\\varepsilon_{\\max}$ 同时较低的抓点，并生成 10 mm 的 `lift_seed`。")
    A.append("- **Benchmark 2（梨形胆囊 + 肝床 + Calot 双管）**：遵循临床解剖约束，把候选限定为"
             "**胆囊底（fundus-only）**；Phase A 已证明 neck/body 在 1 N 内无法完全暴露，因此慢层不再把预算"
             "浪费在不可行抓点上，而是用 fundus 的 3D 牵拉方向评估 `lift_seed`。")
    A.append("- **初始取景**：用 `gb_framing_pose(..., standoff_mm=76.0)` / `framing_scope_pose` 生成 30° 4-DoF RCM 镜的初始位姿，"
             "使初始视距显著大于 $D_{lo}=35$ mm 的硬下界（典型 70–80 mm），避免开局就踩视距边界。")
    A.append("- **事件触发**：`gb_should_replan` 在以下条件返回重规划：① 第 6 步后 cover<0.05 且最近 4 步均<0.05（`zero_gradient`）；"
             "② $F_r>0.95F_{\\max}$ 且 cover<0.90（`force_limit`）；③ 第 10 步后 cover<0.995 且最近 5 步极差<0.01（`stall`）。")
    A.append(f"- **受控微脉冲救援**：触发后只允许 `pulse_mm=2.5 mm` 的安全微位移，重新观测/更新 RLS，绝不 snapshot 回滚。"
             f"在凹暴露残差整形后，B1 的 {len(_b1c)} 条 CBF trial 中 {_b1_zero} 条 **0 次脉冲**；"
             f"B2 `L_low` 的 {len(_b2l)} 个 seed 中 {_b2l_zero} 个为 0 次，"
             f"仅 {len(_b2l_nonzero)} 个出现 {('/'.join(str(x) for x in _b2l_nonzero) if _b2l_nonzero else 0)} 次脉冲（中位数 0），"
             f"说明“最后一段靠脉冲推一下”的旧失败模式已基本消失。\n")
    A.append("慢层伪代码：")
    A.append("```text")
    A.append("g, seed = argmin_{g in G}  J_slow(g)   # G = 7 candidates (B1) / fundus-only (B2)")
    A.append("x0, pose0 = framing_scope_pose(g, standoff=76mm)")
    A.append("if should_replan(ev, cover_hist, k):  x0 += pulse_mm * lift_dir; re-estimate RLS")
    A.append("```")
    A.append("")

    A.append("### 6.3 快层：7-DoF 双臂联合 Pareto QP 与 Route A 光滑物理在线 RLS\n")
    A.append("#### 6.3.1 7 维决策变量与 10 维光滑残差")
    A.append("控制器内部按如下顺序排列 7 维决策向量（与 `x_lo/x_hi`、`pose_from_x` 一致）：")
    A.append("$$x=[p_g^\\top,\\ \\beta,\\ az,\\ s_{\\mathrm{ins}},\\ r]^\\top\\in\\mathbb{R}^7,"
             "\\qquad p_g=[\\Delta x,\\Delta y,\\Delta z]^\\top,$$")
    A.append("其中 $p_g$ 是牵拉臂末端 3-DoF 位移（mm），$\\beta$ 是 30° 镜仰角，$az$ 是方位角，"
             "$s_{\\mathrm{ins}}$ 是插入深度，$r$ 是绕镜轴机械滚转；后四者构成 4-DoF RCM 镜头。")
    A.append("10 维残差按 `_extract_obs` 的实际顺序排列：\n")
    A.append("| 索引 | 残差 | 含义 |")
    A.append("|---|---|---|")
    A.append("| 0 | $\\tilde r_{cov}=\\sqrt{1-cover}$（$cover < 0.99$） | 凹暴露残差 |")
    A.append("| 1 | $r_{lift}=\\max(0,0.90-h_{lift})(1-0.90\\,cover)$ | 掀开高度残差 |")
    A.append("| 2 | $e_x$ | 2D 有符号图像水平居中 |")
    A.append("| 3 | $e_y$ | 2D 有符号图像垂直居中 |")
    A.append("| 4 | $r_{dep}$ | 视距软残差（50–108 mm 外） |")
    A.append("| 5 | $r_{inc}$ | 入射角软残差（>48° 后） |")
    A.append("| 6 | $F_r/F_{\\max}$ | 归一化牵拉力 |")
    A.append("| 7 | $\\varepsilon_{\\max}/\\varepsilon_{\\mathrm{safe}}$ | 归一化最大主应变 |")
    A.append("| 8 | $r_{tro}$ | 戳卡/镜杆负荷代理 |")
    A.append("| 9 | $r_{skew}$ | 反无谓扭斜/侧向正则 |")
    A.append("")
    A.append("#### 6.3.2 凹暴露残差整形（Concave Exposure Residual Shaping）")
    A.append("线性残差 $r_{cov}=1-cover$ 在 cover=0.93 时只剩 0.07；进入二次代价后梯度更弱，"
             "很容易被力/应变正则项抵消，表现为“拉起来但在最后一段停住、等脉冲”。v7.0 在 `_extract_obs` 中对 $r_{cov}>0.01$ 做凹整形：")
    A.append("$$\\tilde r_{cov}=\\sqrt{1-cover},\\qquad \\frac{\\partial \\tilde r_{cov}}{\\partial cover}"
             "=-\\frac{1}{2\\sqrt{1-cover}}.$$")
    A.append("在 cover=0.93 处，$\\tilde r_{cov}=0.2646$、斜率约 1.89；线性残差为 0.07、斜率 1。"
             "凹整形在接近 1.00 时仍保留非零梯度，并在 cover=1.00 平滑归零；配合 7-DoF QP 的盒约束，"
             "即可实现“一气呵成”的连续牵拉，而不需要靠离散救援脉冲。")
    A.append("")
    A.append("#### 6.3.3 Route A：零回滚遗忘因子 RLS 在线辨识")
    A.append("只辨识 **7 维 $C^1$ 光滑物理量**，不直接辨识不连续的像素覆盖率：")
    A.append("$$y_{\\mathrm{phys}}=[O_x,O_y,O_z,h_{lift},F_r,\\varepsilon_{\\max},d_{clear}]^\\top\\in\\mathbb{R}^7.$$")
    A.append("初始化采用一轮安全微探针（`probe_mm=2.0 mm`；实际为 z+ 与 x− 两个微小前向位移），"
             "零 snapshot、零 restore；随后每步用真实前向转移做遗忘因子 $\\lambda=0.90$ 的 RLS：")
    A.append("$$K_k=\\frac{P_{k-1}\\Delta p}{\\lambda+\\Delta p^T P_{k-1}\\Delta p},\\quad "
             "\\hat J_k=\\hat J_{k-1}+(\\Delta y-\\hat J_{k-1}\\Delta p)K_k^T,\\quad "
             "P_k=\\frac{P_{k-1}-K_k\\Delta p^T P_{k-1}}{\\lambda}.$$")
    A.append("初始化后 $P_0=1.5I$，并对 $\\|P\\|_2$ 做 15 的上限裁剪，防止新观测把协方差推到数值爆炸。"
             "当 $\\|\\Delta p\\|<0.15$ mm 时跳过更新，避免在 Exposure-Hold 锁定阶段用零位移污染 RLS。")
    A.append("$d_{clear}$ 在线通道取**跨器械/镜-组织**的连续最小值：")
    A.append("$$d_{clear}=\\min(d_{\\mathrm{scope-tissue}},d_{\\mathrm{sight-rod}}),$$")
    A.append("刻意排除抓持钳杆与被抓胆囊底部的自身接触项 `rod_tissue`：该对间隙在初始掀开阶段呈非凸凹陷，"
             "若纳入 RLS 会造成“起步卡顿”，若中途切换传感器定义又会造成阶跃跳变。终态 `hard_ok` 仍严格检验"
             "`scope_tissue`、`rod_tissue`、`sight_rod` 三对间隙均 $\\ge0.5$ mm。")
    A.append("")
    A.append("#### 6.3.4 解析链式法则与纯运动学相机雅可比")
    A.append("由 $J_{phys}\\in\\mathbb{R}^{7\\times3}$ 通过显式几何偏导合成组织侧残差/障碍雅可比。"
             "令相机帧为 $(C,n,right,up)$，$d=O-C$，$z=d\\cdot n$，$k=\\tan(FOV/2)$：")
    A.append("$$e_x=\\frac{d\\cdot right}{zk},\\quad e_y=\\frac{d\\cdot up}{zk},$$")
    A.append("$$\\frac{\\partial e_x}{\\partial O}=\\frac{right-(x_r/z)n}{zk},\\qquad "
             "\\frac{\\partial e_y}{\\partial O}=\\frac{up-(x_u/z)n}{zk}.$$")
    A.append("视距与入射角偏导：")
    A.append("$$\\frac{\\partial d}{\\partial O}=\\frac{d}{\\|d\\|},\\qquad "
             "\\frac{\\partial \\theta}{\\partial O}=-\\frac{1}{\\sin\\theta}\\frac{180}{\\pi}"
             "\\frac{n_O-(d\\cdot n_O)d/\\|d\\|}{\\|d\\|}.$$")
    A.append("组织侧：$J_{c,tis}=[\\partial \\tilde r_{cov}/\\partial p_g,\\ \\partial r_{lift}/\\partial p_g,\\ "
             "\\partial e_x/\\partial p_g,\\ \\partial e_y/\\partial p_g,\\ \\partial r_{dep}/\\partial p_g,\\ "
             "\\partial r_{inc}/\\partial p_g,\\ \\partial F_r/F_{\\max}/\\partial p_g,\\ "
             "\\partial \\varepsilon/\\varepsilon_{\\mathrm{safe}}/\\partial p_g,\\ \\partial r_{tro}/\\partial p_g,\\ "
             "\\partial r_{skew}/\\partial p_g]$。")
    A.append("镜头侧 $J_{c,cam}$ 只做纯运动学前向投影，不调用 SOFA；并显式置零离散二值射线命中行：")
    A.append("$$J_{c,cam}[0,:]=0,$$")
    A.append("从源头去掉“镜头一动 cover 二值跳变→雅可比毛刺→az 摆锤”的高频抖动。"
             "相机 4 维信任域再与 `CAM_TRUST_CAP=[2.0,3.0,6.0,4.0]` 逐维取小。")
    A.append("")
    A.append("#### 6.3.5 临床暴露保持死区（Clinical Exposure-Hold Deadband）")
    A.append("当以下四条同时成立时，置 `eff_mask[:3]=False`，锁定牵拉臂三个组织自由度，只允许 4-DoF 镜头完成居中与视角收尾：")
    A.append("$$cover\\ge0.99,\\qquad F_r\\le0.98F_{\\max},\\qquad "
             "\\varepsilon_{\\max}\\le0.98\\varepsilon_{\\mathrm{safe}},\\qquad d_{clear}\\ge d_{\\mathrm{safe}}.$$")
    A.append("它消除 cover=0.93↔1.00 边界上的呼吸式微振；锁定只改变控制掩码，不改变硬约束验收，"
             "因此不会把“已越界”状态洗成成功。\n")

    A.append("### 6.4 安全层：Route B 7-Barrier DT-CBF-OSQP 与不可伸长圆弧锥\n")
    A.append("#### 6.4.1 七个离散时间控制障碍函数\n")
    A.append("| # | 障碍函数 | 物理含义 | B1 | B2（控制内收 / 硬验收） |")
    A.append("|---|---|---|---|---|")
    A.append("| 1 | $h_1=F_{\\max}-F_r$ | 牵拉力上限 | 0.30 N | 1.45 N / 1.50 N |")
    A.append("| 2 | $h_2=\\varepsilon_{\\mathrm{safe}}-\\varepsilon_{\\max}$ | 最大主应变上限 | 0.35 | 0.57 / 0.60 |")
    A.append("| 3 | $h_3=d_{clear}-d_{\\mathrm{safe}}$ | 跨器械/镜-组织间隙 | 0.80 mm | 0.55 mm / 0.50 mm |")
    A.append("| 4 | $h_4=65^\\circ-\\theta$ | 入射角上限 | 65° | 65° |")
    A.append("| 5 | $h_5=d-D_{lo}$ | 最小安全视距 | 35 mm | 35 mm |")
    A.append("| 6 | $h_6=D_{hi}-d$ | 最大有效视距 | 120 mm | 120 mm |")
    A.append("| 7 | $h_7=h_{lift}-h_{floor}$ | 暴露防回落 | 0 | 0 |")
    A.append("")
    A.append("#### 6.4.2 带松弛的 OSQP 标准型")
    A.append("令 $W=\\mathrm{diag}(w_{10})$，$R_{dof}=\\mathrm{diag}([0.20,0.20,0.20,0.60,0.60,0.60,0.80])$，"
             "每步解：")
    A.append("$$\\min_{\\Delta u,\\xi}\\ \\frac12\\|W^{1/2}(c_k+J_c\\Delta u)\\|_2^2"
             "+\\frac12\\Delta u^\\top R_{dof}\\Delta u"
             "+\\frac12(2\\rho_s)\\|\\xi\\|_2^2+M_s\\mathbf1^\\top\\xi,$$")
    A.append("$$\\text{s.t.}\\quad J_{h,i}\\Delta u+\\xi_i\\ge-\\gamma_i h_i(x_k),\\quad \\xi_i\\ge0,"
             "\\quad -\\tau\\le\\Delta u\\le\\tau,\\quad x_{lo}\\le x_k+\\Delta u\\le x_{hi}.$$")
    A.append("源码中 $\\rho_s=800$、$M_s=250$（即高罚二次+线性松弛），不是简单的软惩罚；"
             "7 条 $\\gamma$ 依次为 `[0.55,0.55,0.45,0.60,0.65,0.65,0.35]`，"
             "并按 `h_scale=[Fmax,eps,2.0,15,20,20,0.25]` 归一化，避免量纲差异让某一条屏障主导 QP。")
    A.append("信任域：B1 `ONLINE_TRUST_STEP=[3.5,3.5,4.0,1.5,2.5,5.0,3.0]`；"
             "B2 `trust=[2.0,2.0,2.5,2.5,5.0,10.0,8.0]`，前三维即 2.0/2.0/2.5 mm/step；"
             "镜头四维再受 `CAM_TRUST_CAP` 限制。")
    A.append("")
    A.append("#### 6.4.3 不可伸长圆弧锥")
    A.append("对牵拉平面 $(x,z)$ 加一条硬锥约束：")
    A.append("$$\\Delta x+\\alpha_{\\mathrm{arc}}\\Delta z\\le-(x+\\alpha_{\\mathrm{arc}}z),"
             "\\qquad \\alpha_{\\mathrm{arc}}=0.38\\ (B1),\\ 0.50\\ (B2).$$")
    A.append("它要求末端沿胆囊自然掀开的圆弧切线运动，而不是沿组织轴向硬拽；"
             "B2 的 0.50 比 B1 更保守，对应胆囊底更“圆”的解剖弧线。")
    A.append("")
    A.append("#### 6.4.4 零 SOFA 开销纯运动学 Camera Guard")
    A.append("OSQP 解出的相机步长不直接执行，而是按 $(1.0,0.5,0.25)$ 三档回溯做纯几何校验：")
    A.append("$$cover_{try}\\ge cover_{base}-0.04,\\qquad viol_{try}\\le viol_{base}.$$")
    A.append("只有满足才接受；否则保持原相机位姿。该 guard 不调用 SOFA，"
             "保证镜头更新永远不会把目标移出视野或新增硬违约。\n")

    A.append("### 6.5 三层闭环执行流程与约 20 Hz 实时耗时预算\n")
    A.append("```text")
    A.append("1  g, lift_seed = slow_layer(case, port)          # 离散抓点 / 初始取景")
    A.append("2  x, ev, pose = micro_probes(x0, probe_mm=2.0)   # 2 个安全前向，零回滚")
    A.append("3  for k = 1..K:")
    A.append("4      y = [O_x,O_y,O_z,h_lift,F_r,eps,d_clear]   # 7 维光滑观测")
    A.append("5      c = concave_shape(cost_vector(ev,pose,x))   # 10 维残差 + sqrt(1-cover)")
    A.append("6      J_phys = RLS_update(J_phys, dp, dy)         # lambda=0.90")
    A.append("7      J_c_tis,J_h_tis = chain_rule(J_phys)        # 解析组织侧")
    A.append("8      J_c_cam,J_h_cam = kinematic_camera_jac()   # 零 SOFA，J_c_cam[0,:]=0")
    A.append("9      mask = hold_deadband(cover,F,eps,d_clear)   # 锁牵拉臂?")
    A.append("10     du,xi = OSQP(c,h,J_c,J_h,mask)              # 7-Barrier + 圆弧锥")
    A.append("11     x_new = clip(x+du); settle_to(x_new[:3])    # 一次真实 SOFA 前向")
    A.append("12     pose_new = camera_guard(pose,du[3:])        # 1.0/0.5/0.25 回溯")
    A.append("13     ev_new = evaluate_scope(pose_new); update RLS with smooth y")
    A.append("14     if terminal(ev_new): break")
    A.append("```")
    A.append("")
    A.append("分项耗时（`C_adaptive_cbf` 10 seeds 均值；加速比相对同基准 `C_pareto_3d`）：\n")
    A.append("| 基准 | 端口 | sofa_ms | geom_ms | osqp_ms | step_total_ms | vs C_pareto_3d |")
    A.append("|---|---|---|---|---|---|---|")
    for _b in ("B1", "B2"):
        for _p in (("L_low", "U_mid") if _b == "B2" else ("L_low", "U_mid")):
            if (_b, _p, "C_adaptive_cbf") not in g:
                continue
            _st = g[(_b, _p, "C_adaptive_cbf")]
            _fd = g.get((_b, _p, "C_pareto_3d"))
            _sp = (float(_fd["step_total_ms"]["mean"]) / float(_st["step_total_ms"]["mean"])) if _fd else float("nan")
            A.append(f"| {_b} | {_p} | {float(_st['sofa_ms']['mean']):.1f} | {float(_st['geom_ms']['mean']):.1f} | "
                     f"{float(_st['osqp_ms']['mean']):.2f} | {float(_st['step_total_ms']['mean']):.1f} | {_sp:.1f}x |")
    A.append("")
    A.append("OSQP 本身仅约 1–2 ms，几何/相机雅可比约 10–30 ms，主要耗时是真实 SOFA FEM 的一步前向；"
             "因此 20 Hz 量级来自“单次前向 + 零回滚”，而不是简化物理。"
             "严格说 B2 `U_mid` 的 53.5 ms 约 18.7 Hz，略低于 20 Hz；其余三组为 20.9–28.7 Hz，"
             "因此应表述为“约 20 Hz、多数工况 ≥20 Hz”，而不是全工况 20+ Hz。\n")

    A.append("### 6.6 与 v6.2 控制器的逐项演进对照表\n")
    A.append("| 维度 | v6.2 | v7.0 | 变化性质 |")
    A.append("|---|---|---|---|")
    A.append("| 三层架构 | 慢层—快层—安全层 | **同一三层** | 继承，不推翻 |")
    A.append("| 慢层抓点 | 7 候选 / 手工规则 | B1 7 候选；B2 fundus-only + framing | 解剖约束化 |")
    A.append("| 快层雅可比 | snapshot FD + backtracking | Smooth-RLS + 解析链式法则 | 去仿真化 |")
    A.append("| 图像居中 | 1D 范数 $\\sqrt{x_r^2+x_u^2}$ | 2D 有符号 $(e_x,e_y)$ | 消除原点 V 型尖点 |")
    A.append("| 暴露残差 | 线性 $1-cover$ | 凹整形 $\\sqrt{1-cover}$ | 末段梯度保持 |")
    A.append("| 安全层 | 软惩罚 + 事后回退 | 7-Barrier DT-CBF-OSQP | 事前硬约束 |")
    A.append("| 额外安全 | 无 | 不可伸长圆弧锥 + Camera Guard | 解剖/视角双保护 |")
    A.append("| QP 求解器 | 自写 Gauss-Newton | OSQP（带松弛/归一化） | 标准型、可复现 |")
    A.append(f"| 单步耗时 | 58.3 ms | B1 {b1ms:.1f} / B2 {b2ms:.1f} ms | {58.3/b2ms:.1f}–{58.3/b1ms:.1f}× 自身提速 |")
    A.append("| 物理底座 | 轻量 3D 弹簧 | 真实 SOFA 四面体 FEM | 可迁移性提升 |")
    A.append("| 真机体模接口 | 仿真真值 | 7 通道传感器映射（见 6.7） | 明确可部署路径 |")
    A.append("")

    A.append("### 6.7 方法论边界与真机体模迁移接口\n")
    A.append("| 仿真量 | 真实体模/实机通道 | 备注 |")
    A.append("|---|---|---|")
    A.append("| $F_r$ | 6 轴力传感器（器械末端/腕部） | 需扣除器械自重与摩擦 |")
    A.append("| $O,h_{lift}$ | 内窥镜分割/点云/双目深度 | 遮挡与反光会导致缺失 |")
    A.append("| $d_{clear}$ | 视觉深度 + 运动学/碰撞代理 | 三条硬通道需分别标定 |")
    A.append("| $\\varepsilon_{\\max}$ | 标定刚度或局部应变代理 | 离散网格应变不能直接搬到组织 |")
    A.append("| $\\theta,d$ | 相机标定 + RCM 运动学 | 与仿真几何一致 |")
    A.append("| $cover$ | 分割 + 可见性射线 | 报告只用于评估，不进 RLS |")
    A.append("")
    A.append("三条关键差异：① **传感噪声**：力/分割噪声会放大 RLS 的 $J$ 估计方差，需要 $P$ 上限与低通；"
             "② **通信延迟**：相机/力传感 30–100 ms 延迟会破坏 DT-CBF 的“一步”假设，需要延迟补偿或降低控制频率；"
             "③ **非均匀组织滞后**：真实胆囊的粘弹性/摩擦使 $y_{phys}$ 不再是一步马尔可夫，"
             "需要把 $\\lambda$ 调小或引入滞后状态。当前报告的所有结论仍限于 SOFA 仿真，不能直接宣称临床优越性。\n")

    # ---------------- results ----------------
    A.append("## 7. SOFA 双基准全量仿真结果\n")
    A.append("### 7.0 实验设计逻辑、方法对照矩阵与端口几何定义\n")
    A.append("本章不是实验数字的堆叠，而是一条 **Claim → Evidence → Boundary** 的论证链：先用 B1 证明各模块在规范化平板上成立，"
             "再用 B2 证明它在梨形胆囊/Calot 双管的真实解剖上不被推翻，最后用全栈消融回答“到底是哪一层在起作用、代价是什么”。"
             "7.1–7.6 的对应关系如下。\n")
    A.append("| 小节 | 验证的 Claim / 科学假设 | 关键对照 | 回答的 T-RO 审稿质疑 |")
    A.append("|---|---|---|---|")
    A.append("| 7.1 B1 全端口 | H2/H4：零回滚在线控制可在标准端口保持 V/F/安全 | C_adaptive_cbf vs C_pareto / B_serial / B_fixed | 只在困难端口有效，还是标准端口也能不退化？ |")
    A.append("| 7.2 B2 真实解剖 | H1/H3：解剖双管、双向筋膜与 roll 会改变结论 | C_adaptive_cbf vs 4 条基线（6 方法矩阵） | 平板结论能否迁移到胆囊？ |")
    A.append("| 7.3 CBF 消融 | H4：7-Barrier DT-CBF 有独立安全价值 | C_adaptive_cbf vs C_adaptive_nocbf | 安全层是不是“装饰性”软惩罚？ |")
    A.append("| 7.4 Wilcoxon | 差异不是种子噪声 | 同种子配对检验 | 10 seeds 的差异显著吗？ |")
    A.append("| 7.5 roll / 视频 | H3：真实解剖主轴会激活 roll | B1 vs B2 的 `abs(roll)` 分布 | roll 项是否仍是未激活设计？ |")
    A.append("| 7.6 全栈消融 | H1–H5：每一层/每个组件的边际贡献 | Full vs No_Slow / No_Concave / No_2D / No_Arc / No_CBF / λ | 到底哪一层在起作用，是否有中性/负结果？ |")
    A.append("")
    A.append("| 方法 | 慢层 | 快层 | 雅可比来源 | 安全层 | 归因角色 |")
    A.append("|---|---|---|---|---|---|")
    A.append("| `B_fixed` | 固定抓点/固定镜 | 猛拉脚本 | 无 | 无 | 最弱下界 |")
    A.append("| `B_serial_fair` | 固定抓点 | 先拉后追（camera-only QP） | 快照 FD | 无 DT-CBF | 串行公平基线 |")
    A.append("| `C_pareto` | 慢层选抓点 | 7-DoF Pareto QP | 快照 FD | 软惩罚 + backtracking | 离线强基线 |")
    A.append("| `C_pareto_3d` | 慢层选抓点 | 7-DoF + 3D 侧向 | 快照 FD | 软惩罚 + backtracking | 3D 侧向上界 |")
    A.append("| `C_adaptive_nocbf` | 慢层选抓点 | 零回滚在线 QP | Smooth-RLS + 链式法则 | 无 DT-CBF（保留 Camera Guard） | 安全层消融 |")
    A.append("| `C_adaptive_cbf` | 慢层选抓点 | 零回滚在线 QP | Smooth-RLS + 链式法则 | 7-Barrier DT-CBF + 圆弧锥 | 完整 v7.0 |")
    A.append("")
    A.append("两两归因：`C_adaptive_cbf vs B_serial_fair` = **并行协同价值**（不是“先拉后追”）；"
             "`C_adaptive_cbf vs C_pareto_3d` = **零回滚在线 RLS 取代仿真回滚 FD**；"
             "`C_adaptive_cbf vs C_adaptive_nocbf` = **DT-CBF 安全层价值**；"
             "`C_adaptive_cbf vs B_fixed` = **全栈联合价值**。\n")
    # Port geometry is read from flap_scene.py (not hard-coded), then rendered as a table.
    _flap = open(os.path.join(HERE, "flap_scene.py"), encoding="utf-8").read()
    _ref_m = re.search(r"ROI0_PORT_REF\s*=\s*np\.array\(\[([^\]]+)\]", _flap)
    _ref = np.array([float(x) for x in _ref_m.group(1).split(",")]) if _ref_m else np.array([38.0, 0.0, -0.6])
    _port_rows = []
    for _m in re.finditer(r'"(U_mid|U_left|U_right|L_low)"\s*:\s*\(_port_from_roi\(([\d.]+),\s*([\d.]+),\s*([\d.]+)\),\s*([\d.]+),\s*([\d.]+)\)', _flap):
        _name, _b, _a, _sh, _b2, _a2 = _m.group(1), float(_m.group(2)), float(_m.group(3)), float(_m.group(4)), float(_m.group(5)), float(_m.group(6))
        _u = np.array([np.cos(np.deg2rad(_b)) * np.cos(np.deg2rad(_a)),
                       np.cos(np.deg2rad(_b)) * np.sin(np.deg2rad(_a)),
                       -np.sin(np.deg2rad(_b))])
        _xyz = _ref - _sh * _u
        _port_rows.append([_name, f"β={_b2:.0f}°, az={_a2:.0f}°, shaft={_sh:.0f} mm",
                           f"({_xyz[0]:.1f}, {_xyz[1]:.1f}, {_xyz[2]:.1f}) mm"])
    _clinical = {"U_mid": "标准脐部中线，开阔视野", "U_left": "左侧偏斜入路", "U_right": "右侧偏斜入路",
                 "L_low": "低位受限困难入路"}
    _port_rows = [[r[0], r[1], r[2], _clinical.get(r[0], "")] for r in _port_rows]
    A.append(md_table(["端口", "ROI β / az / shaft", "端口 Cartesian 坐标", "临床定位"], _port_rows))
    A.append("")
    A.append("**为什么不能只测 `L_low`？** `U_mid/U_left/U_right` 是标准/偏斜开阔端口，用来检验方法在“本来就不难”的端口**无退化、可泛化**；"
             "`L_low` 是低位受限困难端口，用来检验**结构性优势**。如果只在 L_low 赢，审稿人会问“是不是挑端口”；如果标准端口出现显著退化，"
             "则说明方法的适用边界被高估。两者共同界定论文的适用域，而不是用一个端口包打天下。\n")

    A.append("### 7.1 Benchmark 1（规范化 3D FEM 平板）\n")
    A.append("B1 已完成 **300 条主对照 + 105 条消融**；本节展示 4 端口 10 种子的 v7 统一对照，"
      "完整 300 条/105 条数据仍保留在 `sofa_sim/results/sofa_compare.*` 与 `STAGE4_REPORT.md`。\n")
    rows = []
    for p in ("L_low", "U_mid", "U_left", "U_right"):
        for method in ("B_fixed", "B_serial_fair", "C_pareto", "C_adaptive_cbf", "C_adaptive_nocbf"):
            if (("B1", p, method)) not in g:
                continue
            rows.append([p, method, f"{m('B1',p,method,'V'):.3f}", f"{m('B1',p,method,'F_final_N'):.3f}",
                         f"{m('B1',p,method,'eps_max'):.3f}", f"{hard('B1',p,method)*100:.0f}%",
                         f"{m('B1',p,method,'step_total_ms'):.1f}"])
    A.append(md_table(["端口", "策略", "V", "F_final (N)", "ε_max", "hard", "ms/步"], rows))
    A.append("")
    A.append(f"**模块归因解读（B1）：** ① `C_adaptive_cbf vs C_pareto`：V {overall('B1','C_adaptive_cbf','V'):.3f} vs {overall('B1','C_pareto','V'):.3f}，"
             f"几乎持平（ΔV={overall('B1','C_adaptive_cbf','V')-overall('B1','C_pareto','V'):+.3f}），但单步 {overall('B1','C_adaptive_cbf','step_total_ms'):.1f} vs "
             f"{overall('B1','C_pareto','step_total_ms'):.1f} ms，说明**快层去仿真化的主收益是实时性而非 V**。"
             "② `L_low` 上 CBF 相对 FD 的 V 增益最大，`U_mid` 上接近平手，证明**标准端口无退化、困难端口才有结构性空间**。"
             "③ `B_serial_fair` 在标准端口 V 很高，说明“先拉后追”不是弱脚本；CBF 的价值必须落在安全/实时/零回滚，而不是笼统的“V 更高”。")
    A.append("\n![B1 methods](../sofa_sim/figures/fig_sofa_methods_compare.png)\n")
    A.append("![B1 Pareto](../sofa_sim/figures/fig_sofa_pareto_frontier.png)\n")
    A.append("### 7.2 Benchmark 2（3D 梨形胆囊 + Calot 双管）\n")
    A.append("B2 已完成 **160 条主对照**（2 端口 ×10 种子 ×4 方法 ×κ=0/1），并补充 v7 自适应 40 条；"
      "双向耦合验证：κ=0 drag 0.00 mm/F 0.234 N，κ=1 drag 5.83 mm/F 0.616 N。"
      "Phase A 抓点杠杆：fundus 0.616 N 可暴露；neck/body 不能在 1 N 内暴露（负结果）。\n")
    rows = []
    for p in ("L_low", "U_mid"):
        for method in METHODS6:
            rr = group_rows(b2rows, method, port=p, benchmark=None)
            # B2 original rows use kappa; keep kappa=1
            rr = [r for r in rr if r.get("kappa") == 1.0 and r.get("delta_deg") == 30.0 and r.get("seed") <= 9]
            if method in ("C_adaptive_cbf", "C_adaptive_nocbf"):
                rr = [r for r in v7rows if r.get("benchmark") == "B2" and r.get("method") == method
                      and r.get("port") == p and r.get("seed") <= 9]
            if not rr:
                continue
            rows.append([p, method, f"{np.mean([r['V'] for r in rr]):.3f}",
                         f"{np.mean([r.get('cover', 0) for r in rr]):.3f}",
                         f"{np.mean([r['F_final_N'] for r in rr]):.3f}",
                         f"{np.mean([r['eps_max'] for r in rr]):.3f}",
                         f"{hard_rate(rr)*100:.0f}%", f"{np.mean([r['step_total_ms'] for r in rr]):.1f}"])
    A.append(md_table(["端口", "策略", "V", "cover_cvs", "F_final (N)", "ε_max", "hard", "ms/步"], rows))
    A.append("")
    A.append(f"**模块归因解读（B2）：** ① `C_adaptive_cbf vs B_serial_fair`：全端口 V {overall('B2','C_adaptive_cbf','V'):.3f} vs "
             f"{overall('B2','B_serial_fair','V'):.3f}，基本打平；`L_low` 为 {m('B2','L_low','C_adaptive_cbf','V'):.3f} vs "
             f"{m('B2','L_low','B_serial_fair','V'):.3f}，`U_mid` 为 {m('B2','U_mid','C_adaptive_cbf','V'):.3f} vs "
             f"{m('B2','U_mid','B_serial_fair','V'):.3f}。结论是**并行协同的价值是端口条件化的**，不是普适 V 反超。"
             f"② 与 `C_pareto` 相比，在线 CBF 的 V 更高，但 F 略高（{overall('B2','C_adaptive_cbf','F_final_N'):.3f} vs "
             f"{overall('B2','C_pareto','F_final_N'):.3f} N），`B_serial` 在 U_mid 仍更强；这反过来说明"
             "**V 单项不能作为唯一卖点**，必须同时报告 force/strain/hard/实时。"
             "③ 双向筋膜与双管解剖把平板结论压缩：B2 的 cover 与 roll 分布明显不同于 B1，支持“真实解剖会改变最优策略”的科学边界。")
    A.append("\n![B2 methods with global legend](../sofa_sim/figures/fig_gb_methods_compare.png)\n")
    A.append("![B2 scope L_low](../sofa_sim/figures/fig_gb_scope_L_low.png)\n")
    A.append("![B2 scope U_mid](../sofa_sim/figures/fig_gb_scope_U_mid.png)\n")
    A.append("![B2 anatomical gallery](../sofa_sim/figures/fig_v7_b2_gallery.png)\n")

    A.append("### 7.3 v7.0 在线控制对照与 CBF 消融\n")
    A.append("![v7 adaptive vs FD](../sofa_sim/figures/fig_v7_adaptive_vs_fd.png)\n")
    A.append("![v7 realtime Pareto](../sofa_sim/figures/fig_v7_realtime_pareto.png)\n")
    A.append("![v7 CBF safety margin](../sofa_sim/figures/fig_v7_cbf_safety_margin.png)\n")
    A.append(md_table(
        ["基准/端口", "CBF V", "no-CBF V", "CBF hard", "no-CBF hard", "CBF cover", "no-CBF cover"],
        [[f"{b}/{p}",
          f"{m(b,p,'C_adaptive_cbf','V'):.3f}", f"{m(b,p,'C_adaptive_nocbf','V'):.3f}",
          f"{hard(b,p,'C_adaptive_cbf')*100:.0f}%", f"{hard(b,p,'C_adaptive_nocbf')*100:.0f}%",
          f"{m(b,p,'C_adaptive_cbf','cover'):.3f}", f"{m(b,p,'C_adaptive_nocbf','cover'):.3f}"]
         for b in ("B1", "B2") for p in (("L_low", "U_mid", "U_left", "U_right") if b == "B1" else ("L_low", "U_mid"))
         if (b, p, "C_adaptive_cbf") in g]))
    A.append("")
    A.append(f"**模块归因解读（CBF 消融）：** ① 硬通过率 `C_adaptive_cbf` B1/B2 = "
             f"{overall_hard('B1','C_adaptive_cbf')*100:.0f}%/{overall_hard('B2','C_adaptive_cbf')*100:.0f}%，"
             f"`C_adaptive_nocbf` = {overall_hard('B1','C_adaptive_nocbf')*100:.0f}%/{overall_hard('B2','C_adaptive_nocbf')*100:.0f}%；"
             "这是安全层的**独立、不可替代**贡献。"
             "② no-CBF 在 B2 的 V 甚至略高、但 F_peak/ε_max/backtrack 更差，说明“更高的 V”可能是用越界换来的，不能单独作为成功。"
             "③ 因此 v7.0 的主卖点应写成“在同等/更高 V 下保持 100% 硬约束 + 2.7–5.0× 实时”，而不是“V 全面反超”。")
    A.append("\n实时性拆解（C_adaptive_cbf）：\n")
    A.append(md_table(
        ["基准", "端口", "总 ms", "SOFA", "几何/相机", "OSQP"],
        [[b, p, f"{m(b,p,'C_adaptive_cbf','step_total_ms'):.1f}", f"{m(b,p,'C_adaptive_cbf','sofa_ms'):.1f}",
          f"{m(b,p,'C_adaptive_cbf','geom_ms'):.1f}", f"{m(b,p,'C_adaptive_cbf','osqp_ms'):.2f}"]
         for b in ("B1", "B2") for p in (("L_low", "U_mid") if b == "B2" else ("L_low", "U_mid"))
         if (b, p, "C_adaptive_cbf") in g]))
    A.append("\nCBF-OSQP 自身仅约 1–2 ms；主要耗时是真实 SOFA FEM 一步前向，"
      "因此 2.7–5.0× 提速来自**零快照回滚/单次前向**，不是简化物理。\n")
    A.append("### 7.4 配对 Wilcoxon（C_adaptive_cbf vs 基线，摘要）\n")
    trows = []
    for key, entry in sorted(v7.get("tests", {}).items()):
        if "C_adaptive_cbf_vs" not in key:
            continue
        parts = key.split("|")
        for metric in ("V", "F_final_N"):
            t = entry.get(metric, {})
            if not t or t.get("p") is None:
                continue
            trows.append([parts[0], parts[1], key.split("_vs_")[-1], metric,
                          f"{t.get('median_diff', float('nan')):+.4f}", f"{t['p']:.3g}",
                          f"{t.get('rank_biserial', 0):+.2f}"])
    A.append(md_table(["基准", "端口", "对比", "指标", "中位差", "p", "rank-biserial"], trows))
    A.append("")
    A.append("### 7.5 真实解剖轴下 roll 与视频\n")
    rolls_b1 = [abs(r.get("roll_deg", 0.0)) for r in b1rows]
    rolls_b2 = [abs(r.get("roll_deg", 0.0)) for r in b2rows]
    A.append(md_table(
        ["数据集", "abs(roll) 中位数", "P95", "最大", ">12° 占比"],
        [["B1", f"{np.median(rolls_b1):.2f}°", f"{np.percentile(rolls_b1,95):.2f}°",
          f"{max(rolls_b1):.2f}°", f"{np.mean(np.array(rolls_b1)>12)*100:.0f}%"],
         ["B2", f"{np.median(rolls_b2):.2f}°", f"{np.percentile(rolls_b2,95):.2f}°",
          f"{max(rolls_b2):.2f}°", f"{np.mean(np.array(rolls_b2)>12)*100:.0f}%"]],
    ))
    A.append("\n**结论**：B2 的真实双管解剖主轴把 roll 从 B1 的死区中激活；这是 v7.0 相对 v6.2 的新证据，"
      "但也意味着 roll 不再是可忽略项。\n")

    A.append("### 7.6 全栈组件消融与超参敏感性（慢层 / 快层 / 安全层 / RLS λ）\n")
    A.append("**实验设计**：B2 `L_low`、κ=1、30° 镜、seeds 0–9，共 8 变体 ×10 = 80 条轻量 trial；"
             "默认 `Full_v7` 与主对照使用同一控制律，不重跑 120 条主表。所有数值由 `v7_ablations_summary.json` 程序化填入。\n")
    _abl_order = ["Full_v7", "No_Slow_Layer", "No_Concave_Rcov", "No_2D_Denoise",
                  "No_Arc_Cone", "No_CBF", "RLS_lam_0.80", "RLS_lam_0.98"]
    _abl_layer = {"Full_v7": "完整", "No_Slow_Layer": "慢层", "No_Concave_Rcov": "快层",
                  "No_2D_Denoise": "快层", "No_Arc_Cone": "安全层", "No_CBF": "安全层",
                  "RLS_lam_0.80": "超参", "RLS_lam_0.98": "超参"}
    def _av(name, metric):
        v = v7abl.get("variants", {}).get(name, {})
        if metric == "hard":
            return float(v.get("hard_ok_rate_pct", float("nan")))
        m = v.get(metric, {})
        return float(m.get("mean", float("nan"))) if isinstance(m, dict) else float("nan")
    _abl_rows = []
    for _n in _abl_order:
        if _n not in v7abl.get("variants", {}):
            continue
        _abl_rows.append([_n, _abl_layer[_n], f"{_av(_n,'V'):.3f}", f"{_av(_n,'cover'):.3f}",
                          f"{_av(_n,'F_peak_N'):.3f}", f"{_av(_n,'eps_max'):.3f}",
                          f"{_av(_n,'hard'):.0f}%", f"{_av(_n,'steps'):.1f}",
                          f"{_av(_n,'rescue_count'):.2f}", f"{_av(_n,'cam_path_deg'):.2f}",
                          f"{_av(_n,'tis_backtrack_mm'):.2f}", f"{_av(_n,'step_total_ms'):.1f}"])
    A.append(md_table(["变体", "层级", "V", "cover", "F_peak (N)", "ε_max", "hard%", "steps",
                       "rescue", "cam_path(°)", "backtrack(mm)", "ms/步"], _abl_rows))
    A.append("")
    A.append("配对 Wilcoxon（相对 `Full_v7`，同种子；V / F_peak / cam_path）：")
    _trows = []
    for _k, _t in sorted(v7abl.get("tests", {}).items()):
        _name = _k.replace("_vs_Full_v7", "")
        _cells = [_name]
        for _metric in ("V", "F_peak_N", "cam_path_deg"):
            _e = _t.get(_metric, {})
            _p = _e.get("p")
            _cells.append("n/a" if _p is None else f"{_p:.3g}")
        _trows.append(_cells)
    A.append(md_table(["消融 vs Full", "p(V)", "p(F_peak)", "p(cam_path)"], _trows))
    A.append("")
    A.append("![Component ablations](../sofa_sim/figures/fig_v7_component_ablations.png)\n")
    A.append("**归因（按四段）**：")
    A.append(f"1. **慢层贡献**：`No_Slow_Layer` 把抓点改为胆囊体中段并禁用 `lift_seed`，V={_av('No_Slow_Layer','V'):.3f}、cover={_av('No_Slow_Layer','cover'):.3f}、hard={_av('No_Slow_Layer','hard'):.0f}%、F_peak={_av('No_Slow_Layer','F_peak_N'):.3f} N；"
             "相对 Full 的 V/cover 崩塌，说明**慢层不是可有可无的初始化**，而是决定能否掀开的第一性环节。"
             "这与 B1 的 105 条抓点/重抓消融、B2 Phase A 的 `fundus vs body/neck` 结论一致：body/neck 主要拉伸器官而非掀离床面。")
    A.append(f"2. **快层组件**：`No_2D_Denoise` 的 cam_path={_av('No_2D_Denoise','cam_path_deg'):.1f}° vs Full {_av('Full_v7','cam_path_deg'):.1f}°（约 {_av('No_2D_Denoise','cam_path_deg')/max(_av('Full_v7','cam_path_deg'),1e-9):.0f}×），"
             f"V={_av('No_2D_Denoise','V'):.3f}、cover={_av('No_2D_Denoise','cover'):.3f}、hard={_av('No_2D_Denoise','hard'):.0f}%；这是**二维有符号居中 + 置零二值射线行 + Camera Guard** 的直接证据。"
             f"`No_Concave_Rcov` 的 V={_av('No_Concave_Rcov','V'):.3f}（Full {_av('Full_v7','V'):.3f}）、rescue={_av('No_Concave_Rcov','rescue_count'):.2f} vs {_av('Full_v7','rescue_count'):.2f}、backtrack={_av('No_Concave_Rcov','tis_backtrack_mm'):.2f} vs {_av('Full_v7','tis_backtrack_mm'):.2f} mm：**本 seed 集上没有看到凹整形的 V 增益，甚至略高；这是一个中性/偏负结果，不能粉饰为“必然提升”**。")
    A.append(f"3. **安全层组件**：`No_CBF` V={_av('No_CBF','V'):.3f} 看似更高，但 hard={_av('No_CBF','hard'):.0f}%、F_peak={_av('No_CBF','F_peak_N'):.3f} N、ε_max={_av('No_CBF','eps_max'):.3f}、backtrack={_av('No_CBF','tis_backtrack_mm'):.2f} mm；"
             f"这是**用越界换 V**，不能作为成功。`No_Arc_Cone` 的 cover={_av('No_Arc_Cone','cover'):.3f}、"
             f"F_peak={_av('No_Arc_Cone','F_peak_N'):.3f} N、hard={_av('No_Arc_Cone','hard'):.0f}%，"
             "说明圆弧锥主要改善**掀开几何/峰值力**，而 7-Barrier 才是硬安全的最后防线。")
    A.append(f"4. **RLS λ 鲁棒性**：λ=0.80/0.90/0.98 的 V 分别 {_av('RLS_lam_0.80','V'):.3f}/{_av('Full_v7','V'):.3f}/{_av('RLS_lam_0.98','V'):.3f}，hard 均 {_av('RLS_lam_0.80','hard'):.0f}%/{_av('Full_v7','hard'):.0f}%/{_av('RLS_lam_0.98','hard'):.0f}%，"
             f"单步 {_av('RLS_lam_0.80','step_total_ms'):.1f}/{_av('Full_v7','step_total_ms'):.1f}/{_av('RLS_lam_0.98','step_total_ms'):.1f} ms；λ 在 0.80–0.98 内**没有明显性能悬崖**，但也没有“最优 λ”可宣称。"
             "因此报告只声明**鲁棒区间**，不宣称调参收益。\n")
    A.append("**综合结论**：慢层是“能否掀开”的开关，快层的 2D 去噪是“镜头是否抖动”的开关，安全层的 7-Barrier 是“是否越界”的开关；"
             "凹残差在本次 10 seeds 上未显示 V 增益，圆弧锥改善几何/峰值力但非硬安全主因，λ 在 0.80–0.98 内鲁棒。"
             "这些**中性/负结果**与正结果同等重要，共同界定了 v7.0 的真实贡献边界。\n")

    A.append("## 8. 诚实边界与负结果汇总\n")
    A.append("1. **在线 RLS 不是全面优于 FD-QP**：B1 四端口 CBF V={:.3f} vs FD {:.3f}；"
      "B2 CBF V={:.3f} vs FD {:.3f}。v7.0 的主贡献是实时与安全。".format(b1v, b1fdv, b2v, b2fdv))
    A.append("2. **B1 L_low 上 CBF V 已显著提升，但仍需逐端口报告**；B2 L_low 的 `B_serial_fair` V=0.660，"
      "CBF V=0.694，已反超但力/应变/硬通过率仍应同时报告。")
    A.append("3. **CBF 不是 V 的普遍增益**：B2 U_mid no-CBF V=0.849 高于 CBF 0.802，但 no-CBF hard 仅 30%、"
      "F=1.876 N、ε=0.703；CBF 以可见性换取安全，必须条件化陈述。")
    A.append("4. **3D 侧向开窗不显著降力**：B2 C_pareto_3d−C_pareto ΔF=-0.127 N（p=0.23/0.43），drag 反而更大；"
      "与 B1 的 -0.0012 N 一致。")
    A.append("5. **neck/body 抓点不可行**：B2 两者均不能在 1 N 内完全暴露，慢层只复核 fundus。")
    A.append("6. **尚无体模/离体/人机数据**：所有结论限于 SOFA 仿真；不能宣称临床优越性。\n")

    A.append("## 9. 四级验证协议与 24 个月路线\n")
    A.append("### 9.1 四级验证阶梯\n")
    A.append(md_table(
        ["级别", "对象", "目的", "样本量", "主要指标"],
        [
            ["L1 仿真", "B1/B2 SOFA 双基准", "方法、消融、失败模式", "≥500 回合/配置", "成功率、V、F、ε、时间、净空"],
            ["L2 体模", "硅胶/PVA 仿胆囊 + 双管", "sim-to-real 标定", "≥10 次/条件", "同上 + 力传感器"],
            ["L3 离体", "离体猪肝/胆囊", "真实组织鲁棒性", "≥10 例", "同上 + 损伤评分"],
            ["L4 人机", "外科医生 + 机器人", "接管、可用性、认知负荷", "≥8 位医生", "NASA-TLX、接管次数、任务时间"],
        ],
    ))
    A.append("\n### 9.2 体模与实机路线图\n")
    A.append("1. **硅胶/PVA 双管体模**：标定胆囊 E、筋膜 k_fascia、管径与摩擦；先复现 κ=0/1 拖拽 5–10 mm。")
    A.append("2. **离体猪肝-胆囊**：参考 Kim 2025 SRT-H / Liu 2026 的分层接口，先做固定镜 B_serial 对照，再上 CBF。")
    A.append("3. **视觉闭环路线 C**：点云/单目深度替换 cover/roll 真值，控制接口不变；CBF 的力/应变由力传感或视觉代理提供。\n")
    A.append("### 9.3 24 个月时间表\n")
    A.append(md_table(
        ["阶段", "月份", "目标", "交付物", "退出判据"],
        [
            ["P0 立项与仿真", "1–6", "双基准 + v7 控制器", "本报告 + 代码 + B1/B2 数据", "仿真硬约束零违反，CBF 100%"],
            ["P1 体模标定", "4–9", "硅胶/PVA 双管", "标定报告 + 参数集", "仿真/体模同量级（2×内）"],
            ["P2 视觉闭环", "7–12", "分割/点云估计", "视觉 pipeline + 误差分析", "目标定位误差 <2 mm"],
            ["P3 离体实验", "10–16", "离体猪胆囊", "≥10 例数据 + 损伤评分", "无撕裂，成功率 ≥80%"],
            ["P4 人机研究", "15–20", "8 位外科医生", "NASA-TLX + 接管日志", "认知负荷显著低于手动"],
            ["P5 论文写作", "18–24", "T-RO 主论文 + 补充", "投稿包", "审稿人可复现"],
        ],
    ))
    A.append("\n### 9.4 风险与应对\n")
    A.append(md_table(
        ["风险", "缓冲"],
        [["体模标定超期", "预留 3 个月；先用文献刚度做敏感性分析"],
         ["视觉 pipeline 不准", "预留 2 个月；先用标记点做混合现实"],
         ["医生招募不足", "提前 3 个月联系；先用工程师预实验"],
         ["审稿周期", "预留 6 个月；先投会议短文占位"]],
    ))
    A.append("")

    A.append("## 10. T-RO Abstract & Introduction 聚焦草稿\n")
    A.append("### 10.1 中文摘要\n")
    A.append("腹腔镜胆囊切除的安全关键视野（CVS）要求同时暴露胆囊管与胆囊动脉，但胆囊大形变、自诱导拖拽与硬镜 RCM "
      "约束使“抓点—牵拉—镜头”高度耦合。本文构建两个真实 SOFA 3D FEM 基准：规范化平板与梨形胆囊–Calot 双管场景，"
      "后者用双向 SpringForceField 消除单向位移传递。提出零快照回滚的光滑物理量在线 RLS 与解析链式法则，"
      "并把 7 条离散时间 CBF 嵌入 OSQP。双基准 10 随机种子上，方法将单步耗时降至 40–52 ms（相对快照 FD-QP "
      "约 2.7–5.0×），CBF 版硬约束通过率 100%；同时如实报告 V 的条件化代价、B_serial 的竞争力与 B2 中 roll 被激活。\n")
    A.append("### 10.2 English skeleton\n")
    A.append("**Abstract.** Critical-view-of-safety (CVS) exposure in laparoscopic cholecystectomy requires simultaneous "
      "visualization of the cystic duct and artery under large gallbladder deformation, self-induced dragging, and RCM "
      "constraints. We introduce two SOFA 3D FEM benchmarks, including a pear-shaped gallbladder with a bidirectional "
      "fascia-coupled Calot double-tube. A rollback-free smooth-physics online RLS with an analytical chain rule is combined "
      "with a seven-barrier discrete-time CBF-OSQP. Across ten seeds per port, the method runs at 40–52 ms/step "
      "(2.7–5.0× faster than snapshot FD-QP) with 100% hard-constraint satisfaction; visibility trade-offs, the "
      "competitiveness of a fair serial baseline, and roll activation on the true anatomical axis are reported honestly.\n")
    A.append("**Introduction (skeleton).** (1) CVS is a clinical safety endpoint, not a generic visibility score. "
      "(2) Existing retraction/camera-control work treats the two arms separately or uses one-way coupling. "
      "(3) We contribute an anatomical double-tube benchmark with true bidirectional fascia and a real-time, "
      "safety-filtered online controller. (4) We quantify what survives the leap from lightweight models to true 3D FEM, "
      "including negative and conditional results.\n")

    A.append("## 11. 结论与交付物\n")
    A.append("- v7.0 的核心贡献是**双基准 + 在线零回滚 RLS + 7-Barrier DT-CBF + 可复现视频/报告**；"
      "不是“V 全面反超”。")
    A.append("- 论文写作应把 **B2 roll 激活**、**3D 侧向开窗不降力**、**B_serial 在部分端口更强**、"
      "**neck/body 抓点不可行** 四条作为边界条件。")
    A.append("- 交付物：`sofa_sim/results/v7_adaptive_compare.jsonl` / `v7_adaptive_summary.json` / "
      "`v7_gb_adaptive_verify.json`；`sofa_sim/animations/` 3 支视频；`sofa_sim/figures/fig_v7_adaptive_vs_fd.png`；"
      "本报告三件套。\n")

    A.append("## 参考文献\n")
    A.append(refs)
    A.append("")

    md = "\n".join(A) + "\n"

    def ensure_table_blank_lines(text):
        out = []
        in_table = False
        for ln in text.splitlines():
            is_table = ln.lstrip().startswith("|")
            if is_table and not in_table and out and out[-1].strip() != "":
                out.append("")
            out.append(ln)
            in_table = is_table
        return "\n".join(out) + "\n"

    md = ensure_table_blank_lines(md)
    md_path = os.path.join(REPORT, "TRO_report_v7.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md)

    # ---------- HTML ----------
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from math_to_html import mathjaxify
    import markdown_it

    def img_to_b64(m):
        alt, path = m.group(1), m.group(2)
        full = os.path.normpath(os.path.join(REPORT, path))
        if not os.path.exists(full):
            return f'<p><em>[missing figure: {path}]</em></p>'
        b = base64.b64encode(open(full, "rb").read()).decode()
        ext = os.path.splitext(full)[1].lstrip(".").lower()
        mime = "image/jpeg" if ext in ("jpg", "jpeg") else "image/png"
        return f'<figure><img alt="{alt}" src="data:{mime};base64,{b}"/><figcaption>{alt}</figcaption></figure>'

    blocks = []

    def stash(m):
        blocks.append(m.group(0))
        return f"\x00BLOCK{len(blocks)-1}\x00"

    h = re.sub(r"```.*?```", stash, md, flags=re.S)
    h = re.sub(r"`[^`\n]+`", stash, h)
    h = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', img_to_b64, h)
    h = mathjaxify(h)
    for i, b in enumerate(blocks):
        h = h.replace(f"\x00BLOCK{i}\x00", b)
    mdi = markdown_it.MarkdownIt("commonmark", {"html": True}).enable("table").enable("strikethrough")
    body = mdi.render(h)
    CSS = open(os.path.join(ROOT, "tools", "_build_html.py"), "r", encoding="utf-8").read()
    CSS = CSS.split('CSS = """', 1)[1].split('"""', 1)[0]
    html = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>v7.0 T-RO 调研–仿真总报告</title><style>{CSS}</style></head>
<body><div class="wrap">{body}</div></body></html>"""
    html_path = os.path.join(REPORT, "TRO_report_v7.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)

    # ---------- DOCX ----------
    from math_to_text import md_preprocess
    from docx_writer import convert
    tmp = os.path.join(RES, "_v7_docx_input.md")
    blocks2 = []

    def stash2(m):
        blocks2.append(m.group(0))
        return f"\x00C{len(blocks2)-1}\x00"

    md2 = re.sub(r"```.*?```", stash2, md, flags=re.S)
    md2 = re.sub(r"`[^`\n]+`", stash2, md2)
    md2 = md_preprocess(md2)
    for i, b in enumerate(blocks2):
        md2 = md2.replace(f"\x00C{i}\x00", b)
    # Absolute image paths so docx_writer can resolve from the temp file location.
    def abs_img(m):
        alt, path = m.group(1), m.group(2)
        return f"![{alt}]({os.path.normpath(os.path.join(REPORT, path))})"
    md2 = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', abs_img, md2)
    open(tmp, "w", encoding="utf-8").write(md2)
    docx_path = os.path.join(REPORT, "TRO_report_v7.docx")
    convert(tmp, docx_path, width_px=620)
    os.remove(tmp)

    metrics = {
        "generated": timestamp(),
        "paths": {"md": md_path, "html": html_path, "docx": docx_path},
        "b1": {"cbf": {"V": b1v, "ms": b1ms, "hard": overall_hard("B1", "C_adaptive_cbf")},
               "fd": {"V": b1fdv, "ms": b1fdms}},
        "b2": {"cbf": {"V": b2v, "ms": b2ms, "hard": overall_hard("B2", "C_adaptive_cbf")},
               "fd": {"V": b2fdv, "ms": b2fdms}},
        "gate_pass": bool(gate.get("pass")),
        "n_v7_trials": len(v7rows), "n_b1": len(b1rows), "n_b2": len(b2rows),
        "figures": {"main": fig_main, "b2": fig_b2},
        "animation_series": bool(series),
    }
    with open(os.path.join(RES, "v7_report_metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    print(f"[md] {md_path} ({len(md)} chars)")
    print(f"[html] {html_path} ({len(html)} chars, base64 imgs {html.count('data:image')})")
    print(f"[docx] {docx_path} ({os.path.getsize(docx_path)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(build())
