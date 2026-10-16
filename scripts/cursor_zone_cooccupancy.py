"""How often is the cursor inside more than one result's 100 px proximity zone?

Replaces the §3.2 overlap figures the paper carried from May (70 % of
consecutive episode pairs overlapping, median 3.5 s, 96.6 % of trials, a
median 2.3 co-occupied zones). Those were pasted into the manuscript with no
committed producer, before the AllSERP card-collision fix (454 duplicated
boxes) and before the move to the cursor-only document-space tracker.

Population and stream are the M4 headline's, built by the producer's own
`prepare_trial` (typed v1.1.1 maps, document-space AOI centers, strict X+Y
click filter, press anchor, eligibility at the 1000 ms cutoff). Gate: the
trial and row counts must equal the headline sidecar's before anything is
reported. Retained samples are the native mousemove samples before the
press minus 500 ms, as in the headline features.

Time weighting follows the tracker's dwell rule: each sample owns the
interval to the next retained sample (or to the cutoff), counted only when
0 < dt < 2000 ms. A sample is in AOI i's zone when |y - c_i| < 100 px.

Reports
  - share of retained cursor time in 0, 1, and >= 2 zones;
  - where the >= 2-zone time sits: in the vertical gap between main-column
    cards, and/or outside the column's horizontal extent;
  - per-trial time-weighted mean number of occupied zones;
  - proximity intervals (maximal runs of consecutive samples inside one
    AOI's zone) and how many consecutive interval pairs overlap in time;
  - layout geometry: neighbouring center spacing and inter-card gaps.

Usage: .venv/bin/python scripts/cursor_zone_cooccupancy.py
Output: scripts/output/cursor_zone_cooccupancy/summary.json
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import statistics as st
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'notebooks-v2'))
sys.path.insert(0, str(ROOT / 'scripts'))
import data_loader as dl  # noqa: E402
from m4_cursor_aoi_rerun import load_flavor_cards, main_cards, prepare_trial  # noqa: E402

ZONE_PX = 100.0
BUFFER_MS = 500
ELIGIBILITY_BUFFERS = [0, 250, 500, 1000]  # headline grid: eligibility at 1000 ms
DWELL_CAP_MS = 2000.0
HEADLINE = ROOT / 'scripts/output/m4_cursor_aoi_mousedown/summary.json'
OUT = ROOT / 'scripts/output/cursor_zone_cooccupancy'


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def quantiles(xs):
    xs = sorted(xs)
    q = st.quantiles(xs, n=4)
    return {'median': st.median(xs), 'q1': q[0], 'q3': q[2], 'n': len(xs)}


def intervals(samples, center, cutoff):
    """Maximal runs inside one zone -> [(start_t, end_t)], end = next sample's t."""
    out, start = [], None
    nxt = [s[0] for s in samples[1:]] + [cutoff]
    for (t, y), t_next in zip(samples, nxt):
        inside = abs(y - center) < ZONE_PX
        if inside and start is None:
            start = t
        if start is not None and (not inside or t_next - t >= DWELL_CAP_MS):
            out.append((start, t if not inside else t_next))
            start = None
    if start is not None:
        out.append((start, cutoff))
    return [(a, b) for a, b in out if b > a]


def run():
    headline = json.loads(HEADLINE.read_text())
    excl = dl.typed_alignment_exclusions()
    acc = Counter()
    trial_mean_zones, trial_has_overlap = [], []
    pair_overlap, pair_overlap_ms = [], []
    gaps_center, gaps_card = [], []
    n_trials = n_rows = 0
    for tid in dl.get_trial_ids():
        if tid in excl:
            continue
        cards = load_flavor_cards(dl, tid, 'typed')
        geom = dl.get_trial_geometry(tid)
        if not cards or geom is None:
            continue
        events, _, clicks = dl.load_mouse_events(tid, space='document')
        trial, _ = prepare_trial(tid, cards, events, clicks, geom, ELIGIBILITY_BUFFERS,
                                 anchor='mousedown')
        if trial is None:
            continue
        n_trials += 1
        n_rows += len(trial['aois'])
        sx, sy = geom['ratio_x'], geom['ratio_y']
        boxes = [(c['y'] / sy, (c['y'] + c['height']) / sy, c['x'] / sx, (c['x'] + c['width']) / sx)
                 for c in main_cards(cards)]
        centers = [a['center_document_y'] for a in trial['aois']]
        for (t1, b1, _, _), (t2, _, _, _), c1, c2 in zip(boxes, boxes[1:], centers, centers[1:]):
            gaps_center.append(c2 - c1)
            gaps_card.append(t2 - b1)
        col_l, col_r = min(b[2] for b in boxes), max(b[3] for b in boxes)
        cutoff = trial['anchor_t'] - BUFFER_MS
        mv = [(t, x, y) for t, e, x, y in events
              if e == 'mousemove' and all(math.isfinite(v) for v in (t, x, y)) and t < cutoff]
        zone_time = total = 0.0
        for (t, x, y), t_next in zip(mv, [m[0] for m in mv[1:]] + [cutoff]):
            d = t_next - t
            if not (0 < d < DWELL_CAP_MS):
                continue
            k = sum(abs(y - c) < ZONE_PX for c in centers)
            on_card = any(a <= y <= b for a, b, _, _ in boxes)
            in_col = col_l <= x <= col_r
            total += d
            zone_time += d * k
            acc['all'] += d
            acc[f'k{min(k, 2)}'] += d
            acc['all_gap'] += d * (not on_card)
            if k >= 2:
                acc['co_gap'] += d * (not on_card)
                acc['co_outcol'] += d * (not in_col)
                acc['co_gap_or_outcol'] += d * ((not on_card) or (not in_col))
        if total > 0:
            trial_mean_zones.append(zone_time / total)
        samples = [(t, y) for t, _, y in mv]
        ivs = sorted((a, b, i) for i, c in enumerate(centers) for a, b in intervals(samples, c, cutoff))
        any_ov = False
        for (a1, b1, i1), (a2, b2, i2) in zip(ivs, ivs[1:]):
            if i1 == i2:
                continue
            ov = max(0.0, min(b1, b2) - a2)
            pair_overlap.append(ov > 0)
            if ov > 0:
                pair_overlap_ms.append(ov)
                any_ov = True
        trial_has_overlap.append(any_ov)

    # Reproduction gate: the headline's own population, read from its sidecar.
    exp_trials = headline['counts']['included']
    exp_rows = headline['conditions']['buf500']['M4-7']['n_records']
    gate = {'expected_trials': exp_trials, 'expected_rows': exp_rows,
            'trials': n_trials, 'rows': n_rows,
            'status': 'ok' if (n_trials, n_rows) == (exp_trials, exp_rows) else 'FAIL'}
    if gate['status'] != 'ok':
        raise SystemExit(f'gate failed: {gate}')
    a = acc['all']
    summary = {
        'schema_version': 1,
        'generated': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),
        'gate': gate,
        'params': {'zone_px': ZONE_PX, 'buffer_ms': BUFFER_MS, 'anchor': 'mousedown',
                   'dwell_cap_ms': DWELL_CAP_MS, 'flavor': 'typed', 'space': 'document'},
        'time_share': {'zones_0': acc['k0'] / a, 'zones_1': acc['k1'] / a, 'zones_2plus': acc['k2'] / a,
                       'in_zone_time_that_is_2plus': acc['k2'] / (acc['k1'] + acc['k2'])},
        'cooccupied_location': {'in_vertical_gap': acc['co_gap'] / acc['k2'],
                                'outside_column_x': acc['co_outcol'] / acc['k2'],
                                'gap_or_outside_column': acc['co_gap_or_outcol'] / acc['k2'],
                                'baseline_all_time_in_vertical_gap': acc['all_gap'] / a},
        'per_trial_mean_occupied_zones': quantiles(trial_mean_zones),
        'proximity_intervals': {'consecutive_pairs': len(pair_overlap),
                                'share_overlapping': sum(pair_overlap) / len(pair_overlap),
                                'overlap_ms': quantiles(pair_overlap_ms),
                                'trials_with_any_overlap': sum(trial_has_overlap) / len(trial_has_overlap)},
        'layout_document_px': {'neighbour_center_spacing': quantiles(gaps_center),
                               'share_spacing_below_2x_zone': sum(g < 2 * ZONE_PX for g in gaps_center) / len(gaps_center),
                               'inter_card_gap': quantiles(gaps_card)},
        'provenance': {'producer_sha256': sha256(__file__),
                       'prepare_trial_sha256': sha256(ROOT / 'scripts/m4_cursor_aoi_rerun.py'),
                       'data_loader_sha256': sha256(ROOT / 'notebooks-v2/data_loader.py'),
                       'substrate': json.loads((ROOT / 'data/aoi-typed/substrate.json').read_text()),
                       'headline_sidecar_sha256': sha256(HEADLINE)},
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps({k: summary[k] for k in ('gate', 'time_share', 'cooccupied_location',
                                               'per_trial_mean_occupied_zones', 'proximity_intervals',
                                               'layout_document_px')}, indent=1))


if __name__ == '__main__':
    run()
