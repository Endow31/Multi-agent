from pathlib import Path
p=Path('sim/make_fig_v5_dx.py'); s=p.read_text(encoding='utf-8')
s=s.replace('''fig.colorbar(im,ax=ax,shrink=0.8,label="硬达标比例")''','''_cb=fig.colorbar(im,ax=ax,shrink=0.8)
_cb.set_label("硬达标比例",fontproperties=F.FONT)''')
s=s.replace('''axes[0].legend(frameon=False,fontsize=5.9,prop=F.FONT,ncol=2,loc="lower left")''','''axes[0].legend(frameon=False,fontsize=5.6,prop=F.FONT,ncol=2,loc="upper right",
               borderaxespad=0.2)''')
s=s.replace('''axes[0].set_ylim(-0.02,1.05); axes[0].grid(alpha=0.18)''','''axes[0].set_ylim(-0.02,1.10); axes[0].grid(alpha=0.18)''')
p.write_text(s,encoding='utf-8')
print('patched fig7')
