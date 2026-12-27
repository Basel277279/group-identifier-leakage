"""Paper 3, Figure 6: the two-fit diagnostic the protocol asks for.

Reads covariate_audit.csv (written by covariate_audit.py) and writes
Fig6_audit.pdf / .png.

WHAT THE FIGURE HAS TO SHOW

    (a) The diagnostic itself, as a plane. Each covariate is fitted alone
        twice -- once under a random split, once under pad grouping -- and
        plotted at (random, pad). A covariate carrying transferable
        information sits on the diagonal. One that is a pad label falls to
        the floor: it scores under a random split and scores nothing, or
        less than nothing, once its pad-mates are withheld. Ohio's ground
        elevation sits at (0.392, -0.341).

    (b) Why constancy alone does not predict the fall. Spud year is as
        constant within a pad as elevation is, and barely leaks, because its
        values are shared across hundreds of pads. The leak needs both
        properties: constant within the pad, and singling that pad out.
        Coordinates are the other kind of identifier -- never constant,
        always unique -- and are drawn at the top left corner to make the
        point that the two mechanisms are different.

    python3 make_fig6_audit.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figure_font
import p3_paths as P
os.chdir(P.ROOT)

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

PAL = {'Pennsylvania': '#803b53', 'Ohio': '#d0750a',
       'New Mexico': '#0099e0', 'Colorado': '#3c1ba6'}
MARK = {'Pennsylvania': 'o', 'Ohio': 's', 'New Mexico': '^', 'Colorado': 'D'}
ABBR = {'Pennsylvania': 'PA', 'Ohio': 'OH', 'New Mexico': 'NM', 'Colorado': 'CO'}
INK, MUTED, GRID = '#1a1d21', '#5b6169', '#dfe2e6'

plt.rcParams.update({
    'font.family': figure_font.FAMILY,
    'mathtext.fontset': 'custom',
    'mathtext.rm': figure_font.FAMILY,
    'mathtext.it': figure_font.FAMILY + ':italic',
    'mathtext.bf': figure_font.FAMILY + ':bold',
    'font.size': 8,
    'axes.labelsize': 8,
    'axes.titlesize': 8,
    'xtick.labelsize': 8,
    'ytick.labelsize': 8,
    'legend.fontsize': 8,
    'axes.linewidth': 0.7,
    'xtick.major.width': 0.7,
    'ytick.major.width': 0.7,
    'savefig.dpi': 1000,
    # Type 42 embeds the face as a TrueType subset. Matplotlib's PDF
    # default is Type 3, which some typesetters rasterise; the paper's
    # other figure scripts set 42 for the same reason.
    'pdf.fonttype': 42,
    'ps.fonttype': 42,
    # the same crop the other five figure scripts use, so that every
    # figure in the paper is written by one rule
    'savefig.bbox': 'tight',
    'savefig.pad_inches': 0.05,
})

NAME = {'elevation': 'ground elevation', 'spud_year': 'spud year',
        'coordinates': 'coordinates'}

# Label placement in panel (a), in points from the marker. Set by hand because
# the eight points fall into two clusters and automatic placement collides.
# Label placement for the elevation points in panel (b): Colorado and New
# Mexico sit almost on top of each other.
BOFF = {'Pennsylvania': (-8, 3, 'right', 'bottom'),
        'Ohio': (0, 9, 'center', 'bottom'),
        'New Mexico': (-9, 4, 'right', 'bottom'),
        'Colorado': (-9, -6, 'right', 'top')}

OFF = {
    ('Pennsylvania', 'elevation'): (-10, -2, 'right', 'center'),
    ('Pennsylvania', 'spud_year'): (0, 9, 'center', 'bottom'),
    ('Ohio', 'elevation'): (-11, 0, 'right', 'center'),
    ('Ohio', 'spud_year'): (0, 10, 'center', 'bottom'),
    ('New Mexico', 'elevation'): (9, -1, 'left', 'center'),
    ('New Mexico', 'spud_year'): (0, 10, 'center', 'bottom'),
    ('Colorado', 'elevation'): (9, 1, 'left', 'center'),
    ('Colorado', 'spud_year'): (0, -11, 'center', 'top'),
}


def save(fig, stem, target_mm):
    """Write the PDF and a PNG that is at least 1000 dpi at the printed width.

    The raster targets are 3543 px for a 90 mm single column and 7480 px for
    a 190 mm full page -- 1000 dpi at final size, above any journal
    requirement these figures are prepared against. `savefig.bbox='tight'` crops the unused margin, so the saved image is
    narrower than the figsize and a fixed dpi would undershoot; the dpi is
    therefore derived from the bounding box.

    The bounding box is then CHECKED rather than trusted. `get_tightbbox` and
    the box `savefig` recomputes can differ by a per cent, which is enough to
    land a nominally compliant figure a few dozen pixels under the minimum, so
    the written file is measured and rewritten at a corrected dpi if it is
    short. The printed line reports the width of the file on disk.
    """
    import math
    import struct
    need_px = int(math.ceil(1000.0 * target_mm / 25.4))

    def png_width(path):
        with open(path, 'rb') as fh:
            head = fh.read(24)
        return struct.unpack('>I', head[16:20])[0]

    fig.canvas.draw()
    bb = fig.get_tightbbox(fig.canvas.get_renderer())
    dpi = math.ceil(need_px / bb.width)
    fig.savefig(stem + '.pdf')
    fig.savefig(stem + '.png', dpi=dpi)
    got = png_width(stem + '.png')
    if got < need_px:
        dpi = int(math.ceil(dpi * need_px / float(got))) + 1
        fig.savefig(stem + '.png', dpi=dpi)
        got = png_width(stem + '.png')
    assert got >= need_px, '%s.png is %d px, needs %d' % (stem, got, need_px)
    print('wrote %s.pdf and %s.png (%d dpi, %d px wide, >=1000 dpi at %.0f mm)'
          % (stem, stem, dpi, got, target_mm))

def frame(ax):
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    for s in ('left', 'bottom'):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=MUTED, length=3)


def main():
    d = pd.read_csv('covariate_audit.csv')
    fit = d[d.covariate != 'coordinates'].copy()
    coords = d[d.covariate == 'coordinates'].copy()

    fig, (a, b) = plt.subplots(1, 2, figsize=(6.85, 3.15))

    # ---- (a) the two fits ---------------------------------------------------
    lim = (-0.42, 0.52)
    a.plot(lim, lim, color=GRID, lw=0.9, ls=(0, (4, 3)), zorder=1)
    a.axhline(0.0, color=MUTED, lw=0.7, zorder=1)
    a.annotate('equal under both splits', (0.50, 0.50), xycoords='data',
               ha='right', va='bottom', rotation=38, fontsize=8, color=MUTED)
    # Below the rule rather than on it: at 8 pt the label reached the
    # Colorado marker, which sits just under zero.
    a.annotate('nothing survives leaving the pad', (0.515, -0.075),
               ha='right', va='top', fontsize=8, color=MUTED)

    for _, r in fit.iterrows():
        c = PAL[r.state]
        filled = r.covariate == 'elevation'
        a.errorbar(r.random, r['pad'], xerr=r.random_sd, yerr=r.pad_sd,
                   fmt='none', ecolor=c, elinewidth=0.8, capsize=1.6,
                   capthick=0.8, alpha=0.9, zorder=2)
        a.plot([r.random], [r['pad']], marker=MARK[r.state], ms=5.4,
               mfc=c if filled else 'white', mec=c, mew=1.1, ls='none',
               zorder=3)
        dx, dy, ha, va = OFF[(r.state, r.covariate)]
        a.annotate(ABBR[r.state], (r.random, r['pad']),
                   textcoords='offset points', xytext=(dx, dy), ha=ha, va=va,
                   fontsize=8, color=c)

    a.set_xlim(-0.06, 0.52)
    a.set_ylim(*lim)
    a.set_xlabel('$R^2$ under a random split, covariate fitted alone')
    a.set_ylabel('$R^2$ under pad grouping')
    a.set_yticks([-0.4, -0.2, 0.0, 0.2, 0.4])
    frame(a)
    a.annotate('a', (-0.20, 1.03), xycoords='axes fraction', fontsize=9.5,
               fontweight='bold', color=INK, va='bottom')

    # ---- (b) constancy and uniqueness --------------------------------------
    for _, r in fit.iterrows():
        c = PAL[r.state]
        filled = r.covariate == 'elevation'
        b.plot([100 * r.pad_const], [100 * r.uniq_share], marker=MARK[r.state],
               ms=5.4, mfc=c if filled else 'white', mec=c, mew=1.1,
               ls='none', zorder=3)
        if filled:
            dx, dy, ha, va = BOFF[r.state]
            b.annotate('%s %+.3f' % (ABBR[r.state], r.inflation),
                       (100 * r.pad_const, 100 * r.uniq_share),
                       textcoords='offset points', xytext=(dx, dy),
                       ha=ha, va=va, fontsize=8, color=c)

    # The caption already explains why constancy alone is not enough, so the
    # panel keeps only what the caption does not carry: how little spud year
    # leaks. Three lines of prose at 8 pt did not fit the axes.
    sp = fit[fit.covariate == 'spud_year']
    b.text(50, 96, 'spud year (open markers)\nleaks only +%.3f to +%.3f'
           % (sp.inflation.min(), sp.inflation.max()),
           ha='left', va='top', fontsize=8, color=MUTED)

    for _, r in coords.iterrows():
        b.plot([100 * r.pad_const], [100 * r.uniq_share], marker='x', ms=5.0,
               mew=1.2, color=MUTED, ls='none', zorder=3)
    b.annotate('coordinates,\nall four states:\nnever shared,\nalways unique',
               (1.0, 92.0), textcoords='offset points', xytext=(6, 2),
               ha='left', va='top', fontsize=8, color=MUTED)

    b.set_xlim(-6, 106)
    b.set_ylim(-14, 116)
    b.set_yticks([0, 25, 50, 75, 100])
    b.set_xlabel('constant within the pad (% of multi-well pads)')
    b.set_ylabel('value unique to one pad (% of wells)')
    frame(b)
    b.annotate('b', (-0.20, 1.03), xycoords='axes fraction', fontsize=9.5,
               fontweight='bold', color=INK, va='bottom')

    handles = [Line2D([], [], marker=MARK[s], color=PAL[s], ls='none', ms=5.0,
                      mfc=PAL[s], mec=PAL[s], label=ABBR[s]) for s in PAL]
    handles += [
        Line2D([], [], marker='o', color=INK, ls='none', ms=5.0, mfc=INK,
               mec=INK, label='ground elevation'),
        Line2D([], [], marker='o', color=INK, ls='none', ms=5.0, mfc='white',
               mec=INK, label='spud year'),
    ]
    fig.legend(handles=handles, loc='lower center', ncol=6, frameon=False,
               bbox_to_anchor=(0.5, -0.045), handletextpad=0.4,
               columnspacing=1.4)

    fig.tight_layout(rect=(0, 0.045, 1, 1))
    save(fig, 'Fig6_audit', 174.0)
    print('face:', figure_font.FAMILY)
    print(fit[['state', 'covariate', 'random', 'pad', 'inflation',
               'pad_const', 'uniq_share']].to_string(index=False))


if __name__ == '__main__':
    main()
