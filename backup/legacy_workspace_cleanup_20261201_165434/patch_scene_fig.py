from pathlib import Path
p=Path('sim/make_fig_v5_scene.py')
s=p.read_text(encoding='utf-8')
# replace caption/footer to make explicit which angle is which and add instrument pose card
s=s.replace('''F.txt(axc,0.02,0.98,"这一帧到底长什么样",size=10.0,weight="bold",va="top")
cards=[
    ("端口",F.TEAL,"(%.0f, %.0f, %.0f) mm\\n仰角 β=%.1f°"%(PORT[0],PORT[1],PORT[2],beta)),
    ("镜尖 C",F.INK,"(%.0f, %.0f, %.0f) mm\\n杆长 %.0f mm"%(TIP[0],TIP[1],TIP[2],np.linalg.norm(TIP-PORT))),
    ("光轴 n",F.RED,"(%.2f, %.2f, %.2f)\\nroll=%.1f°"%(axis[0],axis[1],axis[2],ROLL)),
    ("目标 O",F.GREEN,"(%.1f, %.1f, %.1f) mm\\nκ=%.0f，L=%.0f mm"%(t[0],t[1],t[2],KAPPA,L)),
]
y=0.86
for name,col,body in cards:
    F.txt(axc,0.03,y,name,size=8.6,color=col,weight="bold",va="top")
    F.txt(axc,0.03,y-0.055,body,size=7.8,color=F.INK,va="top",linespacing=1.35)
    y-=0.20''','''F.txt(axc,0.02,0.98,"器械位姿（这一帧）",size=10.0,weight="bold",va="top")
cards=[
    ("端口 P（RCM）",F.TEAL,"(%.0f, %.0f, %.0f) mm\\n杆轴仰角 β=%.1f°（平进镜）"%(PORT[0],PORT[1],PORT[2],beta)),
    ("镜尖 C",F.INK,"(%.0f, %.0f, %.0f) mm\\n杆长 %.0f mm"%(TIP[0],TIP[1],TIP[2],np.linalg.norm(TIP-PORT))),
    ("光轴 n",F.RED,"(%.2f, %.2f, %.2f)\\n机械 roll=%.1f°，δ=30°"%(axis[0],axis[1],axis[2],ROLL)),
    ("目标 O / 法向",F.GREEN,"O=(%.1f, %.1f, %.1f) mm\\nn_O=(%.2f, %.2f, %.2f)\\nκ=%.0f，L=%.0f mm"%(t[0],t[1],t[2],n[0],n[1],n[2],KAPPA,L)),
]
y=0.84
for name,col,body in cards:
    F.txt(axc,0.03,y,name,size=8.6,color=col,weight="bold",va="top")
    F.txt(axc,0.03,y-0.052,body,size=7.4,color=F.INK,va="top",linespacing=1.32)
    y-=0.215''')
s=s.replace('''"端口 %s=(%.1f, %.1f, %.1f) mm，β=%.1f°（20–35° 平进镜），镜尖 C，光轴 n 与杆轴夹角 δ=30°，"
         "κ=%.0f，L=%.0f mm。" % (PORT_NAME, PORT[0], PORT[1], PORT[2], beta, KAPPA, L),''','''"端口 %s=(%.1f, %.1f, %.1f) mm；杆轴仰角 β=%.1f°（20–35° 平进镜）；镜尖 C；"
         "光轴 n 与杆轴夹角 δ=%.0f°；θ 是视线 C→O 与目标法向 n_O 的夹角；α 是杆轴与视线的夹角。κ=%.0f，L=%.0f mm。"
         % (PORT_NAME, PORT[0], PORT[1], PORT[2], beta, DELTA, KAPPA, L),''')
p.write_text(s,encoding='utf-8')
print('patched scene fig')
