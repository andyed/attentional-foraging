#!/usr/bin/env python3
"""Redraw the explainer's survival figures in degrees of visual angle.

The F-heatmap explainer (docs/drafts/osec-explainer.md) shipped two figures on
2026-04-04 with pixel axes, drawn by inline code in a session and never saved
as a script:

  f-survival-effect.png     "Who gets there" / "Same reading width, fewer readers"
  f-horizontal-by-depth.png "Horizontal reading pattern by depth" (shipped as
                            bands 0-3 labelled "Results 1-2".."7-8"; redrawn
                            as the position pairs those labels name)

This script restores that method and redraws both figures with horizontal
measures in degrees of visual angle (feedback from A. Duchowski, 2026-12-11:
pixels do not carry across monitors or viewing distances).

Method, as shipped [LAB, AdSERP, absolute-band, legacy pre-2026-05-01]:
  * raw fixation CSVs, trials with >= 6 fixations;
  * "evaluate" fixations = fixation index 6..40 (0-based 5..39);
  * FPOGY is page space (data_loader docstring, 2026-04-12 audit). The
    2026-04-04 code clamped it at 1024 px, which only affects bands >= 8;
  * position = 100 px page band starting at y = 160: int((min(y,1024)-160)/100),
    floored at 0, so band 0 also takes everything above y = 160;
  * reach = share of trials with at least one evaluate fixation in the band;
    spread = SD (and IQR) of fixation X.

Gate: before drawing, the script recomputes the shipped pixel values and stops
(writing summary.FAILED.json) unless they match.

Visual angle: AdSERP's monitor is a 17-inch Dell 1707FP at 1280 x 1024, pixel
pitch 0.264 mm. The dataset does not record viewing distance; 65 cm is the
Gazepoint GP3 HD's ideal distance (operating range 50-80 cm), giving about
43 px per degree (docs/methodology/adserp-vs-ao-corpus-differences.md).
X is converted to horizontal angle from the screen centre, atan(dx * pitch / D),
before the spread is taken, so the SD is an SD of angles, not a rescaled
pixel SD.

Robustness row [LAB, AdSERP, typed]: the same reach / spread by display slot,
using typed AOI tops and unclamped page Y (assign_fixation_to_position).

Usage:
    .venv/bin/python scripts/f_survival_degrees.py [--distance-cm 65]
"""
import argparse
import csv
import json
import math
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from scipy.ndimage import gaussian_filter1d

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'notebooks-v2'))
from data_loader import assign_fixation_to_position, typed_aoi_tops  # noqa: E402

FIX_DIR = ROOT / 'AdSERP' / 'data' / 'fixation-data'
SITE = ROOT / 'site' / 'explainer'
OUT = ROOT / 'scripts' / 'output' / 'f_survival_degrees'

SCREEN_W, CLAMP_Y, HEADER, BAND_H = 1280, 1024, 160, 100
PITCH_CM = 0.0264          # Dell 1707FP pixel pitch
EVAL_LO, EVAL_HI = 5, 40   # 0-based fixation indices, as shipped
N_POS = 8

# Shipped values (osec-explainer.md table; f-survival-effect.png bar labels).
SHIPPED = {
    'std_px': {0: 211, 3: 210, 5: 210, 7: 214},
    'iqr_px': {0: 237, 3: 244, 5: 244, 7: 214},
    'n_fix': {0: 21941, 3: 10147, 5: 7383, 7: 3634},
    'reach_pct': [86, 80, 76, 76, 71, 64, 53, 42],
}
N_FIX_TOL = 0.002          # relative; fixation CSVs were re-exported after 2026-04-04

# Text colours, each >= 8:1 on the #fafaf8 figure background.
BG = '#fafaf8'
INK = '#222222'
RED_INK = '#8a1f1f'
BLUE_INK = '#174a8c'
BAR_RED = '#cc4444'
LINE_BLUE = '#2266cc'
HEAT = LinearSegmentedColormap.from_list(
    'heat', ['#ffffff', '#fffff0', '#ffee88', '#ffaa33', '#ff4400', '#cc0000'])


def contrast(fg, bg=BG):
    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    a, b = lum(fg), lum(bg)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def band(y):
    return max(0, min(9, int((min(y, CLAMP_Y) - HEADER) / BAND_H)))


def load_trials():
    trials = {}
    for fn in sorted(os.listdir(FIX_DIR)):
        if not fn.endswith('.csv'):
            continue
        fixes = []
        with open(FIX_DIR / fn) as fh:
            for r in csv.DictReader(fh):
                try:
                    fixes.append((float(r['FPOGX']), float(r['FPOGY'])))
                except (ValueError, KeyError):
                    continue
        if len(fixes) >= 6:
            trials[fn[:-4]] = fixes
    return trials


def tabulate(trials, slot_of):
    """Reach and X lists per slot. slot_of(tid, y) -> slot or None."""
    reach, xs = defaultdict(int), defaultdict(list)
    n_trials = 0
    for tid, fixes in trials.items():
        slots = slot_of(tid)
        if slots is None:
            continue
        n_trials += 1
        seen = set()
        for x, y in fixes[EVAL_LO:EVAL_HI]:
            p = slots(y)
            if p is None:
                continue
            xs[p].append(x)
            seen.add(p)
        for p in seen:
            reach[p] += 1
    return n_trials, reach, xs


def iqr(a):
    q = np.percentile(a, [25, 75])
    return float(q[1] - q[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--distance-cm', type=float, default=65.0)
    args = ap.parse_args()
    D = args.distance_cm
    to_deg = lambda x: np.degrees(np.arctan((np.asarray(x) - SCREEN_W / 2) * PITCH_CM / D))
    px_per_deg = D * math.tan(math.radians(1)) / PITCH_CM

    for name, c in [('INK', INK), ('RED_INK', RED_INK), ('BLUE_INK', BLUE_INK)]:
        assert contrast(c) >= 8, (name, contrast(c))

    OUT.mkdir(parents=True, exist_ok=True)
    trials = load_trials()

    # ── shipped method ─────────────────────────────────────────────────────
    n_trials, reach, xs = tabulate(trials, lambda tid: (lambda y: band(y)))
    rows = []
    for p in range(N_POS):
        a = np.array(xs[p])
        rows.append({'position': p, 'n_fix': len(a),
                     'reach_pct': 100 * reach[p] / n_trials,
                     'std_px': float(a.std()), 'iqr_px': iqr(a),
                     'std_deg': float(to_deg(a).std()), 'iqr_deg': iqr(to_deg(a))})

    # ── gate ───────────────────────────────────────────────────────────────
    checks = []
    for p, v in SHIPPED['std_px'].items():
        checks.append(('std_px', p, v, round(rows[p]['std_px']), round(rows[p]['std_px']) == v))
    for p, v in SHIPPED['iqr_px'].items():
        checks.append(('iqr_px', p, v, round(rows[p]['iqr_px']), round(rows[p]['iqr_px']) == v))
    for p, v in enumerate(SHIPPED['reach_pct']):
        got = round(rows[p]['reach_pct'])
        checks.append(('reach_pct', p, v, got, got == v))
    for p, v in SHIPPED['n_fix'].items():
        got = rows[p]['n_fix']
        checks.append(('n_fix', p, v, got, abs(got - v) / v <= N_FIX_TOL))
    passed = all(c[-1] for c in checks)
    gate = {'passed': passed,
            'shipped_source': 'osec-explainer.md table + f-survival-effect.png (2026-04-04)',
            'n_fix_relative_tolerance': N_FIX_TOL,
            'checks': [dict(zip(['metric', 'position', 'shipped', 'recomputed', 'ok'], c)) for c in checks]}
    if not passed:
        (OUT / 'summary.FAILED.json').write_text(json.dumps({'gate': gate}, indent=2))
        print('GATE FAILED'); [print(c) for c in checks if not c[-1]]
        sys.exit(1)
    print(f'gate PASS ({len(checks)} checks)')

    # ── typed display-slot robustness row ──────────────────────────────────
    def typed_slots(tid):
        tops = typed_aoi_tops(tid)
        if not tops:
            return None
        def f(y):
            p = assign_fixation_to_position(y, tops, len(tops))
            return p if 0 <= p < N_POS else None
        return f
    t_trials, t_reach, t_xs = tabulate(trials, typed_slots)
    typed_rows = []
    for p in range(N_POS):
        a = np.array(t_xs[p])
        typed_rows.append({'slot': p, 'n_fix': len(a),
                           'reach_pct': 100 * t_reach[p] / t_trials,
                           'std_deg': float(to_deg(a).std()) if len(a) else None,
                           'iqr_deg': iqr(to_deg(a)) if len(a) else None})

    # ── figure 1: survival effect, degrees ─────────────────────────────────
    pos = list(range(N_POS))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 3.5))
    pct = [r['reach_pct'] for r in rows]
    a1.bar(pos, pct, color=BAR_RED, alpha=0.7, width=0.7)
    a1.set_xlabel('Result position (100 px page band)', fontsize=9, color=INK)
    a1.set_ylabel('% of trials', fontsize=9, color=INK)
    a1.set_title('Who gets there', fontsize=10, fontweight='bold', color=INK)
    a1.set_ylim(0, 105)
    for i, v in enumerate(pct):
        a1.text(i, v + 2, f'{v:.0f}%', ha='center', fontsize=7, color=INK)
    a2r = a2.twinx()
    a2.bar([p - 0.18 for p in pos], [r['n_fix'] / 1000 for r in rows], width=0.35,
           color=BAR_RED, alpha=0.4, label='Fixations (K)')
    a2r.plot(pos, [r['std_deg'] for r in rows], 's-', color=LINE_BLUE, linewidth=2,
             markersize=5, label='Horiz. spread (SD, °)', zorder=5)
    a2.set_xlabel('Result position (100 px page band)', fontsize=9, color=INK)
    a2.set_ylabel('Fixations (K)', fontsize=9, color=RED_INK)
    a2r.set_ylabel('Horizontal spread (SD, ° visual angle)', fontsize=9, color=BLUE_INK)
    a2r.set_ylim(3.5, 6.5)
    a2.set_title('Same reading width, fewer readers', fontsize=10, fontweight='bold', color=INK)
    l1, b1 = a2.get_legend_handles_labels()
    l2, b2 = a2r.get_legend_handles_labels()
    a2.legend(l1 + l2, b1 + b2, fontsize=7, loc='upper right', bbox_to_anchor=(1.0, 0.98),
              framealpha=0.9, labelcolor=INK)
    for ax in (a1, a2, a2r):
        ax.tick_params(colors=INK, labelsize=8)
    fig.text(0.5, -0.02, f'Visual angle at {D:g} cm viewing distance (≈{px_per_deg:.0f} px/°). '
             f'[LAB, AdSERP], {n_trials:,} trials, fixations 6–40.',
             ha='center', fontsize=7, color=INK)
    plt.tight_layout()
    fig.savefig(SITE / 'f-survival-effect.png', dpi=200, bbox_inches='tight', facecolor=BG)
    plt.close(fig)

    # ── figure 2: horizontal profile by depth, degrees ─────────────────────
    lim = float(to_deg(SCREEN_W))  # half-width of the screen in degrees
    strip_n = []
    fig, axes = plt.subplots(4, 1, figsize=(8, 3), sharex=True)
    for ax, p in zip(axes, range(0, 8, 2)):
        deg = to_deg(xs[p] + xs[p + 1])
        h, _ = np.histogram(deg, bins=200, range=(-lim, lim))
        h = gaussian_filter1d(h.astype(float), sigma=4)
        h = h / h.max() if h.max() > 0 else h
        ax.imshow(h.reshape(1, -1), cmap=HEAT, aspect='auto', extent=[-lim, lim, 0, 1],
                  interpolation='bilinear', vmin=0, vmax=1)
        ax.set_yticks([])
        ax.set_xlim(-lim, lim)
        ax.set_ylabel(f'Positions {p}–{p + 1}', fontsize=7, rotation=0, ha='right', va='center',
                      labelpad=8, color=INK)
        strip_n.append({'positions': [p, p + 1], 'n_fix': len(deg)})
        ax.text(lim + 0.4, 0.5, f'N={len(deg):,}', fontsize=6, color=INK, va='center')
    axes[0].set_title('Horizontal reading pattern by depth — same shape, different N',
                      fontsize=10, fontweight='bold', pad=8, color=INK)
    axes[-1].set_xlabel(f'Horizontal position (° from screen centre, {D:g} cm)', fontsize=8, color=INK)
    axes[-1].tick_params(colors=INK, labelsize=8)
    plt.tight_layout(h_pad=0.3)
    fig.savefig(SITE / 'f-horizontal-by-depth.png', dpi=200, bbox_inches='tight', facecolor=BG)
    plt.close(fig)

    summary = {
        'generated_utc': datetime.now(timezone.utc).isoformat(),
        'producer': 'scripts/f_survival_degrees.py',
        'regime': '[LAB, AdSERP, absolute-band, legacy pre-2026-05-01]; robustness row [LAB, AdSERP, typed]',
        'viewing_distance_cm': D, 'pixel_pitch_cm': PITCH_CM, 'px_per_deg': px_per_deg,
        'n_trials': n_trials, 'gate': gate,
        'by_band': rows,
        'strip_pairs': strip_n,
        'typed_slot_robustness': {'n_trials': t_trials, 'rows': typed_rows},
        'figures': ['site/explainer/f-survival-effect.png', 'site/explainer/f-horizontal-by-depth.png'],
    }
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2))
    for r in rows:
        print(f"pos {r['position']}: n={r['n_fix']:6d} reach={r['reach_pct']:5.1f}% "
              f"sd={r['std_px']:.1f}px/{r['std_deg']:.2f}° iqr={r['iqr_px']:.0f}px/{r['iqr_deg']:.2f}°")
    print('typed slots:')
    for r in typed_rows:
        print(f"slot {r['slot']}: n={r['n_fix']:6d} reach={r['reach_pct']:5.1f}% sd={r['std_deg']}°")


if __name__ == '__main__':
    main()
