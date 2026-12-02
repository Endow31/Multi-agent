# -*- coding: utf-8 -*-
"""S9: joint-scope pose -- alpha, theta, and why lifting the flap changes O but not I.

Panels:
 (a) section through the joint: sphere R, scope on the pole axis at standoff s,
     a target at angular position alpha, the meniscal flap, and both angles.
 (b) theta(alpha) for s = 20/30/40/60, with the 65-deg line and alpha_max.
 (c) at alpha=40, s=20: lift the flap radially and plot O and I separately.
     O goes 0->1 as the flap clears; I stays 0.  V=min(O,I) never leaves 0.
 (d) required standoff s_req(alpha) to bring theta back to 65 deg.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mplcompat  # noqa: F401
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Wedge, Circle

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIGD = os.path.join(ROOT, "figures")
for _f in [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"]:
    if os.path.exists(_f):
        font_manager.fontManager.addfont(_f)
plt.rcParams["font.family"] = "Microsoft YaHei"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["savefig.dpi"] = 200

D = json.load(open(os.path.join(HERE, "results/e31_joint_pose.json"), encoding="utf-8"))
R = D["R"]; ALPHA = D["alpha"]; S0 = D["s"]
NAVY, ORANGE, RED, GREEN, GREY, INK = "#28618f", "#d97706", "#a83232", "#2e7d5b", "#6b7280", "#111827"
PURPLE = "#8e5aa8"


def th(alpha, s):
    a = np.deg2rad(alpha); d = R + s
    return np.degrees(np.arccos(np.clip((d * np.cos(a) - R) /
                                        np.sqrt(d * d + R * R - 2 * d * R * np.cos(a)), -1, 1)))


fig = plt.figure(figsize=(16.8, 8.8))
gs = fig.add_gridspec(2, 2, left=0.052, right=0.985, top=0.845, bottom=0.085,
                      wspace=0.20, hspace=0.30)

# ---------------------------------------------------------------- (a) section
ax = fig.add_subplot(gs[0, 0])
ax.set_facecolor("#fdfcfa")
t = np.linspace(-np.pi / 2, np.pi / 2, 400)
ax.plot(R * np.sin(t), R * np.cos(t), color="#a98b2f", lw=2.4, zorder=3)
ax.fill_between(R * np.sin(t), R * np.cos(t), -R - 6, color="#f0e2c4", alpha=0.88, zorder=0)
# flap: arc from alpha-beta to alpha+beta at radius R (unlifted)
BETA = D["beta"]
af = np.radians(np.linspace(ALPHA - BETA, ALPHA + BETA, 80))
ax.plot(R * np.sin(af), R * np.cos(af), color="#b3502f", lw=5.0, solid_capstyle="round", zorder=5)
ax.plot((R + 4) * np.sin(af), (R + 4) * np.cos(af), color="#b3502f", lw=2.4, ls="--",
        solid_capstyle="round", zorder=5)
ax.text(R * np.sin(np.radians(ALPHA + BETA)) + 1.0, R * np.cos(np.radians(ALPHA + BETA)) + 4.0,
        "抬起的翻片", fontsize=6.8, color="#b3502f")
# scope
d = R + S0
ax.plot([0, 0], [d, d + 30], color=NAVY, lw=4.2, solid_capstyle="round", zorder=6)
ax.text(1.0, d + 20, "镜杆（极点轴）", fontsize=6.9, color=NAVY)
# target and ray
a = np.radians(ALPHA)
T = np.array([R * np.sin(a), R * np.cos(a)])
ax.scatter(T[0], T[1], color=RED, s=110, marker="*", zorder=9)
ax.plot([0, T[0]], [d, T[1]], color=RED, lw=1.5, zorder=7)
ax.plot([0, T[0]], [0, T[1]], color=PURPLE, lw=1.1, ls=":", zorder=6)
# alpha at centre
aa = np.linspace(np.pi / 2 - a, np.pi / 2, 60)
ax.plot(7.0 * np.cos(aa), 7.0 * np.sin(aa), color=PURPLE, lw=1.7, zorder=8)
ax.text(-2.6, 4.4, "α=%.0f°" % ALPHA, fontsize=8.2, color=PURPLE, fontweight="bold")
# theta at T
n = T / R
ray = (T - np.array([0, d])); ray /= np.linalg.norm(ray)
ang0 = np.arctan2(ray[1], ray[0]); ang1 = np.arctan2(n[1], n[0])
lo, hi = min(ang0, ang1), max(ang0, ang1)
if hi - lo > np.pi:
    lo, hi = hi, lo + 2 * np.pi
tt = np.linspace(lo, hi, 50)
ax.plot(T[0] + 7.0 * np.cos(tt), T[1] + 7.0 * np.sin(tt), color=RED, lw=1.7, zorder=8)
ax.text(T[0] + 9.2 * np.cos(0.5 * (lo + hi)), T[1] + 9.2 * np.sin(0.5 * (lo + hi)),
        "θ", fontsize=10.5, fontweight="bold", color=RED, ha="center", va="center")
ax.text(T[0] + 1.2, T[1] - 3.0, "目标（α=40° 处）", fontsize=6.8, color=RED)
ax.text(-R - 2.5, 2.0, "关节面\nR=25", fontsize=6.8, color="#8a5a1c", ha="right")
ax.plot([-R - 4, -R - 4], [-8, R - 6], color="#9aa5b1", lw=1.1, ls="--")
ax.text(-R - 5.0, R - 9, "关节囊", fontsize=6.6, color="#6b7280", ha="right")
ax.set_xlim(-R - 9, R + 9); ax.set_ylim(-10, d + 34)
ax.set_aspect("equal"); ax.grid(alpha=0.10)
ax.set_xlabel("y (mm)", fontsize=7.8); ax.set_ylabel("z (mm)", fontsize=7.8)
ax.tick_params(labelsize=6.8)
ax.set_title("(a) α 是位置、θ 是该点入射角；翻片只挡视线，不改 α", fontsize=8.8, pad=6)

# ---------------------------------------------------------------- (b) theta(alpha)
ax = fig.add_subplot(gs[0, 1])
ax.set_facecolor("#fdfcfa")
cols = {"20": "#a83232", "30": "#c2681a", "40": "#2e7d5b", "60": "#1f4e79"}
for s, c in cols.items():
    cu = D["curves"][s]
    ax.plot(cu["alpha"], cu["theta"], color=c, lw=2.0, label="s = %s mm" % s)
ax.axhline(65, color=INK, lw=1.2, ls="--")
ax.text(1.0, 66.5, "θmax=65°", fontsize=7.4)
ax.axvline(ALPHA, color=PURPLE, lw=0.9, ls=":")
ax.scatter([ALPHA], [th(ALPHA, S0)], color=RED, s=48, zorder=8)
ax.annotate("α=40°, s=20：θ=71.9°", xy=(ALPHA, th(ALPHA, S0)), xytext=(ALPHA + 2, 84),
            fontsize=7.0, color=RED, arrowprops=dict(arrowstyle="->", color=RED, lw=0.8))
for s, c in cols.items():
    lim = [a for a in np.arange(0, 75, 0.5) if th(a, float(s)) <= 65]
    if lim:
        ax.scatter(lim[-1], 65, marker="|", s=90, color=c, zorder=7)
ax.set_xlabel("关节面角位置 α (°)", fontsize=8.0); ax.set_ylabel("入射角 θ (°)", fontsize=8.0)
ax.set_xlim(0, 62); ax.set_ylim(25, 100)
ax.legend(fontsize=6.6, frameon=False, loc="lower right")
ax.tick_params(labelsize=7); ax.grid(alpha=0.13)
ax.set_title("(b) 同一 α 上退镜能降 θ，但救不了大 α", fontsize=8.8, pad=6)

# ---------------------------------------------------------------- (c) exactness
# theta depends ONLY on (alpha, s).  Lifting / peeling the flap changes what is
# occluded, i.e. O, but cannot change alpha or s, hence cannot change theta.
# So I is a horizontal line in the flap-lift angle, and V=O*I... no: V=min(O,I)
# and I=0 => V=0 for EVERY flap configuration.  No O simulation is needed, and
# none is claimed here.
ax = fig.add_subplot(gs[1, 0])
ax.set_facecolor("#fdfcfa")
psi = np.linspace(0, 75, 100)
th_c = th(ALPHA, S0)
ax.plot(psi, np.full_like(psi, th_c), color=RED, lw=2.2,
        label="θ（只由 α 与 s 决定）")
ax.plot(psi, np.zeros_like(psi), color=INK, lw=2.2, ls="--", label="I = 0（翻片与 I 无关）")
ax.axhline(65, color=GREY, lw=1.0, ls=":")
ax.text(2, 66.5, "65° 上限", fontsize=7.0, color=GREY)
ax.fill_between(psi, 65, th_c, color="#fbe0e0", alpha=0.6)
ax.annotate("整段 71.9°，\n不随翻片掀开而下降", xy=(45, th_c), xytext=(8, 84),
            fontsize=7.2, color=RED, arrowprops=dict(arrowstyle="->", color=RED, lw=0.8))
ax.set_xlabel("翻片掀开角 ψ (°)（0 = 贴面，75 = 完全掀开）", fontsize=8.0)
ax.set_ylabel("角度 / 比例", fontsize=8.0)
ax.set_xlim(0, 75); ax.set_ylim(-4, 100)
ax.legend(fontsize=6.8, frameon=False, loc="center right")
ax.tick_params(labelsize=7); ax.grid(alpha=0.13)
ax.set_title("(c) 精确结论：翻片只改 O，θ 与 I 一点都不动", fontsize=8.8, pad=6)
ax.text(0.02, 0.03,
        "因此 V=min(O,I) 在任意 ψ 下都是 0：\n"
        "O 从 0 涨到 1 也无法把 V 抬起来。",
        transform=ax.transAxes, fontsize=6.9, color="#374151",
        bbox=dict(boxstyle="round,pad=0.28", fc="white", ec="#cbd5e1", lw=0.6))

# ---------------------------------------------------------------- (d) s_req
ax = fig.add_subplot(gs[1, 1])
ax.set_facecolor("#fdfcfa")
sreq = D["s_req"]
ks = sorted(sreq, key=float)
vals = [sreq[k] for k in ks]
ax.plot([float(k) for k in ks], [v if v is not None else np.nan for v in vals],
        "-o", color="#1f4e79", lw=2.0, ms=5)
ax.axhline(60, color=RED, lw=1.0, ls="--")
ax.text(35.5, 62, "常用退镜上限 s≈60 mm", fontsize=6.9, color=RED)
ax.axhline(20, color=GREY, lw=0.9, ls=":")
ax.text(35.5, 15.5, "本算例 s=20 mm", fontsize=6.9, color=GREY)
ax.annotate("α=45° 需 s≈41 mm\nα=50° 需 s≈63 mm\nα≥55° 超出 106 mm",
            xy=(50, 62.55), xytext=(38, 95), fontsize=7.0, color=INK,
            arrowprops=dict(arrowstyle="->", color=INK, lw=0.8))
ax.set_xlabel("目标角位置 α (°)", fontsize=8.0)
ax.set_ylabel("把 θ 拉回 65° 所需 s (mm)", fontsize=8.0)
ax.set_xlim(34, 58); ax.set_ylim(0, 115)
ax.tick_params(labelsize=7); ax.grid(alpha=0.13)
ax.set_title("(d) 退镜的代价随 α 迅速爆炸", fontsize=8.8, pad=6)

fig.text(0.5, 0.955, "补充图 S9　关节镜姿态：α 决定 θ，翻片只决定 O；两者不能互相替代",
         ha="center", fontsize=12.2, fontweight="bold")
fig.text(0.5, 0.905,
         "球面半径 R=25 mm，镜头沿极点轴、距极点 s。α=40°、s=20 mm 时 θ=71.9°，"
         "即使把翻片完全抬离（O→100%），V=min(O,I) 仍为 0；把 s 增到 29 mm 才能让 θ≤65°。"
         "α≥55° 时所需 s 超过 100 mm，关节腔根本放不下。",
         ha="center", fontsize=7.9, color="#374151")
fig.savefig(os.path.join(FIGD, "figS9_joint_pose.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)
print("wrote figures/figS9_joint_pose.png")
