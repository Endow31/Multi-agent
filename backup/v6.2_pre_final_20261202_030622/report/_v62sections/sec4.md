## 4. 科学问题与形式化（v6.2）

### 4.1 核心科学问题

> 在 RCM 约束与软组织安全红线内，**抓持点 g、3D 牵拉 (ψ, ρ, lateral, yaw) 与 4-DoF 硬镜位姿** 如何联合决定“目标可见且可判读”的概率？当三者存在不可分解的耦合时，哪些自由度真正值得花预算？

### 4.2 决策变量

v6.2 的决策向量为 8 维：

$$\mathbf{x}=\big[\psi,\ \rho,\ \ell,\ \chi,\ \beta,\ a,\ s,\ r\big]\in\mathbb{R}^8$$

| 符号 | 含义 | 范围 |
|---|---|---|
| $\psi$ | 翻折角 | 0–150° |
| $\rho$ | 折痕半径 | 6–30 mm |
| $\ell$ | 侧向扫掠（lateral） | ±14 mm |
| $\chi$ | 牵拉方向偏航（yaw） | ±14° |
| $\beta$ | 镜杆仰角 | 20–35° |
| $a$ | 相对临床入路的方位角 | ±70° |
| $s$ | 插入深度 | 100–245 mm |
| $r$ | 机械滚转 | ±80° |

抓持点 $g$ 是**离散变量**，由慢层从 42 个候选点中选出，不进入快层连续 QP。

### 4.3 向量 Pareto 代价

$$\min_{\mathbf{x}}\ \mathbf{c}(\mathbf{x})=\big[c_{\text{pic}},\,c_{\text{tis}},\,c_{\text{tro}},\,c_{\text{skew}}\big]^\top$$

- $c_{\text{pic}}=6\,\mathbb{1}[\text{暴露}<0.995]+5\,\mathbb{1}[\text{lift}<0.78]+\min\big(2,\ 1.6\,\text{居中缺口}+0.9\,\text{视距缺口}+0.8\,\text{入射缺口}+0.9\,\text{roll 惩罚}\big)$
- $c_{\text{tis}}=1.5\,F_r/F_{\max}+0.6\,\varepsilon_{\max}/\varepsilon_{\text{safe}}$（主目标）
- $c_{\text{tro}}=0.5\,L_{\text{trocar}}/30+0.25\,|a|/35$
- $c_{\text{skew}}=0.20\,|r|/40+0.10\,|\chi|/18$

### 4.4 硬约束

| 约束 | 阈值 |
|---|---|
| 视距 | $35\le d\le 120$ mm |
| 入射角 | $\theta\le 65^\circ$ |
| 抓持力 | $F_r\le 0.42$ N |
| 最大主应变 | $\varepsilon_{\max}\le 0.22$ |
| 戳卡负荷 | $L_{\text{trocar}}\le 60$ |
| 目标 roll 残差 | $\le 24^\circ$（软死区 12°） |

### 4.5 三个可证伪假设

| 假设 | 判据 | v6.2 结果 |
|---|---|---|
| H1：抓点越远越省力 | 远端 $F_r$ 显著低于近端 | **成立**：0.257 vs 0.579 N |
| H2：3D 侧向开窗能在同拉力下买到更多暴露 | lateral 增大时暴露↑且 $F_r$↓ | **不成立**：应变↑、力基本不变 |
| H3：roll 对齐能显著改善画面端正度 | $\lvert\Delta\varphi\rvert$ 常态超过 12° | **不成立**：多数落在死区内 |
