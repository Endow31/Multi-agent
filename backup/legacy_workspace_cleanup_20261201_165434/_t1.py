import io
p = "report/_v6sections/sec1.md"
s = io.open(p, encoding="utf-8").read()
s = s.replace("### 1.2.4 主网格：κ=0 时镜型几乎无差别，κ=1 时 30° 只在特定端口领先", "### 1.2.4 主网格：κ=0 时镜型几乎无差别，κ=1 时 30° 只在特定端口领先（详见 §7.3）")
s = s.replace("图 3(a)(b)（见 §7.3）的颜色", "图 3(a)(b) 的颜色")
s = s.replace("不能把 κ=1、U_right 的 19/80 写成“30°/70° 镜普遍更好”", "不能把 κ=1、U_right 的 19/80 写成“30°/70° 镜普遍更好”")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("sec1 tidy")
