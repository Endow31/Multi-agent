from pathlib import Path
import re
p=Path('sim/make_fig_v5_success_failure.py')
t=p.read_text(encoding='utf-8')
t=t.replace('''        u=np.array([PORT[0]-C[0],PORT[2]-C[2]],float); w=np.array([t[0]-C[0],t[2]-C[2]],float)''','''        u=np.array([C[0]-PORT[0],C[2]-PORT[2]],float); w=np.array([t[0]-C[0],t[2]-C[2]],float)''')
t=t.replace('''        flat(ax,(C[0],C[2]),u,w,8,F.NAVY,1.4,"α=%.0f°"%r["alpha"],off=2,fsize=6.8)''','''        flat(ax,(C[0],C[2]),u,w,8,F.NAVY,1.2,"α=%.0f°（3D）"%r["alpha"],off=-5,fsize=6.8)''')
t=t.replace('''fig.text(0.5,0.005,
         "????? x?z ?????? ???????????????????????? 3D ????"
         "? ???????????????? n_O ????",
         ha="center",fontproperties=F.FONT,fontsize=7.0,color="#4b5563")''','''fig.text(0.5,0.004,
         "注：α 弧线为 x–z 平面投影，只帮助读方向；图中 α 数值取自三维杆轴与三维视线的夹角。θ 为镜尖→目标的视 线与目标法向 n_O 的夹角。",
         ha="center",fontproperties=F.FONT,fontsize=7.0,color="#4b5563")''')
p.write_text(t,encoding='utf-8')
print('patched',p)

p=Path('sim/make_fig_v5_insertion.py'); t=p.read_text(encoding='utf-8')
t=t.replace('''fig.suptitle("图 5  沿杆进退：在 55–130 mm 可用视距内 θ 只变约 2°，不能当入射角杠杆；极端的 θ 改善伴随视距塌陷",
             fontproperties=F.FONT_B,fontsize=10.6)''','''fig.suptitle("图 5  沿杆进退：多数 0°/30° 组 θ 仅变 0–2°；70°/κ=1 可出现更大变化，但常以视距或可用像元下降为代价",
             fontproperties=F.FONT_B,fontsize=9.4)''')
t=t.replace('''axes[0].text(-58,66,"θ_max=65°",fontsize=6.8,color=F.INK,fontproperties=F.FONT)''','''axes[0].text(-58,66,"θ_max=65°",fontsize=6.8,color=F.INK,fontproperties=F.FONT)
axes[0].set_ylim(38,90)''')
t=t.replace('''axes[1].text(-58,120,"优选视距带 55–130 mm",fontsize=6.8,color=F.NAVY,fontproperties=F.FONT)''','''axes[1].text(-58,122,"优选视距带 55–130 mm",fontsize=6.8,color=F.NAVY,fontproperties=F.FONT)
axes[1].set_ylim(45,140)''')
p.write_text(t,encoding='utf-8')
print('patched',p)

p=Path('sim/make_fig_v5_roll.py'); t=p.read_text(encoding='utf-8')
t=t.replace('''ax.text(0.02,0.06,"电子消旋只消“相机安装”滚转；\\n斜视镜的注视方向变化仍留下真实倾角",transform=ax.transAxes,
        fontsize=6.2,color="#4b5563",fontproperties=F.FONT,va="bottom")''','''ax.text(0.02,0.06,"三角=摆正滚转（up）；圆点=瞄准滚转（aim）。\\n消旋后 aim 的残留倾角≈0°；未消旋时滚转进入画面。",transform=ax.transAxes,
        fontsize=6.2,color="#4b5563",fontproperties=F.FONT,va="bottom")''')
t=t.replace('''ax.set_title("(c) 左=瞄准滚转；右=摆正滚转（三角）",fontproperties=F.FONT_B,fontsize=8.8)''','''ax.set_title("(c) 消旋后：左=瞄准滚转；右=摆正滚转（三角）",fontproperties=F.FONT_B,fontsize=8.8)''')
t=t.replace('''fig.suptitle("图 4  30°/70° 镜的滚转代价：瞄准需要大角度自转，画面地平线随之倾斜",
             fontproperties=F.FONT_B,fontsize=11.4)''','''fig.suptitle("图 4  30°/70° 镜的滚转代价：不消旋时画面倾角中位 127°/145°；电子消旋后瞄准滚转近似归零",
             fontproperties=F.FONT_B,fontsize=10.2)''')
p.write_text(t,encoding='utf-8')
print('patched',p)