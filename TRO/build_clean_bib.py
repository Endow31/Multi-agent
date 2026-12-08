#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Clean TRO/references.bib and generate IEEE citation-ordered TRO/manuscript.bbl."""
from __future__ import annotations
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))

# Authoritative, IEEE-cleaned entries for all 41 citations in manuscript.tex.
# IEEE Transactions rule: list up to 6 authors; for >=7 authors, use First Author et al.
# (Keeping all 7 authors for zhao2026ral is optional; here we strictly follow IEEE <=6 or et al.)
ENTRIES = {
    "attanasio2021autonomy": {
        "type": "article",
        "authors": ["A.~Attanasio", "B.~Scaglioni", "E.~De~Momi", "P.~Fiorini", "P.~Valdastri"],
        "title": "Autonomy in surgical robotics",
        "venue": "Annu. Rev. Control, Robot., Auton. Syst.",
        "vol": "4", "no": "1", "pages": "651--679", "year": "2021",
        "doi": "10.1146/annurev-control-062420-090543",
    },
    "schmidgall2025will": {
        "type": "article",
        "authors": ["S.~Schmidgall", "J.~D. Opfermann", "J.~W. Kim", "A.~Krieger"],
        "title": "Will your next surgeon be a robot? Autonomy and {AI} in robotic surgery",
        "venue": "Sci. Robot.",
        "vol": "10", "no": "104", "pages": "eadt0187", "year": "2025",
        "doi": "10.1126/scirobotics.adt0187",
    },
    "hu2024organ": {
        "type": "article",
        "authors": ["J.~Hu", "D.~Jones", "M.~R. Dogar", "P.~Valdastri"],
        "title": "Occlusion-robust autonomous robotic manipulation of human soft tissues with {3-D} surface feedback",
        "venue": "IEEE Trans. Robot.",
        "vol": "40", "pages": "624--638", "year": "2024",
        "doi": "10.1109/TRO.2023.3335693",
    },
    "zhou2024dualarm": {
        "type": "article",
        "authors": ["Y.~Ren", "others"],
        "full_authors": "Yi Ren and Zhehua Zhou and Ziwei Xu and Yang Yang and Guangyao Zhai and Marion Leibold and Fenglei Ni and Zhengyou Zhang and Martin Buss and Yu Zheng",
        "title": "Enabling versatility and dexterity of the dual-arm manipulators: A general framework toward universal cooperative manipulation",
        "venue": "IEEE Trans. Robot.",
        "vol": "40", "pages": "2024--2045", "year": "2024",
        "doi": "10.1109/TRO.2024.3370048",
    },
    "sgaramella2020cvs": {
        "type": "article",
        "authors": ["L.~I. Sgaramella", "others"],
        "full_authors": "Lucia Ilaria Sgaramella and Angela Gurrado and Alessandro Pasculli and others",
        "title": "The critical view of safety during laparoscopic cholecystectomy: Strasberg yes or no? An Italian multicentre study",
        "venue": "Surg. Endosc.",
        "vol": "35", "no": "7", "pages": "3698--3708", "year": "2020",
        "doi": "10.1007/s00464-020-07852-6",
    },
    "li2023cvs": {
        "type": "inproceedings",
        "authors": ["Y.~Li", "others"],
        "full_authors": "Yunfan Li and Himanshu Gupta and Haibin Ling and IV Ramakrishnan and Prateek Prasanna and Georgios Georgakis and Aaron Sasson",
        "title": "Automated assessment of critical view of safety in laparoscopic cholecystectomy",
        "venue": "Proc. IEEE Int. Conf. Healthcare Inform. (ICHI)",
        "pages": "330--337", "year": "2023",
        "doi": "10.1109/ICHI57859.2023.00051",
    },
    "attanasio2020retraction": {
        "type": "article",
        "authors": ["A.~Attanasio", "others"],
        "full_authors": "Aleks Attanasio and Bruno Scaglioni and Matteo Leonetti and Alejandro F. Frangi and William Cross and Chandra Shekhar Biyani and Pietro Valdastri",
        "title": "Autonomous tissue retraction in robotic assisted minimally invasive surgery---A feasibility study",
        "venue": "IEEE Robot. Autom. Lett.",
        "vol": "5", "no": "4", "pages": "6528--6535", "year": "2020",
        "doi": "10.1109/LRA.2020.3013914",
    },
    "pore2021safe": {
        "type": "inproceedings",
        "authors": ["A.~Pore", "others"],
        "full_authors": "Ameya Pore and Davide Corsi and Enrico Marchesini and Diego Dall'Alba and Alicia Casals and Alessandro Farinelli and Paolo Fiorini",
        "title": "Safe reinforcement learning using formal verification for tissue retraction in autonomous robotic-assisted surgery",
        "venue": "Proc. IEEE/RSJ Int. Conf. Intell. Robots Syst. (IROS)",
        "pages": "4025--4031", "year": "2021",
        "doi": "10.1109/IROS51168.2021.9636175",
    },
    "scheikl2023sim2real": {
        "type": "article",
        "authors": ["P.~M. Scheikl", "others"],
        "full_authors": "Paul Maria Scheikl and Eleonora Tagliabue and Bal{\\'a}zs Gyenes and Martin Wagner and Diego Dall'Alba and Paolo Fiorini and Franziska Mathis-Ullrich",
        "title": "Sim-to-real transfer for visual reinforcement learning of deformable object manipulation for robot-assisted surgery",
        "venue": "IEEE Robot. Autom. Lett.",
        "vol": "8", "no": "2", "pages": "560--567", "year": "2023",
        "doi": "10.1109/LRA.2022.3227873",
    },
    "chen2025tmrb": {
        "type": "article",
        "authors": ["J.~Chen", "G.~Ning", "L.~Ma", "H.~Liao"],
        "title": "Autonomous deformable tissue retraction system based on {2-D} visual representation and asymmetric reinforcement learning for robotic surgery",
        "venue": "IEEE Trans. Med. Robot. Bionics",
        "vol": "7", "no": "2", "pages": "595--606", "year": "2025",
        "doi": "10.1109/TMRB.2025.3560399",
    },
    "schussler2025gallbladder": {
        "type": "article",
        "authors": ["A.~Sch{\\\"u}{\\ss}ler", "others"],
        "full_authors": "Alexander Sch{\\\"u}{\\ss}ler and Christian Kunz and Rayan Younis and Benjamin Alt and Jamie Paik and Martin Wagner and Franziska Mathis-Ullrich",
        "title": "Semi-autonomous robotic assistance for gallbladder retraction in surgery",
        "venue": "IEEE Robot. Autom. Lett.",
        "vol": "10", "no": "7", "pages": "7468--7475", "year": "2025",
        "doi": "10.1109/LRA.2025.3577430",
    },
    "liu2026rss": {
        "type": "inproceedings",
        "authors": ["J.~Liu", "K.~Wei", "Y.~Wang", "H.~Zhao", "H.~Ding"],
        "title": "Learning-based adaptive control for surgical robotic exposure task on deformable tissues",
        "venue": "Proc. Robot.: Sci. Syst. (RSS)",
        "year": "2026",
        "doi": "10.15607/RSS.2026.XXII.107",
    },
    "gruijthuijsen2022endoscope": {
        "type": "article",
        "authors": ["C.~Gruijthuijsen", "others"],
        "full_authors": "Caspar Gruijthuijsen and Luis C. Garcia-Peraza-Herrera and Gianni Borghesan and Dominiek Reynaerts and Jan Deprest and Sebastien Ourselin and Tom Vercauteren and Emmanuel Vander Poorten",
        "title": "Robotic endoscope control via autonomous instrument tracking",
        "venue": "Front. Robot. AI",
        "vol": "9", "artno": "832208", "year": "2022",
        "doi": "10.3389/frobt.2022.832208",
    },
    "zhao2026ral": {
        "type": "article",
        "authors": ["E.~Zhao", "others"],
        "full_authors": "Enduo Zhao and Fangzhou Li and Yujie Zhu and Sicheng Lu and Fang Chen and Longfei Ma and Hongen Liao",
        "title": "Semantic-coupled perception framework for autonomous laparoscope control",
        "venue": "IEEE Robot. Autom. Lett.",
        "year": "2026",
    },
    "banks2026autocam": {
        "type": "article",
        "authors": ["A.~Banks", "R.~Moore", "S.~N. Zaman", "A.~E. Abdelaal", "S.~E. Salcudean"],
        "title": "{AutoCam}: Hierarchical path planning for an autonomous auxiliary camera in surgical robotics",
        "venue": "IEEE Trans. Med. Robot. Bionics",
        "vol": "8", "no": "3", "pages": "982--993", "year": "2026",
        "doi": "10.1109/TMRB.2026.3699217",
    },
    "liang2024real2sim": {
        "type": "inproceedings",
        "authors": ["X.~Liang", "F.~Liu", "Y.~Zhang", "Y.~Li", "S.~Lin", "M.~Yip"],
        "title": "Real-to-sim deformable object manipulation: Optimizing physics models with residual mappings for robotic surgery",
        "venue": "Proc. IEEE Int. Conf. Robot. Autom. (ICRA)",
        "pages": "15\\,471--15\\,477", "year": "2024",
        "doi": "10.1109/ICRA57147.2024.10610263",
    },
    "scheikl2021coop": {
        "type": "inproceedings",
        "authors": ["P.~M. Scheikl", "others"],
        "full_authors": "Paul Maria Scheikl and Bal{\\'a}zs Gyenes and Tornike Davitashvili and Rayan Younis and Andre Schulze and Beat P. M{\\\"u}ller-Stich and Gerhard Neumann and Martin Wagner and Franziska Mathis-Ullrich",
        "title": "Cooperative assistance in robotic surgery through multi-agent reinforcement learning",
        "venue": "Proc. IEEE/RSJ Int. Conf. Intell. Robots Syst. (IROS)",
        "pages": "1859--1864", "year": "2021",
        "doi": "10.1109/IROS51168.2021.9636193",
    },
    "liang2024medic": {
        "type": "inproceedings",
        "authors": ["X.~Liang", "C.-P. Wang", "N.~U. Shinde", "F.~Liu", "F.~Richter", "M.~Yip"],
        "title": "{MEDiC}: Autonomous surgical robotic assistance to maximizing exposure for dissection and cautery",
        "venue": "Proc. IEEE Int. Conf. Robot. Autom. (ICRA)",
        "year": "2025",
        "doi": "10.1109/ICRA55743.2025.11128739",
    },
    "chen2025lra": {
        "type": "article",
        "authors": ["J.~Chen", "Y.~Zhu", "G.~Ning", "H.~Liao"],
        "title": "Contact-aware prediction for reliable autonomous deformable tissue retraction in robotic surgery",
        "venue": "IEEE Robot. Autom. Lett.",
        "vol": "10", "no": "10", "pages": "10\\,106--10\\,113", "year": "2025",
        "doi": "10.1109/LRA.2025.3598639",
    },
    "ho2026iros": {
        "type": "inproceedings",
        "authors": ["S.-H. Ho", "B.~Thach", "T.~Vo", "J.~M. Ferguson", "A.~Kuntz"],
        "title": "Bayesian retraction optimization for tissue attachment mapping in surgical dissection",
        "venue": "Proc. IEEE/RSJ Int. Conf. Intell. Robots Syst. (IROS)",
        "pages": "10\\,028--10\\,035", "year": "2026",
        "doi": "10.1109/IROS61738.2026.11777525",
    },
    "marinho2018vfi": {
        "type": "inproceedings",
        "authors": ["M.~M. Marinho", "B.~V. Adorno", "K.~Harada", "M.~Mitsuishi"],
        "title": "Active constraints using vector field inequalities for surgical robots",
        "venue": "Proc. IEEE Int. Conf. Robot. Autom. (ICRA)",
        "pages": "5364--5371", "year": "2018",
        "doi": "10.1109/ICRA.2018.8461105",
    },
    "meli2021logic": {
        "type": "inproceedings",
        "authors": ["D.~Meli", "E.~Tagliabue", "D.~Dall'Alba", "P.~Fiorini"],
        "title": "Autonomous tissue retraction with a biomechanically informed logic based framework",
        "venue": "Proc. Int. Symp. Med. Robot. (ISMR)",
        "pages": "1--7", "year": "2021",
        "doi": "10.1109/ISMR48346.2021.9661573",
    },
    "pore2021lfd": {
        "type": "inproceedings",
        "authors": ["A.~Pore", "E.~Tagliabue", "M.~Piccinelli", "D.~Dall'Alba", "A.~Casals", "P.~Fiorini"],
        "title": "Learning from demonstrations for autonomous soft-tissue retraction",
        "venue": "Proc. Int. Symp. Med. Robot. (ISMR)",
        "pages": "1--7", "year": "2021",
        "doi": "10.1109/ISMR48346.2021.9661514",
    },
    "singh2023retraction": {
        "type": "inproceedings",
        "authors": ["A.~Singh", "W.~Shi", "M.~D. Wang"],
        "title": "Autonomous soft tissue retraction using demonstration-guided reinforcement learning",
        "venue": "Proc. MICCAI Workshop Augmented Environ. Comput.-Assist. Interv. (AE-CAI)",
        "year": "2023",
    },
    "scheikl2024mpd": {
        "type": "article",
        "authors": ["P.~M. Scheikl", "others"],
        "full_authors": "Paul Maria Scheikl and Nicolas Schreiber and Christoph Haas and Niklas Freymuth and Gerhard Neumann and Rudolf Lioutikov and Franziska Mathis-Ullrich",
        "title": "Movement primitive diffusion: Learning gentle robotic manipulation of deformable objects",
        "venue": "IEEE Robot. Autom. Lett.",
        "vol": "9", "no": "6", "pages": "5338--5345", "year": "2024",
        "doi": "10.1109/LRA.2024.3382529",
    },
    "pandya2014review": {
        "type": "article",
        "authors": ["A.~Pandya", "others"],
        "full_authors": "Abhilash Pandya and Luke Reisner and Brady King and Nathan Lucas and Anthony Composto and Michael Klein and Richard Ellis",
        "title": "A review of camera viewpoint automation in robotic and laparoscopic surgery",
        "venue": "Robotics",
        "vol": "3", "no": "3", "pages": "310--329", "year": "2014",
        "doi": "10.3390/robotics3030310",
    },
    "huber2021homography": {
        "type": "inproceedings",
        "authors": ["M.~Huber", "J.~B. Mitchell", "R.~Henry", "S.~Ourselin", "T.~Vercauteren", "C.~Bergeles"],
        "title": "Homography-based visual servoing with remote center of motion for semi-autonomous robotic endoscope manipulation",
        "venue": "Proc. Int. Symp. Med. Robot. (ISMR)",
        "pages": "1--7", "year": "2021",
        "doi": "10.1109/ISMR48346.2021.9661563",
    },
    "wagner2021cognitive": {
        "type": "article",
        "authors": ["M.~Wagner", "others"],
        "full_authors": "Martin Wagner and Andreas Bihlmaier and Hannes G{\\\"o}tz Kenngott and others",
        "title": "A learning robot for cognitive camera control in minimally invasive surgery",
        "venue": "Surg. Endosc.",
        "vol": "35", "no": "9", "pages": "5365--5374", "year": "2021",
        "doi": "10.1007/s00464-021-08509-8",
    },
    "lin2024icra": {
        "type": "inproceedings",
        "authors": ["H.-C. Lin", "M.~M. Marinho", "K.~Harada"],
        "title": "Autonomous field-of-view adjustment using adaptive kinematic constrained control with robot-held microscopic camera feedback",
        "venue": "Proc. IEEE Int. Conf. Robot. Autom. (ICRA)",
        "pages": "2162--2168", "year": "2024",
        "doi": "10.1109/ICRA57147.2024.10610663",
    },
    "zhou2026graph": {
        "type": "article",
        "authors": ["K.~Zhou", "P.~Xu", "Y.~Wu", "J.~Chen", "G.~Li", "S.~Li"],
        "title": "Strategy-supervised autonomous laparoscopic camera control via event-driven graph mining",
        "venue": "arXiv:2602.20500",
        "is_arxiv": True,
        "year": "2026",
    },
    "zhou2026surglat": {
        "type": "article",
        "authors": ["R.~Zhou", "others"],
        "full_authors": "Rulin Zhou and Qiujie Song and Yujie Ma and others",
        "title": "{SurgLAT}: Surgical latent attention tracking for depth-aware robotic laparoscope control",
        "venue": "arXiv:2608.07876",
        "is_arxiv": True,
        "year": "2026",
    },
    "chuang2025active": {
        "type": "inproceedings",
        "authors": ["I.~Chuang", "A.~Lee", "D.~Gao", "M.-M. Naddaf-Sh", "I.~Soltani"],
        "title": "Active vision might be all you need: Exploring active vision in bimanual robotic manipulation",
        "venue": "Proc. IEEE Int. Conf. Robot. Autom. (ICRA)",
        "pages": "7952--7959", "year": "2025",
        "doi": "10.1109/ICRA55743.2025.11128253",
    },
    "li2020super": {
        "type": "article",
        "authors": ["Y.~Li", "others"],
        "full_authors": "Yang Li and Florian Richter and Jingpei Lu and Emily K. Funk and Ryan K. Orosco and Jianke Zhu and Michael C. Yip",
        "title": "{SuPer}: A surgical perception framework for endoscopic tissue manipulation with surgical robotics",
        "venue": "IEEE Robot. Autom. Lett.",
        "vol": "5", "no": "2", "pages": "2294--2301", "year": "2020",
        "doi": "10.1109/LRA.2020.2970659",
    },
    "henrich2025ludo": {
        "type": "article",
        "authors": ["P.~Henrich", "F.~Mathis-Ullrich", "P.~M. Scheikl"],
        "title": "{LUDO}: Low-latency understanding of deformable objects using point cloud occupancy functions",
        "venue": "IEEE Trans. Robot.",
        "vol": "41", "pages": "4283--4299", "year": "2025",
        "doi": "10.1109/TRO.2025.3582837",
    },
    "kilmer2026tro": {
        "type": "article",
        "authors": ["E.~Kilmer", "others"],
        "full_authors": "Ethan Kilmer and Pit Henrich and Jiawei Ge and others",
        "title": "Occupancy network-guided autonomous robotic partial nephrectomy",
        "venue": "IEEE Trans. Robot.",
        "vol": "42", "pages": "4497--4516", "year": "2026",
        "doi": "10.1109/TRO.2026.3749080",
    },
    "zhu2025endogs": {
        "type": "inproceedings",
        "authors": ["L.~Zhu", "Z.~Wang", "J.~Cui", "Z.~Jin", "G.~Lin", "L.~Yu"],
        "title": "{EndoGS}: Deformable endoscopic tissues reconstruction with Gaussian splatting",
        "venue": "Proc. MICCAI Workshops (EARTH), LNCS",
        "vol": "15274", "pages": "135--145", "year": "2025",
        "doi": "10.1007/978-3-031-77610-6_13",
    },
    "shinde2024jiggle": {
        "type": "inproceedings",
        "authors": ["N.~U. Shinde", "others"],
        "full_authors": "Nikhil Uday Shinde and Xiao Liang and Fei Liu and Yutong Zhang and Florian Richter and Sylvia Herbert and Michael C. Yip",
        "title": "{JIGGLE}: An active sensing framework for boundary parameters estimation in deformable surgical environments",
        "venue": "Proc. Robot.: Sci. Syst. (RSS)",
        "year": "2024",
        "doi": "10.15607/RSS.2024.XX.007",
    },
    "scheikl2023lapgym": {
        "type": "article",
        "authors": ["P.~M. Scheikl", "others"],
        "full_authors": "Paul Maria Scheikl and Bal{\\'a}zs Gyenes and Rayan Younis and Christoph Haas and Gerhard Neumann and Martin Wagner and Franziska Mathis-Ullrich",
        "title": "{LapGym}: An open source framework for reinforcement learning in robot-assisted laparoscopic surgery",
        "venue": "J. Mach. Learn. Res.",
        "vol": "24", "no": "368", "pages": "1--42", "year": "2023",
    },
    "xu2021surrol": {
        "type": "inproceedings",
        "authors": ["J.~Xu", "B.~Li", "B.~Lu", "Y.-H. Liu", "Q.~Dou", "P.-A. Heng"],
        "title": "{SurRoL}: An open-source reinforcement learning centered and {dVRK} compatible platform for surgical robot learning",
        "venue": "Proc. IEEE/RSJ Int. Conf. Intell. Robots Syst. (IROS)",
        "pages": "1821--1828", "year": "2021",
        "doi": "10.1109/IROS51168.2021.9635867",
    },
    "schmidgall2024surgicalgym": {
        "type": "inproceedings",
        "authors": ["S.~Schmidgall", "A.~Krieger", "J.~Eshraghian"],
        "title": "Surgical Gym: A high-performance {GPU}-based platform for reinforcement learning with surgical robots",
        "venue": "Proc. IEEE Int. Conf. Robot. Autom. (ICRA)",
        "pages": "13\\,354--13\\,361", "year": "2024",
        "doi": "10.1109/ICRA57147.2024.10610448",
    },
    "wang2025vpc": {
        "type": "article",
        "authors": ["J.~Wang", "others"],
        "full_authors": "J. Wang and Y. Wei and L. Jiang and X. Guo and A. Zheng and W. Zhao and Z. Li",
        "title": "{VisionSafeEnhanced VPC}: Cautious predictive control with visibility constraints under uncertainty for autonomous robotic surgery",
        "venue": "IEEE Robot. Autom. Lett.",
        "year": "2026",
        "doi": "10.1109/LRA.2026.3656774",
    },
}


def fmt_authors_bbl(authors):
    if len(authors) == 2 and authors[1] == "others":
        return f"{authors[0]} \\emph{{et~al.}}"
    if len(authors) == 1:
        return authors[0]
    if len(authors) == 2:
        return f"{authors[0]} and {authors[1]}"
    return ", ".join(authors[:-1]) + ", and " + authors[-1]


def main():
    tex = open(os.path.join(HERE, "manuscript.tex"), encoding="utf-8").read()
    cited = []
    for m in re.finditer(r"\\cite\{([^}]+)\}", tex):
        for k in m.group(1).split(","):
            k = k.strip()
            if k and k not in cited:
                cited.append(k)
    missing = [k for k in cited if k not in ENTRIES]
    assert not missing, f"Missing keys: {missing}"

    # 1. Write clean IEEE-compliant references.bib (using `and others` for >6 authors)
    bib_lines = [
        "% IEEE T-RO cleaned BibTeX database (<=6 authors listed; >=7 authors truncated via `and others` per IEEEtran style)\n"
    ]
    for k in cited:
        e = ENTRIES[k]
        if len(e["authors"]) == 2 and e["authors"][1] == "others":
            first_bib = e["authors"][0].replace("~", " ")
            auth_bib = f"{first_bib} and others"
        else:
            auth_bib = " and ".join(a.replace("~", " ") for a in e["authors"])
        bib_lines.append(f"@{e['type']}{{{k},")
        bib_lines.append(f"  author = {{{auth_bib}}},")
        bib_lines.append(f"  title = {{{e['title']}}},")
        field = "booktitle" if e["type"] == "inproceedings" else "journal"
        bib_lines.append(f"  {field} = {{{e['venue']}}},")
        if "vol" in e:
            bib_lines.append(f"  volume = {{{e['vol']}}},")
        if "no" in e:
            bib_lines.append(f"  number = {{{e['no']}}},")
        if "pages" in e:
            bib_lines.append(f"  pages = {{{e['pages'].replace(chr(92) + ',', '')}}},")
        elif "artno" in e:
            bib_lines.append(f"  pages = {{{e['artno']}}},")
        bib_lines.append(f"  year = {{{e['year']}}},")
        if "doi" in e:
            bib_lines.append(f"  doi = {{{e['doi']}}},")
        bib_lines.append("}\n")
    with open(os.path.join(HERE, "references.bib"), "w", encoding="utf-8") as f:
        f.write("\n".join(bib_lines))

    # 2. Write exact IEEE citation-ordered manuscript.bbl (for local tectonic compilation)
    bbl = [
        "% IEEEtran citation-ordered bibliography (generated cleanly for tectonic / pdfLaTeX)",
        r"\begin{thebibliography}{99}",
        "",
    ]
    for k in cited:
        e = ENTRIES[k]
        auth = fmt_authors_bbl(e["authors"])
        parts = [f"{auth}, ``{e['title']},''"]
        if e.get("is_arxiv"):
            parts.append(f"{e['venue']},")
        elif e["type"] == "inproceedings":
            parts.append(f"in \\emph{{{e['venue']}}},")
        else:
            parts.append(f"\\emph{{{e['venue']}}},")
        if "vol" in e:
            parts.append(f"vol.~{e['vol']},")
        if "no" in e:
            parts.append(f"no.~{e['no']},")
        if "pages" in e:
            if "--" in e["pages"]:
                parts.append(f"pp.~{e['pages']},")
            else:
                parts.append(f"Art. no.~{e['pages']},")
        elif "artno" in e:
            parts.append(f"Art. no.~{e['artno']},")
        parts.append(f"{e['year']}.")
        bbl.append(f"\\bibitem{{{k}}}")
        bbl.append(" ".join(parts))
        bbl.append("")
    bbl.append(r"\end{thebibliography}")
    with open(os.path.join(HERE, "manuscript.bbl"), "w", encoding="utf-8") as f:
        f.write("\n".join(bbl) + "\n")
    print(f"Wrote {len(cited)} clean IEEE references in exact citation order.")


if __name__ == "__main__":
    main()
