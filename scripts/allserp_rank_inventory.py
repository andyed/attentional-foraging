"""All-AOI final-click inventory on the released organic_hybrid geometry.

Both panels use one full-corpus export. Organic-only retains organic rows and
reindexes them in display order; hybrid retains every exported main-axis row.
Clicks use screenshot-space X+Y containment, not gaze-selected feature records.
No-click, outside-box, and ambiguous-overlap trials remain in AOI denominators.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / 'scripts/output/adserp_aois_by_trial_id_organic_hybrid.csv'
BASELINE_SOURCE = ROOT / 'scripts/output/typed_ads_vs_shipped/summary.json'


def read_aois(path: Path) -> dict[str, list[dict]]:
    trials = defaultdict(list)
    seen = set()
    with path.open(newline='') as stream:
        for row in csv.DictReader(stream):
            tid, rank = row['trial_id'], int(row['rank'])
            if rank < 0 or row['etype'] not in {'organic', 'dd_top', 'native_ad'}:
                raise ValueError(f'Unexpected main-axis row: {tid}, {rank}, {row["etype"]}')
            if (tid, rank) in seen:
                raise ValueError(f'Duplicate trial/rank: {tid}, {rank}')
            seen.add((tid, rank))
            box = [float(row[k]) for k in ('left_x', 'top_y', 'right_x', 'bottom_y')]
            if not all(math.isfinite(v) for v in box) or box[0] >= box[2] or box[1] >= box[3]:
                raise ValueError(f'Invalid box: {tid}, {rank}')
            trials[tid].append({'rank': rank, 'etype': row['etype'], 'box': box})
    for rows in trials.values():
        rows.sort(key=lambda r: r['rank'])
    return dict(trials)


def reproduce_organic_count(trials, baseline_path: Path, output_dir: Path) -> dict:
    """Reproduce the published Phase-A organic count before deriving new rates.

    This gates the unchanged full-corpus AOI pool, not the retired gaze-selected
    Y-band rates. The new figure deliberately changes that historical estimand.
    """
    baseline = json.loads(baseline_path.read_text())
    shipped = baseline['phase_a_consistency']['n_organic_bboxes_total']
    if isinstance(shipped, bool) or not isinstance(shipped, int) or shipped <= 0:
        raise ValueError('Published organic count is not a positive integer')
    reproduced = sum(row['etype'] == 'organic' for rows in trials.values() for row in rows)
    delta = reproduced - shipped
    if delta != 0:
        raise ValueError(f'Organic-pool reproduction failed: shipped={shipped}, reproduced={reproduced}, delta={delta}')
    return {'status': 'ok', 'name': 'published_phase_a_organic_count',
            'shipped': shipped, 'reproduced': reproduced, 'delta': delta, 'tolerance': 0,
            'source': os.path.relpath(baseline_path.resolve(), output_dir.resolve()),
            'source_path': 'phase_a_consistency.n_organic_bboxes_total',
            'source_sha256': hashlib.sha256(baseline_path.read_bytes()).hexdigest(),
            'scope': 'Unchanged full-corpus organic AOI pool; does not validate historical Y-band rates or new click labels.'}


def contains(box, x, y):
    left, top, right, bottom = box
    return left <= x <= right and top <= y <= bottom


def inventory(trials: dict[str, list[dict]], clicks_by_trial: dict[str, list]) -> dict:
    if set(trials) != set(clicks_by_trial):
        raise ValueError('Click inventory must cover exactly the export trial cohort')
    output = {'n_trials': len(trials), 'flavors': {}}
    for flavor in ('organic', 'organic_hybrid'):
        totals, clicks = Counter(), Counter()
        types = defaultdict(Counter)
        statuses = Counter()
        per_trial = []
        for tid, source_rows in sorted(trials.items()):
            rows = [r for r in source_rows if flavor != 'organic' or r['etype'] == 'organic']
            for position, row in enumerate(rows):
                totals[position] += 1
                types[position][row['etype']] += 1
            events = clicks_by_trial[tid]
            hit = None
            if not events:
                status = 'no_click'
            else:
                # Loader order is event order; use the final recorded physical click.
                _, x, y = events[-1]
                if not math.isfinite(x) or not math.isfinite(y):
                    raise ValueError(f'Non-finite final click: {tid}')
                matches = [p for p, row in enumerate(rows) if contains(row['box'], x, y)]
                if len(matches) == 1:
                    hit, status = matches[0], 'attributed'
                    clicks[hit] += 1
                else:
                    status = 'outside_boxes' if not matches else 'ambiguous_overlap'
            statuses[status] += 1
            per_trial.append({'trial_id': tid, 'n_aois': len(rows), 'status': status,
                              'clicked_position': hit})
        output['flavors'][flavor] = {
            'n_aois': sum(totals.values()), 'n_trials_with_aois': sum(r['n_aois'] > 0 for r in per_trial),
            'trial_outcomes': dict(statuses),
            'by_position': [{'position': p, 'n_aois': totals[p], 'n_clicks': clicks[p],
                             'click_rate': clicks[p] / totals[p], 'etypes': dict(types[p])}
                            for p in sorted(totals)],
            'per_trial': per_trial,
        }
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=DEFAULT_SOURCE)
    parser.add_argument('--geometry', type=Path, default=ROOT / 'scripts/output/allserp_coordinates/geometry.json')
    parser.add_argument('--out', type=Path, default=ROOT / 'scripts/output/allserp_rank_inventory/summary.json')
    parser.add_argument('--expected-trials', type=int, default=2776)
    args = parser.parse_args()
    from allserp_coordinates import Coordinates
    coords = Coordinates(space='screenshot', geometry_path=args.geometry)
    trials = read_aois(args.source)
    if len(trials) != args.expected_trials:
        raise ValueError(f'Expected {args.expected_trials} export trials; found {len(trials)}')
    gate = reproduce_organic_count(trials, BASELINE_SOURCE, args.out.parent)
    # A missing/unreadable recording is a failed run, never a no-click trial.
    events = {tid: coords.clicks(tid) for tid in sorted(trials)}
    result = inventory(trials, events)
    result['gate'] = gate
    result['provenance'] = {
        'schema': 'allserp-rank-inventory-v1', 'regime': 'LAB / AdSERP',
        'coordinate_space': 'screenshot', 'click_selection': 'final recorded click',
        'attribution': 'inclusive X+Y containment; multiple matches unassigned and reported',
        'cohort': 'all trials in released organic_hybrid CSV; no alignment-exclusion filtering',
        'denominator': 'all exported AOIs at position, including trials with no click or unmatched click',
        'organic_definition': 'organic rows from same export, reindexed in display order per trial',
        'source_path': os.path.relpath(args.source.resolve(), ROOT),
        'source_sha256': hashlib.sha256(args.source.read_bytes()).hexdigest(),
        'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'data_loader_sha256': hashlib.sha256((ROOT / 'notebooks-v2/data_loader.py').read_bytes()).hexdigest(),
        'converted_clicks_sha256': hashlib.sha256(json.dumps(events, sort_keys=True, allow_nan=False).encode()).hexdigest(),
        'coordinates': coords.provenance(),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    for flavor, data in result['flavors'].items():
        print(f'{flavor}: {data["n_aois"]} AOIs; {data["trial_outcomes"]}')
    print(f'screenshot-space inventory: {args.out}')


if __name__ == '__main__':
    main()
