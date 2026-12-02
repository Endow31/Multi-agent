import io
p = "report/_v6sections/sec6.md"
lines = io.open(p, encoding="utf-8").read().splitlines()
for i, line in enumerate(lines):
    if line.strip() == "- 牵拉方向 $\\phi,\\theta$ 与幅值 $L$；":
        lines[i] = "- 翻折计划 $(\\psi,\\rho)$ 与侧向偏置；"
    if "选择 $V$ 最大且 $L$ 最小的候选" in line:
        lines[i] = line.replace("选择 $V$ 最大且 $L$ 最小的候选", "选择 $V$ 最大且 $\\psi$ 最小的候选")
io.open(p, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
print("sec6 L scrubbed")
