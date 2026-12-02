# -*- coding: utf-8 -*-
from pathlib import Path
h = Path("report/_v6sections/header.md")
t = h.read_text(encoding="utf-8")
anchor = "**升级前备份**：`backup/v6_pre_20261201_054201`（339 个文件，SHA256 清单校验 missing 0 / bad 0）"
add = anchor + "\n**本版完整备份**：`backup/v6.0_final_20261201_082059`（v6.0 代码、results、figures、report 与 README，含 SHA256 清单）"
if "**本版完整备份**" not in t:
    if anchor not in t:
        raise SystemExit("header anchor missing")
    t = t.replace(anchor, add, 1)
    h.write_text(t, encoding="utf-8", newline="\n")

r = Path("README.md")
t = r.read_text(encoding="utf-8")
anchor2 = "- 升级前备份：`backup/v6_pre_20261201_054201`（339 个文件，`MANIFEST_SHA256.csv` 校验 missing 0 / bad 0）。"
add2 = anchor2 + "\n- 本版完整备份：`backup/v6.0_final_20261201_082059`（算术同源代码、`sim/results`、`figures`、`report`、README；371 个文件，SHA256 清单逐项校验）。"
if "本版完整备份" not in t:
    if anchor2 not in t:
        raise SystemExit("README anchor missing")
    t = t.replace(anchor2, add2, 1)
    r.write_text(t, encoding="utf-8", newline="\n")
print("backup path recorded")
