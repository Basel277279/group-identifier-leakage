# Changelog

## Version 2 — December 2026

Prepared for the submission of the paper to Natural Resources Research. **No
data changed.** Every derived state table and every result CSV is byte for byte
the one version 1 carried; the differences are in the figure code, in what it
draws, and in the documentation around it.

### Two figures added

The paper now has seven figures rather than five.

- **Figure 1, the study area** (`make_fig1_map.py`, with `load_states.py`).
  The four states and their 29,670 modelled wells; two Ohio pads 1.5 km
  apart; and one of those pads at full zoom, 21
  wellheads spanning 38 m with a median nearest neighbour of 4.6 m. That last
  panel is the 3–15 m interval in which the whole of the measured inflation
  appears, which the paper previously asked the reader to take on description.
  It is the one figure that needs the derived state tables of `Data/`.
- **Figure 6, the two-fit diagnostic** (`make_fig6_audit.py`). Each covariate's
  single-feature R² under a random split against its R² under pad grouping,
  and the constancy-against-uniqueness plane that explains why constancy alone
  does not predict a leak. It draws `covariate_audit.csv`, which version 1
  already carried.

### One omission repaired

`operator_vintage.py` was named in §8.2 of the paper, in this README and in
`DATA_DICTIONARY.md`, and called by `run_all.sh`, but was never in the archive:
version 1 shipped its result, `operator_vintage.csv`, without the script that
writes it, so `run_all.sh` stopped at that step. The script is restored here and
reproduces the archived file row for row — 15.3% of the full Ohio register's
pads multi-operator, 2.4% of those spudded entirely from 2016, 2.3% from 2020.
Its docstring now also records the rule those vintage rows apply, which the
result file alone did not state: a pad holding a well with no spud year has no
vintage and is dropped, which is why the 2016 row counts 380 pads and not 436.

### One defect fixed

`make_fig4_radius.py` (version 1's `make_figure3.py`) took every point below
25 m from `radius_fine.csv`, which was run for the two register states only.
New Mexico's 10 m value, +0.033, was therefore in the paper's radius table and
absent from the figure. The script now keeps a state's points from the main
sweep where the fine sweep has no rows for it. The value itself was already in
`radius_sweep.csv`; nothing was recomputed.

### Figures renumbered and renamed

Figures are numbered by order of first citation, and adding the map and the
diagnostic moved the others. Each script is now named for the figure it writes.

| version 1 | version 2 | output |
|---|---|---|
| — | `make_fig1_map.py` | `Fig1_map` |
| `make_figure1.py` | `make_fig2_recovery.py` | `Fig2_recovery` |
| `make_figure2.py` | `make_fig3_occupancy.py` | `Fig3_occupancy` |
| `make_figure3.py` | `make_fig4_radius.py` | `Fig4_radius` |
| `make_figure4.py` | `make_fig5_mechanism.py` | `Fig5_mechanism` |
| — | `make_fig6_audit.py` | `Fig6_audit` |
| `make_figure5.py` | `make_fig7_proxies.py` | `Fig7_proxies` |

### Artwork resized, and its lettering raised to the journal's floor

All seven are drawn at 174 mm, the journal's single-column text width, rather
than the 190 mm and 140 mm of version 1, and all seven embed their fonts as
TrueType subsets. The PNGs remain at 1000 dpi or better at final width, by the
same `save()` rule.

Springer asks for lettering of 8 to 12 pt at the printed size. Harvesting every
drawn `Text` artist and scaling it by 174 mm over the figure's trimmed width
found 204 of 734 items printing below 8 pt — 148 of them in Figure 6, which
trims to 170 mm and so is barely enlarged at all. Printed size is drawn size
times that ratio, so a larger canvas enlarges the text and the trim together
and changes nothing: the only lever is the drawn size. Every size below 8 pt
was therefore raised to 8, which is 8.19 pt printed in the worst case. Figure 6
needed three layout changes to absorb it, including dropping a three-line
annotation that repeated its own caption. Nothing now prints below 8 pt.

`make_tiffs.py` is added. It writes the submission artwork: each figure's PDF
rasterised to 4110 px and labelled 600 dpi, which is exactly 174 mm, so the
figure arrives at its printed size with no scaling left to do.

Figure 7's rows are reordered, mildest scheme to worst, to match Table 6,
which was reordered to the same sequence. §7's prose still takes the
schemes worst first, which is a choice about emphasis rather than a
disagreement. Figure 1's panel (b) no longer calls its axes a
"4 km window", which described the search window rather than what is drawn.

### Added

- `verify_figures.py` — re-runs each figure script with `savefig` intercepted
  and matches every drawn coordinate against the CSV the script read. It asks
  whether the figures agree with the tables, which `reproduce_figures.py`,
  comparing redrawn images with shipped ones, does not.
- `us_states_10m.json` and `LICENSE_us-atlas.txt` — the US Census cartographic
  state boundaries as distributed in the us-atlas TopoJSON, ISC licence,
  shipped so that Figure 1 draws without a network.

### Updated

`reproduce_figures.py`, `run_all.sh` and `reverify_all.sh` drive seven figures
under the new names and label their stages by the new numbers; `README.md` and
`Data/README.md` say which figure needs what; `MANIFEST.sha256` is regenerated.

The supplement's tables are renumbered. The table in S5.1 giving each scheme's
achieved held-out share had no number and no caption, in a supplement whose
other seven tables have both, and the paper's Table 6 caption sends the reader
to it. It sits between S4 and S5, so it becomes Table S5 and the other three
move down one: the ICC measure to S6, the placeholder zeros to S7 and occupancy
by era to S8. Its rows are also put into Table 6's order. Because nothing could
locate that table before, its eighteen cells had never been checked;
`verify_manuscript.py` now re-derives them from `proxy_compare.csv`, which is
why it compares 340 values rather than 321.

`verify_manuscript.py` had four patterns that stopped matching when the
manuscript was reworded for the journal — "at twenty-four seeds they are", "at
the 150 m radius from", "in Table 6", and a `Figure N` citation pattern that a
panel letter defeats, so Figures 1 and 6 read as uncited. A check that stops
matching stops checking and says nothing, which is the one failure mode a
checker must not have, so each now accepts both wordings. A fifth pattern read a
sentence's full stop as part of a number. With those repaired the script
compares 320 values against the result files.
