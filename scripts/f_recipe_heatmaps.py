#!/usr/bin/env python3
"""What you have to do to AdSERP gaze data to see an F.

Draws the same 2,768 trials as classic gaze heatmaps under four time windows:

  A. every fixation in the trial                -> a left stem, no F
  B. the first 20 fixations                     -> F / golden triangle
  C. the first 5 fixations                      -> the top bar alone
  D. fixations 6-20 (drop the first five)       -> how much of B survives

Rendering follows common eye-tracking heatmap tools: fixation duration summed
into 10 px cells in page coordinates, Gaussian smoothing (sigma about 1 deg at
65 cm), scaled to the panel maximum, and cells under 5% of the maximum left
blank. That visibility floor matters: a region with half the looks drops out
of view sooner, so attrition reads as a shape.

The first-fixation check prints where fixations 1-5 land. Gaze arrives on
the page from wherever it was at load; fixation 1 sits near the screen's
horizontal centre in many trials and walks left to the result titles. Part
of the top bar is that arrival path.

Gate: trial count and the pooled band-0 SD must match
scripts/output/f_survival_degrees/summary.json.

Regime: [LAB, AdSERP], page coordinates (rank-type N/A: no AOI attribution).

Usage:
    .venv/bin/python scripts/f_recipe_heatmaps.py
"""
import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import f_survival_degrees as fs  # noqa: E402

OUT = fs.ROOT / 'scripts' / 'output' / 'f_recipe_heatmaps'
W, H, CELL = 1280, 1400, 10
SIGMA_CELLS = 4.3          # 43 px at 65 cm = 1 deg
FLOOR = 0.05
D_CM = 65.0
# Classic tool palette: blank below the floor, then green -> yellow -> red.
CLASSIC = LinearSegmentedColormap.from_list(
    'classic', [(0, '#ffffff'), (FLOOR, '#ffffff'), (FLOOR + 1e-3, '#b9e4b9'),
                (0.35, '#7fcf6a'), (0.65, '#ffe23a'), (1, '#d7191c')])
WINDOWS = [('A. Every fixation', 0, None, 'no F: a stem down the left'),
           ('B. First 20 fixations', 0, 20, 'F / golden triangle'),
           ('C. First 5 fixations', 0, 5, 'the top bar alone'),
           ('D. Fixations 6–20', 5, 20, 'first five removed')]


def load():
    trials = {}
    for fn in sorted(os.listdir(fs.FIX_DIR)):
        if not fn.endswith('.csv'):
            continue
        rows = []
        with open(fs.FIX_DIR / fn) as fh:
            for r in csv.DictReader(fh):
                try:
                    rows.append((float(r['FPOGX']), float(r['FPOGY']), float(r['FPOGD'])))
                except (ValueError, KeyError):
                    continue
        if len(rows) >= 6:
            trials[fn[:-4]] = rows
    return trials


def heat(trials, lo, hi):
    g = np.zeros((H // CELL, W // CELL))
    n = 0
    for f in trials.values():
        for x, y, d in f[lo:hi]:
            if 0 <= x < W and 0 <= y < H:
                g[int(y) // CELL, int(x) // CELL] += d
                n += 1
    g = gaussian_filter(g, SIGMA_CELLS)
    return g / g.max(), n


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    trials = load()
    to_deg = lambda x: np.degrees(np.arctan((np.asarray(x) - W / 2) * fs.PITCH_CM / D_CM))

    # ── gate ───────────────────────────────────────────────────────────────
    ship = json.loads((fs.ROOT / 'scripts/output/f_survival_degrees/summary.json').read_text())
    band0 = [x for f in trials.values() for x, y, _ in f[fs.EVAL_LO:fs.EVAL_HI] if fs.band(y) == 0]
    got_sd = float(to_deg(np.array(band0)).std())
    gate = {'passed': len(trials) == ship['n_trials'] and abs(got_sd - ship['by_band'][0]['std_deg']) < 1e-9,
            'checks': [{'metric': 'n_trials', 'shipped': ship['n_trials'], 'recomputed': len(trials)},
                       {'metric': 'band0_std_deg', 'shipped': ship['by_band'][0]['std_deg'], 'recomputed': got_sd}],
            'shipped_source': 'scripts/output/f_survival_degrees/summary.json'}
    if not gate['passed']:
        (OUT / 'summary.FAILED.json').write_text(json.dumps({'gate': gate}, indent=2))
        print('GATE FAILED', gate); sys.exit(1)
    print('gate PASS')

    # ── first-fixation arrival path ────────────────────────────────────────
    arrival = []
    for i in range(5):
        a = np.array([f[i][:2] for f in trials.values()])
        arrival.append({'fixation': i + 1, 'median_x_px': float(np.median(a[:, 0])),
                        'median_y_px': float(np.median(a[:, 1])),
                        'share_within_60px_of_centre_x': float(np.mean(np.abs(a[:, 0] - W / 2) < 60))})
        print(arrival[-1])

    # ── figure ─────────────────────────────────────────────────────────────
    # Axes in degrees of visual angle at the assumed 65 cm (Duchowski: degrees, not
    # pixels); equal aspect so the page keeps its true proportions. Sized for a
    # full-width two-column figure.
    PXD = 65 * np.tan(np.radians(1)) / fs.PITCH_CM          # ~43 px per degree
    fig, axes = plt.subplots(1, 4, figsize=(7.0, 2.95), sharey=True)
    panels = []
    for ax, (title, lo, hi, note) in zip(axes, WINDOWS):
        g, n = heat(trials, lo, hi)
        ax.imshow(g, cmap=CLASSIC, extent=[0, W / PXD, H / PXD, 0], aspect='equal', vmin=0, vmax=1,
                  interpolation='bilinear')
        ax.set_title(title, fontsize=7.5, fontweight='bold', color=fs.INK, loc='left')
        ax.text(W / PXD / 2, H / PXD - 1, note, ha='center', va='bottom', fontsize=6.2, color=fs.INK)
        ax.set_xticks([0, 10, 20, 29])
        ax.set_yticks([0, 10, 20, 30])
        ax.tick_params(colors=fs.INK, labelsize=6.5)
        ax.set_xlabel('page x (deg)', fontsize=7, color=fs.INK)
        panels.append({'panel': title, 'fix_lo': lo + 1, 'fix_hi': hi, 'n_fixations': n})
    axes[0].set_ylabel('page y (deg from top)', fontsize=7, color=fs.INK)
    plt.tight_layout()
    path = fs.SITE / 'f-recipe-heatmaps.png'
    fig.savefig(path, dpi=200, bbox_inches='tight', facecolor=fs.BG)
    plt.close(fig)

    (OUT / 'summary.json').write_text(json.dumps({
        'generated_utc': datetime.now(timezone.utc).isoformat(),
        'producer': 'scripts/f_recipe_heatmaps.py',
        'regime': '[LAB, AdSERP], page coordinates, rank-type N/A (no AOI attribution)',
        'gate': gate, 'n_trials': len(trials), 'cell_px': CELL, 'sigma_cells': SIGMA_CELLS,
        'visibility_floor': FLOOR, 'panels': panels, 'arrival_path': arrival,
        'figure': str(path.relative_to(fs.ROOT)),
    }, indent=2))


if __name__ == '__main__':
    main()
