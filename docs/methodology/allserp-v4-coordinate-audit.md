# AllSERP v4 coordinate audit — 2026-10-24

This correction changes analysis producers and paper figures, not the frozen
`allserp-v1.1.1` CSV assets or the cell source. Regimes are LAB / AdSERP; rank
plots use `organic_hybrid`, composition uses `typed_gapfill_cellsplit`, and
registration is rank-type-independent.

## Reproduction before correction

`audit_gaze_cursor_coverage.py` and `cellsplit_click_composition.py` first
recompute every aggregate archived in
`scripts/output/allserp_coordinates/legacy_baselines.json` from raw document
clicks. A mismatch aborts the run. Baselines retain the original sidecar hashes.
They then convert each final click once using exact PNG dimensions divided by
XML document dimensions. The committed geometry manifest stores integer
sizes and hashes, not rounded harness ratios. Current XML hashes must match.
No fallback scale is accepted. Gaze is already in screenshot space.

| Measurement | Archived document clicks | Screenshot clicks |
|---|---:|---:|
| Lead-window median, 2,752 trials | 128.773036 px | 75.692121 px |
| Lead-window distance over 250 px | 489 (17.7689%) | 407 (14.7892%) |
| At-click/fallback median, 2,730 trials | 506.753391 px | 468.045651 px |
| Final clicks in released carousel cells | 235 | 264 |
| Four-cell final clicks | 140 | 159 |
| Four-cell shares, left to right | 32.1/21.4/22.1/24.3% | 28.9/22.0/22.0/27.0% |

The at-click diagnostic uses the fixation containing the click time, or the
nearest midpoint within one second (1,672 fallback trials). Lead-window
fixation midpoints fall in the 1.5 seconds before the final click. The 250-pixel
cutoff is descriptive, not a visual-angle or calibration tolerance.

## Rank figure: a changed estimand

`allserp_rank_inventory.py` uses every AOI from the released `organic_hybrid`
CSV, with no fixation selection or typed alignment-exclusion filtering.
Organic-only retains its organic rows and reindexes them within each trial;
hybrid retains all rows. Both use the final recorded click, converted once,
and inclusive X+Y containment without padding. Multiple matching boxes would
be unassigned and reported; none occurs in this run. No-click and unmatched
trials remain in the AOI denominators.

The gate reproduces the published 26,590 Phase-A organic-box count from
`typed_ads_vs_shipped/summary.json` before computing new rates. This certifies
the unchanged AOI pool, not the old gaze-selected rates or new click labels.
The old plot's fixation-selected, Y-only protocol is retired rather than
presented as equivalent to this new protocol.

- All 2,776 trials: 26,590 organic AOIs, 2,224 attributed final clicks, 551
  outside, one without a click; 37,389 hybrid AOIs, 2,633 attributed, 142 outside,
  one without a click.
- Displayed positions 0–9: 25,726 organic AOIs (first-position rate 37.4%);
  27,645 hybrid AOIs (position 0: 18.5%; position 1: 23.3%).

## Cell source and withdrawn claims

Both composition panels now read the same released cellsplit CSV: 6,345 top
cells across 1,543 subdivided carousels. Four-cell layouts occur on 954 of
those carousels (61.8276%). The 159 attributed clicks have counts 46/35/35/43.
This is descriptive composition under legacy boundaries; it does not certify
card identity or a position preference. The DOM count agreement limitation
remains 466/1,582 (29.5%).

The pooled NB23 cell-rank endpoints and three v3 coefficients are withdrawn
from the paper. That producer uses a distinct snapshot cohort and first-click
document coordinates. Rebuilding it is part of adopting the versioned DOM
cell source, not an unmarked CSV swap. Original outputs remain historical.
The 281 DOM-identified card click events and 264 geometrically attributed final
clicks have distinct source populations; no subset relation is asserted.

## Commands

With the public AdSERP corpus available under `AdSERP/data`, and the project
Python environment:

```sh
python scripts/allserp_coordinates.py --screenshots /path/to/full-page-screenshots
python scripts/audit_gaze_cursor_coverage.py
python scripts/cellsplit_click_composition.py
python scripts/allserp_rank_inventory.py
```

The committed exact-geometry manifest is the default for all three producers;
rebuild it only from the original PNGs and trial XML. The paper repository's
`figs/render_rank_effects.py --source <rank-summary>` and
`figs/render_cellsplit_composition.py --source <composition-summary>` consume
these outputs and write image/renderer/input hashes. Each producer output's
`gate` has a resolvable source pin and zero tolerance for its archived value.

Validation: 16 focused coordinate, attribution and gate tests passed on BIGFU
(exit 0). Science-agent reproduction audits parsed and checked all three
outputs with zero findings. Numerical generation ran against the full corpus
on the Mac; these are descriptive counts and distances, not model estimates.
