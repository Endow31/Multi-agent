#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate publication-grade IEEE T-RO figures in TRO/figure/ following ieee-figure-table house style."""
from __future__ import annotations

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import (
    Circle,
    FancyArrowPatch,
    FancyBboxPatch,
    Patch,
    Polygon,
    Rectangle,
    Wedge,
)
from matplotlib.path import Path
import matplotlib.patches as mpatches
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figure")
ROOT = os.path.dirname(HERE)
SOFA = os.path.join(ROOT, "sofa_sim")
os.makedirs(FIG, exist_ok=True)

# IEEE Visual Style House Configuration (Times New Roman + STIX Math)
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "Nimbus Roman", "Liberation Serif"],
    "font.size": 8.4,
    "axes.labelsize": 8.4,
    "axes.titlesize": 8.6,
    "xtick.labelsize": 7.6,
    "ytick.labelsize": 7.6,
    "legend.fontsize": 7.6,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "svg.fonttype": "none",
    "axes.linewidth": 0.8,
    "axes.edgecolor": "#1E293B",
    "text.color": "#172033",
    "axes.labelcolor": "#172033",
    "xtick.color": "#334155",
    "ytick.color": "#334155",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "mathtext.fontset": "stix",
})

# Semantic IEEE T-RO Palette (from ieee-visual-style.md)
C_OURS = "#0B5CAD"       # Proposed method (deep IEEE navy)
C_OURS_BG = "#EDF4FC"
C_TEAL = "#0F766E"       # Strong baseline / Slow Layer
C_TEAL_BG = "#EAF6F4"
C_AMBER = "#C27803"      # Serial baseline / Cost
C_AMBER_BG = "#FEF7E6"
C_RED = "#B64040"        # Safety Layer / Danger / Over-retraction
C_RED_BG = "#FCEFEF"
C_SLATE = "#64748B"      # Fixed / Neutral baseline
C_SLATE_DARK = "#334155"
C_SLATE_BG = "#F1F5F9"
C_GRID = "#DCE3EC"
C_INK = "#172033"


EDITABLE = os.path.join(FIG, "editable")
os.makedirs(EDITABLE, exist_ok=True)


def _save(fig, stem: str, also_svg: bool = True):
    pdf_path = os.path.join(FIG, f"{stem}.pdf")
    png_path = os.path.join(FIG, f"{stem}_preview.png")
    fig.savefig(pdf_path, bbox_inches="tight", pad_inches=0.04)
    fig.savefig(png_path, dpi=220, bbox_inches="tight", pad_inches=0.04)
    if also_svg:
        svg_path = os.path.join(EDITABLE, f"{stem}.svg")
        fig.savefig(svg_path, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return pdf_path


# ============================================================================
# Fig. 1: Dynamic Fascia-Coupled Exposure + 3-Stage Scope Views + Trade-Off
# ============================================================================
def _pear_gb(cx, cy, scale, ang_deg):
    phi = np.linspace(0, 2 * np.pi, 180)
    u_p = np.cos(phi)
    v_p = np.sin(phi) * (0.64 - 0.25 * u_p)
    ang = np.deg2rad(ang_deg)
    gx = cx + scale * (u_p * np.cos(ang) - v_p * np.sin(ang))
    gy = cy + scale * (u_p * np.sin(ang) + v_p * np.cos(ang))
    return gx, gy, ang


def _draw_fig1_anatomy(ax):
    """Layer 1: Liver bed, ghost rest state -> retracted gallbladder, fascia-dragged ducts, forceps."""
    INK = "#111827"
    # Curved liver bed contour (soft pastel terracotta line-art)
    th = np.linspace(0, 2 * np.pi, 160)
    lx = 30.5 + 24.5 * np.cos(th) - 1.0 * np.sin(2 * th)
    ly = 13.5 + 9.4 * np.sin(th) + 0.9 * np.cos(2 * th)
    ax.add_patch(Polygon(
        np.column_stack([lx, ly]), closed=True,
        facecolor="#F6E5E5", edgecolor="#7F1D1D", lw=0.95, zorder=1.2
    ))
    ax.text(14.5, 7.2, "Liver bed", fontsize=6.1, color="#7F1D1D", style="italic", zorder=2)

    # ---- BEFORE (Ghost rest state: narrow neck on LEFT, wide fundus on RIGHT covering rest ducts!) ----
    td = np.linspace(0, 1, 40)
    # Rest ducts (faded dashed, fully underneath the ghost rest gallbladder)
    rx_d = 29.5 + 12.0 * td
    ry_d = 15.2 - 1.2 * td + 0.7 * np.sin(np.pi * td)
    rx_a = 29.5 + 12.0 * td
    ry_a = 12.5 - 1.0 * td - 0.5 * np.sin(np.pi * td)
    ax.plot(rx_d, ry_d, color="#CA8A04", lw=1.5, ls="--", alpha=0.45, zorder=2.3)
    ax.plot(rx_a, ry_a, color="#DC2626", lw=1.3, ls="--", alpha=0.45, zorder=2.3)

    # Ghost rest gallbladder: ang=186 deg -> narrow neck on LEFT (x~21), wide fundus on RIGHT (x~48, facing scope!)
    gx0, gy0, _ = _pear_gb(35.0, 16.4, 13.5, 186.0)
    ax.add_patch(Polygon(
        np.column_stack([gx0, gy0]), closed=True,
        facecolor="#CBE8C2", edgecolor="#4D7C45", lw=0.85, ls="--", alpha=0.42, zorder=2.7
    ))
    ax.text(4.5, 22.8, "Rest\n(occluded)", fontsize=5.7, color="#475569", style="italic",
            ha="left", linespacing=1.08, zorder=3.0)
    ax.annotate("", xy=(22.8, 18.2), xytext=(14.5, 23.2),
                arrowprops=dict(arrowstyle="-|>", color="#64748B", lw=0.65, ls="--", mutation_scale=5.5), zorder=3.0)

    # ---- AFTER (Dragged ducts shifted BACKWARD-LEFT & slightly UPWARD + fundus lifted UP-LEFT!) ----
    dx_d = 25.0 + 11.5 * td
    dy_d = 19.2 - 1.0 * td + 0.8 * np.sin(np.pi * td)
    dx_a = 25.0 + 11.5 * td
    dy_a = 16.6 - 0.9 * td - 0.6 * np.sin(np.pi * td)
    ax.add_patch(Circle((31.2, 17.8), 3.8, facecolor="#FCA5A5", edgecolor="none", alpha=0.25, zorder=2.9))
    ax.plot(dx_d, dy_d, color="#EAB308", lw=2.2, solid_capstyle="round", zorder=3.6)
    ax.plot(dx_d, dy_d, color="#92400E", lw=0.42, alpha=0.5, zorder=3.65)
    ax.plot(dx_a, dy_a, color="#EF4444", lw=1.8, solid_capstyle="round", zorder=3.6)

    # Curved red fascia-drag arrow showing ducts pulled BACKWARD (left) & slightly UPWARD (Delta O)
    ax.annotate("", xy=(36.6, 17.4), xytext=(42.4, 12.2),
                arrowprops=dict(arrowstyle="-|>", color="#DC2626", lw=1.15,
                                connectionstyle="arc3,rad=0.24", mutation_scale=6.8), zorder=6.5)
    ax.text(55.8, 11.4, "Fascia drag\n" + r"($\Delta\boldsymbol{O}$)", fontsize=5.9, color="#B91C1C",
            ha="left", linespacing=1.08, zorder=7.0)
    ax.annotate("", xy=(40.8, 14.0), xytext=(55.2, 12.8),
                arrowprops=dict(arrowstyle="-|>", color="#DC2626", lw=0.65, ls=":", mutation_scale=5.2), zorder=6.4)

    # Solid retracted gallbladder: narrow neck stays anchored at BOTTOM-LEFT (x~20, y~21),
    # while WIDE ROUNDED FUNDUS lifts UPWARD & BACKWARD-LEFT to (x~34, y~36), opening cavity toward scope on RIGHT!
    gx, gy, ang = _pear_gb(27.8, 29.8, 12.2, 224.0)
    ax.add_patch(Polygon(
        np.column_stack([gx, gy]), closed=True,
        facecolor="#CBE8C2", edgecolor=INK, lw=1.2, zorder=4.5
    ))
    for sc in (-0.24, 0.16):
        s_t = np.linspace(-0.70, 0.70, 30)
        cx = 27.8 + 10.2 * (s_t * np.cos(ang) - (sc + 0.12 * np.sin(2 * s_t)) * np.sin(ang))
        cy = 29.8 + 10.2 * (s_t * np.sin(ang) + (sc + 0.12 * np.sin(2 * s_t)) * np.cos(ang))
        ax.plot(cx, cy, color="#6B9E62", lw=0.5, alpha=0.65, zorder=4.7)

    # Stretched fascia coupling springs linking lifted gallbladder underside to dragged ducts
    def draw_spring(x0, y0, x1, y1, n=5, amp=0.52):
        p0, p1 = np.array([x0, y0], float), np.array([x1, y1], float)
        d = p1 - p0
        L = np.linalg.norm(d)
        u = d / max(L, 1e-6)
        perp = np.array([-u[1], u[0]])
        pts = [p0]
        for i in range(1, n):
            pts.append(p0 + u * L * (i / n) + perp * (amp if i % 2 else -amp))
        pts.append(p1)
        ax.plot([q[0] for q in pts], [q[1] for q in pts], color="#D97706", lw=0.85, zorder=5.0)

    draw_spring(27.5, 24.4, 29.6, 19.8, n=5, amp=0.45)
    draw_spring(31.8, 25.8, 34.4, 19.2, n=5, amp=0.45)
    ax.text(35.4, 22.8, "Fascia", fontsize=5.8, color="#B45309", style="italic", zorder=8,
            bbox=dict(boxstyle="round,pad=0.06", fc="#E8F1FC", ec="none", alpha=0.82))

    # Clean laparoscopic forceps gripping the WIDE ROUNDED FUNDUS dome at top-right/top-center (p_g)
    pg = np.array([34.8, 38.8])
    hinge = pg + np.array([-2.2, 3.3])
    shaft_end = hinge + np.array([-5.2, 7.6])
    ax.plot([shaft_end[0], hinge[0]], [shaft_end[1], hinge[1]], color="#1E293B", lw=2.5, solid_capstyle="round", zorder=7.4)
    ax.plot([shaft_end[0], hinge[0]], [shaft_end[1], hinge[1]], color="#94A3B8", lw=1.05, solid_capstyle="round", zorder=7.5)
    jaw_l = np.array([hinge, hinge + np.array([-0.2, -1.8]), pg + np.array([-0.4, -0.2])])
    jaw_r = np.array([hinge, hinge + np.array([1.5, -0.8]), pg + np.array([0.4, 0.25])])
    ax.plot(jaw_l[:, 0], jaw_l[:, 1], color=INK, lw=1.1, solid_joinstyle="round", zorder=7.8)
    ax.plot(jaw_r[:, 0], jaw_r[:, 1], color=INK, lw=1.1, solid_joinstyle="round", zorder=7.8)
    ax.add_patch(Circle(hinge, 0.72, facecolor="#CBD5E1", edgecolor=INK, lw=0.72, zorder=8.0))
    ax.add_patch(Circle(pg, 0.72, facecolor="#FACC15", edgecolor=INK, lw=0.68, zorder=8.2))

    # Curved teal retraction motion arrow: wide fundus lifts UPWARD & BACKWARD-LEFT (from ghost fundus -> lifted fundus!)
    ax.annotate("", xy=(38.6, 36.2), xytext=(47.2, 18.8),
                arrowprops=dict(arrowstyle="-|>", color="#0F766E", lw=1.2,
                                connectionstyle="arc3,rad=0.25", mutation_scale=7.2), zorder=8.3)
    ax.text(46.2, 30.8, "Retraction\n" + r"($\Delta\boldsymbol{p}_g$)", fontsize=5.9, color="#0F766E",
            ha="left", linespacing=1.06, zorder=9,
            bbox=dict(boxstyle="round,pad=0.06", fc="white", ec="none", alpha=0.75))

    ax.text(6.8, 37.8, "Gallbladder\n(fundus lifted)", fontsize=6.0, color=INK, ha="left", linespacing=1.08, zorder=8)
    ax.annotate("", xy=(21.2, 33.4), xytext=(17.2, 36.8),
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.75, mutation_scale=6), zorder=8)

    return {"rest_roi": np.array([36.0, 14.0]), "drag_roi": np.array([31.2, 17.8])}


def _draw_fig1_scope_and_rays(ax, anchors):
    """Layer 2: Static vs actively steered RCM laparoscope through P_port."""
    INK = "#111827"
    rcm_pt = np.array([84.0, 41.2])
    # Trocar abdominal wall dashed line
    ax.plot([80.4, 87.6], [44.8, 37.6], color="#94A3B8", lw=1.3, ls="--", zorder=3)

    # 1) Faded static initial scope q_c(0) aiming low at rest ROI
    tip_static = np.array([72.0, 34.2])
    top_static = np.array([93.2, 46.6])
    ax.plot([top_static[0], tip_static[0]], [top_static[1], tip_static[1]],
            color="#64748B", lw=1.6, ls="--", alpha=0.60, zorder=5.2)
    rest_roi = anchors["rest_roi"]
    cone_static = Polygon(
        [tip_static, rest_roi + np.array([-4.0, 3.8]), rest_roi + np.array([4.0, -5.0])],
        closed=True, facecolor="#94A3B8", edgecolor="#64748B", lw=0.6, ls="--", alpha=0.14, zorder=1.3
    )
    ax.add_patch(cone_static)
    ax.text(65.5, 25.0, "Static FoV\n" + r"$\boldsymbol{q}_c(0)$", fontsize=5.8, color="#64748B",
            ha="center", linespacing=1.06, zorder=6)

    # 2) Solid actively steered scope q_c* through the SAME RCM P_port tracking dragged ROI
    tip_active = np.array([70.2, 39.8])
    top_active = np.array([94.2, 42.2])
    ax.plot([top_active[0], tip_active[0]], [top_active[1], tip_active[1]],
            color="#1E3A5F", lw=2.3, solid_capstyle="round", zorder=6.2)
    bevel = Polygon([
        tip_active + np.array([1.2, 1.1]),
        tip_active + np.array([-1.8, 0.3]),
        tip_active + np.array([-0.8, -1.5]),
        tip_active + np.array([2.0, -0.4]),
    ], closed=True, facecolor="#DCE8F5", edgecolor=INK, lw=0.82, zorder=7.4)
    ax.add_patch(bevel)
    ax.add_patch(Circle(rcm_pt, 1.75, facecolor="#E2E8F0", edgecolor=INK, lw=0.95, zorder=7.8))

    drag_roi = anchors["drag_roi"]
    cone_active = Polygon(
        [tip_active + np.array([-1.2, -0.6]), drag_roi + np.array([-5.2, 6.2]), drag_roi + np.array([4.2, -4.4])],
        closed=True, facecolor="#2563EB", edgecolor="#2563EB", lw=0.7, alpha=0.14, zorder=1.6
    )
    ax.add_patch(cone_active)

    # Curved blue active-steering arrow Delta q_c
    ax.annotate("", xy=(69.4, 39.2), xytext=(71.2, 34.4),
                arrowprops=dict(arrowstyle="-|>", color="#0B5CAD", lw=1.2,
                                connectionstyle="arc3,rad=-0.35", mutation_scale=6.8), zorder=8.2)
    ax.text(68.2, 44.2, "Active RCM\n" + r"steering ($\Delta\boldsymbol{q}_c$)", fontsize=5.9, color="#0B5CAD",
            ha="center", linespacing=1.06, zorder=8.4)
    ax.text(88.2, 33.4, "RCM\n" + r"$\boldsymbol{P}_{\mathrm{port}}$", fontsize=6.0, color=INK,
            ha="center", linespacing=1.06, zorder=8.4)


def _draw_single_scope_circle(ax, cx, cy, W_box, mode, title_txt, status_txt, status_col):
    """Draw one 16:9 rectangular HD laparoscope frame (matching 1280x720 clinical scope)."""
    INK = "#111827"
    H_box = W_box * 9.0 / 16.0  # exact 16:9 aspect ratio!
    hw, hh = 0.5 * W_box, 0.5 * H_box

    # Dark HD monitor bezel + clean uniform pastel liver-bed fill inside 16:9 frame
    ax.add_patch(FancyBboxPatch(
        (cx - hw - 0.55, cy - hh - 0.55), W_box + 1.1, H_box + 1.1,
        boxstyle="round,pad=0.05,rounding_size=1.1",
        facecolor="#1E293B", edgecolor="#0F172A", lw=0.8, zorder=2.0
    ))
    clip_r = Rectangle((cx - hw, cy - hh), W_box, H_box, facecolor="#F5E2E2", edgecolor="none", zorder=2.4)
    ax.add_patch(clip_r)

    # Dashed amber rectangular safe-framing zone (0.66 W x 0.66 H) + center blue crosshair
    sw, sh = 0.66 * hw, 0.66 * hh
    ax.add_patch(Rectangle(
        (cx - sw, cy - sh), 2 * sw, 2 * sh,
        facecolor="none", edgecolor="#D97706", lw=0.75, ls="--", zorder=5.2
    ))
    ax.plot([cx - 1.1, cx + 1.1], [cy, cy], color="#0B5CAD", lw=0.65, zorder=5.4)
    ax.plot([cx, cx], [cy - 1.1, cy + 1.1], color="#0B5CAD", lw=0.65, zorder=5.4)

    zt = np.linspace(0, 1, 80)

    if mode == "occluded":
        # True shallow-oblique foreground occlusion in 16:9:
        # Broad foreshortened fundus belly looms across center & exits upper-right bezel
        phi = np.linspace(0, 2 * np.pi, 160)
        gx = cx + 0.14 * hw + 0.72 * hw * np.cos(phi) - 0.06 * hw * np.sin(2 * phi)
        gy = cy + 0.24 * hh + 0.92 * hh * np.sin(phi)
        gb = Polygon(np.column_stack([gx, gy]), closed=True, facecolor="#CBE8C2", edgecolor=INK, lw=0.95, zorder=4.2)
        ax.add_patch(gb)
        gb.set_clip_path(clip_r)
        s_c = np.linspace(-0.55, 0.55, 40)
        cr = ax.plot(cx + 0.10 * hw + 0.52 * hw * s_c, cy + 0.04 * hh - 0.18 * hh * np.cos(np.pi * s_c),
                     color="#6B9E62", lw=0.55, alpha=0.65, zorder=4.3)[0]
        cr.set_clip_path(clip_r)
        # Dotted hidden ducts underneath broad foreground belly
        h_d = ax.plot([cx - 0.10 * hw, cx - 0.13 * hw], [cy + 0.18 * hh, cy - 0.44 * hh],
                      color="#CA8A04", lw=1.25, ls=":", alpha=0.50, zorder=4.4)[0]
        h_a = ax.plot([cx + 0.10 * hw, cx + 0.13 * hw], [cy + 0.18 * hh, cy - 0.42 * hh],
                      color="#DC2626", lw=1.15, ls=":", alpha=0.50, zorder=4.4)[0]
        h_d.set_clip_path(clip_r); h_a.set_clip_path(clip_r)

    elif mode == "static_drift":
        # Ducts dragged UPWARD & LEFT past the upper safe-framing rectangle!
        dx_d = cx - 0.34 * hw - 0.05 * hw * np.sin(1.4 * np.pi * zt)
        dy_d = cy + 0.74 * hh - 0.50 * hh * zt
        dx_a = cx - 0.16 * hw + 0.04 * hw * np.sin(1.2 * np.pi * zt)
        dy_a = cy + 0.72 * hh - 0.48 * hh * zt
        for px, py, col, lw in [(dx_d, dy_d, "#EAB308", 2.0), (dx_a, dy_a, "#EF4444", 1.65)]:
            ln = ax.plot(px, py, color=col, lw=lw, solid_capstyle="round", zorder=3.8)[0]
            ln.set_clip_path(clip_r)
        # Broad lifted gallbladder belly pushed high against upper-left frame border
        g_x = cx - 0.98 * hw + 1.35 * hw * zt
        g_bot = cy + 1.05 * hh - 0.44 * hh * (np.sin(np.pi * zt) ** 1.15)
        gb = Polygon(np.vstack([[g_x[0], cy + 1.2 * hh], np.column_stack([g_x, g_bot]), [g_x[-1], cy + 1.2 * hh]]),
                     closed=True, facecolor="#CBE8C2", edgecolor=INK, lw=0.92, zorder=4.3)
        ax.add_patch(gb)
        gb.set_clip_path(clip_r)
        # Clean non-overlapping upward-left red drift arrow from center toward drifted ducts
        ax.annotate("", xy=(cx - 0.10 * hw, cy + 0.46 * hh), xytext=(cx + 0.10 * hw, cy - 0.05 * hh),
                    arrowprops=dict(arrowstyle="-|>", color="#DC2626", lw=0.95, mutation_scale=5.8), zorder=5.8)
        ax.text(cx + 0.32 * hw, cy + 0.14 * hh, r"$\Delta\boldsymbol{O}$", fontsize=5.7, color="#DC2626", ha="center", zorder=6.0)
        ax.text(cx + 0.76 * hw, cy - 0.72 * hh, r"$\times$", fontsize=7.8, color="#DC2626", weight="bold",
                ha="center", va="center", zorder=6.2)

    elif mode == "active_coopt":
        # Vertical yellow (left) & red (right) ducts squarely centered on crosshair inside safe box!
        dx_d = cx - 0.11 * hw - 0.05 * hw * np.sin(1.4 * np.pi * zt)
        dy_d = cy + 0.36 * hh - 0.76 * hh * zt
        dx_a = cx + 0.11 * hw + 0.04 * hw * np.sin(1.2 * np.pi * zt)
        dy_a = cy + 0.35 * hh - 0.74 * hh * zt
        for px, py, col, lw in [(dx_d, dy_d, "#EAB308", 2.15), (dx_a, dy_a, "#EF4444", 1.75)]:
            ln = ax.plot(px, py, color=col, lw=lw, solid_capstyle="round", zorder=3.8)[0]
            ln.set_clip_path(clip_r)
        # Broad lifted gallbladder belly curving across top border (matches 16:9 Fig. 3b!)
        g_x = cx - 0.76 * hw + 1.52 * hw * zt
        g_bot = cy + 1.04 * hh - 0.70 * hh * (np.sin(np.pi * zt) ** 1.15)
        gb = Polygon(np.vstack([[g_x[0], cy + 1.2 * hh], np.column_stack([g_x, g_bot]), [g_x[-1], cy + 1.2 * hh]]),
                     closed=True, facecolor="#CBE8C2", edgecolor=INK, lw=0.92, zorder=4.3)
        ax.add_patch(gb)
        gb.set_clip_path(clip_r)
        ax.text(cx + 0.76 * hw, cy - 0.72 * hh, r"$\checkmark$", fontsize=7.5, color="#15803D", weight="bold",
                ha="center", va="center", zorder=6.2)

    # Labels above & below 16:9 frame
    ax.text(cx, cy + hh + 1.6, title_txt, fontsize=6.1, weight="bold", color=INK, ha="center", va="bottom", zorder=7)
    ax.text(cx, cy - hh - 1.7, status_txt, fontsize=5.8, color=status_col, ha="center", va="top", zorder=7)


def _draw_fig1_three_views(ax):
    """Layer 3: 3-stage 16:9 HD laparoscope comparison (Occluded -> Static Drift -> Active Co-Opt)."""
    W_box = 24.4  # H_box = 13.725 (exact 16:9!)
    cy = 15.2
    _draw_single_scope_circle(ax, 14.0, cy, W_box, "occluded", "(i) Initial", "Occluded ($V=0$)", "#475569")
    _draw_single_scope_circle(ax, 50.0, cy, W_box, "static_drift", "(ii) Static Scope", "Dragged to edge", "#B91C1C")
    _draw_single_scope_circle(ax, 86.0, cy, W_box, "active_coopt", "(iii) Co-Opt (Ours)", "Centered & safe", "#0F766E")

    # Connecting progression arrows between the 3 16:9 frames
    ax.annotate("", xy=(36.6, cy), xytext=(27.4, cy),
                arrowprops=dict(arrowstyle="-|>", color="#64748B", lw=1.05, mutation_scale=6.5), zorder=7)
    ax.text(32.0, cy + 1.5, "Retract\nonly", fontsize=5.4, color="#475569", ha="center", va="bottom", linespacing=1.05)

    ax.annotate("", xy=(72.6, cy), xytext=(63.4, cy),
                arrowprops=dict(arrowstyle="-|>", color="#0B5CAD", lw=1.15, mutation_scale=6.8), zorder=7)
    ax.text(68.0, cy + 1.5, r"$+\,\Delta\boldsymbol{q}_c$" + "\n(active)", fontsize=5.4, color="#0B5CAD",
            ha="center", va="bottom", linespacing=1.05)


def _draw_fig1_tradeoff(axb):
    """Layer 4: Self-induced over-retraction U-shaped visibility vs force trade-off curve."""
    u = np.linspace(0, 1, 140)
    v = 0.08 + 0.84 * np.exp(-((u - 0.54) / 0.27) ** 2) - 0.30 * np.maximum(u - 0.63, 0) ** 1.25
    v = np.clip(v, 0, 1.0)
    f = 0.16 + 1.28 * (u ** 1.65)
    axb.axvspan(0.40, 0.63, color=C_OURS, alpha=0.10, zorder=0)
    axb.plot(u, v, color=C_OURS, lw=1.45, label=r"Visibility $V$")
    axb.set_xlim(0, 1)
    axb.set_ylim(0, 1.08)
    axb.set_xticks([0.15, 0.52, 0.86])
    axb.set_xticklabels(["Rest", "Co-opt zone", "Over-retraction"], fontsize=6.4)
    axb.set_yticks([0.0, 0.5, 1.0])
    axb.tick_params(axis="y", labelsize=6.3, length=2.2, pad=1.5)
    axb.set_xlabel(r"Retraction Displacement $\|\boldsymbol{p}_g\|$", fontsize=6.7, labelpad=1.5)
    axb.set_ylabel(r"Visibility $V$", fontsize=6.7, color=C_OURS, labelpad=2.0)
    axb.set_title("(c) Self-Induced Fascia Drag: Visibility–Force Trade-Off", fontsize=7.2, weight="bold", pad=3.2, color=C_INK)
    axb.grid(axis="y", color=C_GRID, lw=0.5)

    axb2 = axb.twinx()
    axb2.spines["top"].set_visible(False)
    axb2.spines["right"].set_color(C_RED)
    axb2.spines["right"].set_linewidth(0.75)
    axb2.plot(u, f, color=C_RED, lw=1.25, ls="--")
    axb2.axhline(1.18, color=C_RED, lw=0.75, ls=":")
    axb2.text(0.03, 1.24, r"$F_{\max}$", fontsize=6.2, color=C_RED)
    axb2.set_ylim(0, 1.55)
    axb2.set_yticks([])
    axb2.set_ylabel(r"Force $F_r$", fontsize=6.7, color=C_RED, labelpad=3.0)
    axb.annotate("Peak safe\nexposure", xy=(0.51, 0.91), xytext=(0.11, 0.48),
                 fontsize=5.9, color=C_OURS, weight="bold", linespacing=1.08,
                 arrowprops=dict(arrowstyle="-|>", lw=0.7, color=C_OURS, mutation_scale=6))
    axb.annotate("Fascia drag\n& roll drop", xy=(0.86, 0.34), xytext=(0.66, 0.08),
                 fontsize=5.8, color=C_SLATE_DARK, linespacing=1.08,
                 arrowprops=dict(arrowstyle="-|>", lw=0.7, color=C_SLATE_DARK, mutation_scale=6))


def fig1():
    fig = plt.figure(figsize=(3.5, 4.18))

    # Top: Panel (a) Dynamic coupled retraction & active RCM steering
    ax = fig.add_axes([0.005, 0.568, 0.99, 0.422])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 54)
    ax.axis("off")
    ax.text(0.5, 51.0, "(a) Dynamic Fascia-Coupled Retraction & Active RCM Steering",
            fontsize=7.2, weight="bold", color=C_INK)
    anchors = _draw_fig1_anatomy(ax)
    _draw_fig1_scope_and_rays(ax, anchors)

    # Middle: Panel (b) Three-stage circular laparoscope views (exact 1:1 data aspect!)
    axm = fig.add_axes([0.005, 0.278, 0.99, 0.285])
    # Width = 0.99 * 3.5 = 3.465 in; Height = 0.285 * 4.18 = 1.1913 in -> ratio = 2.9086
    axm.set_xlim(0, 100)
    axm.set_ylim(0, 34.38)
    axm.set_aspect("equal", adjustable="box")
    axm.axis("off")
    axm.text(0.5, 31.6, "(b) Laparoscope View Progression Under Fascia Drag",
             fontsize=7.2, weight="bold", color=C_INK)
    _draw_fig1_three_views(axm)

    # Bottom: Panel (c) U-shaped visibility-force trade-off
    axb = fig.add_axes([0.13, 0.064, 0.77, 0.168])
    _draw_fig1_tradeoff(axb)
    out = _save(fig, "Fig1_problem", also_svg=True)

    # Export decomposed individual element SVGs (transparent background) for PPT / Illustrator
    elem_dir = os.path.join(EDITABLE, "fig1_elements")
    os.makedirs(elem_dir, exist_ok=True)
    for name, fn in [
        ("01_anatomy_gallbladder_3d", lambda a: _draw_fig1_anatomy(a)),
        ("02_scope_rcm_rays", lambda a: _draw_fig1_scope_and_rays(a, anchors)),
    ]:
        f_el = plt.figure(figsize=(3.5, 1.85))
        a_el = f_el.add_axes([0.0, 0.0, 1.0, 1.0])
        a_el.set_xlim(0, 100); a_el.set_ylim(0, 54); a_el.axis("off")
        fn(a_el)
        f_el.savefig(os.path.join(elem_dir, f"{name}.svg"), transparent=True)
        plt.close(f_el)

    f_v = plt.figure(figsize=(3.5, 1.20))
    a_v = f_v.add_axes([0.0, 0.0, 1.0, 1.0])
    a_v.set_xlim(0, 100); a_v.set_ylim(0, 34.38); a_v.set_aspect("equal"); a_v.axis("off")
    _draw_fig1_three_views(a_v)
    f_v.savefig(os.path.join(elem_dir, "03_three_stage_scope_views.svg"), transparent=True)
    plt.close(f_v)

    f_tr = plt.figure(figsize=(3.1, 1.05))
    a_tr = f_tr.add_axes([0.14, 0.28, 0.76, 0.56])
    _draw_fig1_tradeoff(a_tr)
    f_tr.savefig(os.path.join(elem_dir, "04_overretraction_curve.svg"), transparent=True, bbox_inches="tight")
    plt.close(f_tr)
    return out


# ============================================================================
# Fig. 2: Three-Layer Hierarchical Architecture (Double Column, Clean Vector)
# ============================================================================
def fig2():
    fig = plt.figure(figsize=(7.16, 3.12))
    ax = fig.add_axes([0.004, 0.008, 0.992, 0.984])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    def zone(x, y, w, h, title, color, bg, badge=None, ls="--", header=True):
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.3",
            facecolor=bg, edgecolor=color, lw=0.95, ls=ls, zorder=1
        ))
        if header:
            ax.add_patch(FancyBboxPatch(
                (x + 0.25, y + h - 7.0), w - 0.5, 6.75, boxstyle="round,pad=0.08,rounding_size=1.0",
                facecolor=color, edgecolor="none", zorder=2
            ))
            ax.text(x + 1.3, y + h - 3.6, title, va="center", ha="left",
                    fontsize=7.3, weight="bold", color="white", zorder=3)
            if badge:
                ax.text(x + w - 1.1, y + h - 3.6, badge, va="center", ha="right",
                        fontsize=6.3, weight="bold", color=color, zorder=4,
                        bbox=dict(boxstyle="round,pad=0.18,rounding_size=0.55", fc="white", ec="none"))
        else:
            # Clean centered title pill on top border (zero arrow interference!)
            ax.text(x + w / 2, y + h, f"  {title}  ", va="center", ha="center",
                    fontsize=7.3, weight="bold", color="white", zorder=5,
                    bbox=dict(boxstyle="round,pad=0.24,rounding_size=0.7", fc=color, ec="none"))

    def card(x, y, w, h, title, body, ec, title_color=None, body_fs=6.4):
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.22,rounding_size=0.9",
            facecolor="white", edgecolor=ec, lw=0.82, zorder=3
        ))
        ax.text(x + w / 2, y + h - 4.0, title, ha="center", va="center",
                fontsize=6.9, weight="bold", color=(title_color or ec), zorder=4)
        ax.plot([x + 1.4, x + w - 1.4], [y + h - 7.1, y + h - 7.1], color="#E2E8F0", lw=0.6, zorder=4)
        ax.text(x + w / 2, y + (h - 7.4) / 2, body, ha="center", va="center",
                fontsize=body_fs, color=C_INK, linespacing=1.34, zorder=4)

    def arrow(pts, color=C_SLATE_DARK, lw=1.05, label=None, lx=0, ly=0, lcolor=None, ls="-"):
        for i in range(len(pts) - 2):
            ax.plot([pts[i][0], pts[i + 1][0]], [pts[i][1], pts[i + 1][1]],
                    color=color, lw=lw, ls=ls, solid_capstyle="round", zorder=6)
        ax.add_patch(FancyArrowPatch(
            pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=8.5,
            lw=lw, linestyle=ls, color=color, zorder=6, shrinkA=0, shrinkB=0
        ))
        if label:
            ax.text(lx, ly, label, ha="center", va="center", fontsize=6.05,
                    color=(lcolor or color), zorder=7, linespacing=1.18,
                    bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.95))

    # 1. Slow Layer (Top-Left)
    zone(0.8, 41.0, 19.2, 56.5, "Slow Layer", C_TEAL, C_TEAL_BG, badge="Episodic")
    card(1.9, 66.8, 17.0, 21.6, "Anatomical Grasp",
         "Fundus-only candidate set\nlever-arm minimization\n" + r"$\rightarrow (g^*,\; \boldsymbol{p}_{\mathrm{seed}})$",
         C_TEAL, body_fs=6.35)
    card(1.9, 42.8, 17.0, 21.6, "Initial Framing",
         r"Oblique RCM standoff $\geq$ 76 mm" + "\nstall / saturation trigger\n(2.5 mm bounded pulse)",
         C_TEAL, body_fs=6.25)

    # 2. Fast Layer (Top-Center)
    zone(25.2, 41.0, 37.2, 56.5, "Fast Layer (~20 Hz, Zero-Rollback)", C_OURS, C_OURS_BG, badge="Prop. 1")
    card(26.4, 42.8, 16.8, 45.6, "Smooth-Physics RLS",
         "7-D $C^1$ observables $\\boldsymbol{y}_{\\mathrm{phys}}$:\n"
         "$[\\boldsymbol{O},\\, h_{\\mathrm{lift}},\\, F_r,\\, \\varepsilon_{\\max},\\, d_{\\mathrm{clear}}]^\\top$\n"
         "Single forward steps\n"
         "$(\\lambda = 0.90,\\; \\|\\boldsymbol{P}_k\\|_2 \\leq 15)$\n"
         "$\\rightarrow (\\hat{\\boldsymbol{J}}_{\\mathrm{phys},k},\\, \\boldsymbol{P}_k,\\, \\hat{\\boldsymbol{\\sigma}}_k)$",
         C_OURS, body_fs=6.3)
    # Leave clean top channel y=82.2..88.4 above Chain Rule for P_k, sigma_k bus!
    card(45.0, 42.8, 16.3, 38.0, "Chain Rule & Tasks",
         "Exact oblique RCM partials\n"
         "2-D centering $(e_x, e_y)$\n"
         "Row $\\boldsymbol{J}_{c,\\mathrm{cam}}[0,:]=0$\n"
         "Concave $\\tilde{r}_{\\mathrm{cov}}=\\sqrt{1-c_{\\mathrm{cov}}}$\n"
         "Exposure-Hold mask $\\mathcal{A}$",
         C_OURS, body_fs=6.3)

    # 3. Co-Frequency Safety Layer (Top-Right)
    zone(68.6, 41.0, 30.6, 56.5, "Co-Frequency Safety Layer", C_RED, C_RED_BG, badge="Thm. 1")
    card(69.8, 66.8, 28.2, 21.6, "Active-Subspace Tightening",
         "Project $\\boldsymbol{P}_k \\rightarrow \\boldsymbol{P}_{\\mathcal{A},k}$ on active axes $\\mathcal{A}$\n"
         "$\\delta_{i,k} = \\beta\\hat{\\sigma}_{i,k}\\sqrt{\\lambda_{\\max}(\\boldsymbol{P}_{\\mathcal{A},k})}\\|\\boldsymbol{\\tau}_{\\mathcal{A}}\\|_2 + \\frac{1}{2}L_{h,i}\\|\\boldsymbol{\\tau}_{\\mathcal{A}}\\|_2^2$",
         C_RED, body_fs=6.3)
    card(69.8, 42.8, 28.2, 20.8, "7-Barrier Robust DT-CBF-OSQP",
         "Single convex QP + inextensible-arc cone\n"
         "$\\hat{\\boldsymbol{J}}_{h,i}\\Delta\\boldsymbol{u}+\\xi_i \\geq -\\gamma_i h_i + \\delta_{i,k}$  +  Camera Guard",
         C_RED, body_fs=6.3)

    # 4. Bottom Plant & Sensing Bus (centered top title pill -> zero arrow collisions)
    zone(25.2, 2.0, 74.0, 27.0, "Coupled Dual-Arm Plant & Real-Time Sensing",
         C_SLATE_DARK, C_SLATE_BG, ls="-", header=False)
    card(26.4, 4.0, 33.4, 20.6, "Multimodal Feedback (15–29 Hz)",
         "6-Axis Wrist F/T ($F_r$)  +  Stereo Oblique Vision\n"
         "$(\\boldsymbol{O}, c_{\\mathrm{cov}}, d_{\\mathrm{clear}}, \\varepsilon)$  +  Robot FK ($\\Delta\\boldsymbol{p}_g, h_{\\mathrm{lift}}, d_{\\mathrm{sr}}$)",
         C_SLATE_DARK, body_fs=6.3)
    card(62.8, 4.0, 35.2, 20.6, "Heterogeneous Dual-Arm Actuation",
         "UR5 (3-DoF $\\Delta\\boldsymbol{p}_g$)  +  KUKA iiwa 7 (4-DoF Oblique RCM $\\Delta\\boldsymbol{q}_c$)\n"
         "Deformable Gallbladder  +  Fascia-Coupled Calot Ducts",
         C_SLATE_DARK, body_fs=6.3)

    # Clean orthogonal routing arrows (ZERO header-bar crossings!)
    # Slow -> Fast
    arrow([(20.0, 67.0), (26.4, 67.0)], color=C_TEAL, label=r"$g^*,\;\boldsymbol{q}_{c,0}$", lx=22.6, ly=72.2)
    # RLS -> Chain Rule
    arrow([(43.2, 59.0), (45.0, 59.0)], color=C_OURS)
    # RLS -> Active-Subspace Tightening (clean straight channel y=84.4 below header, above Chain Rule)
    arrow([(43.2, 84.4), (69.8, 84.4)], color=C_OURS, lw=0.95,
          label=r"$\boldsymbol{P}_k,\; \hat{\boldsymbol{\sigma}}_k$", lx=53.5, ly=84.4)
    # Chain Rule -> OSQP
    arrow([(61.3, 53.2), (69.8, 53.2)], color=C_INK,
          label="$\\boldsymbol{J}_c,\\boldsymbol{J}_h$\n$\\boldsymbol{c}_k,\\boldsymbol{h}_k$", lx=65.5, ly=53.2)
    # Tightening -> OSQP
    arrow([(83.8, 66.8), (83.8, 63.6)], color=C_RED)
    ax.text(85.0, 65.2, r"$\delta_{i,k}$", va="center", ha="left", fontsize=6.0, color=C_RED, weight="bold", zorder=7)
    # OSQP -> Actuators
    arrow([(83.8, 42.8), (83.8, 24.6)], color=C_RED, lw=1.15,
          label=r"$\Delta\boldsymbol{u}_k = [\Delta\boldsymbol{p}_g^\top,\; \Delta\boldsymbol{q}_c^\top]^\top$",
          lx=83.8, ly=35.0)
    # Actuators -> Sensors
    arrow([(62.8, 14.3), (59.8, 14.3)], color=C_SLATE_DARK)
    # Sensors -> Fast Layer RLS
    arrow([(34.9, 24.6), (34.9, 42.8)], color=C_SLATE_DARK, lw=1.1,
          label=r"$\boldsymbol{y}_{\mathrm{phys},k},\; c_{\mathrm{cov},k}$", lx=34.9, ly=35.0)
    # Sensors -> Slow Layer event trigger
    arrow([(26.4, 14.3), (10.3, 14.3), (10.3, 42.8)], color=C_TEAL, lw=0.9, ls="--",
          label="Event monitor\n(stall / saturation)", lx=10.3, ly=26.5)

    return _save(fig, "Fig2_architecture")


# ============================================================================
# Fig. 3: Benchmark 2 Anatomical Gallery (100% Fresh Capped-Tube SOFA Views)
# ============================================================================
def fig3():
    # Render all 4 panels freshly with identical 30-deg laparoscope framing & capped tubes
    sys.path.insert(0, SOFA)
    from gallbladder_scene import SofaGallbladderScene, GB_TARGET_CENTER
    from gb_controller import gb_framing_pose
    from gb_closed_loop import gb_case_from_seed, gb_compute_slow
    from v7_adaptive import run_adaptive
    from make_v7_animations import set_scene, make_gb_scene

    tmp_dir = os.path.join(FIG, "_tmp_fig3")
    os.makedirs(tmp_dir, exist_ok=True)
    rendered = {}

    # 1. Initial rest (occluded) & Over-retraction drag (16:9 HD rectangular 1280x720 FoV)
    pose_demo = gb_framing_pose("L_low", GB_TARGET_CENTER)
    sc_rest = SofaGallbladderScene(grasp_name="fundus", kappa=1.0)
    p_rest = os.path.join(tmp_dir, "rest.png")
    sc_rest.render_scope_rgb(pose_demo, p_rest, size=(640, 360), draw_overlay=True, label_text="")
    sc_rest.close()
    del sc_rest

    sc_over = SofaGallbladderScene(grasp_name="fundus", kappa=1.0)
    sc_over.settle_to(np.array([-8.0, 14.0, 20.0]), max_steps=30, min_steps=8, f_tol=2e-3)
    p_over = os.path.join(tmp_dir, "overretract.png")
    sc_over.render_scope_rgb(pose_demo, p_over, size=(640, 360), draw_overlay=True, label_text="")
    sc_over.close()
    del sc_over

    # 2. Ours (Full) on L_low (seed 1) and U_mid (seed 2 — representative high-V view)
    for port, seed in (("L_low", 1), ("U_mid", 2)):
        case = gb_case_from_seed(port, seed, kappa=1.0, delta=30.0, randomise=True)
        slow = gb_compute_slow(case)
        r = run_adaptive(case, slow, model="B2", use_cbf=True, record_trajectory=True)
        last = r["trajectory"][-1]
        sc = make_gb_scene(case, slow["best"]["xy_mm"], presettle=True)
        set_scene(sc, last["gb"], last["calot"], last["grasper"])
        out_png = os.path.join(tmp_dir, f"ours_{port}.png")
        sc.render_scope_rgb(last["pose"], out_png, size=(640, 360), draw_overlay=True, label_text="")
        sc.close()
        del sc
        rendered[port] = (out_png, r["V"], r["cover"], r["F_final_N"])

    specs = [
        (p_rest, "(a) Initial Rest (Occluded)"),
        (rendered["L_low"][0], f"(b) Ours: L_low ($V$={rendered['L_low'][1]:.2f}, {rendered['L_low'][3]:.2f} N)"),
        (rendered["U_mid"][0], f"(c) Ours: U_mid ($V$={rendered['U_mid'][1]:.2f}, {rendered['U_mid'][3]:.2f} N)"),
        (p_over, "(d) Over-Retraction Drag"),
    ]
    fig, axes = plt.subplots(1, 4, figsize=(7.16, 1.32), gridspec_kw={"wspace": 0.04})
    for ax, (path, title) in zip(axes, specs):
        im = Image.open(path).convert("RGB")
        ax.imshow(im)
        ax.set_title(title, fontsize=7.5, weight="bold", pad=3.5, color=C_INK)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color("#CBD5E1")
            sp.set_linewidth(0.7)
    fig.subplots_adjust(left=0.004, right=0.996, top=0.87, bottom=0.02)
    out = _save(fig, "Fig3_b2_gallery")
    import shutil
    shutil.rmtree(tmp_dir, ignore_errors=True)
    return out


# ============================================================================
# Fig. 4: Dual-Benchmark Performance Comparison (1x4 IEEE Strip + SD Bars)
# ============================================================================
def _load(name):
    with open(os.path.join(SOFA, "results", name), encoding="utf-8") as f:
        return json.load(f)


def fig4():
    raw = _load("v7_adaptive_summary.json")["groups"]
    g = {}
    for k, v in raw.items():
        parts = k.split("|")
        g[(parts[0], parts[1], parts[-1])] = v

    methods = ["B_fixed", "B_serial_fair", "C_pareto_3d", "C_adaptive_nocbf", "C_adaptive_cbf"]
    labels = ["Fixed Scope", "Serial (Fair)", "Rollback FD-QP", "Ours (No CBF)", "Ours (Full)"]
    colors = [C_SLATE, C_AMBER, C_TEAL, "#E07A7A", C_OURS]
    hatches = ["", "", "", "///", ""]
    groups = [("B1", "L_low", "B1\nL_low"), ("B2", "L_low", "B2\nL_low"), ("B2", "U_mid", "B2\nU_mid")]
    metrics = [
        ("V", "(a) Visibility $V\\uparrow$", 1.15, None),
        ("F_final_N", "(b) Steady Force $F_{\\mathrm{fin}}$ (N)$\\downarrow$", 2.70, 1.50),
        ("hard_ok", "(c) Hard Safety (%)$\\uparrow$", 112, 100.0),
        ("step_total_ms", "(d) Step Time (ms)$\\downarrow$", 325, 50.0),
    ]

    fig, axes = plt.subplots(1, 4, figsize=(7.16, 2.30), gridspec_kw={"wspace": 0.34})
    x = np.arange(len(groups))
    w = 0.155
    for ax, (key, title, ymax, ref_y) in zip(axes, metrics):
        for i, m in enumerate(methods):
            vals, errs = [], []
            for b, p, _ in groups:
                st = g.get((b, p, m))
                if st is None:
                    vals.append(0.0)
                    errs.append(0.0)
                elif key == "hard_ok":
                    vals.append(float(st["hard_ok"]) * 100.0)
                    errs.append(0.0)
                else:
                    vals.append(float(st[key]["mean"]))
                    errs.append(float(st[key].get("std", 0.0)))
            ec = C_INK if m == "C_adaptive_cbf" else "#475569"
            lw = 0.85 if m == "C_adaptive_cbf" else 0.45
            ax.bar(
                x + (i - 2) * w, vals, w * 0.92, color=colors[i], edgecolor=ec,
                linewidth=lw, hatch=hatches[i], zorder=3,
                yerr=(errs if key != "hard_ok" else None),
                error_kw=dict(ecolor="#334155", elinewidth=0.55, capsize=1.3, capthick=0.55, zorder=4),
            )
        if ref_y is not None:
            rcol = C_RED if key == "F_final_N" else (C_OURS if key == "step_total_ms" else C_TEAL)
            ax.axhline(ref_y, color=rcol, lw=0.75, ls="--", zorder=2, alpha=0.85)
            if key == "F_final_N":
                ax.text(0.05, 1.58, "B2 limit", fontsize=5.8, color=C_RED)
            elif key == "step_total_ms":
                ax.text(0.45, 62, "20 Hz", fontsize=5.8, color=C_OURS, weight="bold",
                        bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.88))
        ax.set_xticks(x)
        ax.set_xticklabels([grp[2] for grp in groups], fontsize=7.4)
        ax.set_title(title, fontsize=8.1, weight="bold", pad=5)
        ax.set_ylim(0, ymax)
        if key == "V":
            ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
        ax.grid(axis="y", color=C_GRID, lw=0.55, zorder=0)
        ax.tick_params(axis="y", labelsize=6.6, length=2.5)

    handles = [
        Patch(facecolor=colors[i], edgecolor=(C_INK if i == 4 else "#475569"),
              linewidth=(0.85 if i == 4 else 0.5), hatch=hatches[i], label=labels[i])
        for i in range(len(methods))
    ]
    fig.legend(handles=handles, loc="upper center", ncol=5, frameon=False,
               bbox_to_anchor=(0.5, 1.02), fontsize=7.6, handlelength=1.4, columnspacing=1.1)
    fig.subplots_adjust(left=0.05, right=0.99, top=0.80, bottom=0.17)
    return _save(fig, "Fig4_compare")


# ============================================================================
# Fig. 5: Full-Stack Component Ablations & RLS Sensitivity (1x3 IEEE Strip)
# ============================================================================
def fig5():
    s = _load("v7_ablations_summary.json")["variants"]
    order = [
        "Full_v7", "No_Slow_Layer", "No_2D_Denoise", "No_Concave_Rcov",
        "No_Arc_Cone", "No_CBF", "RLS_lam_0.80", "RLS_lam_0.98",
    ]
    short = [
        "Full", "w/o Slow", "w/o 2-D Den.", "w/o Concave",
        "w/o Arc", "w/o DT-CBF", r"$\lambda=0.80$", r"$\lambda=0.98$",
    ]

    def av(name, metric):
        v = s[name]
        if metric == "hard":
            return float(v["hard_ok_rate_pct"])
        return float(v[metric]["mean"])

    # Semantic bar colors: Full=navy, Critical failure=crimson, Moderate=amber/slate, RLS=light navy
    cols = [C_OURS, C_RED, C_RED, "#94A3B8", C_AMBER, C_RED, "#60A5FA", "#60A5FA"]
    x = np.arange(len(order))

    fig, axes = plt.subplots(1, 3, figsize=(7.16, 2.65), gridspec_kw={"wspace": 0.56})

    # (a) Exposure V (solid) and Coverage (hatched)
    ax = axes[0]
    ax.axvspan(5.55, 7.45, color="#EFF6FF", zorder=0)
    ax.bar(x - 0.19, [av(n, "V") for n in order], 0.36, color=cols, edgecolor=C_INK, lw=0.45, zorder=3)
    ax.bar(x + 0.19, [av(n, "cover") for n in order], 0.36, color=cols, alpha=0.42,
           edgecolor=C_INK, lw=0.45, hatch="///", zorder=3)
    ax.set_ylim(0, 1.15)
    ax.set_xticks(x)
    ax.set_xticklabels(short, fontsize=6.8, rotation=36, ha="right", rotation_mode="anchor")
    ax.set_ylabel("Exposure Ratio", fontsize=7.0, color=C_INK, labelpad=2)
    ax.set_title("(a) $V$ (solid) & Cov (hatched)", fontsize=7.4, weight="bold", pad=5)
    ax.grid(axis="y", color=C_GRID, lw=0.55, zorder=0)
    ax.text(1.0, 0.08, "0.00", ha="center", fontsize=6.0, color=C_RED, weight="bold")
    ax.text(6.5, 1.05, r"RLS $\lambda$", ha="center", fontsize=6.0, color=C_OURS, weight="bold")

    # (b) Hard Safety (%) + Peak Force F_pk (N)
    ax = axes[1]
    ax.axvspan(5.55, 7.45, color="#EFF6FF", zorder=0)
    ax.bar(x, [av(n, "hard") for n in order], 0.56, color=cols, edgecolor=C_INK, lw=0.45, alpha=0.82, zorder=2)
    ax.set_ylim(0, 118)
    ax.set_xticks(x)
    ax.set_xticklabels(short, fontsize=6.8, rotation=36, ha="right", rotation_mode="anchor")
    ax.set_ylabel("Hard Safety (%)", fontsize=7.0, color=C_INK, labelpad=2)
    ax.set_title("(b) Safety (%) & Peak Force (N)", fontsize=7.4, weight="bold", pad=5)
    ax.grid(axis="y", color=C_GRID, lw=0.55, zorder=0)
    ax2 = ax.twinx()
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_color(C_RED)
    fpk = [av(n, "F_peak_N") for n in order]
    ax2.plot(x, fpk, "o-", color=C_RED, lw=1.15, ms=3.4, mfc="white", mew=1.0, zorder=5)
    ax2.axhline(1.50, color=C_RED, lw=0.75, ls=":", zorder=4)
    ax2.set_ylim(0.5, 1.75)
    ax2.set_ylabel(r"Peak $F_{\mathrm{pk}}$ (N)", fontsize=6.9, color=C_RED, labelpad=2)
    ax2.tick_params(axis="y", colors=C_RED, labelsize=6.3)

    # (c) Camera Angular Travel (deg, log scale)
    ax = axes[2]
    ax.axvspan(5.55, 7.45, color="#EFF6FF", zorder=0)
    cp = [av(n, "cam_path_deg") for n in order]
    ax.bar(x, cp, 0.56, color=cols, edgecolor=C_INK, lw=0.45, zorder=3)
    ax.set_yscale("log")
    ax.set_ylim(1.5, 550)
    ax.set_xticks(x)
    ax.set_xticklabels(short, fontsize=6.8, rotation=36, ha="right", rotation_mode="anchor")
    ax.set_ylabel("Cam. Travel (°, log)", fontsize=6.9, labelpad=2)
    ax.set_title("(c) Viewpoint Stability (Prop. 1)", fontsize=7.4, weight="bold", pad=5)
    ax.grid(axis="y", color=C_GRID, lw=0.55, zorder=0)
    ax.annotate("60× jitter\n(227.8°)", xy=(2, 228), xytext=(3.6, 175),
                fontsize=6.2, color=C_RED, weight="bold",
                arrowprops=dict(arrowstyle="-|>", color=C_RED, lw=0.85, mutation_scale=7))
    ax.text(0, 4.9, "3.8°", ha="center", fontsize=6.0, color=C_OURS, weight="bold")

    fig.subplots_adjust(left=0.06, right=0.985, top=0.88, bottom=0.26)
    return _save(fig, "Fig5_ablations")


if __name__ == "__main__":
    outs = [fig1(), fig2(), fig3(), fig4(), fig5()]
    for p in outs:
        print(f"[OK] {os.path.basename(p)} ({os.path.getsize(p):,} bytes)")
