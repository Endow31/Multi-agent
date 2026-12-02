from pathlib import Path
p=Path('sim/make_fig_v5_insertion.py'); s=p.read_text(encoding='utf-8')
s=s.replace('''fig.suptitle("图 5  沿杆进退：θ 确实会变（约 73°→36°），但代价是视距从 129 mm 塌到 10 mm；不能当免费杠杆",
             fontproperties=F.FONT_B,fontsize=11.0)''','''fig.suptitle("图 5  沿杆进退：在 55–130 mm 可用视距内 θ 只变约 2°，不能当入射角杠杆；极端的 θ 改善伴随视距塌陷",
             fontproperties=F.FONT_B,fontsize=10.6)''')
p.write_text(s,encoding='utf-8')
print('patched title')
