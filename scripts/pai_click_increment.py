#!/usr/bin/env python3
"""PAI click increment on the post-fix substrate -- does peripheral mass add
to click prediction over point-in-AOI dwell?

Re-derivation (2026-12-11) of pai_exposure_ablation.py (2026-08-18/31), whose
rows were the gaze-selected organic_hybrid caches the 09-04 lineage audit
retired. Same question, asked on the rows every post-fix producer uses: the
cursor-only typed press-anchored cache (34,328 main-axis typed AOIs, 2,608
trials, one clicked AOI each), buf500.

Gaze features per (trial, AOI), fixations clipped at press - buffer. The
cutoff is one instant per trial, so every candidate in a trial accumulates
over the same window (no unequal-window / record-length trap):

  dwell_ms    point-in-AOI: each fixation assigned to one band by the label
              producers' rule (assign_fixation_to_position on typed tops)
  pp_spec     peripheral mass, published Eq. 2 (pai_spec via
              peripheral_kernel 'spec'): sum d * alpha over fixations NOT
              assigned to the band
  pp_bcm      same under the boundary_cm PROPOSAL kernel
              (alpha = 1/(1 + E/2deg), 24 px/deg) -- not the published method
  gaze_prox   kernel-free control: sum d / (1 + |fy - centre| / 48 px) over the
              same peripheral fixations is deliberately NOT used; the control is
              plain duration-weighted mean vertical gaze distance to the band
  fix_total_ms, band_h   the "page-wide duration count weighted by band size"
              control: what the flat Eq. 2 kernel reduces to on wide bands

Duration x alpha accumulation is this repo's construction; the PAI paper
defines an instantaneous per-fixation alpha only.

GATE: M4-7 (seven cursor features, click label) must reproduce the shipped
m4_cursor_aoi_mousedown sidecar pooled AUC on the full record set before any
new number is written.

Output: scripts/output/pai_click_increment/summary.json
Run:    .venv/bin/python scripts/pai_click_increment.py [--limit N]
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'notebooks-v2'))
sys.path.insert(0, str(ROOT / 'scripts'))

from data_loader import _RESULT_COL_X_MIN, _RESULT_COL_X_MAX  # noqa: E402
from m4_cursor_aoi_rerun import APPROACH_7, within_trial_ranking  # noqa: E402
from m4_cursor_only_downstream import loso_proba, summarize, paired  # noqa: E402
from peripheral_kernel import alpha_grid  # noqa: E402

OUT_DIR = ROOT / 'scripts/output/pai_click_increment'
GATE_TOL = 1e-6

GAZE = ('dwell_ms', 'pp_spec', 'pp_bcm', 'soft_spec', 'gaze_dist', 'fix_total_ms', 'band_h')
M2 = ['position', 'dwell_ms']
M3 = M2 + APPROACH_7
MODELS = {
    'M1': ['position'],
    'D1': ['dwell_ms'],
    'PpS1': ['pp_spec'],
    'PpB1': ['pp_bcm'],
    'M2': M2,
    'M2-soft': ['position', 'soft_spec'],
    'M2+PpS': M2 + ['pp_spec'],
    'M2+PpB': M2 + ['pp_bcm'],
    'M2+GD': M2 + ['gaze_dist'],
    'M2+SZ': M2 + ['fix_total_ms', 'band_h'],
    'M2+SZ+PpS': M2 + ['fix_total_ms', 'band_h', 'pp_spec'],
    'M2+GD+PpB': M2 + ['gaze_dist', 'pp_bcm'],
    'M4-7': list(APPROACH_7),
    'M3': M3,
    'M3+PpS': M3 + ['pp_spec'],
    'M3+PpB': M3 + ['pp_bcm'],
    'M3+GD': M3 + ['gaze_dist'],
    'M3+GD+PpB': M3 + ['gaze_dist', 'pp_bcm'],
}
PAIRS = [('M2+PpS', 'M2'), ('M2+PpB', 'M2'), ('M2+GD', 'M2'), ('M2+SZ', 'M2'),
         ('M2+SZ+PpS', 'M2+SZ'), ('M2+GD+PpB', 'M2+GD'), ('M2-soft', 'M2'),
         ('PpS1', 'D1'), ('PpB1', 'D1'),
         ('M3', 'M4-7'), ('M3+PpS', 'M3'), ('M3+PpB', 'M3'), ('M3+GD', 'M3'),
         ('M3+GD+PpB', 'M3+GD')]


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def press_time(events, clicks):
    """Last mousedown at or before the final click (m4_cursor_aoi_rerun rule)."""
    click_t = max(c[0] for c in clicks)
    presses = [t for t, event, _x, _y in events
               if event == 'mousedown' and math.isfinite(t) and t <= click_t]
    return max(presses) if presses else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--feature-cache', type=Path,
                    default=ROOT / 'AdSERP/data/cursor-only-typed-features-mousedown.json')
    ap.add_argument('--summary-dir', default='m4_cursor_aoi_mousedown')
    ap.add_argument('--buffer', type=int, default=500)
    ap.add_argument('--limit', type=int, default=0, help='first N trials (smoke run; gate skipped)')
    ap.add_argument('--output', type=Path, default=OUT_DIR / 'summary.json')
    args = ap.parse_args()

    import data_loader as dl

    cache = json.loads(args.feature_cache.read_text())
    cond = f'buf{args.buffer}'
    stored = cache['conditions'][cond]
    sidecar = json.loads((ROOT / 'scripts/output' / args.summary_dir / 'summary.json').read_text())
    got = hashlib.sha256(json.dumps(stored, sort_keys=True).encode()).hexdigest()
    if sidecar['provenance']['feature_records_sha256'][cond] != got:
        raise ValueError('Feature cache does not match the aggregate sidecar it claims to accompany')
    records = sorted(stored, key=lambda r: (r['trial_id'], r['position']))
    clicked = np.asarray([int(r['was_clicked']) for r in records])
    args.output.parent.mkdir(parents=True, exist_ok=True)

    # --- GATE: reproduce the shipped M4-7 click AUC on the full record set ----
    gate = None
    if not args.limit:
        target = sidecar['conditions'][cond]['M4-7']['pooled_auc']
        proba, pid = loso_proba(records, APPROACH_7, clicked)
        rep, _ = summarize(clicked, proba, pid, np.ones(len(records), bool))
        ok = abs(rep['pooled_auc'] - target) <= GATE_TOL
        gate = {'target': 'm4_cursor_aoi_mousedown buf%d M4-7 pooled_auc' % args.buffer,
                'shipped': target, 'reproduced': rep['pooled_auc'], 'tolerance': GATE_TOL, 'pass': bool(ok)}
        print(f"GATE M4-7 shipped={target:.6f} reproduced={rep['pooled_auc']:.6f} {'PASS' if ok else 'FAIL'}",
              flush=True)
        if not ok:
            json.dump({'gate': gate}, open(args.output.parent / 'summary.FAILED.json', 'w'), indent=1)
            sys.exit(1)

    by_trial = {}
    for r in records:
        by_trial.setdefault(r['trial_id'], []).append(r)
    tids = sorted(by_trial)
    if args.limit:
        tids = tids[:args.limit]
    x0, x1 = float(_RESULT_COL_X_MIN), float(_RESULT_COL_X_MAX)

    drop = {'band_count_mismatch': 0, 'no_press': 0, 'no_fixation_before_cutoff': 0}
    kept = set()
    for i, tid in enumerate(tids, 1):
        if i % 400 == 0:
            print(f'  trials {i}/{len(tids)}', flush=True)
        rows = by_trial[tid]
        bands = dl.typed_aoi_bands(tid)
        if [r['position'] for r in rows] != list(range(len(bands))):
            drop['band_count_mismatch'] += 1
            continue
        events, _, clicks = dl.load_mouse_events(tid, space='document')
        t_press = press_time(events, clicks) if clicks else None
        if t_press is None:
            drop['no_press'] += 1
            continue
        cutoff = t_press - args.buffer
        fix = [f for f in dl.load_fixations(tid)
               if all(math.isfinite(f[k]) for k in ('t', 'x', 'y')) and f['t'] < cutoff]
        if not fix:
            drop['no_fixation_before_cutoff'] += 1
            continue
        ft = np.array([f['t'] for f in fix], float)
        fx = np.array([f['x'] for f in fix], float)
        fy = np.array([f['y'] for f in fix], float)
        fd = np.array([f.get('d', 200) or 200 for f in fix], float)
        fd = np.minimum(fd, cutoff - ft)  # a fixation straddling the cutoff counts up to it
        tops = np.array([b[0] for b in bands], float)
        bots = np.array([b[1] for b in bands], float)
        n = len(bands)
        assigned = np.array([-1 if (p := dl.assign_fixation_to_position(y, list(tops), n)) is None else p
                             for y in fy])
        own = assigned[:, None] == np.arange(n)[None, :]
        periph = ~own
        a_spec = alpha_grid(fx, fy, x0, x1, tops, bots, kernel='spec')
        a_bcm = alpha_grid(fx, fy, x0, x1, tops, bots, kernel='boundary_cm')
        dist = np.abs(fy[:, None] - ((tops + bots) / 2.0)[None, :])
        w = fd[:, None] * periph
        dwell = (fd[:, None] * own).sum(0)
        pp_spec = (w * a_spec).sum(0)
        pp_bcm = (w * a_bcm).sum(0)
        wsum = w.sum(0)
        total = float(fd.sum())
        for r in rows:
            p = r['position']
            r['dwell_ms'] = float(dwell[p])
            r['pp_spec'] = float(pp_spec[p])
            r['pp_bcm'] = float(pp_bcm[p])
            r['soft_spec'] = float(dwell[p] + pp_spec[p])
            # every fixation on the band itself -> no peripheral fixation: distance 0
            r['gaze_dist'] = float((w[:, p] * dist[:, p]).sum() / wsum[p]) if wsum[p] > 0 else 0.0
            r['fix_total_ms'] = total
            r['band_h'] = float(bots[p] - tops[p])
        kept.add(tid)

    recs = [r for r in records if r['trial_id'] in kept]
    y = np.asarray([int(r['was_clicked']) for r in recs])
    mask = np.ones(len(recs), bool)
    trial_ids = [r['trial_id'] for r in recs]
    for k in GAZE:
        assert all(np.isfinite(r[k]) for r in recs), k

    models, folds = {}, {}
    for name, feats in MODELS.items():
        proba, pid = loso_proba(recs, feats, y)
        s, f = summarize(y, proba, pid, mask)
        s.update(within_trial_ranking(trial_ids, y, proba))
        s['features'] = feats
        models[name], folds[name] = s, f
        print(f"{name:11s} AUC {s['pooled_auc']:.4f}  fold-mean {s['fold_auc_mean']:.4f}  "
              f"MRR@10 {s['mrr_at_10']:.4f}", flush=True)

    comps = {}
    for a, b in PAIRS:
        c = paired(folds[a], folds[b])
        c['pooled_delta'] = models[a]['pooled_auc'] - models[b]['pooled_auc']
        c['mrr_at_10_delta'] = models[a]['mrr_at_10'] - models[b]['mrr_at_10']
        comps[f'{a} vs {b}'] = c
        lo, hi = c['bootstrap_ci95']
        print(f"{a:10s} - {b:6s} fold dAUC {c['mean_delta']:+.4f} [{lo:+.4f}, {hi:+.4f}] "
              f"p={c['wilcoxon_two_sided_p']:.2g}  pooled {c['pooled_delta']:+.4f}  "
              f"dMRR {c['mrr_at_10_delta']:+.4f}", flush=True)

    out = {
        'schema_version': 1,
        'generated_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'question': 'Does peripheral mass add to click prediction over point-in-AOI dwell?',
        'tags': '[LAB, AdSERP, typed, cursor-only rows; gaze features added]',
        'kernels': {'pp_spec': 'published PAI Eq. 2 (spec_eq2), peripheral = fixations not assigned to the band',
                    'pp_bcm': 'boundary_cm PROPOSAL: alpha = 1/(1 + E/2deg), 24 px/deg -- not the published method'},
        'accumulation_note': 'duration x alpha mass is this repo construction; the paper defines per-fixation alpha only',
        'window': f'fixations clipped at press - {args.buffer} ms; one cutoff per trial, shared by its candidates',
        'inputs': {'feature_cache': str(args.feature_cache.relative_to(ROOT)),
                   'feature_cache_sha256': sha256(args.feature_cache),
                   'anchor_event': cache['anchor_event'], 'buffer_ms': args.buffer,
                   'substrate': sidecar.get('substrate')},
        'gate': gate,
        'population': {'records_in_cache': len(records), 'records_scored': len(recs),
                       'trials_scored': len(kept), 'trials_dropped': drop,
                       'clicks_scored': int(y.sum()), 'limit': args.limit},
        'models': models,
        'paired': comps,
    }
    json.dump(out, open(args.output, 'w'), indent=1)
    print('wrote', args.output)


if __name__ == '__main__':
    main()
