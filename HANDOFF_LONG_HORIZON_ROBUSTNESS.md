# HANDOFF: 长程鲁棒性实验、去真值视觉前端验证与 T-RO 三联补充视频制作

> **项目根目录**：`/home/endow/projects/Multi-agent`
> **Python 解释器**：统一使用 `/home/endow/projects/Multi-agent/sofa_sim/.venv/bin/python`（内置 SOFA v26.06、PyOpenGL、pygame、SciPy、OSQP、Matplotlib、PIL，且系统已装 `ffmpeg`）。
> **定位**：面向 IEEE T-RO 审稿防线（Sim-to-Real 传感噪声、个体力学差异、术中刚度突变、去真值视觉闭环）以及真机/硅胶体模部署前最后一道纯软件长程压力测试。

---

## 0. 绝对红线（严格遵守）

1. **严禁修改以下受保护路径**：
   - `TRO/` 下全部文件（论文 `.tex`、`.pdf`、`.bib`、`figure/`、`editable/` 已定稿，一律不动）；
   - `touchx_sim_bundle_20261205/` 下全部原始文件（只读引用）；
   - v6.2 原始目录与文件（`README.md`, `SPEC_v62.md`, `sim/`, `figures/`, `tools/`, `backup/`, `reference/`, `report/TRO_report.*`）。
2. **禁止破坏现有默认行为**：如需在 `sofa_sim/v7_adaptive.py` 或 `sofa_sim/controller_adaptive_cbf.py` 增加噪声注入/延迟/刚度突变钩子，必须通过**默认关闭的可选参数**实现（如 `sensor_noise: dict | None = None`, `obs_delay_steps: int = 0`, `shock_cfg: dict | None = None`），保证不传参时与既有结果 100% 逐比特兼容。
3. **不要执行 `git commit` 或 `git push`**；严禁编造或美化数据，所有失败/安全违背须如实写入 JSON 与总结。
4. **图表统一规范**：Times New Roman 衬线字体（`font.family="serif"`, `font.serif=["Times New Roman", "Nimbus Roman"]`, `mathtext.fontset="stix"`），无文字重叠，人类可读方法名（不要在图上出现 `C_adaptive_cbf` 等代码下划线名）。

---

## 1. 四项长程任务规格（按顺序执行，每项独立落盘验收）

---

### Task A（最高优先）：去真值传感噪声与视觉延迟压力测试（Sim-to-Real Noise & Delay Stress Test）

**科学目的**：验证控制器在**真实硬件传感噪声与视觉延迟**下（不再依赖无噪 SOFA 几何真值）的闭环稳定性，并定量证明 **Theorem 1（Active-Subspace Robust DT-CBF）** 相比 Nominal DT-CBF 在真实噪声下的决定性安全优势。

**硬件噪声标定锚点**（匹配项目真实双目 30° 内镜 `1280×720, baseline=4.16 mm, f=791.1 px, 75 mm 理论深度分辨率 0.34 mm` 与 UR5 腕部 6 轴 F/T）：
- 在 `sofa_sim/exp_v7_sensor_noise.py` 中，向控制器观测到的 `obs`（注意：**安全验收 `hard_ok` 必须始终用真实的无噪 SOFA 物理状态判定**，绝不能用加噪观测糊弄！）注入四档渐进式复合噪声与延迟：
  1. `Clean`：无噪无延迟基线；
  2. `Mild (Hardware-Nominal)`：$\sigma_O = 0.5\text{ mm}$、$\sigma_{h} = 0.5\text{ mm}$、$\sigma_F = 0.02\text{ N}$、$\sigma_\varepsilon = 0.015$、$\sigma_d = 0.15\text{ mm}$、无延迟；
  3. `Moderate (2x-Noise + 1-Step Delay)`：$\sigma_O = 1.0\text{ mm}$、$\sigma_h = 1.0\text{ mm}$、$\sigma_F = 0.05\text{ N}$、$\sigma_\varepsilon = 0.03$、$\sigma_d = 0.30\text{ mm}$、视觉通道 $(\bm{O}, c_{\text{cov}})$ 延迟 1 步（50 ms）；
  4. `Severe (3x-Noise + 1-Step Delay + 10% Outlier)`：$\sigma_O = 1.5\text{ mm}$、$\sigma_h = 1.5\text{ mm}$、$\sigma_F = 0.08\text{ N}$、$\sigma_\varepsilon = 0.05$、$\sigma_d = 0.40\text{ mm}$、视觉延迟 1 步 + 10% 帧偶发 3 mm 质心毛刺。
- **测试矩阵**：
  - 场景：Benchmark 2 `L_low` 和 `U_mid`（精确物理硬边界 `1.50 N / 0.60 / 0.50 mm`）；
  - 方法：`Nominal DT-CBF (delta=0)`、`Robust DT-CBF (Thm. 1, beta=1.0)`、`Robust DT-CBF (Thm. 1, beta=1.5)`；
  - 每组 `seed = 0..9`（10 seeds × 2 ports × 4 noise levels × 3 methods = **240 trials**）。
- **产出文件**：
  - `sofa_sim/results/v7_sensor_noise_stress.json`
  - `sofa_sim/results/v7_sensor_noise_table.md`
  - `sofa_sim/figures/fig_v7_sensor_noise_stress.png` & `.pdf`（1×3 图：(a) 各噪声档下的真实硬安全率 %，(b) 可见度 $V$ 退化曲线，(c) 真实峰值力 $F_{\text{pk}}$ vs `1.50 N` 红线）。

---

### Task B（高优先）：跨个体软组织力学泛化与术中刚度突变测试（Domain Randomization & Mid-Trial Stiffness Shock）

**科学目的**：直接回应 T-RO 审稿人对“不同病人组织弹性模量差异大、筋膜粘连刚度未知、术中突发组织卡滞/刚度跳变时在线 RLS 能否自适应并守住硬安全”的质疑。

**实验设计**（新建 `sofa_sim/exp_v7_mechanics_generalization.py`，**控制器所有超参保持固定不重调**）：
1. **跨个体组织刚度扫描（B2 `L_low` & `U_mid`, 10 seeds）**：
   - 将胆囊杨氏模量相对默认值缩放 $s_E \in \{0.5\times, 1.0\times, 2.0\times, 3.0\times\}$（检查 `SofaGallbladderScene` 的 `young_modulus` 参数，如未暴露则以向后兼容默认值暴露）；
   - 将筋膜耦合增益/刚度缩放 $\kappa \in \{0.0, 0.5, 1.0, 2.0\}$；
   - 对比 `Serial (Fair)`、`Nominal DT-CBF`、`Robust DT-CBF (Thm. 1, beta=1.0)` 的安全率、可见度 $V$、峰值力 $F_{\text{pk}}$ 与收敛步数。
2. **术中刚度突变压力测试（Mid-Trial Stiffness Shock，对应论文 Section V-E Tier 1 夹紧筋膜条测试）**：
   - 在 B2 `L_low` 和 `U_mid`（10 seeds）运行到第 $k = 5$ 步时，**在线突然将筋膜耦合弹簧刚度乘以 `3.0×`**（通过实时修改 SOFA `SpringForceField.stiffness` 生效，模拟术中牵拉遇到致密粘连/瘢痕）；
   - 对比 `Nominal DT-CBF` vs `Robust DT-CBF (Thm. 1, beta=1.0, 1.5)`，记录突变前后的真实力 $F_r(k)$、RLS 创新残差 $\|\bm{e}_k\|$、$\lambda_{\max}(\bm{P}_{\mathcal{A},k})$ 恢复步数以及最终硬安全率。
- **产出文件**：
  - `sofa_sim/results/v7_mechanics_generalization.json`
  - `sofa_sim/results/v7_mechanics_generalization_table.md`
  - `sofa_sim/figures/fig_v7_mechanics_generalization.png` & `.pdf`（展示跨 $E/\kappa$ 泛化热图/折线 + 术中 $k=5$ 刚度突变时 RLS 创新残差尖峰与 Robust DT-CBF 零违背响应轨迹）。

---

### Task C（直接服务真机体模部署）：RGB 轻量视觉前端闭环相关性标定（RGB-to-State Prototype）

**科学目的**：摆脱“仅靠几何射线真值”的依赖，为即将到货的硅胶胆囊体模提前跑通一套极轻量、可在真机 20–30 Hz 运行的**纯图像视觉感知前端**，并在 SOFA 渲染的 30° 内镜 RGB 图像上验证其与几何真值的误差及抗光照/反光干扰能力。

**实现要求**（新建 `sofa_sim/vision_frontend_check.py`）：
1. 编写一个轻量、无重度深度学习依赖的 RGB 视觉提取函数 `extract_visual_observables(rgb_img)`（基于 OpenCV/NumPy HSV 颜色分割 + 形态学去噪，分别提取绿色胆囊、黄色胆囊管、红色胆囊动脉掩码）：
   - 输出 2-D 图像归一化居中误差 $(e_x^{\text{vis}}, e_y^{\text{vis}})$；
   - 输出 2-D 双管像素可见面积比与 2-D 胆囊管–动脉像素分离度 $d_{\text{sep}}^{\text{vis}}$；
   - 输出处理单帧耗时（ms，验证是否 `< 5 ms`）。
2. 在 B2 `L_low` 和 `U_mid`（各 5 seeds 的完整轨迹，共 ~150 帧）上，用 `render_scope_rgb(..., draw_overlay=False)` 渲染真实 RGB 帧，同时叠加合成**真实内镜常见视觉干扰**（亮度漂移 $\pm 25\%$、局部高光镜面反射斑块、高斯图像噪声），统计：
   - $(e_x^{\text{vis}}, e_y^{\text{vis}})$ 相对几何真值 $(e_x, e_y)$ 的 MAE / RMSE 与 Pearson 相关系数 $r$；
   - 将视觉前端估计的 $(e_x^{\text{vis}}, e_y^{\text{vis}})$ 直接接入 `Ours (Robust Thm. 1)` 做 **5 seeds 真实 RGB 图像闭环伺服测试**（视觉闭环 vs 几何真值闭环对比）。
- **产出文件**：
  - `sofa_sim/results/v7_vision_frontend_check.json`
  - `sofa_sim/results/v7_vision_frontend_summary.md`
  - `sofa_sim/figures/fig_v7_vision_frontend.png` & `.pdf`（展示原始 RGB / 含高光干扰 RGB / 分割掩码叠加 + 视觉 vs 真值散点相关图）。

---

### Task D（T-RO 补充视频素材）：真实双臂 3-D 实体 + 30° 内镜三联同步高清 MP4 视频

**科学目的**：制作一条可直接作为 **IEEE T-RO Supplementary Video** 提交的 1080p/720p 三联同步闭环动画，一次性直观展示真实 KUKA iiwa 7 + UR5/dVRK 420048 实体协同运动、滑动 RCM 约束与 30° 内镜暴露全过程。

**实现要求**（新建 `sofa_sim/make_dual_arm_video.py`，复用 `sofa_sim/render_dual_arm_setup.py` 的 STL/OpenGL 渲染逻辑）：
1. 选取 B2 `L_low`（seed 0 或 1，最能体现受限端口双臂协同）和 `U_mid`（seed 2，高可见度）的完整 `Ours (Full)` 闭环轨迹，对相邻步做平滑线性/样条插值（如每步插 4 帧，使视频流畅柔和，总长约 12–18 秒，20 fps）。
2. 每帧拼合**三联高清画面**（例如 `1920 × 640`）：
   - **左栏**：真实 KUKA iiwa 7 + UR5 + 420048 3-D STL 全景协同动画；
   - **中栏**：术区近景特写（420048 钳头提拉绿色胆囊 + 黄色胆囊管/红色动脉露出 + 蓝色 30° 镜杆过 RCM 戳卡 + 透明视锥）；
   - **右栏**：真实 SOFA 30° 腹腔镜第一视角画面（带封口双管 + 黄色安全视场圈），底部叠加简洁干净的实时指标条（Step $k$、Visibility $V$、Force $F_r$ / 1.50 N、Min Arm Clearance mm、RCM Error < 0.01 mm）。
3. 使用 `ffmpeg` 编码为 **VLC / 浏览器 / IEEE Xplore 全兼容 MP4**（`-c:v libx264 -profile:v baseline -level 4.0 -pix_fmt yuv420p -movflags +faststart`），并抽 3 帧关键帧静态图检查无黑屏、无穿模、无文字截断。
- **产出文件**：
  - `sofa_sim/videos/v7_dual_arm_3d_sync_L_low.mp4`
  - `sofa_sim/videos/v7_dual_arm_3d_sync_U_mid.mp4`（可选，时间充裕时一并生成）

---

## 2. 总验收报告

全部完成后，请生成 `sofa_sim/results/LONG_HORIZON_SUMMARY.md`，包含：
1. Task A–D 全部核心实测数字汇总表与异常/负结果诚实说明；
2. 每张生成图和视频关键帧的视觉检查结论；
3. `git status` 红线自检（确认 `TRO/`、`touchx_sim_bundle_20261205/` 和 v6.2 原目录零改动，且无任何 `git commit`）。
