# -*- coding: utf-8 -*-
from pathlib import Path
fixes = {
    "report/_v6sections/sec7.md": [
        ("| 1 | 7.00 ms | 10.01 ms | 8.94 ms | 19.03 ms/步 | 28.77 s（一次） |",
         "| 1 | 7.00 ms | 10.01 ms | 8.94 ms | 19.04 ms/步 | 28.77 s（一次） |"),
    ],
    "report/_v6sections/sec6.md": [
        ("在线 19.03 ms/步（κ=1）", "在线 19.04 ms/步（κ=1）"),
        ("**19.03 ms/步**（梯度 + QP + 校验，单进程）", "**19.04 ms/步**（梯度 + QP + 校验，单进程）"),
        ("在线合计 19.03 ms/步，慢层 28.77 s", "在线合计 19.04 ms/步，慢层 28.77 s"),
        ("梯度 + QP + 校验 19.03 ms", "梯度 + QP + 校验 19.04 ms"),
    ],
    "README.md": [
        ("在线 **19.03 ms/步**", "在线 **19.04 ms/步**"),
        ("在线 19.03/12.70 ms", "在线 19.04/12.70 ms"),
        ("C 的在线 12.70/19.03 ms/步", "C 的在线 12.70/19.04 ms/步"),
    ],
}
for name, pairs in fixes.items():
    p = Path(name); t = p.read_text(encoding="utf-8")
    for old, new in pairs:
        if old not in t: print("MISS", name, old[:60])
        t = t.replace(old, new)
    p.write_text(t, encoding="utf-8", newline="\n")
print("rounding fixed")
