#!/usr/bin/env python3
"""Orientation on AdSERP: where gaze is when the page appears, and how it arrives.

Replaces the orientation block of NB06 (06_orientation_evaluation, K1-K10,
last verified 2026-04-12). That block attributed fixations with three
problems the later audits found:

  * result positions came from `result_bands(10, doc_h)`: ten equal bands
    from y = 200 to doc_h - 400, not the result boxes (pre-2026-05-01
    band-estimated AOIs);
  * fixation Y was clamped to the screen height and then had the scroll
    offset added, though FPOGY is already page space (data_loader docstring,
    2026-04-12 audit), so scrolled fixations were double-counted;
  * page header, ads and widgets were all "result" bands.

Its headline, "90.7 % of trials land the first fixation on result 0 in a
stereotyped 194 ms; the orient phase is nearly a no-op", follows from those
bands, not from where the eye went.

This producer first recomputes NB06 K1, K2 and K6 with NB06's own method
(the gate), then measures orientation against the typed_gapfill AOI boxes
with X+Y containment:

  * fixation 1: does it begin at the page's load event (gaze already there),
    where is it, what does it land on;
  * fixations 1-8: what each lands on, and the median x/y (the arrival path);
  * time and fixations from load to the first fixation on an organic result,
    and on any main-column result box.

Regime: [LAB, AdSERP, typed_gapfill] for the new values; the gate row is
[LAB, AdSERP, absolute-band, legacy pre-2026-05-01].

Usage:
    .venv/bin/python scripts/orientation_arrival.py
"""
import json
import os
import sys
import xml.etree.ElementTree as ET
from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'notebooks-v2'))
import data_loader as dl  # noqa: E402

OUT = ROOT / 'scripts' / 'output' / 'orientation_arrival'
FIX_DIR = ROOT / 'AdSERP' / 'data' / 'fixation-data'
META_DIR = ROOT / 'AdSERP' / 'data' / 'trial-metadata'
SCREEN_W = 1280
N_PATH = 8
SHIPPED_NB06 = {'K1_trials': 2773, 'K2_median_ms': 194, 'K6_first_pos0': 2516}

GROUP = {'organic': 'organic', 'native_ad': 'ad', 'dd_top': 'ad', 'dd_right': 'right-rail ad',
         'image_pack': 'widget', 'paa': 'widget', 'unknown_widget': 'widget',
         'top_places': 'widget', 'other_widget': 'widget', 'chrome': 'page header'}
MAIN_COLUMN = {'organic', 'ad', 'widget'}


def legacy_nb06(tid):
    """NB06 cell 3 + cell 6, restated. Returns (orientation_ms, first_pos) or None."""
    try:
        tree = ET.parse(META_DIR / f'{tid}.xml')
        doc_h = int(tree.find('.//document').text.split('x')[1])
        scr_h = int(tree.find('.//screen').text.split('x')[1])
    except Exception:
        return None
    fixations = dl.load_fixations(tid)
    if not fixations:
        return None
    try:
        events, scrolls, clicks = dl.load_mouse_events(tid)
    except Exception:
        return None
    all_ts = [e[0] for e in events]
    if not all_ts or not clicks:
        return None
    start = min(all_ts)
    tops = [b[0] for b in dl.result_bands(10, doc_h)]
    sts = [s[0] for s in scrolls]
    sys_ = [s[1] for s in scrolls]
    for fix in fixations:
        fy = max(0.0, min(fix['y'], scr_h))
        so = 0.0
        if sts:
            if fix['t'] <= sts[0]:
                so = sys_[0]
            elif fix['t'] >= sts[-1]:
                so = sys_[-1]
            else:
                so = sys_[bisect_right(sts, fix['t']) - 1]
        pos = bisect_right(tops, fy + so) - 1
        if 0 <= pos < 10:
            return fix['t'] - start, pos
    return 'no_result_fix'


def classify(x, y, cards, first_top):
    """Group label for a page-space fixation, smallest containing box first."""
    best, best_area = None, float('inf')
    for c in cards:
        if c.get('x') is None or c.get('y') is None:
            continue
        if c['x'] <= x <= c['x'] + c['width'] and c['y'] <= y <= c['y'] + c['height']:
            area = max(1.0, c['width'] * c['height'])
            if area < best_area:
                best, best_area = c, area
    if best is not None:
        return GROUP.get(best['type'], 'other box')
    if first_top is not None and y < first_top:
        return 'page top, no box'
    if x > SCREEN_W * 0.62:
        return 'right of column, no box'
    return 'between boxes'


def share(counter, total):
    return {k: round(v / total, 4) for k, v in counter.most_common()}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tids = sorted(f[:-4] for f in os.listdir(FIX_DIR) if f.endswith('.csv'))

    # ── gate: NB06's own numbers, NB06's own method ────────────────────────
    leg = [r for r in (legacy_nb06(t) for t in tids) if r is not None]
    leg_ok = [r for r in leg if r != 'no_result_fix']
    n_trials = len(leg_ok)
    med = float(np.median([r[0] for r in leg_ok]))
    pos0 = sum(1 for r in leg_ok if r[1] == 0)
    checks = [{'metric': 'K1_trials', 'shipped': SHIPPED_NB06['K1_trials'], 'recomputed': n_trials},
              {'metric': 'K2_median_ms', 'shipped': SHIPPED_NB06['K2_median_ms'], 'recomputed': med},
              {'metric': 'K6_first_pos0', 'shipped': SHIPPED_NB06['K6_first_pos0'], 'recomputed': pos0}]
    for c in checks:
        c['ok'] = abs(c['recomputed'] - c['shipped']) <= max(1, 0.002 * c['shipped'])
    gate = {'passed': all(c['ok'] for c in checks), 'checks': checks,
            'shipped_source': 'docs/notebook-key-claims.md NB06 K1/K2/K6 (verified 2026-04-12)'}
    print('gate', gate)
    if not gate['passed']:
        (OUT / 'summary.FAILED.json').write_text(json.dumps({'gate': gate}, indent=2))
        print('GATE FAILED'); sys.exit(1)

    # ── corrected orientation ──────────────────────────────────────────────
    n = 0
    at_load = 0
    fix1_dur, fix1_x, fix1_y = [], [], []
    path = defaultdict(Counter)
    path_xy = defaultdict(list)
    to_org_ms, to_org_n, to_main_ms, to_main_n = [], [], [], []
    never_org = 0
    excluded = Counter()
    t0_source = Counter()
    at_load_by_src = Counter()
    for tid in tids:
        fixes = dl.load_fixations(tid)
        if not fixes:
            excluded['no fixations'] += 1
            continue
        cards = dl.load_typed_gapfill_aois(tid)
        main = [c for c in (cards or []) if c.get('position', -1) >= 0 and c.get('y') is not None]
        if not main:
            excluded['no typed_gapfill AOIs'] += 1
            continue
        try:
            events, _, _ = dl.load_mouse_events(tid)
        except Exception:
            excluded['no mouse file'] += 1
            continue
        # Page appearance: the evtrack 'load' event, else 'pageshow', else the
        # first logged event (NB06 used the first logged event throughout).
        load = [e[0] for e in events if e[1] == 'load'] or [e[0] for e in events if e[1] == 'pageshow']
        if load:
            t0, src = load[0], 'load/pageshow'
        elif events:
            t0, src = min(e[0] for e in events), 'first event'
        else:
            excluded['no mouse events'] += 1
            continue
        t0_source[src] += 1
        first_top = min(c['y'] for c in main)
        n += 1
        f0 = fixes[0]
        at_load += abs(f0['t'] - t0) < 1
        at_load_by_src[src] += abs(f0['t'] - t0) < 1
        fix1_dur.append(f0['d'])
        fix1_x.append(f0['x'])
        fix1_y.append(f0['y'])
        labels = [classify(f['x'], f['y'], cards, first_top) for f in fixes]
        for i in range(min(N_PATH, len(fixes))):
            path[i][labels[i]] += 1
            path_xy[i].append((fixes[i]['x'], fixes[i]['y']))
        org = next((i for i, l in enumerate(labels) if l == 'organic'), None)
        mn = next((i for i, l in enumerate(labels) if l in MAIN_COLUMN), None)
        if org is None:
            never_org += 1
        else:
            to_org_n.append(org)
            to_org_ms.append(fixes[org]['t'] - t0)
        if mn is not None:
            to_main_n.append(mn)
            to_main_ms.append(fixes[mn]['t'] - t0)

    def q(a):
        a = np.asarray(a, dtype=float)
        return {'median': float(np.median(a)), 'iqr': [float(np.percentile(a, 25)), float(np.percentile(a, 75))],
                'mean': float(a.mean()), 'n': int(len(a))}

    fx = np.array(fix1_x)
    arrival = []
    for i in range(N_PATH):
        xy = np.array(path_xy[i])
        tot = sum(path[i].values())
        arrival.append({'fixation': i + 1, 'n': tot, 'lands_on': share(path[i], tot),
                        'median_x_px': float(np.median(xy[:, 0])), 'median_y_px': float(np.median(xy[:, 1])),
                        'share_within_60px_of_centre_x': float(np.mean(np.abs(xy[:, 0] - SCREEN_W / 2) < 60))})

    summary = {
        'generated_utc': datetime.now(timezone.utc).isoformat(),
        'producer': 'scripts/orientation_arrival.py',
        'regime': '[LAB, AdSERP, typed_gapfill]; gate [LAB, AdSERP, absolute-band, legacy pre-2026-05-01]',
        'gate': gate,
        'n_trials': n, 'excluded': dict(excluded),
        'page_appearance_source': dict(t0_source), 'fix1_at_appearance_by_source': dict(at_load_by_src),
        'fixation_1': {
            'starts_at_load_event_share': at_load / n,
            'duration_ms': q(fix1_dur),
            'x_px': q(fix1_x), 'y_px': q(fix1_y),
            'share_within_60px_of_centre_x': float(np.mean(np.abs(fx - SCREEN_W / 2) < 60)),
        },
        'arrival_path': arrival,
        'to_first_organic': {'fixation_index_0based': q(to_org_n), 'ms_from_load': q(to_org_ms),
                             'trials_never_on_organic': never_org},
        'to_first_main_column_box': {'fixation_index_0based': q(to_main_n), 'ms_from_load': q(to_main_ms)},
        'groups': GROUP,
    }
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: summary[k] for k in ('n_trials', 'excluded', 'fixation_1', 'to_first_organic',
                                               'to_first_main_column_box')}, indent=1))
    for a in arrival:
        top3 = list(a['lands_on'].items())[:4]
        print(a['fixation'], a['median_x_px'], a['median_y_px'], round(a['share_within_60px_of_centre_x'], 2), top3)


if __name__ == '__main__':
    main()
