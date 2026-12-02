from pathlib import Path
p=Path('sim/make_fig_v5_scene.py'); s=p.read_text(encoding='utf-8')
# imports for retraction pivot/grasp
s=s.replace('''import scene_v5 as s5
import metrics_v5 as m
import figstyle_v4 as F''','''import scene_v5 as s5
import metrics_v5 as m
import feasibility_sim as fs
import figstyle_v4 as F''')
# after Q definition add grasp/pivot
s=s.replace('''Q = P.reshape(s5.NX, s5.NY, 3)''','''Q = P.reshape(s5.NX, s5.NY, 3)
GP = np.asarray(P[fs.GRASP], float)
PV = np.asarray(fs.RET_PIVOT, float)''')
# 3D draw retraction rod after target normal label block
marker='''F.txt3(ax, t[0] + 22 * n[0], t[1] + 22 * n[1], t[2] + 22 * n[2] + 3,
       "目标法向 n_O", size=7.4, color=F.INK, weight="bold")'''
add='''
# retraction rod (instrument pose, not just the scope)
F.cyl(ax, PV, GP, 1.2, F.ORANGE, 0.92)
ax.scatter([PV[0]], [PV[1]], [PV[2]], marker="o", s=55, color=F.ORANGE,
           depthshade=False, zorder=50)
ax.scatter([GP[0]], [GP[1]], [GP[2]], marker="o", s=45, facecolor="white",
           edgecolor=F.ORANGE, linewidths=1.5, depthshade=False, zorder=50)
F.txt3(ax, PV[0] + 2, PV[1] + 2, PV[2] + 7, "牵拉器支点 P_r", size=7.4,
       color=F.ORANGE, weight="bold")
F.txt3(ax, GP[0] + 2, GP[1] - 6, GP[2] + 3, "抓持点 G", size=7.0,
       color=F.ORANGE)
'''
assert marker in s
s=s.replace(marker,marker+add,1)
# side view draw retraction rod
marker2='''ax_xz.axhline(0, color="#9ca3af", lw=1.0, ls="--")'''
add2='''ax_xz.plot([PV[0], GP[0]], [PV[2], GP[2]], color=F.ORANGE, lw=2.6,
           solid_capstyle="round", zorder=7)
ax_xz.scatter([PV[0], GP[0]], [PV[2], GP[2]], color=[F.ORANGE, "white"],
              edgecolors=[F.ORANGE, F.ORANGE], s=[36, 36], zorder=8)
ax_xz.annotate("牵拉器", xy=(0.62 * (PV[0] + GP[0]), 0.62 * (PV[2] + GP[2])),
               xytext=(PV[0] + 6, GP[2] + 26), fontsize=6.8, color=F.ORANGE,
               fontproperties=F.FONT_B,
               arrowprops=dict(arrowstyle="-", color=F.ORANGE, lw=0.8))
ax_xz.axhline(0, color="#9ca3af", lw=1.0, ls="--")'''
assert marker2 in s
s=s.replace(marker2,add2,1)
# replace cards block using exact current text
start=s.index('F.txt(axc, 0.02, 0.98, "这一帧到底长什么样"')
end=s.index('# ---------------- (f) image plane', start)
new='''F.txt(axc, 0.02, 0.98, "器械位姿（这一帧）", size=10.0, weight="bold", va="top")
cards = [
    ("端口 P（RCM）", F.TEAL, "(%.0f, %.0f, %.0f) mm\\n杆轴仰角 β=%.1f°" % (PORT[0], PORT[1], PORT[2], beta)),
    ("镜尖 C", F.INK, "(%.0f, %.0f, %.0f) mm\\n杆长 %.0f mm" % (TIP[0], TIP[1], TIP[2], np.linalg.norm(TIP - PORT))),
    ("光轴 n", F.RED, "(%.2f, %.2f, %.2f)\\n机械 roll=%.1f°，δ=%.0f°" % (axis[0], axis[1], axis[2], ROLL, DELTA)),
    ("目标 O / 法向", F.GREEN, "O=(%.1f, %.1f, %.1f) mm\\nn_O=(%.2f, %.2f, %.2f)\\nκ=%.0f，L=%.0f mm" % (t[0], t[1], t[2], n[0], n[1], n[2], KAPPA, L)),
    ("牵拉器", F.ORANGE, "支点 P_r=(%.0f, %.0f, %.0f)\\n抓持 G=(%.1f, %.1f, %.1f)" % (PV[0], PV[1], PV[2], GP[0], GP[1], GP[2])),
]
y = 0.90
for name, col, body in cards:
    F.txt(axc, 0.03, y, name, size=8.3, color=col, weight="bold", va="top")
    F.txt(axc, 0.03, y - 0.047, body, size=7.0, color=F.INK, va="top", linespacing=1.30)
    y -= (0.196 if name != "目标 O / 法向" else 0.225)

'''
s=s[:start]+new+s[end:]
# footer replace exact current
old='''fig.text(0.025, 0.018,
         "端口 %s=(%.1f, %.1f, %.1f) mm，β=%.1f°（20–35° 平进镜），镜尖 C，光轴 n 与杆轴夹角 δ=30°，"
         "κ=%.0f，L=%.0f mm。" % (PORT_NAME, PORT[0], PORT[1], PORT[2], beta, KAPPA, L),
         fontproperties=F.FONT, fontsize=7.0, color="#4b5563")'''
newf='''fig.text(0.025, 0.012,
         "端口 %s=(%.1f, %.1f, %.1f) mm；β=%.1f° 为杆轴仰角（20–35° 平进镜）；镜尖 C；"
         "δ=%.0f° 为光轴 n 与杆轴的固定夹角；θ 为视线 C→O 与目标法向 n_O 的夹角；α 为杆轴与视线的夹角。"
         "κ=%.0f，L=%.0f mm。" % (PORT_NAME, PORT[0], PORT[1], PORT[2], beta, DELTA, KAPPA, L),
         fontproperties=F.FONT, fontsize=6.6, color="#4b5563")'''
assert old in s
s=s.replace(old,newf,1)
# tags add grasp/pivot and inplane
s=s.replace('''F.tag("target", np.round(t, 3).tolist()); F.tag("normal", np.round(n, 4).tolist())''','''F.tag("target", np.round(t, 3).tolist()); F.tag("normal", np.round(n, 4).tolist())
F.tag("grasp", np.round(GP, 3).tolist()); F.tag("pivot", np.round(PV, 3).tolist())
F.tag("inplane_roll", round(float(e.get("inplane_roll", 0.0)), 3))''')
p.write_text(s,encoding='utf-8')
print('patched scene fig 2')
