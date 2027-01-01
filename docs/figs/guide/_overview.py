"""Shared pieces for the figures of the overview and of the program-structure page (ja/en), and their form for a journal.

Used by fig_overview_* and fig_program_*.  Same conventions as _primer.py: a pixel canvas with y increasing downwards.
Colours stand for what is computed, in every figure of the two pages: BLUE = water, ORANGE = sediment, ground and ice
that shape the land, TEAL = dissolved matter, MAGENTA = floating matter and houses.  BLUE, ORANGE, VIOLET, TEAL and
MAGENTA pass the CVD check against each other.

  python3 make_guide_figs.py overview_scope ...       (in docs/figs) the figures of the guide
  python3 guide/_overview.py DIR [name ...]           (in docs/figs) the same figures for a paper, written to DIR:
                                                      English, no title (the caption carries it), PDF with embedded fonts
"""
import glob
import importlib
import os
import sys
import warnings

import numpy as np
import matplotlib as mpl
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle
from matplotlib.transforms import Bbox
from _primer import (W, GRID, WHITE, PANEL, VIOLET, SOIL, SOIL_EDGE, ROCK, DEPOSIT, MUD, INK, MUTED, RULE, BLUE, ORANGE, WATER, BED,
                     canvas, plot_axes, line, arrow, kblock, quiet, poly, rect, grain, badge, dim, ripple, drawing_style)
from _schematic import curve, patch
from _terms import export

TEAL, MAGENTA = '#00a88a', '#a8336b'
TINT = {BLUE: '#dce9f9', ORANGE: '#fce3d8', VIOLET: '#e3dff3', TEAL: '#d5f1ea', MAGENTA: '#f2dbe5', MUTED: '#ecebe8'}
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
PAPER = os.environ.get('ENCFLOW_FIGS_FOR_PAPER') == '1'


def text(ax, x, y, s, size=9, color=INK, ha='left', va='top', weight='normal', pitch=1.27, **kw):
    """Every line stands on a computed baseline, so labels in one row line up whatever letters they hold."""
    lines = str(s).split('\n')
    em = size * 150 / 72
    n, p = len(lines), pitch * em
    first = {'top': y + 0.88 * em, 'center': y - (n - 1) / 2 * p + 0.365 * em, 'bottom': y - (n - 1) * p - 0.2 * em,
             'baseline': y - (n - 1) * p}[va]
    z = kw.pop('zorder', 20)
    for i, t in enumerate(lines):
        obj = ax.text(x, first + i * p, t, fontsize=size, color=color, ha=ha, va='baseline', fontweight=weight, zorder=z, **kw)
    return obj


def title(ax, t, sub=None):
    if PAPER:
        return
    text(ax, 48, 34, t, 14, weight='bold')
    if sub:
        text(ax, 48, 82, sub, 9.5, color=MUTED)


def box(ax, x, y, w, h, face=WHITE, edge=GRID, lw=1.2, r=8, z=2):
    p = FancyBboxPatch((x + r, y + r), w - 2 * r, h - 2 * r, boxstyle=f'round,pad={r},rounding_size={r}', facecolor=face,
                       edgecolor=edge, linewidth=lw, zorder=z)
    ax.add_patch(p)
    return p


def width(ax, s, size, weight='normal'):
    """Width of a text in the units of the axes (pixels of the canvas)."""
    r = ax.figure.canvas.get_renderer()
    fp = FontProperties(family=mpl.rcParams['font.family'], size=size, weight=weight)
    px = max(r.get_text_width_height_descent(t, fp, False)[0] for t in s.split('\n'))
    return px / abs(ax.transData.transform((1, 0))[0] - ax.transData.transform((0, 0))[0])


def fit(ax, x, y, s, w, size, ha='center', weight='normal', **kw):
    """One line, made smaller when it is wider than w."""
    while width(ax, s, size, weight) > w and size > 7:
        size -= 0.2
    return text(ax, x, y, s, size, ha=ha, va='center', weight=weight, **kw)


def chip(ax, x, y, s, color, size=8.8, pad=12, h=34, weight='normal', tone='tint', anchor='l'):
    """Rounded label; returns its right edge."""
    w = width(ax, s, size, weight) + 2 * pad
    x0 = {'l': x, 'c': x - w / 2, 'r': x - w}[anchor]
    face, edge, tc = {'solid': (color, color, WHITE), 'line': (WHITE, color, INK), 'tint': (TINT.get(color), 'none', INK)}[tone]
    box(ax, x0, y - h / 2, w, h, face, edge, r=6, z=9)
    text(ax, x0 + w / 2, y, s, size, color=tc, ha='center', va='center', weight=weight)
    return x0 + w


def render(build, stem, lang):
    """Draw build(lang) and write docs/figs/<stem>[_en]; a glyph that the font lacks is an error."""
    with warnings.catch_warnings():
        warnings.simplefilter('error', UserWarning)
        with drawing_style():
            return export(build(lang), stem, lang)


def ink_box(fig, pad=0.05):
    """Bounding box of everything that is not white, in inches (the canvas spans the page, so 'tight' keeps empty bands)."""
    fig.canvas.draw()
    a = np.asarray(fig.canvas.buffer_rgba())[:, :, :3].min(axis=2) < 250
    r, c = np.where(a.any(axis=1))[0], np.where(a.any(axis=0))[0]
    d, h = fig.dpi, a.shape[0]
    return Bbox([[c[0] / d - pad, (h - 1 - r[-1]) / d - pad], [(c[-1] + 1) / d + pad, (h - r[0]) / d + pad]])


def paper(dest, names):
    os.makedirs(dest, exist_ok=True)
    with drawing_style():
        mpl.rcParams.update({'font.family': ['Liberation Sans', 'DejaVu Sans'], 'pdf.fonttype': 42})
        for n in names:
            fig = importlib.import_module('fig_' + n).build('en')
            path = os.path.join(dest, n + '.pdf')
            fig.savefig(path, format='pdf', dpi=400, metadata={'CreationDate': None}, bbox_inches=ink_box(fig))
            plt.close(fig)
            print('wrote', path)


if __name__ == '__main__':
    os.environ['ENCFLOW_FIGS_FOR_PAPER'] = '1'        # read by the copy of this module that the figure scripts import
    if len(sys.argv) < 2:
        sys.exit('usage: python3 guide/_overview.py DIR [name ...]')
    paper(sys.argv[1], sys.argv[2:] or sorted(os.path.basename(f)[4:-3] for k in ('overview', 'program')
                                              for f in glob.glob(os.path.join(HERE, f'fig_{k}_*.py'))))
