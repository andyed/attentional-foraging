#!/usr/bin/env python3
"""Reading width by depth, per participant, plus the pooled-vs-per-reader heatmap.

Companion to scripts/f_survival_degrees.py (same trials, fixation window, band
and slot definitions, visual-angle conversion). Two questions:

1. Does width given reach stay flat *within* participants? Pooled width at a
   depth mixes everyone who got there. Fewer participants reach the lower
   slots, so a pooled spread there can shrink just because fewer people's
   habitual horizontal positions are mixed in. Per participant, we take the
   SD and IQR of horizontal fixation angle at each depth (>= MIN_FIX
   fixations), fit a slope of width on depth, and bootstrap the median slope
   over participants. Reach gets the same per-participant slope for contrast.

2. Heatmap. A classic pooled fixation heatmap (x in degrees by page y) next to
   the same counts divided, row by row, by the number of trials that reached
   that row. The first is what F-pattern figures show; the second is what a
   reader who got there did.

Gate: recomputes the pooled band and typed-slot SDs in summary.json of
f_survival_degrees and stops unless they match to 1e-9.

Regime: [LAB, AdSERP, absolute-band, legacy pre-2026-05-01] for bands;
[LAB, AdSERP, typed] for slots.

Usage:
    .venv/bin/python scripts/f_width_per_participant.py [--distance-cm 65]
"""
import argparse
import json
import math
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import f_survival_degrees as fs  # noqa: E402
import data_loader as fs_dl  # noqa: E402  (on sys.path via f_survival_degrees)

OUT = fs.ROOT / 'scripts' / 'output' / 'f_width_per_participant'
MIN_FIX = 20          # fixations a participant needs at a depth for a width estimate
MIN_DEPTHS = 4        # depths a participant needs for a slope
N_BOOT = 10000
ROW_PX = 20           # heatmap row height (page px)
Y_LO, Y_HI = fs.HEADER, fs.HEADER + fs.N_POS * fs.BAND_H   # bands 0-7: 160-960 px


def iqr(a):
    q = np.percentile(a, [25, 75])
    return float(q[1] - q[0])


def collect(trials, slot_of, hi=fs.EVAL_HI):
    """Per trial: list of (participant, slot, x). Also returns trials used."""
    out, used = [], []
    for tid, fixes in trials.items():
        f = slot_of(tid)
        if f is None:
            continue
        used.append(tid)
        pid = tid.split('-')[0]
        for x, y in fixes[fs.EVAL_LO:hi]:
            p = f(y)
            if p is not None:
                out.append((tid, pid, p, x))
    return out, used


def per_participant(rows, used, to_deg):
    by = defaultdict(list)
    for tid, pid, p, x in rows:
        by[(pid, p)].append(x)
    trials_by_pid = defaultdict(set)
    for t in used:
        trials_by_pid[t.split('-')[0]].add(t)
    reached = defaultdict(set)
    for tid, pid, p, x in rows:
        reached[(pid, p)].add(tid)
    res = {}
    for pid in sorted(trials_by_pid):
        w = []
        for p in range(fs.N_POS):
            xs = by.get((pid, p), [])
            reach = len(reached.get((pid, p), ())) / len(trials_by_pid[pid])
            if len(xs) >= MIN_FIX:
                d = to_deg(np.array(xs))
                w.append((p, float(d.std()), iqr(d), len(xs), reach))
            else:
                w.append((p, None, None, len(xs), reach))
        res[pid] = w
    return res


def slopes(res, idx):
    """OLS slope of column idx (1=SD, 2=IQR, 4=reach) on depth, per participant."""
    out = {}
    for pid, w in res.items():
        pts = [(r[0], r[idx]) for r in w if r[idx] is not None and (idx == 4 or r[1] is not None)]
        if len(pts) >= MIN_DEPTHS:
            x, y = np.array(pts, dtype=float).T
            out[pid] = float(np.polyfit(x, y, 1)[0])
    return out


def boot_median(v, rng):
    v = np.array(list(v))
    b = np.median(rng.choice(v, size=(N_BOOT, len(v)), replace=True), axis=1)
    return {'n': len(v), 'median': float(np.median(v)),
            'ci95': [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))],
            'share_negative': float(np.mean(v < 0))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--distance-cm', type=float, default=65.0)
    args = ap.parse_args()
    D = args.distance_cm
    to_deg = lambda x: np.degrees(np.arctan((np.asarray(x) - fs.SCREEN_W / 2) * fs.PITCH_CM / D))
    rng = np.random.default_rng(20261211)
    OUT.mkdir(parents=True, exist_ok=True)

    trials = fs.load_trials()

    def band_of(tid):
        return lambda y: fs.band(y) if fs.band(y) < fs.N_POS else None

    def slot_of(tid):
        tops = fs.typed_aoi_tops(tid)
        if not tops:
            return None
        def f(y):
            p = fs.assign_fixation_to_position(y, tops, len(tops))
            return p if 0 <= p < fs.N_POS else None
        return f

    b_rows, b_used = collect(trials, band_of)
    s_rows, s_used = collect(trials, slot_of)
    # Full window: fixation 6 to the end of the trial. 79% of trials run past
    # fixation 40 (median 75), so the shipped 6-40 window drops much of the
    # reading done lower on the page.
    bf_rows, bf_used = collect(trials, band_of, None)
    sf_rows, sf_used = collect(trials, slot_of, None)

    # ── gate: pooled SDs must match the shipped producer ───────────────────
    ship = json.loads((fs.ROOT / 'scripts/output/f_survival_degrees/summary.json').read_text())
    checks = []
    for scheme, rows, shipped in [('band', b_rows, [r['std_deg'] for r in ship['by_band']]),
                                  ('slot', s_rows, [r['std_deg'] for r in ship['typed_slot_robustness']['rows']])]:
        for p in range(fs.N_POS):
            got = float(to_deg(np.array([x for _, _, q, x in rows if q == p])).std())
            checks.append({'scheme': scheme, 'position': p, 'shipped': shipped[p],
                           'recomputed': got, 'ok': abs(got - shipped[p]) < 1e-9})
    gate = {'passed': all(c['ok'] for c in checks),
            'shipped_source': 'scripts/output/f_survival_degrees/summary.json', 'checks': checks}
    if not gate['passed'] or D != ship['viewing_distance_cm']:
        (OUT / 'summary.FAILED.json').write_text(json.dumps({'gate': gate}, indent=2))
        print('GATE FAILED'); sys.exit(1)
    print(f'gate PASS ({len(checks)} checks)')

    # ── per-participant width and reach slopes ─────────────────────────────
    analysis = {}
    for scheme, rows, used in [('band', b_rows, b_used), ('slot', s_rows, s_used),
                               ('band_full', bf_rows, bf_used), ('slot_full', sf_rows, sf_used)]:
        res = per_participant(rows, used, to_deg)
        pooled_rows = []
        for p in range(fs.N_POS):
            xs = [x for _, _, q, x in rows if q == p]
            reached = {t for t, _, q, _ in rows if q == p}
            d = to_deg(np.array(xs))
            pooled_rows.append({'position': p, 'n_fix': len(xs),
                                'reach_pct': 100 * len(reached) / len(used),
                                'fix_per_reaching_trial': len(xs) / max(len(reached), 1),
                                'sd_deg': float(d.std()), 'iqr_deg': iqr(d)})
        per_depth = []
        for p in range(fs.N_POS):
            sd = [w[p][1] for w in res.values() if w[p][1] is not None]
            iq = [w[p][2] for w in res.values() if w[p][2] is not None]
            per_depth.append({'position': p, 'n_participants': len(sd),
                              'median_sd_deg': float(np.median(sd)) if sd else None,
                              'median_iqr_deg': float(np.median(iq)) if iq else None})
        analysis[scheme] = {
            'window': 'fixations 6-40' if 'full' not in scheme else 'fixations 6-end',
            'n_trials': len(used), 'pooled': pooled_rows,
            'n_participants': len(res),
            'per_depth_median_across_participants': per_depth,
            'slope_sd_deg_per_position': boot_median(slopes(res, 1).values(), rng),
            'slope_iqr_deg_per_position': boot_median(slopes(res, 2).values(), rng),
            'slope_reach_per_position': boot_median(slopes(res, 4).values(), rng),
        }
        a = analysis[scheme]
        print(f"{scheme}: participants={a['n_participants']} trials={len(used)}")
        for r in pooled_rows:
            print(f"  pooled {r['position']}: reach={r['reach_pct']:5.1f}% fix/reach={r['fix_per_reaching_trial']:5.2f} "
                  f"sd={r['sd_deg']:.2f} iqr={r['iqr_deg']:.2f}")
        for r in per_depth:
            print(f"  {r['position']}: n_p={r['n_participants']:2d} sd={r['median_sd_deg']} iqr={r['median_iqr_deg']}")
        for k in ('slope_sd_deg_per_position', 'slope_iqr_deg_per_position', 'slope_reach_per_position'):
            print(f"  {k}: {a[k]}")

    # ── split by the clicked slot (full window, typed slots) ───────────────
    # Is the fall in fixations per look a commit effect (dwell where people
    # end up choosing)? Clicks attributed with X+Y containment on the
    # typed_gapfill boxes, whose slot order matches typed_aoi_tops.
    clicked = {}
    for tid in sf_used:
        try:
            _, _, cl = fs_dl.load_mouse_events(tid, space='screenshot')
        except Exception:
            continue
        xy = fs_dl.get_click_page_xy(cl)
        a = fs_dl.attribute_click_to_typed_gapfill(xy[0], xy[1], tid) if xy else None
        if a is not None:
            clicked[tid] = a[0]
    looks = defaultdict(list)
    for tid, pid, p, x in sf_rows:
        if tid in clicked:
            looks[(tid, p)].append(x)
    ctrials = [t for t in sf_used if t in clicked]

    def split(keep):
        out = []
        for p in range(fs.N_POS):
            ts = [t for t in ctrials if keep(clicked[t], p)]
            L = [looks[(t, p)] for t in ts if (t, p) in looks]
            if not ts or not L:
                out.append({'position': p, 'n_trials': len(ts)})
                continue
            d = to_deg(np.concatenate([np.array(v) for v in L]))
            b3 = [float(np.ptp(to_deg(np.array(v[:3])))) for v in L if len(v) >= 3]
            out.append({'position': p, 'n_trials': len(ts), 'looked_pct': 100 * len(L) / len(ts),
                        'fix_per_look': float(np.mean([len(v) for v in L])), 'sd_deg': float(d.std()),
                        'breadth_first3_deg_median': float(np.median(b3)) if b3 else None})
        return out
    by_click = {
        'n_trials_with_attributed_click': len(ctrials),
        'clicked_slot_counts': {str(k): v for k, v in sorted(
            defaultdict(int, {p: sum(1 for c in clicked.values() if c == p) for p in set(clicked.values())}).items())},
        'all': split(lambda c, p: True),
        'excluding_clicked_slot': split(lambda c, p: c != p),
        'above_click_only': split(lambda c, p: c > p),
        'below_click_only': split(lambda c, p: c < p),
    }
    for k in ('all', 'excluding_clicked_slot', 'above_click_only'):
        print(k, [(r['position'], round(r.get('fix_per_look', float('nan')), 2)) for r in by_click[k]])

    # ── heatmap: pooled vs per reaching trial ──────────────────────────────
    lim = float(to_deg(fs.SCREEN_W))
    n_rows = (Y_HI - Y_LO) // ROW_PX
    x_edges = np.linspace(-lim, lim, 129)
    counts = np.zeros((n_rows, len(x_edges) - 1))
    reach_rows = np.zeros(n_rows)
    for tid, fixes in trials.items():
        seen = set()
        for x, y in fixes[fs.EVAL_LO:]:
            if not (Y_LO <= y < Y_HI):
                continue
            r = int((y - Y_LO) // ROW_PX)
            c = np.searchsorted(x_edges, to_deg(x), side='right') - 1
            if 0 <= c < counts.shape[1]:
                counts[r, c] += 1
                seen.add(r)
        for r in seen:
            reach_rows[r] += 1
    pooled = gaussian_filter(counts, sigma=(0.8, 1.5))
    per_reader = gaussian_filter(counts / np.maximum(reach_rows[:, None], 1), sigma=(0.8, 1.5))

    fig, axes = plt.subplots(1, 3, figsize=(9.6, 3.9), gridspec_kw={'width_ratios': [4, 1.1, 4]})
    ext = [-lim, lim, Y_HI, Y_LO]
    for ax, img, title in [(axes[0], pooled, 'A. All fixations pooled'),
                           (axes[2], per_reader, 'C. Per trial that reached the row')]:
        ax.imshow(img / img.max(), cmap=fs.HEAT, aspect='auto', extent=ext, vmin=0, vmax=1,
                  interpolation='bilinear')
        ax.set_title(title, fontsize=9.5, fontweight='bold', color=fs.INK)
        ax.set_xlabel(f'Horizontal position (° from centre, {D:g} cm)', fontsize=8, color=fs.INK)
        ax.tick_params(colors=fs.INK, labelsize=7.5)
    axes[0].set_ylabel('Page y (px)', fontsize=8, color=fs.INK)
    axes[2].set_yticklabels([])
    yc = Y_LO + ROW_PX * (np.arange(n_rows) + 0.5)
    axes[1].barh(yc, 100 * reach_rows / len(trials), height=ROW_PX * 0.9, color=fs.BAR_RED, alpha=0.7)
    axes[1].set_ylim(Y_HI, Y_LO)
    axes[1].set_xlim(0, 100)
    axes[1].set_title('B. Reach', fontsize=9.5, fontweight='bold', color=fs.INK)
    axes[1].set_xlabel('% of trials', fontsize=8, color=fs.INK)
    axes[1].set_yticklabels([])
    axes[1].tick_params(colors=fs.INK, labelsize=7.5)
    fig.text(0.5, -0.03, f'Each panel scaled to its own maximum. [LAB, AdSERP], {len(trials):,} trials, '
             f'fixations 6 to end of trial, page y {Y_LO}–{Y_HI} px in {ROW_PX} px rows. C = A ÷ B, row by row.',
             ha='center', fontsize=7, color=fs.INK)
    plt.tight_layout()
    heat_path = fs.SITE / 'f-heatmap-pooled-vs-per-reader.png'
    fig.savefig(heat_path, dpi=200, bbox_inches='tight', facecolor=fs.BG)
    plt.close(fig)

    # Row-wise horizontal SD of the per-reader map, as a check on panel C.
    centres = 0.5 * (x_edges[1:] + x_edges[:-1])
    row_sd = []
    for r in range(n_rows):
        w = counts[r]
        if w.sum() > 0:
            m = (w * centres).sum() / w.sum()
            row_sd.append(float(math.sqrt((w * (centres - m) ** 2).sum() / w.sum())))
        else:
            row_sd.append(None)
    summary = {
        'generated_utc': datetime.now(timezone.utc).isoformat(),
        'producer': 'scripts/f_width_per_participant.py',
        'regime': '[LAB, AdSERP, absolute-band, legacy pre-2026-05-01] bands; [LAB, AdSERP, typed] slots',
        'viewing_distance_cm': D, 'min_fix_per_depth': MIN_FIX, 'min_depths_for_slope': MIN_DEPTHS,
        'n_boot': N_BOOT, 'gate': gate, 'analysis': analysis, 'by_clicked_slot': by_click,
        'heatmap': {'figure': str(heat_path.relative_to(fs.ROOT)), 'row_px': ROW_PX,
                    'y_range_px': [Y_LO, Y_HI], 'n_trials': len(trials),
                    'reach_pct_by_row': (100 * reach_rows / len(trials)).tolist(),
                    'fixations_by_row': counts.sum(axis=1).tolist(),
                    'per_reader_fixations_by_row': (counts.sum(axis=1) / np.maximum(reach_rows, 1)).tolist(),
                    'horizontal_sd_deg_by_row': row_sd},
    }
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2))
    print('rows: reach% / fix per reaching trial / sd°')
    for r in range(n_rows):
        print(f"  y={Y_LO + r * ROW_PX}: {summary['heatmap']['reach_pct_by_row'][r]:5.1f} "
              f"{summary['heatmap']['per_reader_fixations_by_row'][r]:5.2f} {row_sd[r]:.2f}")


if __name__ == '__main__':
    main()
