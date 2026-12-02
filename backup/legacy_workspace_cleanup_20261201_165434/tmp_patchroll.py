from pathlib import Path
p=Path('sim/make_fig_v5_roll.py'); t=p.read_text(encoding='utf-8')
t=t.replace('''import json, os, sys
import numpy as np''','''import json, os, sys
from matplotlib.lines import Line2D
import numpy as np''')
t=t.replace('''ax.set_ylabel("残留地平线倾角 |φ| (°)",fontproperties=F.FONT)
ax.set_title("(c) 消旋后：左=瞄准滚转；右=摆正滚转（三角）",fontproperties=F.FONT_B,fontsize=8.8)
ax.grid(alpha=0.15)
ax.text(0.02,0.06,"三角=摆正滚转（up）；圆点=瞄准滚转（aim）。\\n消旋后 aim 的残留倾角≈0°；未消旋时滚转进入画面。",transform=ax.transAxes,
        fontsize=6.2,color="#4b5563",fontproperties=F.FONT,va="bottom")''','''ax.set_ylabel("残留地平线倾角 |φ| (°)",fontproperties=F.FONT)
ax.set_title("(c) 消旋后：左=瞄准滚转；右=摆正滚转（三角）",fontproperties=F.FONT_B,fontsize=8.8)
ax.grid(alpha=0.15)
ax.legend(handles=[Line2D([0],[0],marker="o",ls="",color=F.INK,label="瞄准滚转 aim"),
                   Line2D([0],[0],marker="^",ls="",color=F.INK,label="摆正滚转 up")],
          frameon=False,fontsize=6.2,prop=F.FONT,loc="center right")
ax.text(0.02,0.04,"消旋后 aim/up 的残留倾角都在 0° 附近；\\n未消旋时滚转直接进入画面（图 a）。",transform=ax.transAxes,
        fontsize=6.2,color="#4b5563",fontproperties=F.FONT,va="bottom")''')
p.write_text(t,encoding='utf-8')
print('patched')