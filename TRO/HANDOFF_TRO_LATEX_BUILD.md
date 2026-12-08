# HANDOFF: IEEE T-RO 路线 B 参考文献整理、IEEE 出版级矢量插图制作与 PDF 编译排版

> **工作目录**：`TRO/`（严格只修改 `TRO/` 内部文件；严禁修改 `sofa_sim/`、`report/` 或任何 v6.2 文件；不要执行 `git commit`）。
> **主稿路径**：`TRO/manuscript.tex`（已完成 `/ieee-writing` + `/humanizer` + `/ieee-figure-table` 全面精修：全斜体加粗向量 `\bm{}`、全 `\text{}` 文字下标、无 `\resizebox` 压缩的标准 IEEE 表格、Proposition 1 + Theorem 1 + KUKA iiwa 7 / UR5 / 双目内镜参数）。

---

## 任务 1：生成并校验 `TRO/references.bib`

1. 扫描 `TRO/manuscript.tex` 中所有 `\cite{...}` 引用键，确认 100% 覆盖无遗漏。
2. 以 `report/TRO_report_v7.md` 末尾已核实的 55 条真实参考文献为核心来源，补全 2024 T-RO 条目 `hu2024organ`（J. Hu, D. Jones, and M. Dogar, "Automating Organ Conformation in Robotic Surgery," *IEEE Trans. Robot.*, 2024）与 `zhou2024dualarm`（Z. Zhou et al., "Enabling Versatility and Dexterity of the Dual-Arm Manipulators: A General Framework Toward Universal Cooperative Manipulation," *IEEE Trans. Robot.*, vol. 40, pp. 2024–2045, 2024 — 请核实精确信息，绝不编造），重写 `TRO/references.bib`。
3. 使用 `{...}` 保护 IEEE 标题中的大写缩写（`{RCM}`, `{CBF}`, `{SOFA}`, `{CVS}`, `{3-D}`, `{RLS}`, `{OSQP}`）。

---

## 任务 2：按 IEEE Figure Contract 制作 5 张出版级插图（存入 `TRO/figure/`）

所有图表必须满足 **IEEE Figure & Table Standards**：
- **字号与可读性**：矢量 PDF（或 ≥300 DPI），在最终单栏 `3.5 in` / 双栏 `7.16 in` 缩放后，所有坐标轴、刻度、图例文字 **≥ 7.5 pt**，绝不靠缩图硬塞；
- **灰度与色盲可区分性**：使用色盲友好配色（如 Okabe–Ito / 蓝-橙-绿-灰）+ 不同线型/填充纹理（hatch），黑白打印仍清晰可辨；
- **零遮挡**：图例置顶或置底外侧，严禁压住柱顶数值或曲线；所有坐标轴标明单位与方向；
- **数据来源**：所有数据图（Fig. 4、Fig. 5）必须直接从 `sofa_sim/results/*.json` 程序化读取，严禁手抄数字。

请制作以下 5 张图：

1. **`TRO/figure/Fig1_problem.pdf`**（单栏 `3.5 × 2.3 in`，矢量图）：
   - **Core claim**：展示自诱导筋膜耦合（$\kappa=1$）与 30° RCM 几何导致的 U 型过度牵拉权衡。
   - **面板设计**：左半部分画出梨形胆囊 + 弯曲肝床 + 双向筋膜弹簧 + 黄色胆囊管 / 红色胆囊动脉 + 30° 刚性腹腔镜（经戳卡 RCM）+ 牵拉钳；右半小插图画“牵拉位移 vs 可见度 $V$ / 牵拉力 $F_r$”的 U 型退化曲线示意。
2. **`TRO/figure/Fig2_architecture.pdf`**（双栏 `7.16 × 2.4 in`，矢量框图）：
   - **Core claim**：展示三层架构与 Proposition 1 / Theorem 1 的信号流。
   - **面板设计**：清晰三模块框图：**Slow Layer**（Fundus-only 抓点 + 初始取景）→ **Fast Layer**（7-D Smooth-Physics Online RLS 输出 $\hat{\bm{J}}_{\text{phys},k}, \bm{P}_k, \hat{\bm{\sigma}}_k$ + 30° RCM 解析链式法则，标注 `Prop. 1`）↔ **Co-Frequency Safety Layer**（活跃子空间投影 $\bm{P}_{\mathcal{A},k} \to \delta_{i,k}$ 嵌入 7-Barrier DT-CBF + 圆弧锥 + Camera Guard，标注 `Thm. 1` → 单次 OSQP → UR5 3-DoF 牵拉 + KUKA iiwa 4-DoF 30° 镜）。
3. **`TRO/figure/Fig3_b2_gallery.pdf`**（双栏 `7.16 in` 宽）：
   - **Core claim**：展示 Benchmark 2 真实解剖场景（初始遮挡 vs 协同暴露 vs 过度牵拉 + $\kappa=0/1$ 对比）。
   - **制作**：基于 `sofa_sim/figures/fig_v7_b2_gallery.png` 裁剪多余白边、统一无衬线子图标签 `(a)–(d)` 后导出高分辨率 PDF。
4. **`TRO/figure/Fig4_compare.pdf`**（双栏 `7.16 × 2.8 in`，矢量多面板柱状图）：
   - **Core claim**：在 B1 `L_low`、B2 `L_low`、B2 `U_mid` 上同时证明 100% 安全、4.6–6.8× 实时提速、受限端口优势与开阔端口无退化。
   - **面板设计**：1×4 紧凑面板（Visibility $V \uparrow$、Steady Force $F_{\text{fin}}$ [N] $\downarrow$、Hard Safety [\%] $\uparrow$、Step Time [ms] $\downarrow$），从 `sofa_sim/results/v7_adaptive_summary.json` 读取，柱顶带误差棒（±1 SD），顶部统一单行全局图例（与 `Table II` 人类可读方法名严格一致，不出现代码下划线名）。
5. **`TRO/figure/Fig5_ablations.pdf`**（双栏 `7.16 × 2.6 in`，矢量多面板图）：
   - **Core claim**：量化慢层、2-D 去噪（Prop. 1）、圆弧锥、DT-CBF、以及 RLS $\lambda$ 鲁棒性的边际贡献。
   - **面板设计**：从 `sofa_sim/results/v7_ablations_summary.json` 读取，1×3 面板：(a) Visibility $V$ & Coverage（凸显 `w/o Slow Layer` 归零）、(b) Peak Force $F_{\text{pk}}$ [N] & Hard Safety [\%]（凸显 `w/o DT-CBF` 跌至 70% 与 `w/o Arc Cone` 增力 31%）、(c) Camera Travel [deg] 对数或截断对比（凸显 `w/o 2-D Denoising` 暴涨 60×：227.8° vs 3.8°）+ RLS $\lambda \in \{0.80, 0.90, 0.98\}$ 鲁棒标注。

---

## 任务 3：将插图接入 `TRO/manuscript.tex` 并完整编译校验 PDF

1. 将 `TRO/manuscript.tex` 中 Fig.~1 / Fig.~2 的 `\fbox` 占位符替换为 `\includegraphics[width=\columnwidth]{figure/Fig1_problem.pdf}` 和 `\includegraphics[width=\textwidth]{figure/Fig2_architecture.pdf}`，并在 Section V（Experiments）合适位置插入 Fig.~3–5 及正文引用。
2. 严禁修改正文已精修的公式符号风格（保持全 `\bm{}` 斜体加粗向量 + 全 `\text{}` 文字下标，绝不引入 `\mathbf` 或 `\mathrm`）。
3. 在 `TRO/` 目录执行完整编译链：
   ```bash
   cd TRO && pdflatex -interaction=nonstopmode manuscript.tex && bibtex manuscript && pdflatex -interaction=nonstopmode manuscript.tex && pdflatex -interaction=nonstopmode manuscript.tex
   ```
4. 逐项验收 `.log` 与 PDF：
   - **0 个未定义引用**、**0 个 `??`**；
   - **0 个公式/表格越界**（检查 `.log` 中所有公式行与 4 张表均无 `Overfull \hbox (>5pt)`；如某张表略宽，微调 `\tabcolsep` 而非滥用 `\resizebox`）；
   - 用 `pdftoppm -png -r 150 manuscript.pdf /tmp/tro_page` 逐页抽查首页、公式页、表格页、插图页，确认公式斜体清爽、表格无挤压、图例无遮挡。
5. 汇报：页数、参考文献数、`.log` 中 `Overfull \hbox` 情况、每张图尺寸与视觉自检结论。不要执行 `git commit`。
