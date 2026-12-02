import io
p='report/_v4sections/sec1.md'
t=io.open(p,encoding='utf-8').read()
t=t.replace('| 镜头视距 | 45–105 mm | 3–10 cm | 腹腔镜典型工作距离 |','| 镜头视距 | 55–130 mm（优选带） | 5.5–13 cm | 腹腔镜精细解剖工作距离；带外平滑降分 |')
t=t.replace('| 镜尖仰角 $\\mathrm{el}$ | 10–70° | 斜视观察 | 取 30° 附近为标称位姿（注意：这是镜尖位置，不是镜杆倾角） |','| 镜杆仰角 $\\beta$ | 22–35° | 斜向平进镜 | 符合腹腔镜胆囊切除的脐部/脐旁入路；不是镜尖仰角 |')
t=t.replace('**禁止**把“横移镜尖”当作独立自由度：v5 与 v4 一样，镜尖必须绕端口转，不能像可弯镜头那样自由平移。也不能把“沿杆进退”当作改善入射角的主要手段——`e52` 显示多数 0°/30° 组的 θ 只变 0–2°。','**禁止**把“镜尖横移”当作独立自由度：v5 与 v4 一样，镜尖必须绕端口转，不能像可弯镜头那样自由平移。也不能把“沿杆进退”当作改善入射角的主要手段——`e52` 显示多数 0°/30° 组的 θ 只变 0–2°。')
# remove the duplicate figure 3 from chapter 1? keep it as the preview and drop from ch7
# correct table wording for L_low
t=t.replace('**换端口/换镜型都不能改变 L=0 的覆盖问题**：所有组合在 L=0 都没有可行姿态。κ=0 是暴露 0；κ=1 是目标仍在床面附近、镜尖必须钻到很低且保持向下俯视，4-DoF 搜索无解。','**换端口/换镜型都不能改变 L=0 的覆盖问题**：所有组合在 L=0 都没有可行姿态。κ=0 是暴露 0；κ=1 是目标仍在床面附近、镜尖必须钻到很低且保持向下俯视，4-DoF 搜索无解。')
io.open(p,'w',encoding='utf-8',newline='\n').write(t)
# sec0 references: 图 4/5/6/7
p='report/_v5sections/sec0.md'
t=io.open(p,encoding='utf-8').read()
t=t.replace('（§7.7、图 5）','（§7.7、图 6）')
t=t.replace('（§7.8、图 4）','（§7.8、图 5）')
t=t.replace('（§7.9、图 6）','（§7.9、图 7）')
io.open(p,'w',encoding='utf-8',newline='\n').write(t)
# sec8 reference
p='report/_v5sections/sec8.md'
t=io.open(p,encoding='utf-8').read()
t=t.replace('（§7.8、图 4）','（§7.8、图 5）')
io.open(p,'w',encoding='utf-8',newline='\n').write(t)
# sec11: remove numbering from timetable
p='report/_v4sections/sec11.md'
t=io.open(p,encoding='utf-8').read()
t=t.replace('![图 9 24 个月时间表]','![24 个月时间表（非证据图）]')
io.open(p,'w',encoding='utf-8',newline='\n').write(t)
# header: e57 + e50-e57
p='report/_v5sections/header.md'
t=io.open(p,encoding='utf-8').read()
t=t.replace('全部仿真用 `e50–e56` 重跑，全部证据图重绘，正文、表格、图注与 JSON 逐项对齐。','全部仿真用 `e50–e57` 重跑，全部证据图重绘，正文、表格、图注与 JSON 逐项对齐。')
io.open(p,'w',encoding='utf-8',newline='\n').write(t)
print('text fixes done')