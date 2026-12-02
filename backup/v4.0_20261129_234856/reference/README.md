# 参考文献库说明

本目录共 **55 条文献记录**，其中 **48 篇含唯一全文 PDF**（已按 SHA-256 去重），**7 条仅有元数据**（受访问权限限制未获取全文，引用时以 DOI 为准）。`catalog.json` / `catalog.csv` / `references.bib` 由同一数据源生成，`fulltext` 字段与磁盘上的 PDF 严格一致。

## 状态图例

- **✅ 全文**：已下载可直接阅读的 PDF（`reference/<文件名>`）
- **— 仅元数据**：仅有完整书目信息（标题/作者/DOI/卷期页）

## 阅读顺序建议

若只有一周：读 **B（牵拉）→ C（持镜）→ A（MARL 起点）**，再读 **H（双臂形态）**。做方法时补 **E（安全）**；做实验时补 **D（形变感知）** 与 **F（仿真平台）**；写作时用 **G（CVS）** 定义任务成功。

## A. 多智能体协同 / 手术自主性总览

| 文献 | 年份 | 出处 | 全文 | 与本课题的关系 |
|---|---|---|---|---|
| Scheikl, *Cooperative Assistance in Robotic Surgery through Multi-Agent Reinforcement…* | 2021 | 2021 IEEE/RSJ International Conference on I… | ✅ | 方法学起点：双器械 MARL；但相机固定、奖励手工设计 |
| Attanasio, *Autonomy in Surgical Robotics* | 2021 | Annual Review of Control, Robotics, and Aut… | — | 手术自主性综述，提供 0–5 级自主性框架 |
| Schmidgall, *Will your next surgeon be a robot? Autonomy and AI in robotic surgery* | 2025 | Science Robotics | — | 下一代手术机器人展望（自主性路线图） |
| Schmidgall, *Surgical Gym: A high-performance GPU-based platform for reinforcement learn…* | 2024 | 2024 IEEE International Conference on Robot… | ✅ | SurgicalGym：大规模并行手术学习环境 |
| Shademan, *Supervised autonomous robotic soft tissue surgery* | 2016 | Science Translational Medicine | — | STAR：监督式自主软组织手术里程碑 |
| Pandya, *A Review of Camera Viewpoint Automation in Robotic and Laparoscopic Surgery* | 2014 | Robotics | ✅ | 手术机器人综述（历史脉络） |
| Saeidi, *Autonomous robotic laparoscopic surgery for intestinal anastomosis* | 2022 | Science Robotics | ✅ | 自主腹腔镜肠道吻合（活体） |
| Richter, *Open-Sourced Reinforcement Learning Environments for Surgical Robotics* | 2019 | arXiv | ✅ | 开源 dVRK RL 环境，早期原型可选 |

## B. 组织牵拉 / 暴露（核心竞争工作）

| 文献 | 年份 | 出处 | 全文 | 与本课题的关系 |
|---|---|---|---|---|
| Liang, *MEDiC: Autonomous Surgical Robotic Assistance to Maximizing Exposure for Di…* | 2024 | arXiv preprint arXiv:2409.14287 | ✅ | 最强单臂牵拉基线：固定立体相机，只优化暴露 |
| Liu, *Learning-Based Adaptive Control for Surgical Robotic Exposure Task on Defor…* | 2026 | Robotics: Science and Systems XXII | ✅ | 形变雅可比 + 质量弹簧；镜头手动预置（基线 B1 的现代版） |
| Chen, *Autonomous Deformable Tissue Retraction System Based on 2-D Visual Represen…* | 2025 | IEEE Transactions on Medical Robotics and B… | — | 非对称 RL 自主牵拉，仿真→真实；单臂 |
| Chen, *Contact-Aware Prediction for Reliable Autonomous Deformable Tissue Retracti…* | 2025 | IEEE Robotics and Automation Letters | — | 接触感知预测，前接触阶段建模；离体猪 |
| Schüßler, *Semi-Autonomous Robotic Assistance for Gallbladder Retraction in Surgery* | 2025 | IEEE Robotics and Automation Letters | — | 模仿学习 + 概率运动基元，胆囊牵拉半自主 |
| Mazza, *Supervised Mixture-of-Experts for Surgical Grasping and Retraction* | 2026 | Robotics: Science and Systems XXII | ✅ | 少于 150 次示教、仅立体图像的抓取/牵拉混合专家 |
| Ho, *Bayesian Retraction Optimization for Tissue Attachment Mapping in Surgical …* | 2026 | 2026 IEEE/RSJ International Conference on I… | ✅ | 贝叶斯 Hilbert 图 + 主动牵拉；目标是附着点建图 |
| Attanasio, *Autonomous Tissue Retraction in Robotic Assisted Minimally Invasive Surgery…* | 2020 | IEEE Robotics and Automation Letters | ✅ | 自主牵拉可行性研究（RA-L 2020） |
| Pore, *Learning from Demonstrations for Autonomous Soft-tissue Retraction* | 2021 | 2021 International Symposium on Medical Rob… | ✅ | GAIL 示教学习做牵拉；样本效率参考 |
| Pore, *Safe Reinforcement Learning using Formal Verification for Tissue Retraction…* | 2021 | 2021 IEEE/RSJ International Conference on I… | ✅ | 形式化验证 + 安全 DRL 做牵拉（本报告安全层的思想来源） |
| Meli, *Autonomous tissue retraction with a biomechanically informed logic based fr…* | 2021 | 2021 International Symposium on Medical Rob… | ✅ | 生物力学信息 + 逻辑框架的牵拉 |
| Singh, *Autonomous Soft Tissue Retraction Using Demonstration-Guided Reinforcement …* | 2023 | MICCAI 2023 AE-CAI Workshop | ✅ | 示教引导 RL；单臂 |
| Scheikl, *Movement Primitive Diffusion: Learning Gentle Robotic Manipulation of Defor…* | 2024 | IEEE Robotics and Automation Letters | ✅ | 运动基元扩散，轻柔操作可形变物体 |
| Abdelaal, *Force-Aware Autonomous Robotic Surgery* | 2025 | arXiv preprint arXiv:2501.11742 | ✅ | 力输入 ACT 做牵拉；证明“力必须进入观测” |

## C. 持镜 / 自主相机控制

| 文献 | 年份 | 出处 | 全文 | 与本课题的关系 |
|---|---|---|---|---|
| Banks, *AutoCam: Hierarchical Path Planning for an Autonomous Auxiliary Camera in S…* | 2026 | IEEE Transactions on Medical Robotics and B… | ✅ | 辅助相机分层路径规划，99.84% 可见率、6.8 ms；持镜侧最强基线 |
| Iyama, *Autonomous countertraction for secure field of view in laparoscopic surgery…* | 2024 | International Journal of Computer Assisted … | ✅ | 点云 CNN + RL 对抗牵引；牵引期间相机固定 |
| Wagner, *A learning robot for cognitive camera control in minimally invasive surgery* | 2021 | Surgical Endoscopy | ✅ | 认知相机控制临床研究，含手动接管；人机评估范式可借鉴 |
| Gruijthuijsen, *Robotic Endoscope Control Via Autonomous Instrument Tracking* | 2022 | Frontiers in Robotics and AI | ✅ | 器械自主跟踪镜控，可与牵拉联动 |
| Zhou, *Strategy-Supervised Autonomous Laparoscopic Camera Control via Event-Driven…* | 2026 | arXiv preprint arXiv:2602.20500 | ✅ | VLM + IBVS-RCM 持镜策略监督（预印本） |
| Zhou, *SurgLAT: Surgical Latent Attention Tracking for Depth-Aware Robotic Laparos…* | 2026 | arXiv preprint arXiv:2608.07876 | ✅ | 深度感知腹腔镜注意力跟踪 + RCM 控制（预印本） |
| Lin, *Autonomous Field-of-View Adjustment Using Adaptive Kinematic Constrained Co…* | 2024 | 2024 IEEE International Conference on Robot… | ✅ | RCM 约束下的自适应视野调整（ICRA 2024） |
| Chuang, *Active Vision Might Be All You Need: Exploring Active Vision in Bimanual Ro…* | 2025 | 2025 IEEE International Conference on Robot… | ✅ | 双臂操作中的主动视觉，论证“动相机”的价值 |
| Wang, *VisionSafeEnhanced VPC: Cautious Predictive Control with Visibility Constra…* | 2025 | arXiv preprint arXiv:2508.18937 | ✅ | 最接近的视野约束工作：CBF + 机会约束；纯持镜、无牵拉 |
| Gu, *Action-Grounded Tissue Affordance Enables Anticipatory Auto-Framing that Lo…* | 2026 | arXiv preprint arXiv:2608.02471 | ✅ | 临床 12 对胆囊切除（24 台）；预判式构图降低认知负荷；只动镜头 |
| Zhao, *Semantic-Coupled Perception Framework for Autonomous Laparoscope Control* | 2026 | IEEE Robotics and Automation Letters | ✅ | 手术阶段识别 + 运动补偿感知；阶段先验可作慢层输入 |
| Li, *Autonomous Laparoscope Control through Unified Mechanics-Based Representati…* | 2026 | arXiv preprint arXiv:2605.04408 | ✅ | 把位置/力/图像统一为等效力旋量，可借鉴量纲归一化 |
| Huber, *Homography-Based Visual Servoing with Remote Center of Motion for Semi-Auto…* | 2021 | arXiv preprint arXiv:2110.13245 | ✅ | 无需显式深度/位置的镜控；无标定场景备选 |

## D. 形变感知、重建与建模

| 文献 | 年份 | 出处 | 全文 | 与本课题的关系 |
|---|---|---|---|---|
| Henrich, *LUDO: Low-Latency Understanding of Deformable Objects Using Point Cloud Occ…* | 2025 | IEEE Transactions on Robotics | ✅ | 可形变组织重建（LUDO），ROI 定位与形变跟踪 |
| Zhu, *EndoGS: Deformable Endoscopic Tissues Reconstruction with Gaussian Splatting* | 2025 | Lecture Notes in Computer Science | ✅ | EndoGS：可形变组织的 Gaussian Splatting 重建 |
| Liang, *Real-to-Sim Deformable Object Manipulation: Optimizing Physics Models with …* | 2024 | 2024 IEEE International Conference on Robot… | ✅ | Real2Sim 可形变手术，sim-to-real 标定方法 |
| Li, *SuPer: A Surgical Perception Framework for Endoscopic Tissue Manipulation W…* | 2020 | IEEE Robotics and Automation Letters | ✅ | SuPer：手术感知（分割/深度） |
| Thach, *Learning Visual Shape Control of Novel 3D Deformable Objects from Partial-V…* | 2021 | arXiv preprint arXiv:2110.04685 | ✅ | 可形变点云的视觉形状控制 |
| Shinde, *JIGGLE: An Active Sensing Framework for Boundary Parameters Estimation in D…* | 2024 | arXiv preprint arXiv:2405.09743 | ✅ | JIGGLE：主动感知探索组织边界 |
| Kilmer, *Occupancy Network-Guided Autonomous Robotic Partial Nephrectomy* | 2026 | IEEE Transactions on Robotics | ✅ | 占用栅格 + 肾部分切除；T-RO 级真实验证标杆 |
| Lin, *Visuomotor Grasping with World Models for Surgical Robots* | 2025 | arXiv preprint arXiv:2508.11200 | ✅ | 视觉运动世界模型做手术抓取 |

## E. 安全约束与控制理论

| 文献 | 年份 | 出处 | 全文 | 与本课题的关系 |
|---|---|---|---|---|
| Marinho, *Active Constraints Using Vector Field Inequalities for Surgical Robots* | 2018 | 2018 IEEE International Conference on Robot… | ✅ | 向量场不等式安全滤波（本报告安全层的理论基础） |
| Pore, *Safe Reinforcement Learning using Formal Verification for Tissue Retraction…* | 2021 | 2021 IEEE/RSJ International Conference on I… | ✅ | 形式化验证 + 安全 DRL 做牵拉（本报告安全层的思想来源） |

## F. 仿真平台

| 文献 | 年份 | 出处 | 全文 | 与本课题的关系 |
|---|---|---|---|---|
| Scheikl, *Sim-to-Real Transfer for Visual Reinforcement Learning of Deformable Object…* | 2023 | IEEE Robotics and Automation Letters | ✅ | 可形变物体视觉 RL 的 sim-to-real |
| Yu, *Orbit-Surgical: An Open-Simulation Framework for Learning Surgical Augmente…* | 2024 | 2024 IEEE International Conference on Robot… | ✅ | Orbit-Surgical：GPU 并行手术仿真 |
| Schmidgall, *Surgical Gym: A high-performance GPU-based platform for reinforcement learn…* | 2024 | 2024 IEEE International Conference on Robot… | ✅ | SurgicalGym：大规模并行手术学习环境 |
| Richter, *Open-Sourced Reinforcement Learning Environments for Surgical Robotics* | 2019 | arXiv | ✅ | 开源 dVRK RL 环境，早期原型可选 |
| Scheikl, *LapGym -- An Open Source Framework for Reinforcement Learning in Robot-Assi…* | 2023 | arXiv | ✅ | LapGym：可形变组织 RL 框架（推荐主平台） |
| Dall’Alba, *FF-SRL: High Performance GPU-Based Surgical Simulation For Robot Learning* | 2024 | 2024 IEEE/RSJ International Conference on I… | ✅ | FF-SRL：GPU 高性能手术仿真 |
| Ou, *CRESSim-Neo: A Batched GPU Simulation Engine for Surgical Robotics and Robo…* | 2026 | arXiv | ✅ | CRESSim-Neo：批量 GPU 手术仿真引擎 |
| Xu, *SurRoL: An Open-source Reinforcement Learning Centered and dVRK Compatible …* | 2021 | 2021 IEEE/RSJ International Conference on I… | ✅ | SurRoL：dVRK 学习环境（RCM 精确、常用基线平台） |

## G. 临床评价标准（CVS）

| 文献 | 年份 | 出处 | 全文 | 与本课题的关系 |
|---|---|---|---|---|
| Sgaramella, *The critical view of safety during laparoscopic cholecystectomy: Strasberg …* | 2020 | Surgical Endoscopy | ✅ | CVS 多中心研究，任务成功判据的临床依据 |
| Li, *Automated Assessment of Critical View of Safety in Laparoscopic Cholecystec…* | 2023 | 2023 IEEE 11th International Conference on … | ✅ | CVS 自动评估（深度学习） |

## H. 双臂 / 切除+牵拉协同（形态最接近）

| 文献 | 年份 | 出处 | 全文 | 与本课题的关系 |
|---|---|---|---|---|
| Kim, *SRT-H: A hierarchical framework for autonomous surgery via language-conditi…* | 2025 | Science Robotics | ✅ | SRT-H：分层自主手术，长程任务的系统级参照 |
| Ge, *Autonomous System for Tumor Resection (ASTR) - Dual-Arm Robotic Midline Par…* | 2024 | IEEE Robotics and Automation Letters | — | ASTR：双臂肿瘤切除（舌部） |
| Smith, *A Supervised Autonomous Resection and Retraction Framework for Transurethra…* | 2025 | arXiv preprint arXiv:2511.08490 | ✅ | 经尿道前列腺剜除的切除 + 牵拉协同 |

## 仅有元数据的 7 条

| key | 文献 | 出处 | DOI |
|---|---|---|---|
| `chen2025tmr` | Autonomous Deformable Tissue Retraction System Based on 2-D Visual Representation and Asymmetric Reinforcement Learning for Robotic Surgery | IEEE Transactions on Medical Robotics and Bionics | 10.1109/TMRB.2025.3560399 |
| `ning2025contact` | Contact-Aware Prediction for Reliable Autonomous Deformable Tissue Retraction in Robotic Surgery | IEEE Robotics and Automation Letters | 10.1109/LRA.2025.3598639 |
| `schussler2025gallbladder` | Semi-Autonomous Robotic Assistance for Gallbladder Retraction in Surgery | IEEE Robotics and Automation Letters | 10.1109/LRA.2025.3577430 |
| `attanasio2020autonomy` | Autonomy in Surgical Robotics | Annual Review of Control, Robotics, and Autonomous Systems | 10.1146/annurev-control-062420-090543 |
| `haidegger2025nextsurgeon` | Will your next surgeon be a robot? Autonomy and AI in robotic surgery | Science Robotics | 10.1126/scirobotics.adt0187 |
| `shademan2016star` | Supervised autonomous robotic soft tissue surgery | Science Translational Medicine | 10.1126/scitranslmed.aad9398 |
| `astr2023` | Autonomous System for Tumor Resection (ASTR) - Dual-Arm Robotic Midline Partial Glossectomy | IEEE Robotics and Automation Letters | 10.1109/LRA.2023.3341773 |

> 这 7 条中，`chen2025tmr`、`ning2025contact`、`schussler2025gallbladder` 是本课题最直接的竞争者，建议通过机构订阅补齐；其余只影响背景叙述，不影响方法论证。

## 开放获取核查（2026-11-29）

对 7 条仅元数据的记录，已用 OpenAlex、Unpaywall、Semantic Scholar、arXiv、Europe PMC、NCBI BioC 与 EPFL DSpace API 逐条核查，结果保存在 `oa_audit.json`。结论如下：

| key | 状态 | 结论 |
|---|---|---|
| `chen2025tmr` | OpenAlex `closed`，Unpaywall `is_oa=false` | 需机构订阅；本课题最直接的竞争者，建议优先补 |
| `ning2025contact` | OpenAlex `closed`，Unpaywall `is_oa=false` | 需机构订阅；前接触阶段建模，建议优先补 |
| `schussler2025gallbladder` | EPFL 仓库 `metadata.only` | 仓库无 PDF bitstream；需机构订阅或联系作者 |
| `attanasio2020autonomy` | PoliMi 开放着陆页 | 脚本访问 403，可用浏览器手动下载 |
| `haidegger2025nextsurgeon` | PMC `PMC12836364` 有全文索引 | Europe PMC XML 500、出版社 PDF 403；可用浏览器从 PMC 读 |
| `astr2023` | PMC `PMC10824540` 有全文 | BioC JSON/XML 可取；PDF 被 PMC 中间页拦截 |
| `shademan2016star` | OpenAlex `closed`，Unpaywall `is_oa=false` | 需机构订阅 |

> 没有从付费墙下载任何 PDF。`fulltext` 字段仍与磁盘严格一致：48 篇全文、7 条仅元数据。

## 复现与校验

```powershell
# 校验 catalog 与磁盘 PDF 是否一致（应输出 55 / 48 / 7）
python sim/check_reference.py
```
