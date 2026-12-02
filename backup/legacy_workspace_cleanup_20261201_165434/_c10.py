import io
s = io.open("report/_v5sections/sec10.md", encoding="utf-8").read()
s = s.replace("v5.1", "v6.0")
s = s.replace("v6.0 单进程下梯度+QP 中位 20.03 ms/步、端到端 25.79 ms/步（p99 28.66 ms），仅约 40 Hz；e55 并行墙钟会被拉长，不能直接当作实时性",
              "v6.0 的 C 在线 12.8–18.7 ms/步（κ=0/1），但慢层一次 28–33 s；B2o 为 808–995 ms/步的离线 oracle")
s = s.replace("v6.0 只保留 κ=0/1 两个物理边界", "v6.0 只保留 κ=0/1 两个物理边界")
s = s.replace("§7.3/§7.9", "§7.3/§7.7")
io.open("report/_v6sections/sec10.md", "w", encoding="utf-8", newline="\n").write(s)
print("sec10")
