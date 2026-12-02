import io
p = "report/_v6sections/sec5.md"
lines = io.open(p, encoding="utf-8").read().splitlines()
i = 37
assert lines[i].startswith("3. **")
lines[i] = ("3. **杠杆选择（§1.2.2 的判据落地）**：快层不是把 "
            "$(\\Delta\\beta,\\Delta\\mathrm{az},\\Delta s,\\Delta\\mathrm{roll},\\Delta\\psi,\\Delta\\rho)$ "
            "一视同仁地优化，而是**先判瓶颈再选动作**——入射角/构图不足时优先**绕端口重摆镜杆**、"
            "必要时换端口或换镜型；**沿杆进退首先作为视距调节，不能当作稳定的入射角手段**"
            "（`e63` 显示 κ=1、30° 镜的可用工作点是 Δs=0，V 中位 0.960、视距 53–62 mm；"
            "Δs=+20 mm 虽把 θ 从约 60.4–61.5° 降到 51.2–54.0°，但视距压到 37.7–45.7 mm、"
            "V 中位掉到 0.407）；覆盖不足时才允许动牵拉。这一条把几何事实变成控制器的可行性约束，"
            "是本路线相对纯 QP 的具体增量。")
io.open(p, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
print(lines[i][:80])
