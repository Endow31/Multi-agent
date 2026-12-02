import io
# Move the figure 3 preview to chapter 1 only; chapter 7 cites it instead of
# re-embedding it, so the PDF/HTML figure sequence stays consecutive.
p='report/_v5sections/sec7.md'
t=io.open(p,encoding='utf-8').read()
t=t.replace('''![图 3 端口 × 镜型 × 随动边界：κ=0 时 30° 镜不占优（0°=30°）；κ=1 时 30° 镜领先，0° 明显落后](../figures/fig19_v5_port_bevel_kappa.png)

''','''（图 3 已在 §1.2.4 给出；本节只补充逐状态数值，不重复嵌入同一 PNG。）

''')
t=t.replace('![图 7 横向偏移 × 镜型 × 耦合：κ=1 时 30° 镜在侧移后仍保留更多可救状态；κ=0 时镜型差异很小](../figures/fig23_v5_dx_reaim.png)','![图 4 横向偏移 × 镜型 × 耦合：κ=1 时 30° 镜在侧移后仍保留更多可救状态；κ=0 时镜型差异很小](../figures/fig23_v5_dx_reaim.png)')
t=t.replace('![图 5 沿杆进退：多数 0°/30° 组 θ 仅变 0–2°；70°/κ=1 可出现更大变化，但常以视距或可用像元下降为代价](../figures/fig21_v5_insertion.png)','![图 6 沿杆进退：多数 0°/30° 组 θ 仅变 0–2°；70°/κ=1 可出现更大变化，但常以视距或可用像元下降为代价](../figures/fig21_v5_insertion.png)')
t=t.replace('![图 4 30°/70° 镜的滚转代价：不消旋时画面倾角中位 127°/145°；电子消旋后瞄准滚转近似归零](../figures/fig20_v5_roll.png)','![图 5 30°/70° 镜的滚转代价：不消旋时画面倾角中位 127°/145°；电子消旋后瞄准滚转近似归零](../figures/fig20_v5_roll.png)')
t=t.replace('![图 7 横向偏移','![图 4 横向偏移')
t=t.replace('![图 6 真实硬镜','![图 7 真实硬镜')
# references in the narrative
t=t.replace('（§7.7、图 5）','（§7.7、图 6）')
t=t.replace('（§7.8、图 4）','（§7.8、图 5）')
t=t.replace('（§7.9、图 6）','（§7.9、图 7）')
io.open(p,'w',encoding='utf-8',newline='\n').write(t)
print('reordered sec7 figures')