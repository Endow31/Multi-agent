from pathlib import Path
p=Path('sim/make_fig_v6_scene.py')
s=p.read_text(encoding='utf-8')
# Add beta arc at port after port annotation block
old='''axs.scatter([PORT[0]], [PORT[2]], marker="s", s=58, color=F.TEAL, zorder=16)
'''
new='''axs.scatter([PORT[0]], [PORT[2]], marker="s", s=58, color=F.TEAL, zorder=16)
axs.plot([PORT[0] - 22.0, PORT[0]], [PORT[2], PORT[2]], color=F.TEAL, lw=1.0, ls="--", zorder=10)
axs.add_patch(Arc((PORT[0], PORT[2]), 34, 34, theta1=180, theta2=180 + BETA,
                  color=F.TEAL, lw=1.5, zorder=12))
axs.text(PORT[0] - 20.0, PORT[2] - 7.5, "β=%.1f°" % BETA, color=F.TEAL,
         fontsize=8.0, fontproperties=F.FONT_B, ha="right", va="top",
         bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.92), zorder=17)
'''
assert old in s
s=s.replace(old,new,1)
# Fix camera up drawing
old2='''axc.annotate("", xy=(cx + 0.22 * right[1], cy + 0.22 * up[1]),
             xytext=(cx, cy), arrowprops=dict(arrowstyle="-|>", color=F.INK, lw=1.8))
axc.text(cx + 0.22 * right[1] + 0.015, cy + 0.22 * up[1], "up", fontsize=7.6,
         fontproperties=F.FONT_B, color=F.INK)
'''
new2='''tilt = np.deg2rad(float(row["inplane_roll"]))
up_img = np.array([-np.sin(tilt), np.cos(tilt)])
right_img = np.array([np.cos(tilt), np.sin(tilt)])
axc.annotate("", xy=(cx + 0.22 * up_img[0], cy + 0.22 * up_img[1]),
             xytext=(cx, cy), arrowprops=dict(arrowstyle="-|>", color=F.INK, lw=1.8))
axc.text(cx + 0.22 * up_img[0] + 0.015, cy + 0.22 * up_img[1], "up", fontsize=7.6,
         fontproperties=F.FONT_B, color=F.INK)
'''
assert old2 in s
s=s.replace(old2,new2,1)
# Short ytick labels in angle bars
old3='''vals = [("δ 光轴-镜杆", DELTA, F.RED), ("α 镜杆-视线", ALPHA, F.NAVY),
        ("θ 视线-法向", THETA, "#7c3aed"), ("β 镜杆仰角", BETA, F.TEAL)]
'''
new3='''vals = [("δ", DELTA, F.RED), ("α", ALPHA, F.NAVY),
        ("θ", THETA, "#7c3aed"), ("β", BETA, F.TEAL)]
'''
assert old3 in s
s=s.replace(old3,new3,1)
old4='''axd.set_yticks(y); axd.set_yticklabels([v[0] for v in vals], fontsize=8.0, fontproperties=F.FONT_B)
'''
new4='''axd.set_yticks(y); axd.set_yticklabels([v[0] for v in vals], fontsize=10.0, fontproperties=F.FONT_B)
axd.text(0.98, 0.04, "δ: 光轴−镜杆\\nα: 镜杆−视线\\nθ: 视线−法向\\nβ: 镜杆仰角",
         transform=axd.transAxes, fontsize=6.8, fontproperties=F.FONT, ha="right",
         va="bottom", linespacing=1.45, color="#4b5563")
'''
assert old4 in s
s=s.replace(old4,new4,1)
# shorter bottom note
old5='''fig.text(0.5, 0.022,
         "注：ψ 为绕固定根部向后（−x）扫过的翻折角，ρ 为折半径；牵拉杆 P_r→G 在 3-D 中横向偏置 70 mm。"
         "ROI 为 κ=1 弱筋膜耦合床面上的 7×7 patch。",
         ha="center", fontproperties=F.FONT, fontsize=7.0, color="#4b5563")
'''
new5='''fig.text(0.5, 0.024,
         "ψ：绕固定根部向后（−x）的翻折角；ρ：折半径；牵拉杆 P_r→G 横向偏置 70 mm；ROI 为 κ=1 的 7×7 patch。",
         ha="center", fontproperties=F.FONT, fontsize=6.8, color="#4b5563")
'''
assert old5 in s
s=s.replace(old5,new5,1)
p.write_text(s,encoding='utf-8')
print('patched')
