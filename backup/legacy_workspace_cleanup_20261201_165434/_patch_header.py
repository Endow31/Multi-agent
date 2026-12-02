# -*- coding: utf-8 -*-
from pathlib import Path
p = Path("report/_v6sections/header.md")
t = p.read_text(encoding="utf-8")
needle = "**配套材料**：`reference/`（55 条文献，48 篇唯一全文 PDF）、`sim/`（v6 主链：`flap_v6.py` + `scene_v6.py` + `exp_v6_*.py`）、`figures/`（当前证据图 1–7 + 架构图）"
add = needle + "\n**升级前备份**：`backup/v6_pre_20261201_054201`（339 个文件，SHA256 清单校验 missing 0 / bad 0）"
if "**升级前备份**" not in t:
    if needle not in t:
        raise SystemExit("header anchor not found")
    t = t.replace(needle, add, 1)
    p.write_text(t, encoding="utf-8", newline="\n")
print("header updated")
