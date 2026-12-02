# -*- coding: utf-8 -*-
"""Shared plotting style and 3D primitives for the v4 figures."""
import hashlib
import json
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIGD = os.path.join(ROOT, "figures")


# Every v4 figure carries the numbers it actually drew.  qa_report.py
# recomputes those numbers from the JSON files and compares, so a stale PNG
# (e.g. one drawn with kappa=0 while the report quotes kappa=1) cannot pass.
_META = {}


def tag(key, value):
    _META[str(key)] = value


def emit(name, fig=None, bbox="tight"):
    payload = json.dumps(_META, sort_keys=True, ensure_ascii=False)
    path = os.path.join(FIGD, name)
    if fig is not None:
        fig.savefig(path, metadata={"figdata": payload},
                    bbox_inches=bbox, facecolor="white")
    import PIL.Image as _Im
    got = _Im.open(path).info.get("figdata")
    if got != payload:
        raise RuntimeError("figdata metadata missing in %s" % name)
    with open(path + ".figdata.json", "w", encoding="utf-8") as fh:
        fh.write(payload)
    print("wrote %s  figdata=%s" % (name,
          hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]))
    return path

_FONT = r"C:\Windows\Fonts\msyh.ttc"
if os.path.exists(_FONT):
    FONT = fm.FontProperties(fname=_FONT)
    FONT_B = fm.FontProperties(fname=r"C:\Windows\Fonts\msyhbd.ttc") if os.path.exists(r"C:\Windows\Fonts\msyhbd.ttc") else FONT
else:
    FONT = fm.FontProperties(family="DejaVu Sans")
    FONT_B = FONT

plt.rcParams.update({
    "axes.unicode_minus": False,
    "font.size": 9,
    "savefig.dpi": 220,
    "axes.linewidth": 0.8,
    "axes.edgecolor": "#4b5563",
    "xtick.color": "#374151",
    "ytick.color": "#374151",
})

NAVY = "#2563a6"
DEEP = "#1e3a5f"
RED = "#b23a3a"
GREEN = "#2f7d57"
ORANGE = "#c96a15"
GREY = "#6b7280"
INK = "#111827"
TEAL = "#0f766e"
GOLD = "#caa64a"

def txt(ax, x, y, s, size=9, color=INK, weight="normal", ha="left", va="baseline", **kw):
    fp = FONT_B if weight == "bold" else FONT
    return ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, fontproperties=fp, **kw)

def txt3(ax, x, y, z, s, size=9, color=INK, weight="normal", **kw):
    fp = FONT_B if weight == "bold" else FONT
    return ax.text(x, y, z, s, fontsize=size, color=color, fontproperties=fp, **kw)

def cyl(ax, p0, p1, r, color, alpha=1.0, n=18, shade=True):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
    v = p1 - p0; L = float(np.linalg.norm(v))
    if L < 1e-9:
        return
    z = v / L
    a = np.array([1.0, 0, 0]) if abs(z[0]) < 0.9 else np.array([0, 1.0, 0])
    x = np.cross(z, a); x /= np.linalg.norm(x); y = np.cross(z, x)
    t = np.linspace(0, 2 * np.pi, n); u = np.linspace(0, 1, 2)
    T, U = np.meshgrid(t, u)
    X = p0[0] + v[0] * U + r * (np.cos(T) * x[0] + np.sin(T) * y[0])
    Y = p0[1] + v[1] * U + r * (np.cos(T) * x[1] + np.sin(T) * y[1])
    Z = p0[2] + v[2] * U + r * (np.cos(T) * x[2] + np.sin(T) * y[2])
    ax.plot_surface(X, Y, Z, color=color, alpha=alpha, linewidth=0, shade=shade,
                    antialiased=True, rcount=2, ccount=n)

def cone(ax, C, axis, dist, half_deg, color=NAVY, alpha=0.10, n=44):
    axis = np.asarray(axis, float); axis = axis / np.linalg.norm(axis)
    a = np.array([0, 1.0, 0]) if abs(axis[1]) < 0.9 else np.array([1.0, 0, 0])
    a = np.cross(axis, a); a /= np.linalg.norm(a); b = np.cross(axis, a)
    t = np.linspace(0, 2 * np.pi, n); S, T = np.meshgrid(np.linspace(0, 1, 2), t)
    R = dist * S * np.tan(np.deg2rad(half_deg))
    X = C[0] + (dist * S) * axis[0] + R * (np.cos(T) * a[0] + np.sin(T) * b[0])
    Y = C[1] + (dist * S) * axis[1] + R * (np.cos(T) * a[1] + np.sin(T) * b[1])
    Z = C[2] + (dist * S) * axis[2] + R * (np.cos(T) * a[2] + np.sin(T) * b[2])
    ax.plot_surface(X, Y, Z, color=color, alpha=alpha, linewidth=0, shade=False,
                    rcount=2, ccount=n)

def arc3(ax, center, v1, v2, radius, color, lw=1.6, n=26):
    center = np.asarray(center, float)
    v1 = np.asarray(v1, float); v1 = v1 / np.linalg.norm(v1)
    v2 = np.asarray(v2, float); v2 = v2 / np.linalg.norm(v2)
    c = np.clip(v1 @ v2, -1, 1); ang = np.arccos(c)
    if ang < 1e-6:
        return center + radius * v1
    perp = v2 - c * v1
    perp /= np.linalg.norm(perp)
    ts = np.linspace(0, ang, n)
    pts = center + radius * (np.cos(ts)[:, None] * v1 + np.sin(ts)[:, None] * perp)
    ax.plot(pts[:, 0], pts[:, 1], pts[:, 2], color=color, lw=lw)
    return pts[len(pts) // 2]

def panel_tag(ax, s, color=INK, size=9.5):
    ax.text2D(0.012, 0.982, s, transform=ax.transAxes, fontsize=size,
              fontproperties=FONT_B, color=color, va="top", ha="left",
              bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#d1d5db", lw=0.5, alpha=0.94))

def caption_card(ax, lines, x=0.012, y=0.905, size=7.4):
    ax.text2D(x, y, "\n".join(lines), transform=ax.transAxes, fontsize=size,
              fontproperties=FONT, color="#374151", va="top", ha="left",
              bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="none", alpha=0.86))

def style3d(ax, xlim, ylim, zlim, box, elev=22, azim=-62, labels=("x (mm)", "y (mm)", "z (mm)")):
    ax.set_xlim(*xlim); ax.set_ylim(*ylim); ax.set_zlim(*zlim)
    ax.set_box_aspect(box); ax.view_init(elev=elev, azim=azim)
    ax.set_xlabel(labels[0], fontsize=6.4, labelpad=-8, fontproperties=FONT)
    ax.set_ylabel(labels[1], fontsize=6.4, labelpad=-8, fontproperties=FONT)
    ax.set_zlabel(labels[2], fontsize=6.4, labelpad=-9, fontproperties=FONT)
    ax.tick_params(labelsize=5.2, pad=-3)
    ax.grid(alpha=0.05)
    for pane in (ax.xaxis, ax.yaxis, ax.zaxis):
        pane.pane.set_facecolor("white")
        pane.pane.set_edgecolor("#e5e7eb")
