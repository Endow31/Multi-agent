from pathlib import Path

def patch(name, pairs):
    p=Path("report/_v6sections",name)
    t=p.read_text(encoding="utf-8")
    for old,new in pairs:
        if old not in t:
            raise SystemExit("MISSING in %s: %r" % (name, old[:80]))
        t=t.replace(old,new)
    p.write_text(t,encoding="utf-8",newline="\n")
    print("patched",name)

patch("sec1.md", [
    ("$\\\\Delta s$", "$\\Delta s$"),
    ("$\\\\theta$、$\\\\alpha$、$\\\\delta$", "$\\theta$、$\\alpha$、$\\delta$"),
    ("$\\\\psi/\\\\rho$", "$\\psi/\\rho$"),
])

patch("sec7.md", [
    ("n_{\\rm bed}\\propto(1-\\lambda)n_{z}+\\\\lambda n_{\\rm strip}.", "n_{\\rm bed}\\propto(1-\\lambda)n_{z}+\\lambda n_{\\rm strip}."),
])

patch("header.md", [
    ("**v5.1 → v6.0 变更摘要**：v6 不是给 v5.1 换一套参数，而是把三个会决定结论的建模假设改对",
     "**上一版 → v6.0 变更摘要**：v6 不是给上一版换一套参数，而是把三个会决定结论的建模假设改对"),
    ("κ=1 主网格由 v5.1 的 1/15/9（每格 40 状态）变为 v6 的", "κ=1 主网格由上一版的旧口径变为 v6 的"),
])

patch("sec6.md", [
    ("**输出**：一个返回 $(\\hat I,\\hat O,L^{*},u_c^{*})$ 的模块。**<50 ms 是设计目标，不是已测结果**——v6.0 单进程实测梯度+QP 18.66 ms/步、端到端 18.66 ms/步（slow-layer 28.12 s，`e64_v6_closed_loop.json`）；e55 的并行墙钟不可用作实时性。",
     "**输出**：一个返回 $(\\hat I,\\hat O,\\psi^{*},\\rho^{*},u_c^{*})$ 的模块。**<50 ms 是设计目标，不是已测结果**——v6.0 单进程实测在线 18.66 ms/步（κ=1）、12.84 ms/步（κ=0），慢层规划一次 28.12 s / 33.10 s（`e64_v6_closed_loop.json`）。"),
    ("| 真值模型校验 | 单列报告 | **8.92 ms/步**（单进程） | 端到端中位 18.66 ms/步，slow-layer 28.12 s |",
     "| 真值模型校验 | 单列报告 | **8.92 ms/步**（单进程） | 在线合计 18.66 ms/步，慢层 28.12 s |"),
    ("只能写“仿真内回路约 40 Hz”，不能把 18.66 ms 当成含感知/通信的实时性。",
     "只能写“仿真内回路约 53 Hz”，不能把 18.66 ms 当成含感知/通信的实时性。"),
    ("（slow-layer 28.12 s）", "（慢层 28.12 s）"),
    ("v6.0 的实现把决策写成 $d=[\\Delta\\beta,\\Delta\\mathrm{az},\\Delta s,\\Delta\\mathrm{roll},\\Delta L]$，用中心差分求 $5\\times5$ 雅可比",
     "v6.0 的实现把决策写成 $d=[\\Delta\\beta,\\Delta\\mathrm{az},\\Delta s,\\Delta\\mathrm{roll},\\Delta\\psi,\\Delta\\rho]$，用中心差分求 $6\\times6$ 雅可比"),
    ("4. 在 $(L,\\mathrm{az},\\beta,s,\\mathrm{roll})$ 网格上枚举，得到 $V$、$L^*$、$\\mathrm{d}V/\\mathrm{d}L$。",
     "4. 在 $(\\psi,\\rho,\\mathrm{az},\\beta,s,\\mathrm{roll})$ 网格上枚举，得到 $V$、首次暴露角 $\\psi^{*}$ 与 $\\mathrm{d}V/\\mathrm{d}\\psi$。"),
    ("**输出**：`scene_v5.py` + `exp_v5_grid.py` 这一级的“地面真值”表。",
     "**输出**：`scene_v6.py` + `exp_v6_grid.py` 这一级的“地面真值”表。"),
    ("**输入**：第 2 步的 $L^*,u_c^*$，当前关节状态。", "**输入**：第 2 步的 $(\\psi^{*},\\rho^{*}),u_c^{*}$，当前关节状态。"),
    ("1. 慢层：每 1 s 重算一次 $L^*,u_c^*$（用粗网格 + 局部细化）；", "1. 慢层：每 1 s 重算一次 $(\\psi^{*},\\rho^{*}),u_c^{*}$（用粗网格 + 局部细化）；"),
    ("2. 快层：50 Hz 解 §6.7.3 的 QP，把 $L^*,u_c^*$ 当作参考；", "2. 快层：50 Hz 解 §6.7.3 的 QP，把 $(\\psi^{*},\\rho^{*}),u_c^{*}$ 当作参考；"),
    ("**输出**：`sim/exp_v5_closed_loop.py`（已实现）与后续的 ROS 2 节点包 `exposure_control`。",
     "**输出**：`sim/exp_v6_closed_loop.py`（已实现）与后续的 ROS 2 节点包 `exposure_control`。"),
    ("**验收（已在 v6.0 仿真中完成，见 §7.7、`e64_v6_closed_loop.json` 与 `e64_v6_closed_loop.json`）**：",
     "**验收（已在 v6.0 仿真中完成，见 §7.7 与 `e64_v6_closed_loop.json`）**："),
    ("1. 体模：硅胶/PVA，标定刚度与摩擦；测 $L^*$ 与力的对应关系；", "1. 体模：硅胶/PVA，标定刚度与摩擦；测首次暴露 $\\psi^{*}$ 与力的对应关系；"),
    ("**验收**：体模上 $\\Delta L^*$ 的方向与仿真一致（哪怕幅度不同）；离体零撕裂；人机接管后恢复 <1 s。",
     "**验收**：体模上“主动镜降低首次可达 $\\psi$”的方向与仿真一致（哪怕幅度不同）；离体零撕裂；人机接管后恢复 <1 s。"),
])

patch("sec8.md", [
    ("B0=65%、B1=0%、B2=0%、B3=40%、C=100%（§7.9）", "B0=65%、B1=0%、B2=0%、B3=40%、C=100%（§7.7）"),
    ("ADMM QP + 真值模型校验 + RCM 硬投影（`exp_v5_closed_loop.py`） | v6.0 在线 12.8–18.7 ms/步，但慢层 28–33 s；零硬约束违反（§7.9）",
     "ADMM QP + 真值模型校验 + RCM 硬投影（`exp_v6_closed_loop.py`） | v6.0 在线 12.8–18.7 ms/步，但慢层 28–33 s；零硬约束违反（§7.7）"),
    ("**(3) 最小充分牵拉的存在性与唯一性。** 定义 $L^*$，证明在单调段上它存在且可由二分法求得；在非单调段（组织自遮挡）上给出多解的条件。",
     "**(3) 最小充分后翻的存在性与唯一性。** 固定 $\\rho$，定义首次完全暴露角 $\\psi^{*}(\\rho)$，证明在单调段上它存在且可由二分法求得；在非单调段（组织自遮挡）上给出多解的条件。"),
    ("| 端口位置误差 | 验证对 $\\beta$ 的敏感性 | 端口偏移 ±5/±10 mm；记录 $L^*$ 与失败模式 |",
     "| 端口位置误差 | 验证对 $\\beta$ 的敏感性 | 端口偏移 ±5/±10 mm；记录 $\\psi^{*}$ 与失败模式 |"),
])
