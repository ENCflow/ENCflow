"""Shared pieces for the figures of the sediment primers (ja/en).

Used by fig_geomorph_guide, fig_river_sediment, fig_river_banks, fig_debris_flow, fig_coastal_sediment and
fig_landscape.  Same conventions as _terms.py: a pixel canvas with y increasing downwards, plots in their own axes.
Colours stand for what moves the sediment, in every figure of the six pages: BLUE = flowing water and waves,
ORANGE = gravity (soil and rock falling or creeping), VIOLET = sediment and water flowing as one mixture,
MUTED = changes of the rock and soil themselves.  The three hues pass the CVD check against each other.
"""
import math
import numpy as np
from matplotlib.patches import Circle, Polygon, Rectangle, FancyArrowPatch
from _terms import canvas, plot_axes, export, text, line, arrow, INK, MUTED, RULE, BLUE, ORANGE, WATER, BED
from _geomorph import kwrap, kblock
from _schematic import drawing_style

W = 1500
GRID, WHITE, PANEL = '#c7d0d7', '#ffffff', '#f7f8fa'
VIOLET = '#4a3aa7'
SOIL, SOIL_EDGE, ROCK = '#e4d9c8', '#8c7b63', '#cfcac0'
DEPOSIT, MUD = '#c9a97c', '#a9927a'
G = 9.81
S_REL = 1.65                    # submerged specific gravity of sediment


def title(ax, t, sub=None):
    text(ax, 48, 34, t, 14, weight='bold')
    if sub:
        text(ax, 48, 82, sub, 9.5, color=MUTED)


def quiet(pa, grid=None):
    for k in ('left', 'bottom'):
        pa.spines[k].set_color(GRID)
    pa.tick_params(which='both', color=GRID, labelcolor=MUTED, labelsize=8.5)
    if grid:
        pa.grid(axis=grid, color=RULE, lw=0.8, zorder=0)
        pa.set_axisbelow(True)


def key(ax, x, y, color, label, ls='-', size=9.5, lw=2.0):
    line(ax, [(x, y), (x + 44, y)], color, lw, ls=ls)
    return text(ax, x + 58, y, label, size, va='center')


def poly(ax, pts, face, edge='none', lw=1.0, z=2, **kw):
    p = Polygon(np.asarray(pts, float), closed=True, facecolor=face, edgecolor=edge, linewidth=lw, zorder=z, **kw)
    ax.add_patch(p)
    return p


def rect(ax, x, y, w, h, face, edge='none', lw=1.0, z=1, **kw):
    p = Rectangle((x, y), w, h, facecolor=face, edgecolor=edge, linewidth=lw, zorder=z, **kw)
    ax.add_patch(p)
    return p


def grain(ax, x, y, r, face=DEPOSIT, edge=SOIL_EDGE, lw=0.9, z=8):
    p = Circle((x, y), r, facecolor=face, edgecolor=edge, linewidth=lw, zorder=z)
    ax.add_patch(p)
    return p


def badge(ax, x, y, s, color, r=15, size=9):
    """Filled disc with a white letter."""
    ax.add_patch(Circle((x, y), r, facecolor=color, edgecolor='none', zorder=18))
    text(ax, x, y, s, size, color=WHITE, ha='center', va='center', weight='bold')


def dim(ax, a, b, label=None, color=MUTED, size=8.8, dxy=(0, 0), ha='center', va='center', lw=1.0):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle='<->', mutation_scale=9, color=color, lw=lw, shrinkA=0, shrinkB=0,
                                 zorder=12))
    if label:
        text(ax, (a[0] + b[0]) / 2 + dxy[0], (a[1] + b[1]) / 2 + dxy[1], label, size, color=color, ha=ha, va=va)


def ripple(ax, x0, x1, y, amp=4, wave=46, color=BLUE, lw=1.6, z=6):
    """Wavy water surface."""
    x = np.linspace(x0, x1, max(int(x1 - x0), 2))
    line(ax, np.column_stack([x, y + amp * np.sin(2 * np.pi * (x - x0) / wave)]), color, lw, z=z)


def draw_all(figs, lang):
    """figs: [(stem, build)].  Writes every figure of the page and returns the last path (make_guide_figs prints it)."""
    with drawing_style():
        for stem, build in figs:
            last = export(build(lang), stem, lang)
    return last


# ---------------------------------------------------------------- formulas shared by the estimates
def rubey(d):
    """Settling velocity (m/s) of a grain of diameter d (m) in clean water at 20 deg C (Rubey 1933)."""
    nu = 1.0e-6
    a = 36 * nu * nu / (S_REL * G * d ** 3)
    return (math.sqrt(2 / 3 + a) - math.sqrt(a)) * math.sqrt(S_REL * G * d)


def shields(ustar, d):
    """Dimensionless shear stress of friction velocity ustar (m/s) on grains of diameter d (m)."""
    return ustar ** 2 / (S_REL * G * d)
