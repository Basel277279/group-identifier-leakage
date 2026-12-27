"""Paper 3, Figure 1: the study area and the geometry the partition unit rests on.

Writes Fig1_map.pdf / .png.

    python3 make_fig1_map.py

WHAT THE FIGURE HAS TO SHOW

    (a) Where the 29,670 wells are. Four states, four plays, two of them
        with a published pad register and two without.

    (b) That pads are far apart. Two pads in Ohio, 1.5 km from each
        other, each a tight knot of wellheads. They were found inside a
        4 km window, but the axes are set to the pads, so the panel is
        titled for the separation it shows rather than for the search.

    (c) That a pad is tight. Twenty-one wellheads of one Ohio pad, spanning
        38 m end to end with a median nearest neighbour of 4.6 m. The band
        marks 3-15 m, the interval in which the entire validation inflation
        appears (Section 5). The paper's measured answer to 'what is the unit
        of dependence' is the width of this panel.

    State outlines are the US Census cartographic boundaries as distributed
    in the us-atlas TopoJSON (states-10m), decoded here rather than fetched
    at run time.

"""
import json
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
from matplotlib.patches import Rectangle
from pyproj import Transformer

import load_states

PAL = {'Pennsylvania': '#803b53', 'Ohio': '#d0750a',
       'New Mexico': '#0099e0', 'Colorado': '#3c1ba6'}
ABBR = {'Pennsylvania': 'PA', 'Ohio': 'OH', 'New Mexico': 'NM',
        'Colorado': 'CO'}
INK, MUTED, GRID = '#1a1d21', '#5b6169', '#dfe2e6'
# State outlines: the US Census cartographic boundaries as distributed in the
# us-atlas TopoJSON (states-10m), shipped here so the figure draws offline.
# ISC licence, LICENSE_us-atlas.txt.
TOPO = 'us_states_10m.json'
REG = P.oh('oh_register.csv')
PAD = 1553
R_EARTH = 6371000.0

plt.rcParams.update({
    'font.family': figure_font.FAMILY,
    'mathtext.fontset': 'custom',
    'mathtext.rm': figure_font.FAMILY,
    'mathtext.it': figure_font.FAMILY + ':italic',
    'font.size': 8,
    'axes.labelsize': 8,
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

# Alaska, Hawaii and the territories are dropped: the study is in the
# contiguous states and a national frame that included them would shrink it.
SKIP = {'02', '15', '60', '66', '69', '72', '78'}


def topo_polygons(path):
    """Decode a TopoJSON object into {state name: [ring, ...]} in lon/lat."""
    t = json.load(open(path))
    sx, sy = t['transform']['scale']
    tx, ty = t['transform']['translate']
    arcs = []
    for arc in t['arcs']:
        x = y = 0
        pts = []
        for dx, dy in arc:
            x += dx
            y += dy
            pts.append((x * sx + tx, y * sy + ty))
        arcs.append(np.asarray(pts))

    def ring(idx):
        out = []
        for i in idx:
            a = arcs[~i][::-1] if i < 0 else arcs[i]
            out.append(a[1:] if out else a)
        return np.vstack(out)

    states = {}
    for g in t['objects']['states']['geometries']:
        if g.get('id') in SKIP:
            continue
        name = g['properties']['name']
        if g['type'] == 'Polygon':
            rings = [ring(r) for r in g['arcs']]
        else:
            rings = [ring(r) for poly in g['arcs'] for r in poly]
        states[name] = rings
    return states


def local_metres(lat, lon, lat0, lon0):
    x = R_EARTH * np.radians(lon - lon0) * np.cos(np.radians(lat0))
    y = R_EARTH * np.radians(lat - lat0)
    return x, y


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
    wells = {k: f() for k, f in load_states.STATES.items()}
    states = topo_polygons(TOPO)
    tr = Transformer.from_crs('EPSG:4326', 'ESRI:102003', always_xy=True)

    fig = plt.figure(figsize=(6.85, 3.6))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.62, 1.0],
                          height_ratios=[1, 1], wspace=0.26, hspace=0.62)
    a = fig.add_subplot(gs[:, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 1])

    # ---- (a) the four states ------------------------------------------------
    for name, rings in states.items():
        col = PAL.get(name)
        for r in rings:
            x, y = tr.transform(r[:, 0], r[:, 1])
            a.fill(x, y, facecolor='#f4f5f7' if col is None else col,
                   edgecolor='white' if col is None else col,
                   lw=0.4, alpha=1.0 if col is None else 0.14, zorder=1)
            a.plot(x, y, color=GRID if col is None else col,
                   lw=0.4 if col is None else 0.8, zorder=2)

    for name, d in wells.items():
        x, y = tr.transform(d.lon.values, d.lat.values)
        a.plot(x, y, ls='none', marker='.', ms=0.7, color=PAL[name],
               alpha=0.55, zorder=3)
        a.annotate('%s\n%s wells' % (ABBR[name], format(len(d), ',')),
                   (np.mean(x), np.mean(y)), textcoords='offset points',
                   xytext=LBL[name][:2], ha=LBL[name][2], va=LBL[name][3],
                   fontsize=8, color=PAL[name], zorder=4)

    a.set_aspect('equal')
    a.set_axis_off()
    a.annotate('a', (0.01, 0.99), xycoords='axes fraction', fontsize=9.5,
               fontweight='bold', color=INK, va='top')

    # ---- (b) two pads, 1.5 km apart ----------------------------------------
    reg = pd.read_csv(REG).dropna(subset=['lat', 'lon'])
    home = reg[reg.PadNumber == PAD]
    lat0, lon0 = home.lat.mean(), home.lon.mean()
    x, y = local_metres(reg.lat.values, reg.lon.values, lat0, lon0)
    reg = reg.assign(x=x, y=y)
    win = reg[(reg.x.abs() < 2000) & (reg.y.abs() < 1300)]

    for pad, d in win.groupby('PadNumber'):
        col = PAL['Ohio'] if pad == PAD else MUTED
        b.plot(d.x, d.y, ls='none', marker='o', ms=2.6, mfc=col, mec=col,
               zorder=3)
        b.annotate('%d wells' % len(d), (d.x.mean(), d.y.mean()),
                   textcoords='offset points', xytext=(0, 11), ha='center',
                   va='bottom', fontsize=8, color=col)
    o = win[win.PadNumber != PAD]
    b.annotate('', xy=(0, 0), xytext=(o.x.mean(), o.y.mean()),
               arrowprops=dict(arrowstyle='<->', color=MUTED, lw=0.7,
                               shrinkA=6, shrinkB=6))
    sep = np.hypot(o.x.mean(), o.y.mean())
    b.annotate('%.1f km' % (sep / 1000.0),
               (0.5 * o.x.mean(), 0.5 * o.y.mean()),
               textcoords='offset points', xytext=(0, -12), ha='center',
               va='top', fontsize=8, color=MUTED)
    b.set_xlim(-1900, 600)
    b.set_ylim(-950, 650)
    b.set_aspect('equal')
    b.set_xlabel('metres east of the pad', labelpad=1.5)
    b.set_ylabel('metres north', labelpad=1.5)
    b.annotate('two pads 1.5 km apart, Ohio', (0.5, 1.10),
               xycoords='axes fraction', ha='center', va='bottom',
               fontsize=8, color=INK)
    frame(b)
    b.annotate('b', (-0.16, 1.06), xycoords='axes fraction', fontsize=9.5,
               fontweight='bold', color=INK, va='top')

    # ---- (c) one pad, 21 wellheads -----------------------------------------
    hx, hy = local_metres(home.lat.values, home.lon.values, lat0, lon0)
    dd = np.hypot(hx[:, None] - hx[None, :], hy[:, None] - hy[None, :])
    nn = np.sort(dd + np.eye(len(hx)) * 1e9, axis=1)[:, 0]
    c.axhspan(-100, 100, xmin=0, xmax=0, color='none')          # keep limits
    c.plot(hx, hy, ls='none', marker='o', ms=4.0, mfc='white',
           mec=PAL['Ohio'], mew=1.0, zorder=3)
    c.set_aspect('equal')
    span = dd.max()
    c.annotate('%d wellheads, %.0f m end to end, median spacing %.1f m:\n'
               'the 3–15 m scale at which the whole inflation appears'
               % (len(hx), span, np.median(nn)), (0.0, 0.99),
               xycoords='axes fraction', ha='left', va='top', fontsize=8,
               color=MUTED)
    j = int(np.argsort(nn)[len(nn) // 2])
    k = int(np.argmin(dd[j] + np.eye(len(hx))[j] * 1e9))
    c.annotate('', xy=(hx[k], hy[k]), xytext=(hx[j], hy[j]),
               arrowprops=dict(arrowstyle='<->', color=INK, lw=0.7,
                               shrinkA=3.5, shrinkB=3.5))
    c.annotate('%.1f m' % nn[j], (0.5 * (hx[j] + hx[k]), 0.5 * (hy[j] + hy[k])),
               textcoords='offset points', xytext=(11, 6), ha='left',
               va='bottom', fontsize=8, color=INK)
    c.annotate('one pad, Ohio', (0.5, 1.03), xycoords='axes fraction',
               ha='center', va='bottom', fontsize=8, color=INK)
    c.plot([-14, -4], [-16, -16], color=INK, lw=1.2, solid_capstyle='butt')
    c.annotate('10 m', (-9, -15), ha='center', va='bottom', fontsize=8,
               color=INK)
    c.set_xlim(-22, 22)
    c.set_ylim(-19, 19)
    c.set_axis_off()
    c.annotate('c', (-0.16, 1.06), xycoords='axes fraction', fontsize=9.5,
               fontweight='bold', color=INK, va='top')

    save(fig, 'Fig1_map', 174.0)
    print('face:', figure_font.FAMILY)
    for k, d in wells.items():
        print('%-14s %6d' % (k, len(d)))
    print('pad %d: %d wells, span %.1f m, median nearest %.2f m'
          % (PAD, len(hx), span, np.median(nn)))
    print('neighbour pad separation %.0f m' % sep)


LBL = {'Pennsylvania': (2, 20, 'center', 'bottom'),
       'Ohio': (-18, -6, 'right', 'center'),
       'New Mexico': (12, -8, 'left', 'top'),
       'Colorado': (-16, 10, 'right', 'bottom')}

if __name__ == '__main__':
    main()
