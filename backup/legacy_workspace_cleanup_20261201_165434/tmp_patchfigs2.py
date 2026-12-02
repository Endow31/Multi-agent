from pathlib import Path
p=Path('sim/make_fig_v5_port_kappa.py'); t=p.read_text(encoding='utf-8')
t=t.replace('''fig.suptitle("图 3  端口 × 镜型 × 随动边界：κ=0 时镜型几乎无差别；κ=1 时 30° 镜把达标拉早，0° 在多数端口失败",
             fontproperties=F.FONT_B,fontsize=11.4)''','''fig.suptitle("图 3  端口 × 镜型 × 随动边界：κ=0 时 30° 镜不占优（0°=30°）；κ=1 时 30° 镜领先，0° 明显落后",
             fontproperties=F.FONT_B,fontsize=11.0)''')
p.write_text(t,encoding='utf-8')

p=Path('sim/make_fig_v5_closed_loop.py'); t=p.read_text(encoding='utf-8')
t=t.replace('''fig.suptitle("图 6  真实硬镜 + 耦合场景上的闭环 QP：C 达标但并非唯一；B2o 证明“只追遮挡 + 自由调镜”已很强",
             fontproperties=F.FONT_B,fontsize=10.4)''','''fig.suptitle("图 6  真实硬镜 + 耦合场景上的闭环 QP：C 达到 100%；但 B2/B2o 说明“多拉 + 重瞄”本身已很强",
             fontproperties=F.FONT_B,fontsize=10.4)''')
p.write_text(t,encoding='utf-8')

p=Path('sim/make_fig_v5_dx.py'); t=p.read_text(encoding='utf-8')
t=t.replace('''fig.suptitle("图 7  横向偏移 × 镜型 × 耦合：30° 镜的优势集中在 κ=1 的早期牵拉与侧移工况",
             fontproperties=F.FONT_B,fontsize=11.0)''','''fig.suptitle("图 7  横向偏移 × 镜型 × 耦合：κ=1 时 30° 镜在侧移后仍保留更多可救状态；κ=0 时镜型差异很小",
             fontproperties=F.FONT_B,fontsize=10.2)''')
p.write_text(t,encoding='utf-8')
print('ok')