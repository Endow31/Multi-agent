#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build TRO/figure/editable/TRO_Figures_Editable.pptx with native Office SVG vector blips + PNG fallbacks.

In PowerPoint 2019/2021/365:
  - Slide 1 contains Fig. 1 decomposed into 5 independently movable SVG layers.
  - Slides 2-5 contain full editable vector SVGs of Fig. 2 - Fig. 5.
  - Slide 6 contains the 3-D OpenGL STL Dual-Arm Simulation Setup render.
Right-click any vector graphic -> 'Convert to Shape' to ungroup into native PowerPoint shapes & editable text.
"""
from __future__ import annotations

import os
import sys
import zipfile
from xml.sax.saxutils import escape

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figure")
EDIT = os.path.join(FIG, "editable")
ELEM = os.path.join(EDIT, "fig1_elements")
SOFA_FIG = os.path.join(os.path.dirname(HERE), "sofa_sim", "figures")
OUT_PPTX = os.path.join(EDIT, "TRO_Figures_Editable.pptx")

# 16:9 widescreen slide in EMU (13.333 x 7.5 in)
SW = 12192000
SH = 6858000
EMU_PER_IN = 914400


def ensure_elem_pngs():
    """Render transparent PNG fallbacks for the 4 decomposed Fig. 1 SVG elements."""
    sys.path.insert(0, HERE)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import make_figures as mf

    os.makedirs(ELEM, exist_ok=True)
    f0 = plt.figure(figsize=(3.5, 1.85))
    a0 = f0.add_axes([0, 0, 1, 1])
    a0.set_xlim(0, 100); a0.set_ylim(0, 54); a0.axis("off")
    anchors = mf._draw_fig1_anatomy(a0)
    plt.close(f0)

    for name, fn in [
        ("01_anatomy_gallbladder_3d", lambda a: mf._draw_fig1_anatomy(a)),
        ("02_scope_rcm_rays", lambda a: mf._draw_fig1_scope_and_rays(a, anchors)),
    ]:
        f_el = plt.figure(figsize=(3.5, 1.85))
        a_el = f_el.add_axes([0.0, 0.0, 1.0, 1.0])
        a_el.set_xlim(0, 100); a_el.set_ylim(0, 54); a_el.axis("off")
        fn(a_el)
        f_el.savefig(os.path.join(ELEM, f"{name}.png"), dpi=240, transparent=True)
        plt.close(f_el)

    f_v = plt.figure(figsize=(3.5, 1.20))
    a_v = f_v.add_axes([0.0, 0.0, 1.0, 1.0])
    a_v.set_xlim(0, 100); a_v.set_ylim(0, 34.38); a_v.set_aspect("equal"); a_v.axis("off")
    mf._draw_fig1_three_views(a_v)
    f_v.savefig(os.path.join(ELEM, "03_three_stage_scope_views.png"), dpi=240, transparent=True)
    plt.close(f_v)

    f_tr = plt.figure(figsize=(3.1, 1.05))
    a_tr = f_tr.add_axes([0.14, 0.28, 0.76, 0.56])
    mf._draw_fig1_tradeoff(a_tr)
    f_tr.savefig(os.path.join(ELEM, "04_overretraction_curve.png"), dpi=240, transparent=True, bbox_inches="tight")
    plt.close(f_tr)


def pic_xml(shape_id: int, name: str, r_png: str, r_svg: str | None, x: int, y: int, cx: int, cy: int) -> str:
    ext = ""
    if r_svg:
        ext = (
            '<a:extLst>'
            '<a:ext uri="{96DAC541-7B7A-43D3-8B79-37D633B846F1}">'
            f'<asvg:svgBlip xmlns:asvg="http://schemas.microsoft.com/office/drawing/2016/SVG/main" r:embed="{r_svg}"/>'
            '</a:ext>'
            '</a:extLst>'
        )
    return (
        f'<p:pic>'
        f'<p:nvPicPr>'
        f'<p:cNvPr id="{shape_id}" name="{escape(name)}"/>'
        f'<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr>'
        f'<p:nvPr/>'
        f'</p:nvPicPr>'
        f'<p:blipFill>'
        f'<a:blip r:embed="{r_png}">{ext}</a:blip>'
        f'<a:stretch><a:fillRect/></a:stretch>'
        f'</p:blipFill>'
        f'<p:spPr>'
        f'<a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        f'</p:spPr>'
        f'</p:pic>'
    )


def title_xml(shape_id: int, text: str) -> str:
    return (
        f'<p:sp>'
        f'<p:nvSpPr><p:cNvPr id="{shape_id}" name="Title"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
        f'<p:spPr>'
        f'<a:xfrm><a:off x="457200" y="182880"/><a:ext cx="11277600" cy="457200"/></a:xfrm>'
        f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        f'<a:noFill/>'
        f'</p:spPr>'
        f'<p:txBody>'
        f'<a:bodyPr wrap="square"/><a:lstStyle/>'
        f'<a:p><a:r><a:rPr lang="en-US" sz="1800" b="1"><a:solidFill><a:srgbClr val="172033"/></a:solidFill>'
        f'<a:latin typeface="Times New Roman"/></a:rPr><a:t>{escape(text)}</a:t></a:r></a:p>'
        f'</p:txBody>'
        f'</p:sp>'
    )


def fit_box(img_path: str, max_w: int, max_h: int) -> tuple[int, int]:
    w, h = Image.open(img_path).size
    scale = min(max_w / w, max_h / h)
    return int(w * scale), int(h * scale)


def main():
    ensure_elem_pngs()

    # Slide definitions: list of (title, [(label, png_path, svg_path, x, y, cx, cy), ...])
    slides = []

    # Slide 1: Fig. 1 Decomposed into 4 independently selectable SVG layers (aligned!)
    top_cx, top_cy = int(5.4 * EMU_PER_IN), int(2.85 * EMU_PER_IN)
    top_x = (SW - top_cx) // 2
    top_y = int(0.78 * EMU_PER_IN)
    mid_cx, mid_cy = int(5.4 * EMU_PER_IN), int(1.85 * EMU_PER_IN)
    mid_x = (SW - mid_cx) // 2
    mid_y = top_y + top_cy + int(0.05 * EMU_PER_IN)
    curve_png = os.path.join(ELEM, "04_overretraction_curve.png")
    c_cx, c_cy = fit_box(curve_png, int(5.0 * EMU_PER_IN), int(1.65 * EMU_PER_IN))
    c_x = (SW - c_cx) // 2
    c_y = mid_y + mid_cy + int(0.06 * EMU_PER_IN)
    slides.append((
        "Fig. 1 — Decomposed Editable Vector Layers (Right-click any layer -> Convert to Shape)",
        [
            ("Layer 1: Dynamic Anatomy & Fascia Drag", os.path.join(ELEM, "01_anatomy_gallbladder_3d.png"), os.path.join(ELEM, "01_anatomy_gallbladder_3d.svg"), top_x, top_y, top_cx, top_cy),
            ("Layer 2: Static vs Active RCM Scope", os.path.join(ELEM, "02_scope_rcm_rays.png"), os.path.join(ELEM, "02_scope_rcm_rays.svg"), top_x, top_y, top_cx, top_cy),
            ("Layer 3: 3-Stage Laparoscope Views", os.path.join(ELEM, "03_three_stage_scope_views.png"), os.path.join(ELEM, "03_three_stage_scope_views.svg"), mid_x, mid_y, mid_cx, mid_cy),
            ("Layer 4: Over-Retraction Trade-Off Curve", curve_png, os.path.join(ELEM, "04_overretraction_curve.svg"), c_x, c_y, c_cx, c_cy),
        ],
    ))

    # Slides 2-5: Full editable SVGs of Fig. 2 .. Fig. 5
    full_figs = [
        ("Fig. 2 — Three-Layer Co-Optimization Architecture (Editable Vector SVG)", "Fig2_architecture"),
        ("Fig. 3 — Benchmark 2 Anatomical Gallery (30° Capped-Tube Views)", "Fig3_b2_gallery"),
        ("Fig. 4 — Dual-Benchmark Performance Comparison (Editable Vector SVG)", "Fig4_compare"),
        ("Fig. 5 — Full-Stack Component Ablations & RLS Sensitivity (Editable Vector SVG)", "Fig5_ablations"),
    ]
    for title, stem in full_figs:
        png = os.path.join(FIG, f"{stem}_preview.png")
        svg = os.path.join(EDIT, f"{stem}.svg")
        cx, cy = fit_box(png, int(12.2 * EMU_PER_IN), int(5.9 * EMU_PER_IN))
        x, y = (SW - cx) // 2, int(0.95 * EMU_PER_IN) + (int(5.9 * EMU_PER_IN) - cy) // 2
        slides.append((title, [(stem, png, svg if os.path.exists(svg) else None, x, y, cx, cy)]))

    # Slide 6: 3-D OpenGL STL Dual-Arm Simulation Setup
    setup_png = os.path.join(SOFA_FIG, "fig_dual_arm_setup_3d.png")
    if os.path.exists(setup_png):
        cx, cy = fit_box(setup_png, int(12.2 * EMU_PER_IN), int(5.9 * EMU_PER_IN))
        x, y = (SW - cx) // 2, int(0.95 * EMU_PER_IN) + (int(5.9 * EMU_PER_IN) - cy) // 2
        slides.append(("Dual-Arm 3-D Simulation Setup — KUKA iiwa 7 R800 + UR5 + dVRK 420048 + SOFA FEM",
                       [("Dual-Arm 3-D Setup", setup_png, None, x, y, cx, cy)]))

    # Build valid OOXML .pptx zip archive
    with zipfile.ZipFile(OUT_PPTX, "w", zipfile.ZIP_DEFLATED) as zf:
        media_idx = 1
        slide_overrides = []
        pres_sld_ids = []
        pres_rels = []

        for si, (stitle, items) in enumerate(slides, start=1):
            srels = [
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
            ]
            rid_n = 2
            shapes = [title_xml(2, stitle)]
            sh_id = 3

            for label, png_p, svg_p, x, y, cx, cy in items:
                png_name = f"image{media_idx}.png"
                media_idx += 1
                zf.write(png_p, f"ppt/media/{png_name}")
                r_png = f"rId{rid_n}"
                rid_n += 1
                srels.append(
                    f'<Relationship Id="{r_png}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/{png_name}"/>'
                )
                r_svg = None
                if svg_p and os.path.exists(svg_p):
                    svg_name = f"image{media_idx}.svg"
                    media_idx += 1
                    zf.write(svg_p, f"ppt/media/{svg_name}")
                    r_svg = f"rId{rid_n}"
                    rid_n += 1
                    srels.append(
                        f'<Relationship Id="{r_svg}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/{svg_name}"/>'
                    )
                shapes.append(pic_xml(sh_id, label, r_png, r_svg, x, y, cx, cy))
                sh_id += 1

            slide_xml = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
                'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
                '<p:cSld><p:spTree>'
                '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
                '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
                + "".join(shapes) +
                '</p:spTree></p:cSld>'
                '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'
                '</p:sld>'
            )
            zf.writestr(f"ppt/slides/slide{si}.xml", slide_xml)
            zf.writestr(
                f"ppt/slides/_rels/slide{si}.xml.rels",
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                + "".join(srels) +
                '</Relationships>',
            )
            slide_overrides.append(
                f'<Override PartName="/ppt/slides/slide{si}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
            )
            prid = f"rId{si + 1}"
            pres_sld_ids.append(f'<p:sldId id="{255 + si}" r:id="{prid}"/>')
            pres_rels.append(
                f'<Relationship Id="{prid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{si}.xml"/>'
            )

        # Minimal valid slide master, layout, theme, presentation, and package rels
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Default Extension="png" ContentType="image/png"/>'
            '<Default Extension="svg" ContentType="image/svg+xml"/>'
            '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
            '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>'
            '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>'
            '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
            + "".join(slide_overrides) +
            '</Types>',
        )
        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            "ppt/presentation.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
            'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
            '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
            '<p:sldIdLst>' + "".join(pres_sld_ids) + '</p:sldIdLst>'
            f'<p:sldSz cx="{SW}" cy="{SH}"/><p:notesSz cx="6858000" cy="9144000"/>'
            '</p:presentation>',
        )
        zf.writestr(
            "ppt/_rels/presentation.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>'
            + "".join(pres_rels) +
            '</Relationships>',
        )
        zf.writestr(
            "ppt/slideMasters/slideMaster1.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
            'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
            '<p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'
            '<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/></p:spTree></p:cSld>'
            '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
            '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
            '</p:sldMaster>',
        )
        zf.writestr(
            "ppt/slideMasters/_rels/slideMaster1.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            "ppt/slideLayouts/slideLayout1.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
            'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1">'
            '<p:cSld name="Blank"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/></p:spTree></p:cSld>'
            '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'
            '</p:sldLayout>',
        )
        zf.writestr(
            "ppt/slideLayouts/_rels/slideLayout1.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            "ppt/theme/theme1.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="IEEE">'
            '<a:themeElements>'
            '<a:clrScheme name="IEEE">'
            '<a:dk1><a:srgbClr val="172033"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>'
            '<a:dk2><a:srgbClr val="334155"/></a:dk2><a:lt2><a:srgbClr val="F1F5F9"/></a:lt2>'
            '<a:accent1><a:srgbClr val="0B5CAD"/></a:accent1><a:accent2><a:srgbClr val="B64040"/></a:accent2>'
            '<a:accent3><a:srgbClr val="0F766E"/></a:accent3><a:accent4><a:srgbClr val="C27803"/></a:accent4>'
            '<a:accent5><a:srgbClr val="64748B"/></a:accent5><a:accent6><a:srgbClr val="7C3AED"/></a:accent6>'
            '<a:hlink><a:srgbClr val="0B5CAD"/></a:hlink><a:folHlink><a:srgbClr val="64748B"/></a:folHlink>'
            '</a:clrScheme>'
            '<a:fontScheme name="Times">'
            '<a:majorFont><a:latin typeface="Times New Roman"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>'
            '<a:minorFont><a:latin typeface="Times New Roman"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>'
            '</a:fontScheme>'
            '<a:fmtScheme name="IEEE">'
            '<a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>'
            '<a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>'
            '<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>'
            '<a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst>'
            '</a:fmtScheme>'
            '</a:themeElements></a:theme>',
        )

    print(f"[OK] {OUT_PPTX} ({os.path.getsize(OUT_PPTX):,} bytes, {len(slides)} slides)")


if __name__ == "__main__":
    main()
