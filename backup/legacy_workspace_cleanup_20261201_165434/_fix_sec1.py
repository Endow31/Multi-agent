import io
p="report/_v6sections/sec1.md"
s=io.open(p,encoding="utf-8").read()
line="![图 3 v6 主网格：4 端口 × 0°/30°/70° × κ=0/1（颜色越深越好）](../figures/fig26_v6_grid_port_scope_kappa.png)\n"
assert line in s
s=s.replace(line,"")
s=s.replace("图 3(a)(b) 的颜色","§7.3 图 3(a)(b) 的颜色")
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("removed duplicate fig3 embed from sec1")
