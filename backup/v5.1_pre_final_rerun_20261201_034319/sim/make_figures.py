import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np, json, os, importlib.util

for _f in [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"]:
    if os.path.exists(_f):
        font_manager.fontManager.addfont(_f)
plt.rcParams["font.family"] = "Microsoft YaHei"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["savefig.dpi"] = 220
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.alpha"] = 0.25
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False

OUT = "figures"; os.makedirs(OUT, exist_ok=True)
spec = importlib.util.spec_from_file_location("fs", "sim/feasibility_sim.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
ROI0 = np.array([38.0, 0.0, -0.6]); RP = m.roi_patch(ROI0)
C_GREEN, C_BLUE, C_ORANGE, C_RED, C_GREY = "#2e7d5b", "#28618f", "#d97706", "#a83232", "#6b7280"

def save(fig, name):
    fig.savefig(os.path.join(OUT, name), bbox_inches="tight", facecolor="white")
    plt.close(fig); print("wrote", name)

# ---------------- Fig 1: 3D concept, three retraction levels ----------------
fig = plt.figure(figsize=(12.8, 4.7))
levels = [(0, "未牵拉：目标完全遮挡", 131), (16, "适度牵拉 + 抬升视角：暴露", 132), (32, "过度牵拉：暴露但风险升高", 133)]
for L, title, pos in levels:
    ax = fig.add_subplot(pos, projection="3d")
    P = m.retract(L)
    X, Y, Z = P[:,0].reshape(m.NX, m.NY), P[:,1].reshape(m.NX, m.NY), P[:,2].reshape(m.NX, m.NY)
    ax.plot_surface(X, Y, Z, color="#c9a227", alpha=0.82, linewidth=0.15, edgecolor="#8a6d1a", shade=True)
    gx, gy = np.meshgrid(np.linspace(-5,85,10), np.linspace(-40,40,8))
    ax.plot_surface(gx, gy, np.full_like(gx, -0.6), color="#efeae0", alpha=0.35, linewidth=0)
    ax.scatter(*ROI0, color=C_RED, s=95, marker="*", depthshade=False, label="ROI")
    ax.scatter(*P[m.GRASP], color=C_BLUE, s=55, depthshade=False, label="抓持点")
    ax.scatter(*m.CAM_PIVOT, color="#111827", s=45, marker="s", depthshade=False, label="镜头 RCM")
    ax.scatter(*m.RET_PIVOT, color=C_ORANGE, s=45, marker="^", depthshade=False, label="牵拉 RCM")
    ax.set_xlim(0, 90); ax.set_ylim(-40, 40); ax.set_zlim(-8, 50)
    ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)"); ax.set_zlabel("z (mm)")
    ax.set_title(title, fontsize=10.5)
    ax.view_init(elev=17, azim=-62)
    if L == 0: ax.legend(loc="upper left", fontsize=7.2, frameon=False)
fig.suptitle("同一组织在不同牵拉量下的三维形态（简化膜/帘模型，非解剖真实形变）", fontsize=11.5, y=1.02)
save(fig, "fig04_concept_3d.png")

# ---------------- Fig 2: visibility heatmap lift x elevation ----------------
e1 = json.load(open("sim/results/e1b_heatmap.json"))
lifts = sorted(set(r["lift"] for r in e1)); elevs = sorted(set(r["elev"] for r in e1))
Z = np.full((len(elevs), len(lifts)), np.nan); R = np.full_like(Z, np.nan)
for r in e1:
    i = elevs.index(r["elev"]); j = lifts.index(r["lift"])
    Z[i,j] = r["usable"] if r["usable"] is not None else np.nan
    R[i,j] = 0 if r["usable"] is None else 1
fig, ax = plt.subplots(figsize=(8.6, 4.9))
cmap = plt.cm.YlGnBu.copy(); cmap.set_bad("#d9d9d9")
im = ax.imshow(Z, origin="lower", aspect="auto", cmap=cmap, vmin=0, vmax=1,
               extent=[lifts[0]-2, lifts[-1]+2, elevs[0]-5, elevs[-1]+5])
for i,e in enumerate(elevs):
    for j,l in enumerate(lifts):
        if R[i,j] == 0:
            ax.plot(l, e, marker="x", color="#b91c1c", ms=6, mew=1.4)
ax.axvline(16, color=C_RED, ls="--", lw=1.2)
ax.text(16.8, 66, "最小有效牵拉 ≈16 mm", color=C_RED, fontsize=9)
ax.set_xlabel("抓持点提拉量 (mm)"); ax.set_ylabel("镜头仰角 (°)")
ax.set_title("可用可见率 = f(牵拉量, 镜头仰角)；× 表示该镜头位姿违反 RCM/碰撞约束", fontsize=10.5)
cb = fig.colorbar(im, ax=ax, pad=0.02); cb.set_label("可用可见率")
save(fig, "fig05_visibility_heatmap.png")

# ---------------- Fig 3: curves ----------------
e6 = json.load(open("sim/results/e6_curve.json"))
L = np.array([r["lift"] for r in e6]); U = np.array([r["best_usable"] for r in e6])
S = np.array([r["strain"]*100 for r in e6]); F = np.array([r["force"] for r in e6]); E = np.array([r["exposure"] for r in e6])
fig, ax1 = plt.subplots(figsize=(8.4, 4.6))
ax1.plot(L, U, "-o", color=C_BLUE, ms=3.4, label="最优可用可见率")
ax1.plot(L, E, "-s", color=C_GREEN, ms=3.0, label="组织抬离面积占比")
ax1.set_xlabel("抓持点提拉量 (mm)"); ax1.set_ylabel("比例"); ax1.set_ylim(-0.02, 1.05)
ax2 = ax1.twinx()
ax2.plot(L, S, "-^", color=C_ORANGE, ms=3.2, label="最大主应变 (%)")
ax2.set_ylabel("最大主应变 (%)", color=C_ORANGE); ax2.tick_params(axis="y", colors=C_ORANGE)
ax2.spines["right"].set_visible(True); ax2.grid(False)
ax1.axvspan(14, 18, color="#fde68a", alpha=0.45)
ax1.text(18.3, 0.06, "可行窗口", fontsize=9, color="#92400e")
h1,l1 = ax1.get_legend_handles_labels(); h2,l2 = ax2.get_legend_handles_labels()
ax1.legend(h1+h2, l1+l2, loc="center right", fontsize=8.6, frameon=False)
ax1.set_title("暴露收益与组织风险的此消彼长（单一 ROI，镜头位姿逐点优化）", fontsize=10.5)
save(fig, "fig07_tradeoff_curve.png")

# ---------------- Fig 4: moving ROI ----------------
e2 = json.load(open("sim/results/e2_moving_roi.json"))
shifts = sorted(set(r["roi_shift"] for r in e2)); lv = sorted(set(r["lift"] for r in e2))
M = np.zeros((len(lv), len(shifts)))
for r in e2: M[lv.index(r["lift"]), shifts.index(r["roi_shift"])] = r["usable"]
fig, ax = plt.subplots(figsize=(7.6, 4.4))
im = ax.imshow(M, origin="lower", aspect="auto", cmap="YlGnBu", vmin=0, vmax=1,
               extent=[shifts[0]-3, shifts[-1]+3, lv[0]-2, lv[-1]+2])
for i in range(len(lv)):
    for j in range(len(shifts)):
        ax.text(shifts[j], lv[i], f"{M[i,j]:.2f}", ha="center", va="center",
                fontsize=7.4, color="white" if M[i,j] > 0.55 else "#1f2937")
ax.set_xlabel("ROI 相对抓持点的横向偏移 (mm)"); ax.set_ylabel("提拉量 (mm)")
ax.set_title("目标位置迁移时的可用可见率（每格内镜头位姿已重优化）", fontsize=10.5)
fig.colorbar(im, ax=ax, pad=0.02, label="可用可见率")
save(fig, "fig12_moving_roi.png")

# ---------------- Fig 5: fixed vs active camera ----------------
rows = json.load(open("sim/results/e5_static_vs_active.json"))
lv = sorted(set(r[0] for r in rows))
st = np.array([r[2] for r in rows]); ac = np.array([r[3] for r in rows]); lf = np.array([r[0] for r in rows])
fig, (axA, axB) = plt.subplots(1, 2, figsize=(10.4, 4.2), gridspec_kw={"width_ratios":[1.55,1]})
ms, ma = [], []
for L in lv:
    k = lf == L
    ms.append(st[k].mean()); ma.append(ac[k].mean())
x = np.arange(len(lv)); w = 0.36
axA.bar(x-w/2, ms, w, color=C_GREY, label="固定镜头（位姿与光轴锁死）")
axA.bar(x+w/2, ma, w, color=C_BLUE, label="主动镜头（可重定位/重定向）")
for xi,a,b in zip(x,ms,ma):
    axA.text(xi-w/2, a+0.02, f"{a:.2f}", ha="center", fontsize=7.6, color="#374151")
    axA.text(xi+w/2, b+0.02, f"{b:.2f}", ha="center", fontsize=7.6, color=C_BLUE)
axA.set_xticks(x); axA.set_xticklabels([f"{L}" for L in lv])
axA.set_xlabel("提拉量 (mm)"); axA.set_ylabel("平均可用可见率"); axA.set_ylim(0,1.1)
axA.legend(fontsize=8.2, frameon=False, loc="upper left")
axA.set_title("(a) 按提拉量分组的平均可用可见率", fontsize=9.6)
axB.scatter(st, ac, s=26, color=C_BLUE, alpha=0.75, edgecolor="white", linewidth=0.5)
axB.plot([0,1],[0,1],"--",color=C_RED,lw=1.1,label="y = x")
axB.set_xlabel("固定镜头 可用可见率"); axB.set_ylabel("主动镜头 可用可见率")
axB.set_xlim(-0.03,1.05); axB.set_ylim(-0.03,1.05); axB.set_aspect("equal")
axB.legend(fontsize=8.2, frameon=False, loc="upper left")
axB.set_title("(b) 45 个状态逐点对比", fontsize=9.6)
above = float(np.mean(ac > st + 1e-6)); equal = float(np.mean(np.abs(ac-st) <= 1e-6))
axB.text(0.97, 0.05, f"主动更优: {100*above:.0f}%\n两者相同: {100*equal:.0f}%", fontsize=8.2,
         color="#374151", transform=axB.transAxes, va="bottom", ha="right")
fig.suptitle("固定镜头 vs 主动镜头：单目标场景下两者接近，差距集中在低牵拉与目标迁移", fontsize=10.5, y=1.02)
save(fig, "fig11_static_vs_active.png")

# ---------------- Fig 6: system architecture ----------------
fig, ax = plt.subplots(figsize=(9.6, 6.0)); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 6.6)
def box(x, y, w, h, txt, fc, ec, fs=8.4, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.045,rounding_size=0.09",
                                fc=fc, ec=ec, lw=1.15))
    ax.text(x+w/2, y+h/2, txt, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", linespacing=1.35)
def arrow(x1,y1,x2,y2,label="",color="#374151",ls="-",fs=7.4,rad=0.0):
    ax.add_patch(FancyArrowPatch((x1,y1),(x2,y2), arrowstyle="-|>", mutation_scale=11,
                                 lw=1.1, color=color, linestyle=ls,
                                 connectionstyle=f"arc3,rad={rad}"))
    if label: ax.text((x1+x2)/2, (y1+y2)/2+0.12, label, ha="center", fontsize=fs, color=color)
box(0.25, 5.35, 2.25, 0.85, "任务层\n（秒级）抓持点 / 牵拉方向\n视角模式选择", "#eef2ff", "#4f46e5", 8.0, True)
box(3.0, 5.35, 2.55, 0.85, "安全层\n应变/力上限 · 碰撞 · RCM\n紧急冻结 / 人工接管", "#fef2f2", "#b91c1c", 8.0, True)
box(6.1, 5.35, 2.3, 0.85, "感知层\n软组织形变 / 边界\n遮挡与可见场估计", "#ecfdf5", "#047857", 8.0, True)
box(0.25, 3.85, 2.25, 0.9, "牵拉臂\nRCM 约束 PSM\nu_r = (x,y,z,roll)", "#fff7ed", C_ORANGE, 8.2)
box(3.0, 3.85, 2.55, 0.9, "约束最优控制 / MPC\nmin  ‖u‖² + λ·risk\ns.t.  V(x,u_r,u_c) ≥ V*", "#eff6ff", C_BLUE, 8.2, True)
box(6.1, 3.85, 2.3, 0.9, "持镜臂\nRCM 约束 ECM\nu_c = (pan,tilt,ins,roll)", "#f0f9ff", "#0369a1", 8.2)
box(0.25, 2.25, 2.25, 0.9, "软组织 + ROI\n（血管/胆管/病灶）", "#fefce8", "#a16207", 8.2)
box(3.0, 2.25, 2.55, 0.9, "内窥镜图像\n深度 / 分割 / 点云", "#f5f3ff", "#7c3aed", 8.2)
box(6.1, 2.25, 2.3, 0.9, "可见场 V, 遮挡 O\n入射角 / 视距", "#f0fdf4", C_GREEN, 8.2)
box(3.0, 0.55, 5.4, 0.85, "评价与闭环：CVS 指标 · 暴露时间 · 器械路径 · 碰撞 · 应变峰值 · 人机切换次数", "#f9fafb", C_GREY, 8.2, True)
arrow(2.5, 5.77, 3.0, 5.77); arrow(5.55, 5.77, 6.1, 5.77)
arrow(7.25, 5.35, 7.25, 4.75, "视角约束", "#047857")
arrow(1.375, 5.35, 1.375, 4.75, "牵拉指令", C_ORANGE)
arrow(4.275, 5.35, 4.275, 4.75, "安全边界")
arrow(2.5, 4.3, 3.0, 4.3, "u_r")
arrow(5.55, 4.3, 6.1, 4.3, "u_c")
arrow(1.375, 3.85, 1.375, 3.15, "", C_ORANGE)
arrow(6.85, 3.85, 6.85, 3.15, "", "#0369a1")
arrow(2.5, 2.7, 3.0, 2.7, "图像")
arrow(5.55, 2.7, 6.1, 2.7, "重建")
arrow(7.25, 2.25, 7.25, 1.4, "", C_GREEN, "--")
arrow(4.275, 2.25, 4.275, 1.4, "", "#7c3aed", "--")
arrow(1.375, 2.25, 1.375, 1.4, "", "#a16207", "--")
arrow(3.0, 3.85, 2.4, 3.2, "动作", C_GREY, "--", 7.0)
ax.set_title("推荐方案：可观测性感知的分层协同暴露控制架构", fontsize=11.5)
save(fig, "fig03_architecture.png")

# ---------------- Fig 7: method flowchart (research plan) ----------------
fig, ax = plt.subplots(figsize=(10.6, 4.0)); ax.axis("off"); ax.set_xlim(0,10.5); ax.set_ylim(0,4.2)
steps = [("任务定义\n临床流程\nCVS 指标", "#eef2ff", "#4f46e5"),
         ("平台\nSOFA/LapGym\n+ 镜头 RCM", "#ecfdf5", "#047857"),
         ("表征\n形变雅可比\n可见场模型", "#f5f3ff", "#7c3aed"),
         ("控制\n分层 + 约束\n安全滤波", "#eff6ff", C_BLUE),
         ("验证\n仿真→体模→\n离体→人机", "#fff7ed", C_ORANGE),
         ("产出\nT-RO 论文\n+ 开源包", "#fef2f2", "#b91c1c")]
w, gap = 1.46, 0.22
for i,(t,fc,ec) in enumerate(steps):
    x = 0.25 + i*(w+gap)
    box(x, 1.5, w, 1.45, t, fc, ec, 8.0, True)
    if i < len(steps)-1:
        arrow(x+w+0.02, 2.17, x+w+gap-0.02, 2.17)
ax.text(5.2, 3.55, "研究路线：先证明问题，再证明方法，最后证明可迁移", ha="center", fontsize=11, fontweight="bold")
ax.text(5.2, 0.85, "每一阶段都有明确的 go / no-go 判据（见报告第 9 节）", ha="center", fontsize=9, color=C_GREY)
save(fig, "fig16_roadmap.png")
print("all figures done")

# ---------------- Fig 8: azimuth window (heatmap) ----------------
e7 = json.load(open("sim/results/e7_azimuth_window.json"))
lifts8 = [r["lift"] for r in e7]; azs = list(range(0,360,15))
W = np.array([[r[str(a)] for a in azs] for r in e7])
fig, (axA, axB) = plt.subplots(1, 2, figsize=(11.2, 4.3), gridspec_kw={"width_ratios":[1.30,1]})
im = axA.imshow(W, origin="lower", aspect="auto", cmap="YlGnBu", vmin=0, vmax=1,
                extent=[0-7.5, 360-7.5, lifts8[0]-2, lifts8[-1]+2])
axA.axvline(0, color="#b91c1c", lw=1.0, ls="--")
axA.axvline(360, color="#b91c1c", lw=1.0, ls="--")
axA.set_xticks(range(0,361,60)); axA.set_xlabel("镜头方位角 (°)（0°/360° 为正对目标）")
axA.set_ylabel("提拉量 (mm)")
axA.set_title("(a) 可用可见率随方位角的分布", fontsize=9.6)
fig.colorbar(im, ax=axA, pad=0.02, label="可用可见率")

lo, hi = [], []
for i, L in enumerate(lifts8):
    good = sorted(int(k) for k, v in e7[i].items() if k != "lift" and v >= 0.9)
    if not good:
        lo.append(np.nan); hi.append(np.nan); continue
    signed = sorted([a if a <= 180 else a-360 for a in good])
    lo.append(signed[0]); hi.append(signed[-1])
axB.fill_between(lifts8, lo, hi, color=C_BLUE, alpha=0.16, step="mid")
axB.plot(lifts8, lo, "-o", color="#0e7490", ms=4.0, label="左边界")
axB.plot(lifts8, hi, "-s", color=C_BLUE, ms=4.0, label="右边界")
axB.axhline(0, color="#b91c1c", lw=0.9, ls=":")
axB.set_xlabel("提拉量 (mm)"); axB.set_ylabel("允许的最优方位角 (°)")
axB.set_title("(b) 可用方位窗口：下限扩张快于上限", fontsize=9.6)
axB.legend(fontsize=8, frameon=False, loc="lower left")
axB.annotate("牵拉不足\n无可用视角", xy=(18, -8), xytext=(3, -100), fontsize=7.8,
             color="#b91c1c", arrowprops=dict(arrowstyle="->", color="#b91c1c", lw=1.0))
axB.set_ylim(-135, 130)
fig.suptitle("牵拉量决定镜头允许的方位窗口：从“无解”到 −120°…+105°", fontsize=10.4, y=1.02)
save(fig, "fig06_azimuth_window.png")

# ---------------- Fig 9: timetable ----------------
tasks = [
 ("文献审计·临床任务·CVS指标",        0, 2,  "#6366f1"),
 ("平台搭建(SOFA/LapGym+镜头RCM)",   2, 3,  "#0ea5e9"),
 ("可见场/形变表征与标定",            4, 3,  "#8b5cf6"),
 ("κ（ROI 随动）标定 + L_max 界",     7, 3,  "#db2777"),
 ("分层协同控制器 + 安全滤波",        6, 4,  "#2563eb"),
 ("大规模仿真/消融/统计",             9, 3,  "#0891b2"),
 ("体模实验(硅胶/PVA)",              11, 3,  "#f59e0b"),
 ("离体猪肝/胆囊实验",               13, 4,  "#dc2626"),
 ("外科医生人机协同研究",             16, 3,  "#16a34a"),
 ("论文写作·开源·复现包",            19, 4,  "#64748b"),
]
fig, ax = plt.subplots(figsize=(11.0, 5.0))
for i,(name,start,dur,color) in enumerate(tasks):
    y = len(tasks)-1-i
    ax.barh(y, dur, left=start, height=0.58, color=color, alpha=0.9, edgecolor="white", linewidth=1.1)
    ax.text(start+dur/2, y, f"{dur}M", ha="center", va="center", color="white", fontsize=7.6, fontweight="bold")
ax.set_yticks(range(len(tasks)))
ax.set_yticklabels([t[0] for t in tasks][::-1], fontsize=8.4)
ax.set_xlabel("月 (M0 – M24)"); ax.set_xlim(0,25); ax.set_xticks(range(0,25,3))
ax.set_ylim(-0.7, len(tasks)+0.55)
ax.grid(axis="x", alpha=0.3); ax.grid(axis="y", visible=False)
for gx,lab in [(8,"M8 科学关口"),(14,"M14 体模/离体"),(21,"M21 投稿")]:
    ax.axvline(gx, color="#111827", ls=":", lw=1.0, alpha=0.55)
    ax.text(gx+0.15, len(tasks)-0.42, lab, fontsize=7.2, color="#111827", va="bottom",
            bbox=dict(fc="white", ec="none", alpha=0.75, pad=1.0))
ax.set_title("24 个月研究时间表（T-RO 导向）", fontsize=10.8)
save(fig, "fig15_timetable.png")
print("fig 8-9 done")

# ---------------- Fig 10: direction-dependent safety ----------------
e3 = json.load(open("sim/results/e3_directions.json"))
fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.2, 4.1))
cmap = {55:"#0ea5e9", 70:"#2563eb", 85:"#dc2626"}
for th in [55,70,85]:
    rows = [r for r in e3 if r["theta"]==th and r["phi"]==180]
    rows.sort(key=lambda r: r["lift"])
    L = [r["lift"] for r in rows]; S = [100*r["strain"] for r in rows]; F = [r["force"] for r in rows]
    a1.plot(L, S, "-o", color=cmap[th], ms=3.6, label=f"θ={th}°")
    a2.plot(L, F, "-s", color=cmap[th], ms=3.6, label=f"θ={th}°")
a1.set_xlabel("提拉量 (mm)"); a1.set_ylabel("最大主应变 (%)")
a1.set_title("(a) 牵拉方向决定应变风险", fontsize=9.6)
a1.axhspan(10, 15, color="#fee2e2", alpha=0.7)
a1.text(1, 12.2, "建议安全上限 10–15%", fontsize=7.8, color="#b91c1c")
a1.legend(fontsize=8, frameon=False)
a2.set_xlabel("提拉量 (mm)"); a2.set_ylabel("抓持点合力 (N)")
a2.set_title("(b) 牵拉方向决定所需拉力", fontsize=9.6)
a2.axhspan(5, 10, color="#fee2e2", alpha=0.7)
a2.text(1, 6.2, "建议力上限 5–10 N", fontsize=7.8, color="#b91c1c")
a2.legend(fontsize=8, frameon=False)
fig.suptitle("“斜向上提拉”(θ=55–70°) 比“正上提拉”(θ=85°) 安全得多：方向本身就是安全杠杆", fontsize=10.4, y=1.02)
save(fig, "fig08_direction_safety.png")
print("fig10 done")
