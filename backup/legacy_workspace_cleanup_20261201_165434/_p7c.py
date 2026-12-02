import io
p = "report/_v6sections/sec7.md"
lines = io.open(p, encoding="utf-8").read().splitlines()
lines[197] = "### 7.10 与上一版的结论反转"
lines[203] = "| κ=1 主网格 30° 的优势 | 曾在三个上腹端口均领先 | 仅 U_mid 11/80、U_right 19/80；U_left 0 | 圆弧后翻使目标后移与法向变化不同；平进镜端口对 30° 的可达性更苛刻 |"
lines[204] = "| κ=0 的 30° 优势 | U_mid/U_right 与 0° 相同，U_left 有优势 | U_mid/U_right 相同；U_left 仍只有 30° 可行 | 固定床面机制未变，但网格分母与首次暴露口径改为 80 状态 |"
lines[205] = "| 70° 镜 | κ=1 有部分端口可用 | U_right 19/80，与 30° 并列；其余端口 0 | 70° 在特定端口仍可用，“70° 一定更差”被证伪 |"
lines[206] = "| 沿杆进退 | κ=1 可改 θ 但视距压缩 | 30° 最优 Δs=0；+20 mm 时 θ 降但 V 掉到 0.407 | 平进镜 + 向下俯视的工作点更窄 |"
lines[207] = "| 闭环 QP | 上一版中 C 明显领先，B2/B3 仍有部分成功 | κ=1 C=75%、B0=10%、B2=0%、B3=0% | 新几何下“只追遮挡”与“先拉后追”都失效；固定镜因离线 oracle 仍能拿 10% |"
lines[208] = "| 实时性 | 上一版只报告快层与端到端中位 | 在线 12.8–18.7 ms/步，但慢层 28–33 s | 快层更快，慢层更贵；不能只报一个数 |"
io.open(p, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
print("patched reversal table")
