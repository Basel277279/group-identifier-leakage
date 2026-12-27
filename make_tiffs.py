"""Write the submission TIFFs from the figure PDFs.

WHY TIFF, AND AT WHAT SIZE

    Springer asks for artwork sized to the text width -- 84 mm for one column,
    174 mm for two -- with lettering of 8 to 12 pt at that size, and for raster
    artwork at 300 dpi for halftones, 600 dpi for combination art and 1200 dpi
    for line art. These figures are coloured line drawings with dense marker
    fields rather than photographs or bitonal line art, which is combination
    art: 600 dpi.

    Every figure is drawn 174 mm wide and saved with `bbox_inches='tight'`, so
    the PDF on disk is the drawn ink, 155 to 172 mm wide, and the printed size
    is reached by enlarging it into the 174 mm column. This script does that
    enlargement itself rather than leaving it to the typesetter: each PDF is
    rasterised at whatever resolution yields 4110 px, and the TIFF then
    declares 600 dpi, so 4110 px is exactly 174 mm. What the journal receives
    is the figure at its printed size and resolution, with no scaling left to
    do and no question about what the lettering will measure.

    LZW is lossless and is the compression Springer names. The TIFFs are
    8-bit RGB; nothing here is greyscale-only or bitonal.

    The PNGs beside them remain the 1000 dpi copies and are not replaced.

    python3 make_tiffs.py             -> Fig1.tif .. Fig7.tif
    python3 make_tiffs.py --check     -> measure the TIFFs, write nothing
"""
import os
import re
import subprocess
import sys

from PIL import Image

MM = 174.0                      # Springer's two-column text width
DPI = 600                       # combination art
PX = int(round(MM / 25.4 * DPI))

FIGURES = [(1, 'Fig1_map'), (2, 'Fig2_recovery'), (3, 'Fig3_occupancy'),
           (4, 'Fig4_radius'), (5, 'Fig5_mechanism'), (6, 'Fig6_audit'),
           (7, 'Fig7_proxies')]

HERE = os.path.dirname(os.path.abspath(__file__))


def pdf_width_mm(path):
    out = subprocess.run(['pdfinfo', path], capture_output=True, text=True,
                         check=True).stdout
    m = re.search(r'Page size:\s+([\d.]+) x ([\d.]+)', out)
    return float(m.group(1)) * 25.4 / 72.0


def check(out_dir):
    bad = 0
    for n, _ in FIGURES:
        p = os.path.join(out_dir, 'Fig%d.tif' % n)
        if not os.path.exists(p):
            print('  MISSING  Fig%d.tif' % n)
            bad += 1
            continue
        im = Image.open(p)
        dpi = im.info.get('dpi', (0, 0))
        mm = im.size[0] / float(dpi[0]) * 25.4 if dpi[0] else 0
        ok = (im.size[0] == PX and round(dpi[0]) == DPI
              and im.mode == 'RGB'
              and im.info.get('compression') in ('tiff_lzw', None))
        print('  %-4s Fig%d.tif  %d x %d px  %.0f dpi  %.1f mm  %s  %.1f MB'
              % ('ok' if ok else 'FAIL', n, im.size[0], im.size[1],
                 dpi[0] or 0, mm, im.mode, os.path.getsize(p) / 1e6))
        bad += 0 if ok else 1
    return bad


def main():
    out_dir = HERE
    if '--check' in sys.argv:
        sys.exit(1 if check(out_dir) else 0)

    for n, stem in FIGURES:
        pdf = os.path.join(HERE, stem + '.pdf')
        if not os.path.exists(pdf):
            sys.exit('%s is missing; run reproduce_figures.py first' % pdf)
        # Rasterise at the resolution that lands exactly on PX, so the only
        # resampling is the one pdftoppm does from the vector source.
        r = PX / (pdf_width_mm(pdf) / 25.4)
        base = os.path.join(out_dir, 'Fig%d' % n)
        subprocess.run(['pdftoppm', '-png', '-r', '%.4f' % r, '-singlefile',
                        pdf, base], check=True)
        im = Image.open(base + '.png').convert('RGB')
        if im.size[0] != PX:                      # rounding, a pixel either way
            h = int(round(im.size[1] * PX / im.size[0]))
            im = im.resize((PX, h), Image.LANCZOS)
        im.save(base + '.tif', format='TIFF', compression='tiff_lzw',
                dpi=(DPI, DPI))
        os.remove(base + '.png')
        print('wrote Fig%d.tif  %d x %d px at %d dpi = %.0f mm wide'
              % (n, im.size[0], im.size[1], DPI, MM))

    print()
    sys.exit(1 if check(out_dir) else 0)


if __name__ == '__main__':
    main()
