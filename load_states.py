"""The four states' modelled well tables, with coordinates, for Figure 1.

The filters are the ones `leakage_experiment.py` applies, repeated here so the
map plots exactly the wells the experiment models: 2,464 Pennsylvania, 1,158
Ohio, 13,947 New Mexico and 12,101 Colorado, the counts Table 1 reports.

Needs the derived state tables, which are the `Data/` folder of the archived
record rather than part of the code repository; see Data/README.md.

    python3 load_states.py        print the four counts and extents
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p3_paths as P

import numpy as np
import pandas as pd


def tidy(d):
    """The common tail of every loader in leakage_experiment.py."""
    d = d[d.y_raw > 0].copy()
    d['y'] = np.log10(d.y_raw)
    d = d.dropna(subset=['lat', 'lon', 'y', 'spud_year'])
    d = d[d.lat.between(24, 50) & d.lon.between(-125, -65)]
    return d.reset_index(drop=True)[['lat', 'lon', 'pad', 'spud_year']]


def pennsylvania():
    d = pd.read_csv(P.pa('P2_wells_with_logs.csv'), low_memory=False)
    d = d[d.well_pad_id.notna()].copy()
    d['lat'] = pd.to_numeric(d.lat_index, errors='coerce')
    d['lon'] = pd.to_numeric(d.lon_index, errors='coerce')
    d['y_raw'] = pd.to_numeric(d.gas_first365_mcf, errors='coerce')
    d['spud_year'] = pd.to_datetime(d.spud_date, errors='coerce').dt.year
    d['pad'] = d.well_pad_id.astype(str)
    return tidy(d)


def ohio():
    d = pd.read_csv(P.oh('oh_analysis.csv'), low_memory=False)
    d['lat'] = pd.to_numeric(d.lat, errors='coerce')
    d['lon'] = pd.to_numeric(d.lon, errors='coerce')
    d['y_raw'] = pd.to_numeric(d.first4_gas, errors='coerce')
    d['spud_year'] = pd.to_datetime(d.DT_SPUD, errors='coerce',
                                    format='mixed').dt.year
    d['pad'] = d.PadNumber.astype(str)
    return tidy(d)


def new_mexico():
    d = pd.read_csv(P.nmcsv('nm_well_summary.csv'), low_memory=False,
                    dtype={'api10': str, 'operator': str})
    d = d[d.directional_status == 'H'].copy()
    d = d[pd.to_numeric(d.n_months_in_window, errors='coerce') == 12].copy()
    d['lat'] = pd.to_numeric(d.lat, errors='coerce')
    d['lon'] = pd.to_numeric(d.lon, errors='coerce')
    d['spud_year'] = pd.to_datetime(d.spud_dte, errors='coerce').dt.year
    d = d[(d.spud_year >= 2010) & (d.spud_year <= 2026)]
    d['y_raw'] = pd.to_numeric(d.first365_G, errors='coerce')
    d['pad'] = np.nan
    return tidy(d)


def colorado():
    d = pd.read_csv(P.co('co_analysis.csv'), low_memory=False)
    d['lat'] = pd.to_numeric(d.lat, errors='coerce')
    d['lon'] = pd.to_numeric(d.lon, errors='coerce')
    d['y_raw'] = pd.to_numeric(d.first365_G, errors='coerce')
    d['spud_year'] = pd.to_datetime(d.spud_dte, errors='coerce').dt.year
    d['pad'] = np.nan
    return tidy(d)


STATES = {'Pennsylvania': pennsylvania, 'Ohio': ohio,
          'New Mexico': new_mexico, 'Colorado': colorado}

if __name__ == '__main__':
    for k, f in STATES.items():
        d = f()
        print('%-14s %6d wells  lat %.2f-%.2f  lon %.2f-%.2f'
              % (k, len(d), d.lat.min(), d.lat.max(), d.lon.min(), d.lon.max()))
