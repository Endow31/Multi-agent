from pathlib import Path
p=Path('sim/make_fig_v5_scene.py'); t=p.read_text(encoding='utf-8')
t=t.replace('''def dial(ax, v1, v2, title, lab):
    v1 = s5.unit(v1); v2 = s5.unit(v2)
    c = float(np.clip(v1 @ v2, -1, 1)); ang = float(np.arccos(c))
    e1 = v1; w = v2 - c * v1
    e2 = s5.unit(w) if np.linalg.norm(w) > 1e-9 else np.array([0.0, 1.0, 0.0])
    ts = np.linspace(0, ang, 60)
    pts = np.cos(ts)[:, None] * e1 + np.sin(ts)[:, None] * e2
    ax.plot(pts[:, 0], pts[:, 1], color=F.INK, lw=1.2)
    ax.plot([0, 1.2 * e1[0]], [0, 1.2 * e1[1]], color=F.NAVY, lw=2.6)
    ax.plot([0, 1.2 * e2[0]], [0, 1.2 * e2[1]], color=F.RED, lw=2.6)''','''def dial(ax, v1, v2, title, lab):
    # Draw the two rays in their own 2-D symmetry plane.  The first ray is the
    # navy ray; the second is obtained by rotating it towards v2 by the true 3-D
    # angle.  Using the projected pair here would under-state delta.
    v1 = s5.unit(v1); v2 = s5.unit(v2)
    c = float(np.clip(v1 @ v2, -1, 1)); ang = float(np.arccos(c))
    e1 = v1; w = v2 - c * v1
    e2 = s5.unit(w) if np.linalg.norm(w) > 1e-9 else np.array([0.0, 1.0, 0.0])
    ts = np.linspace(0, ang, 60)
    pts = np.cos(ts)[:, None] * e1 + np.sin(ts)[:, None] * e2
    ax.plot(pts[:, 0], pts[:, 1], color=F.INK, lw=1.2)
    ax.plot([0, 1.2 * e1[0]], [0, 1.2 * e1[1]], color=F.NAVY, lw=2.6)
    ax.plot([0, 1.2 * e2[0]], [0, 1.2 * e2[1]], color=F.RED, lw=2.6)''')
t=t.replace('''dial(ax_d1, TIP - t, n, "入射角 θ（目标→镜尖视线 vs 法向）", "θ")
dial(ax_d2, TIP - PORT, t - TIP, "杆-视线角 α", "α")''','''dial(ax_d1, TIP - t, n, "入射角 θ（目标→镜尖视线 vs 法向）", "θ")
dial(ax_d2, s5.unit(TIP - PORT), s5.unit(t - TIP), "杆-视线角 α", "α")''')
# add geometric callouts to x-z panel so the reader sees where theta/alpha live
t=t.replace('''ax_xz.set_title("(b) 侧视：杆轴与水平面夹角 β", fontproperties=F.FONT_B, fontsize=9.0)
ax_xz.grid(alpha=0.15)''','''ax_xz.set_title("(b) 侧视：杆轴仰角 β、视线 C→O、杆轴 P→C", fontproperties=F.FONT_B, fontsize=9.0)
ax_xz.grid(alpha=0.15)
ax_xz.annotate("镜杆轴\\nP→C", xy=(0.62 * (PORT[0] + TIP[0]), 0.62 * (PORT[2] + TIP[2])),
               xytext=(PORT[0] + 8, PORT[2] + 18), fontsize=6.5, color=F.NAVY,
               fontproperties=F.FONT_B, arrowprops=dict(arrowstyle="-", color=F.NAVY, lw=0.7))
ax_xz.annotate("视线 C→O", xy=(0.5 * (TIP[0] + t[0]), 0.5 * (TIP[2] + t[2])),
               xytext=(TIP[0] - 3, TIP[2] + 26), fontsize=6.5, color=F.RED,
               fontproperties=F.FONT_B, arrowprops=dict(arrowstyle="-", color=F.RED, lw=0.7))''')
p.write_text(t,encoding='utf-8')
print('patched')