import json, io, os
cat = json.load(open('reference/catalog.json', encoding='utf-8'))
by = {c['key']: c for c in cat}

GROUPS = [
 ("A. 多智能体协同 / 手术自主性总览", ["scheikl2021marl","attanasio2020autonomy","haidegger2025nextsurgeon","schmidgall2024surgicalgym","shademan2016star","saeidi2014review","yang2022anastomosis","richter2020openrl"]),
 ("B. 组织牵拉 / 暴露（核心竞争工作）", ["liang2024medic","liu2026exposure","chen2025tmr","ning2025contact","schussler2025gallbladder","mazza2026moe","cheng2026bayesian","attanasio2020retraction","pore2021lfd","pore2021safe","meli2021logic","scheikl2023demoretraction","scheikl2024mpd","abdelaal2025force"]),
 ("C. 持镜 / 自主相机控制", ["banks2026autocam","iyama2025countertraction","wagner2021camera","gruijthuijsen2022endoscope","zhou2026strategy","zhou2026surglat","lin2024fov","chuang2025activevision","vision2025vpc","gu2026affordview","zhao2026semantic","li2026unified","huber2021homography"]),
 ("D. 形变感知、重建与建模", ["henrich2025ludo","zhu2025endogs","liang2024real2sim","li2020super","thach2021shape","shinde2024jiggle","kilmer2026occupancy","lin2025visuomotor"]),
 ("E. 安全约束与控制理论", ["marinho2018vfi","pore2021safe"]),
 ("F. 仿真平台", ["scheikl2023simtoreal","yu2024orbit","schmidgall2024surgicalgym","richter2020openrl","scheikl2023lapgym","ffsrl2024","cressim2026","xu2021surol"]),
 ("G. 临床评价标准（CVS）", ["strasberg2020cvs","li2023cvs"]),
 ("H. 双臂 / 切除+牵拉协同（形态最接近）", ["kim2025srth","astr2023","smith2025resection"]),
]

REL = {
 "scheikl2021marl":"方法学起点：双器械 MARL；但相机固定、奖励手工设计",
 "attanasio2020autonomy":"手术自主性综述，提供 0–5 级自主性框架",
 "haidegger2025nextsurgeon":"下一代手术机器人展望（自主性路线图）",
 "schmidgall2024surgicalgym":"SurgicalGym：大规模并行手术学习环境",
 "shademan2016star":"STAR：监督式自主软组织手术里程碑",
 "saeidi2014review":"手术机器人综述（历史脉络）",
 "yang2022anastomosis":"自主腹腔镜肠道吻合（活体）",
 "richter2020openrl":"开源 dVRK RL 环境，早期原型可选",
 "liang2024medic":"最强单臂牵拉基线：固定立体相机，只优化暴露",
 "liu2026exposure":"形变雅可比 + 质量弹簧；镜头手动预置（基线 B1 的现代版）",
 "chen2025tmr":"非对称 RL 自主牵拉，仿真→真实；单臂",
 "ning2025contact":"接触感知预测，前接触阶段建模；离体猪",
 "schussler2025gallbladder":"模仿学习 + 概率运动基元，胆囊牵拉半自主",
 "mazza2026moe":"少于 150 次示教、仅立体图像的抓取/牵拉混合专家",
 "cheng2026bayesian":"贝叶斯 Hilbert 图 + 主动牵拉；目标是附着点建图",
 "attanasio2020retraction":"自主牵拉可行性研究（RA-L 2020）",
 "pore2021lfd":"GAIL 示教学习做牵拉；样本效率参考",
 "pore2021safe":"形式化验证 + 安全 DRL 做牵拉（本报告安全层的思想来源）",
 "meli2021logic":"生物力学信息 + 逻辑框架的牵拉",
 "scheikl2023demoretraction":"示教引导 RL；单臂",
 "scheikl2024mpd":"运动基元扩散，轻柔操作可形变物体",
 "abdelaal2025force":"力输入 ACT 做牵拉；证明“力必须进入观测”",
 "banks2026autocam":"辅助相机分层路径规划，99.84% 可见率、6.8 ms；持镜侧最强基线",
 "iyama2025countertraction":"点云 CNN + RL 对抗牵引；牵引期间相机固定",
 "wagner2021camera":"认知相机控制临床研究，含手动接管；人机评估范式可借鉴",
 "gruijthuijsen2022endoscope":"器械自主跟踪镜控，可与牵拉联动",
 "zhou2026strategy":"VLM + IBVS-RCM 持镜策略监督（预印本）",
 "zhou2026surglat":"深度感知腹腔镜注意力跟踪 + RCM 控制（预印本）",
 "lin2024fov":"RCM 约束下的自适应视野调整（ICRA 2024）",
 "chuang2025activevision":"双臂操作中的主动视觉，论证“动相机”的价值",
 "vision2025vpc":"最接近的视野约束工作：CBF + 机会约束；纯持镜、无牵拉",
 "gu2026affordview":"临床 12 对胆囊切除（24 台）；预判式构图降低认知负荷；只动镜头",
 "zhao2026semantic":"手术阶段识别 + 运动补偿感知；阶段先验可作慢层输入",
 "li2026unified":"把位置/力/图像统一为等效力旋量，可借鉴量纲归一化",
 "huber2021homography":"无需显式深度/位置的镜控；无标定场景备选",
 "henrich2025ludo":"可形变组织重建（LUDO），ROI 定位与形变跟踪",
 "zhu2025endogs":"EndoGS：可形变组织的 Gaussian Splatting 重建",
 "liang2024real2sim":"Real2Sim 可形变手术，sim-to-real 标定方法",
 "li2020super":"SuPer：手术感知（分割/深度）",
 "thach2021shape":"可形变点云的视觉形状控制",
 "shinde2024jiggle":"JIGGLE：主动感知探索组织边界",
 "kilmer2026occupancy":"占用栅格 + 肾部分切除；T-RO 级真实验证标杆",
 "lin2025visuomotor":"视觉运动世界模型做手术抓取",
 "marinho2018vfi":"向量场不等式安全滤波（本报告安全层的理论基础）",
 "scheikl2023simtoreal":"可形变物体视觉 RL 的 sim-to-real",
 "yu2024orbit":"Orbit-Surgical：GPU 并行手术仿真",
 "scheikl2023lapgym":"LapGym：可形变组织 RL 框架（推荐主平台）",
 "ffsrl2024":"FF-SRL：GPU 高性能手术仿真",
 "cressim2026":"CRESSim-Neo：批量 GPU 手术仿真引擎",
 "xu2021surol":"SurRoL：dVRK 学习环境（RCM 精确、常用基线平台）",
 "strasberg2020cvs":"CVS 多中心研究，任务成功判据的临床依据",
 "li2023cvs":"CVS 自动评估（深度学习）",
 "kim2025srth":"SRT-H：分层自主手术，长程任务的系统级参照",
 "astr2023":"ASTR：双臂肿瘤切除（舌部）",
 "smith2025resection":"经尿道前列腺剜除的切除 + 牵拉协同",
}
seen=set()
for _, keys in GROUPS:
    for k in keys:
        assert k in by, k
        seen.add(k)
missing = [c['key'] for c in cat if c['key'] not in seen]
print('ungrouped:', missing)

out = []
out.append('# 参考文献库说明\n')
out.append('本目录共 **55 条文献记录**，其中 **44 篇含唯一全文 PDF**（已按 SHA-256 去重），'
           '**11 条仅有元数据**（受访问权限限制未获取全文，引用时以 DOI 为准）。'
           '`catalog.json` / `catalog.csv` / `references.bib` 由同一数据源生成，'
           '`fulltext` 字段与磁盘上的 PDF 严格一致。\n')
out.append('## 状态图例\n')
out.append('- **✅ 全文**：已下载可直接阅读的 PDF（`reference/<文件名>`）')
out.append('- **— 仅元数据**：仅有完整书目信息（标题/作者/DOI/卷期页）\n')
out.append('## 阅读顺序建议\n')
out.append('若只有一周：读 **B（牵拉）→ C（持镜）→ A（MARL 起点）**，再读 **H（双臂形态）**。'
           '做方法时补 **E（安全）**；做实验时补 **D（形变感知）** 与 **F（仿真平台）**；'
           '写作时用 **G（CVS）** 定义任务成功。\n')
n_full = 0; counted = set()
for title, keys in GROUPS:
    out.append('## %s\n' % title)
    out.append('| 文献 | 年份 | 出处 | 全文 | 与本课题的关系 |')
    out.append('|---|---|---|---|---|')
    for k in keys:
        c = by[k]
        t = c['title'].replace('|','\\|')
        if len(t) > 78: t = t[:75] + '…'
        v = (c.get('venue') or '').replace('|','\\|')
        if len(v) > 46: v = v[:43] + '…'
        mark = '✅' if c['fulltext'] else '—'
        if c['fulltext'] and k not in counted:
            n_full += 1; counted.add(k)
        out.append('| %s, *%s* | %s | %s | %s | %s |' % (
            (c['authors'][0].split()[-1] if c.get('authors') else '?'), t,
            c.get('year'), v, mark, REL.get(k, '')))
    out.append('')
out.append('## 仅有元数据的 11 条\n')
out.append('| key | 文献 | 出处 | DOI |')
out.append('|---|---|---|---|')
for c in cat:
    if not c['fulltext']:
        out.append('| `%s` | %s | %s | %s |' % (c['key'], c['title'].replace('|','\\|'),
                   (c.get('venue') or '').replace('|','\\|'), c.get('doi') or '—'))
out.append('')
out.append('> 这 11 条中，`chen2025tmr`、`ning2025contact`、`schussler2025gallbladder` 是本课题最直接的竞争者，'
           '建议通过机构订阅补齐；`astr2023`、`saeidi2014review`、`yang2022anastomosis`、`ffsrl2024`、'
           '`cressim2026` 只影响背景叙述，不影响方法论证。\n')
out.append('## 复现与校验\n')
out.append('```powershell')
out.append('# 校验 catalog 与磁盘 PDF 是否一致（应输出 55 / 44 / 11）')
out.append('python -X utf8 tools/verify_reference.py')
out.append('```\n')
io.open('reference/README.md','w',encoding='utf-8',newline='\n').write('\n'.join(out))
print('README written, fulltext rows', n_full)
