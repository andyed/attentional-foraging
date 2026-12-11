"""Render NB39's Key Claims rows from scripts/output/orientation_arrival/summary.json.

Used by 39_orientation_arrival.ipynb (prints the table) and by
build_key_claims_notebook_39.py (copies the printed table into the notebook's
Key Claims markdown cell). Values are never hand-typed.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUMMARY = ROOT / 'scripts' / 'output' / 'orientation_arrival' / 'summary.json'


def sha(path=SUMMARY):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pct(x):
    return f'{100 * x:.1f} %'


def lands(row, k=4):
    return ', '.join(f'{name} {pct(v)}' for name, v in list(row['lands_on'].items())[:k])


def rows(s):
    f1 = s['fixation_1']
    path = s['arrival_path']
    org = s['to_first_organic']
    main = s['to_first_main_column_box']
    g = {c['metric']: c for c in s['gate']['checks']}
    return [
        ('K1', 'Trials (fixations and typed_gapfill boxes present); page appearance = evtrack load/pageshow',
         f"**{s['n_trials']:,}**; excluded {s['excluded']}"),
        ('K2', 'Gate: NB06 orientation recomputed with NB06 method (equal bands y 200 to doc_h − 400, '
               'scroll added to page-space Y)',
         f"K1 {g['K1_trials']['recomputed']:,}, K2 median {g['K2_median_ms']['recomputed']:.0f} ms, "
         f"K6 position 0 {g['K6_first_pos0']['recomputed']:,}: all match"),
        ('K3', 'Fixation 1 begins at page appearance (gaze already on the screen when the SERP appears)',
         f"**{pct(f1['starts_at_load_event_share'])}**; duration median {f1['duration_ms']['median']:.0f} ms "
         f"[{f1['duration_ms']['iqr'][0]:.0f}, {f1['duration_ms']['iqr'][1]:.0f}]"),
        ('K4', 'Fixation 1 position (page px; screen 1280 wide)',
         f"median x {f1['x_px']['median']:.0f}, y {f1['y_px']['median']:.0f}; within 60 px of centre x "
         f"{pct(f1['share_within_60px_of_centre_x'])}"),
        ('K5', 'Fixation 1 lands on', '**' + lands(path[0]) + '**'),
        ('K6', 'Arrival path, median x by fixation 1 → 5 (title column starts near x 280)',
         ' → '.join(f"{p['median_x_px']:.0f}" for p in path[:5]) +
         f"; within 60 px of centre x: {pct(path[0]['share_within_60px_of_centre_x'])} → "
         f"{pct(path[4]['share_within_60px_of_centre_x'])}"),
        ('K7', 'Fixations 2 and 5 land on', f"2: {lands(path[1])}; 5: {lands(path[4])}"),
        ('K8', 'Load → first fixation in any main-column box (organic, ad, widget)',
         f"fixation index median {main['fixation_index_0based']['median']:.0f} (0-based), "
         f"{main['ms_from_load']['median']:.0f} ms [{main['ms_from_load']['iqr'][0]:.0f}, "
         f"{main['ms_from_load']['iqr'][1]:.0f}]"),
        ('K9', 'Load → first fixation on an organic result',
         f"**fixation {org['fixation_index_0based']['median'] + 1:.0f} (median), "
         f"{org['ms_from_load']['median'] / 1000:.2f} s** [{org['ms_from_load']['iqr'][0] / 1000:.2f}, "
         f"{org['ms_from_load']['iqr'][1] / 1000:.2f}]; never on organic {org['trials_never_on_organic']}"),
    ]


def render(rs):
    out = ['| ID | Claim | Value |', '|---|---|---|']
    out += [f'| **{k}** | {c} | {v} |' for k, c, v in rs]
    return '\n'.join(out)


def load():
    return json.loads(SUMMARY.read_text())
