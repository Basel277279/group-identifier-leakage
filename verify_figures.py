"""Check that the seven figures draw the numbers the result tables hold.

Each figure script is re-run with `Figure.savefig` intercepted, every marker,
line vertex and annotation anchor is harvested from the figure in memory, and
the coordinates are matched against the CSV the script read. Nothing is
compared by eye and nothing is compared to a stored image, so this still passes
on a machine whose typeface differs from the one the deposited artwork was
drawn in.

Figure 1 needs the derived state tables in `Data/`; the other six need only the
result tables beside this script. Figure 1 is skipped, with a message, when
`Data/` is empty.

    python3 verify_figures.py
"""
import importlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import matplotlib
matplotlib.use('Agg')
import numpy as np
import pandas as pd
from matplotlib.figure import Figure

import p3_paths as P

os.chdir(P.ROOT)

FAIL = []
MARKS = {'o', 's', '^', 'D', 'v', '<', '>', 'P', 'X', '*', 'x'}


def check(ok, label, detail=''):
    print('  %-4s %s%s' % ('ok' if ok else 'FAIL', label,
                           ('  ' + detail) if detail else ''))
    if not ok:
        FAIL.append(label)


def harvest(module):
    """Run a figure script without writing files; return its figures."""
    out = []
    real = Figure.savefig
    Figure.savefig = lambda self, *a, **k: (out.append(self)
                                            if self not in out else None)
    try:
        m = importlib.import_module(module)
        importlib.reload(m)
        if hasattr(m, 'main'):
            m.main()
    finally:
        Figure.savefig = real
    return out


def marks(ax):
    pts = []
    for ln in ax.lines:
        if ln.get_marker() in MARKS:
            pts.extend(zip(np.atleast_1d(ln.get_xdata()),
                           np.atleast_1d(ln.get_ydata())))
    for col in ax.collections:
        off = col.get_offsets()
        if off is not None and len(off):
            pts.extend([(p[0], p[1]) for p in np.asarray(off)])
    return [p for p in pts if np.isfinite(p[0]) and np.isfinite(p[1])]


def verts(ax):
    pts = []
    for ln in ax.lines:
        pts.extend(zip(np.atleast_1d(ln.get_xdata()),
                       np.atleast_1d(ln.get_ydata())))
    for t in ax.texts:
        xy = getattr(t, 'xy', None)
        if xy is not None:
            pts.append((float(xy[0]), float(xy[1])))
    return [p for p in pts if np.isfinite(p[0]) and np.isfinite(p[1])]


def texts(figs):
    out = []
    for f in figs:
        for ax in f.axes:
            out.extend(t.get_text() for t in ax.texts)
        out.extend(t.get_text() for t in f.texts)
    return out


def has(pts, v, axis=1, tol=5e-4):
    return any(abs(p[axis] - v) <= tol for p in pts)


def printed(figs, v, nd=3):
    s = ('%+.*f' % (nd, v)).replace('-', '\u2212')
    return any(s in t or s.replace('+', '') in t for t in texts(figs))


print('Figure 2  recovery_sweep.csv')
rs = pd.read_csv('recovery_sweep.csv')
figs = harvest('make_fig2_recovery')
pts = sum((marks(ax) for ax in figs[0].axes), [])
best = rs[rs.constraint == 'distance']
best = best.loc[best.groupby('state').f1.idxmax()]
for _, r in best.iterrows():
    check(has(pts, r.f1, 1, 1e-9), 'best distance-only F1 drawn for %s' % r.state,
          '%.4f at %d m' % (r.f1, r.radius_m))

print()
print('Figure 3  fig_data.csv, co_gradient.csv')
fd = pd.concat([pd.read_csv('fig_data.csv'), pd.read_csv('co_gradient.csv')])
agg = fd.groupby(['state', 'bin']).inflation.mean()
figs = harvest('make_fig3_occupancy')
pts = sum((marks(ax) for ax in figs[0].axes), [])
missing = [k for k, v in agg.items() if not has(pts, v, 1, 1e-6)]
check(not missing, 'every state-by-occupancy inflation is plotted', str(missing))

print()
print('Figure 4  radius_sweep.csv, radius_fine.csv')
sw = pd.read_csv('radius_sweep.csv')
fi = pd.read_csv('radius_fine.csv')
figs = harvest('make_fig4_radius')
pts = sum((marks(ax) for ax in figs[0].axes), [])
want = []
fine_states = set(fi[fi.radius_m > 0].state)
for _, r in fi[(fi.radius_m > 0) & (fi.radius_m <= 20)].iterrows():
    want.append((r.state, r.radius_m, r.inflation))
for _, r in sw[(sw.radius_m >= 25)
               | ((sw.radius_m > 0) & (~sw.state.isin(fine_states)))].iterrows():
    want.append((r.state, r.radius_m, r.inflation))
missing = [(s, m) for s, m, v in want
           if not (has(pts, v, 1, 1e-6) or printed(figs, v))]
check(not missing, 'every swept radius is plotted or printed', str(missing[:5]))
nm10 = sw[(sw.state == 'New Mexico') & (sw.radius_m == 10)].inflation.iloc[0]
check(has(pts, nm10, 1, 1e-6), "New Mexico's 10 m point is on the curve",
      '%+.3f' % nm10)

print()
print('Figure 5  fig5_data.csv')
f5 = pd.read_csv('fig5_data.csv')
figs = harvest('make_fig5_mechanism')
a, b = figs[0].axes[0], figs[0].axes[1]
pa, pb = verts(a), verts(b)
for _, r in f5.iterrows():
    check(has(pa, r.full_infl, 0, 1e-9) and has(pa, r.nocoord_infl, 0, 1e-9),
          'both inflations drawn for %s' % r.state,
          '%+.3f -> %+.3f' % (r.full_infl, r.nocoord_infl))
    check(has(pb, r.elev_random, 0, 1e-9) and has(pb, r.elev_pad, 0, 1e-9),
          'elevation-alone pair drawn for %s' % r.state)

print()
print('Figure 6  covariate_audit.csv')
ca = pd.read_csv('covariate_audit.csv')
fit = ca[ca.covariate != 'coordinates']
figs = harvest('make_fig6_audit')
pa, pb = marks(figs[0].axes[0]), marks(figs[0].axes[1])
miss = [(r.state, r.covariate) for _, r in fit.iterrows()
        if not any(abs(p[0] - r.random) < 1e-6 and abs(p[1] - r['pad']) < 1e-6
                   for p in pa)]
check(not miss, 'every (random, pad) pair is plotted', str(miss))
miss = [(r.state, r.covariate) for _, r in ca.iterrows()
        if not any(abs(p[0] - 100 * r.pad_const) < 1e-4
                   and abs(p[1] - 100 * r.uniq_share) < 1e-4 for p in pb)]
check(not miss, 'every (constancy, uniqueness) pair is plotted', str(miss))

print()
print('Figure 7  proxy_compare.csv')
pc = pd.read_csv('proxy_compare.csv')
figs = harvest('make_fig7_proxies')
pts = sum((marks(ax) for ax in figs[0].axes), [])
miss = [(r.state, r.scheme) for _, r in pc.iterrows()
        if not r.scheme.startswith('pad (')
        and not (has(pts, r.delta, 0, 1e-9) or printed(figs, r.delta))]
check(not miss, 'every scheme difference is drawn or printed', str(miss))

print()
print('Figure 1  the derived state tables')
try:
    import load_states
    wells = {k: f() for k, f in load_states.STATES.items()}
except Exception as e:                                       # noqa: BLE001
    print('  skipped: %s' % e)
    print('  Figure 1 needs Data/; see Data/README.md.')
else:
    for k, n in (('Pennsylvania', 2464), ('Ohio', 1158),
                 ('New Mexico', 13947), ('Colorado', 12101)):
        check(len(wells[k]) == n, 'Table 1 count reproduced for %s' % k,
              str(len(wells[k])))
    figs = harvest('make_fig1_map')
    A, B, C = figs[0].axes
    drawn = [len(np.atleast_1d(ln.get_xdata())) for ln in A.lines
             if ln.get_marker() == '.']
    for k, n in (('Pennsylvania', 2464), ('Ohio', 1158),
                 ('New Mexico', 13947), ('Colorado', 12101)):
        check(n in drawn, 'panel a plots %d points for %s' % (n, k))
    reg = pd.read_csv(P.oh('oh_register.csv')).dropna(subset=['lat', 'lon'])
    home = reg[reg.PadNumber == 1553]
    pc_ = [p for ln in C.lines if ln.get_marker() == 'o'
           for p in zip(np.atleast_1d(ln.get_xdata()),
                        np.atleast_1d(ln.get_ydata()))]
    check(len(pc_) == len(home), 'panel c draws one marker per wellhead',
          '%d of %d' % (len(pc_), len(home)))

print()
print('FAILURES: %d' % len(FAIL))
for f in FAIL:
    print('  -', f)
sys.exit(1 if FAIL else 0)
