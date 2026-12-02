from pathlib import Path
p=Path('sim/make_fig_v5_roll.py'); t=p.read_text(encoding='utf-8')
t=t.replace('''ax.set_title("(a) 无电子消旋：瞄准滚转直接把画面转斜",fontproperties=F.FONT_B,fontsize=9.0)''','''ax.set_title("(a) 无电子消旋：瞄准滚转直接把画面转斜",fontproperties=F.FONT_B,fontsize=9.0)
for de in [0.0,30.0,70.0]:
    v=[abs(r["aim_raw"]["inplane"]) for r in rows if r["delta"]==de and r["aim_raw"]]
    if v:
        ax.axvline(float(np.median(v)),color={0.0:F.NAVY,30.0:F.ORANGE,70.0:F.RED}[de],
                   lw=1.2,ls="--")''')
t=t.replace('''ax.set_title("(c) 消旋后：左=瞄准滚转；右=摆正滚转（三角）",fontproperties=F.FONT_B,fontsize=8.8)''','''ax.set_ylim(-5,190)
ax.set_title("(c) 消旋后：左=瞄准滚转；右=摆正滚转（三角）",fontproperties=F.FONT_B,fontsize=8.8)''')
p.write_text(t,encoding='utf-8')
print('ok')