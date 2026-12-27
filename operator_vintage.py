"""How often a registered Ohio pad carries more than one operator, by vintage.

WHY THIS EXISTS
    §3 rejects the operator field as a constraint on the clustering because a
    pad whose wells changed hands splits: 15.3% of Ohio's registered pads carry
    more than one operator code. §8.2 then makes the sharper point, that the
    hazard is vintage-dependent. Operator turnover accumulates with age, so on
    a recent sample the multi-operator share collapses to about 2% and an
    evaluation restricted to recent wells finds operator grouping nearly
    harmless — supporting the wrong conclusion that it substitutes for the pad.
    A replication on recent wells alone would therefore not reproduce §7.

WHAT IS COUNTED
    The FULL published register, every vintage, not only the wells still
    producing: 4,618 wells on 1,070 pads, as `oh_register.csv` carries them.
    A pad is multi-operator if its wells hold more than one distinct OPNO.

    "Spudded entirely from Y" means every well on the pad has a spud year of Y
    or later. 543 of the 4,618 wells carry no spud year at all, and a pad
    holding one of those cannot be placed in a vintage either way, so each
    vintage row drops every pad containing such a well — 287 pads in all. That
    is why the 2016 row counts 380 pads rather than the 436 a bare minimum-year
    rule would admit, and why the shares it reports are of the pads whose
    vintage is known rather than of all pads. The full-register row does not
    apply the rule, since it asks nothing about dates.

    Cutting the register by a date window and re-forming pads inside it would
    be the mistake §3 warns against — a spud window splits pads drilled out
    slowly — so pads are kept whole and selected, never cut.

    python3 operator_vintage.py      -> operator_vintage.csv
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p3_paths as P

import pandas as pd

VINTAGES = (2016, 2018, 2020, 2022)


def multi_operator_share(reg):
    """Pads holding more than one operator code, as a share of the pads given."""
    per_pad = reg.groupby('PadNumber').OPNO.nunique()
    return len(per_pad), int((per_pad > 1).sum())


def main():
    reg = pd.read_csv(P.oh('oh_register.csv'),
                      dtype={'PadNumber': str, 'OPNO': str})

    rows = []
    pads, multi = multi_operator_share(reg)
    rows.append(dict(sample='full register, all vintages',
                     pads=pads, multi=multi))

    # A pad with any undated well has no vintage; drop those pads, not the wells,
    # so that no pad is split by the date rule.
    undated = set(reg.loc[reg.yr.isna(), 'PadNumber'])
    dated = reg[~reg.PadNumber.isin(undated)]
    first = dated.groupby('PadNumber').yr.min()

    for y in VINTAGES:
        keep = first[first >= y].index
        pads, multi = multi_operator_share(dated[dated.PadNumber.isin(keep)])
        rows.append(dict(sample='pads spudded entirely from %d' % y,
                         pads=pads, multi=multi))

    out = pd.DataFrame(rows)
    out['share'] = out.multi / out.pads
    out['share_pct'] = (100 * out.share).round(1)
    out.to_csv(P.out('operator_vintage.csv'), index=False)
    print(out.to_string(index=False))
    print('\n%d of the %d registered wells carry no spud year, touching %d pads,'
          % (int(reg.yr.isna().sum()), len(reg), len(undated)))
    print('which the vintage rows exclude.')
    print('\nwrote operator_vintage.csv')


if __name__ == '__main__':
    main()
