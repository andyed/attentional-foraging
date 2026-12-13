#!/usr/bin/env python3
"""Attention by display rank, measured several ways, and what predicts its decline.

One row per (trial, typed slot 0-7). Fixations are placed in typed_gapfill
boxes by X+Y containment (smallest box wins). Fixation 1 is dropped: it is
under way before the page appears (NB39 K3).

Attention measures
  looked          >= 1 fixation in the box
  fixations       fixations in the box (given looked)
  dwell_ms        summed fixation duration (given looked)
  visits          separate entries into the box (given looked)
  first_pass      fixations in the first visit (given looked)
  revisit_share   share of the box's fixations after the first visit
  t_first_s       seconds from page appearance to the first fixation
  mean_fix_ms     mean fixation duration (given looked)
  breadth3_deg    horizontal extent of the first 3 fixations, degrees at 65 cm
                  (given >= 3 fixations): reading width at matched effort

Predictors
  slot; element type; box height; box top (page px); initially visible
  (top < 1024 px, the project's fold convention); clicked / above the click;
  SERP composition (ads and widgets above the slot; page opens with an ad;
  ads, right-rail ads and knowledge panel on the page);
  SERP difficulty (Jaccard overlap, relevance spread); trial length;
  for looked rows only, and post hoc: order of first entry among slots and
  entry time.

Nested OLS with participant fixed effects and participant-clustered SEs; the
slot coefficient at each step shows what absorbs the rank decline.

Gate: the Y-only typed-slot reach and fixations-per-reaching-trial for the
full window recomputed here must match f_width_per_participant summary.json.

Regime: [LAB, AdSERP, typed_gapfill]; gate [LAB, AdSERP, typed].

Usage:
    .venv/bin/python scripts/attention_by_rank.py
"""
import json
import math
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd  # statsmodels formula interface needs it
import statsmodels.formula.api as smf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import f_survival_degrees as fs  # noqa: E402
import data_loader as dl  # noqa: E402  (on sys.path via f_survival_degrees)

OUT = fs.ROOT / 'scripts' / 'output' / 'attention_by_rank'
N_SLOT = 8
FOLD_PX = 1024
D_CM = 65.0
ETYPE = {'organic': 'organic', 'native_ad': 'ad', 'dd_top': 'ad', 'image_pack': 'widget', 'paa': 'widget',
         'unknown_widget': 'widget', 'top_places': 'widget', 'other_widget': 'widget'}
deg = lambda x: np.degrees(np.arctan((np.asarray(x, dtype=float) - fs.SCREEN_W / 2) * fs.PITCH_CM / D_CM))


def gate(trials):
    ship = json.loads((fs.ROOT / 'scripts/output/f_width_per_participant/summary.json').read_text())
    shipped = ship['analysis']['slot_full']['pooled']
    nf, rt, used = defaultdict(int), defaultdict(set), 0
    for tid, fixes in trials.items():
        tops = fs.typed_aoi_tops(tid)
        if not tops:
            continue
        used += 1
        for x, y in fixes[fs.EVAL_LO:]:
            p = fs.assign_fixation_to_position(y, tops, len(tops))
            if 0 <= p < N_SLOT:
                nf[p] += 1
                rt[p].add(tid)
    checks = []
    for p in range(N_SLOT):
        reach = 100 * len(rt[p]) / used
        fpr = nf[p] / len(rt[p])
        checks.append({'slot': p, 'reach_pct': [shipped[p]['reach_pct'], reach],
                       'fix_per_reaching_trial': [shipped[p]['fix_per_reaching_trial'], fpr],
                       'ok': abs(reach - shipped[p]['reach_pct']) < 1e-9
                       and abs(fpr - shipped[p]['fix_per_reaching_trial']) < 1e-9})
    return {'passed': all(c['ok'] for c in checks), 'checks': checks,
            'shipped_source': 'scripts/output/f_width_per_participant/summary.json analysis.slot_full.pooled'}


def build_rows(difficulty):
    rows = []
    for tid in dl.get_trial_ids():
        fixes = dl.load_fixations(tid)
        if not fixes or len(fixes) < 6:
            continue
        cards = dl.load_typed_gapfill_aois(tid)
        boxes = [c for c in (cards or []) if 0 <= c.get('position', -1) < N_SLOT and c.get('y') is not None]
        if not boxes:
            continue
        try:
            events, _, clicks = dl.load_mouse_events(tid, space='screenshot')
        except Exception:
            continue
        t0s = [e[0] for e in events if e[1] in ('load', 'pageshow')]
        if not t0s:
            continue
        t0 = t0s[0]
        xy = dl.get_click_page_xy(clicks)
        ca = dl.attribute_click_to_typed_gapfill(xy[0], xy[1], tid) if xy else None
        clicked = ca[0] if ca else None
        all_cards = [c for c in cards if c.get('x') is not None and c.get('y') is not None]

        def where(f):
            best, area = None, float('inf')
            for c in all_cards:
                if c['x'] <= f['x'] <= c['x'] + c['width'] and c['y'] <= f['y'] <= c['y'] + c['height']:
                    a = max(1.0, c['width'] * c['height'])
                    if a < area:
                        best, area = c, a
            return best['position'] if best is not None and best.get('position', -1) >= 0 else None

        seq = [(i, f, where(f)) for i, f in enumerate(fixes) if i >= 1]
        per = defaultdict(list)
        for i, f, p in seq:
            if p is not None and p < N_SLOT:
                per[p].append((i, f))
        # visits: runs of consecutive fixations (by fixation index) in the same box
        first_entry = {p: v[0][0] for p, v in per.items()}
        order = {p: k for k, p in enumerate(sorted(first_entry, key=first_entry.get))}
        diff = difficulty.get(tid, {})
        n_fix = len(fixes)
        # SERP composition (whole page, main column positions >= 0, plus the right rail)
        main_all = sorted((c for c in cards if c.get('position', -1) >= 0), key=lambda c: c['position'])
        kinds = [ETYPE.get(c['type'], 'other') for c in main_all]
        page = {'page_ad_topped': int(bool(kinds) and kinds[0] == 'ad'),
                'page_n_ads': sum(k == 'ad' for k in kinds),
                'page_n_widgets': sum(k == 'widget' for k in kinds),
                'page_right_rail_ads': int(any(c['type'] == 'dd_right' for c in cards)),
                'page_knowledge_panel': int(any(c['type'] == 'knowledge_panel' for c in cards))}
        for c in boxes:
            p = c['position']
            v = per.get(p, [])
            r = {'trial': tid, 'pid': tid.split('-')[0], 'slot': p, 'etype': ETYPE.get(c['type'], 'other'),
                 'top_px': float(c['y']), 'height_px': float(c['height']),
                 'visible_at_load': int(c['y'] < FOLD_PX),
                 'clicked': int(clicked == p), 'above_click': int(clicked is not None and p < clicked),
                 'click_known': int(clicked is not None),
                 'jaccard': diff.get('jaccard', np.nan), 'relevance_spread': diff.get('relevance_spread', np.nan),
                 'log_trial_fix': math.log(n_fix), 'looked': int(bool(v)),
                 'ads_above': sum(k == 'ad' for k in kinds[:p]),
                 'widgets_above': sum(k == 'widget' for k in kinds[:p]),
                 'organics_above': sum(k == 'organic' for k in kinds[:p]), **page}
            if v:
                idx = [i for i, _ in v]
                visits = 1 + sum(1 for a, b in zip(idx, idx[1:]) if b != a + 1)
                fp = 1
                while fp < len(idx) and idx[fp] == idx[fp - 1] + 1:
                    fp += 1
                durs = [f['d'] for _, f in v]
                r.update({'fixations': len(v), 'dwell_ms': float(sum(durs)), 'visits': visits,
                          'first_pass': fp, 'revisit_share': 1 - fp / len(v),
                          't_first_s': (v[0][1]['t'] - t0) / 1000, 'mean_fix_ms': float(np.mean(durs)),
                          'breadth3_deg': float(np.ptp(deg([f['x'] for _, f in v[:3]]))) if len(v) >= 3 else np.nan,
                          'entry_order': order[p], 'entry_time_s': (v[0][1]['t'] - t0) / 1000})
            rows.append(r)
    return pd.DataFrame(rows)


def describe(df):
    out = []
    for p in range(N_SLOT):
        s = df[df.slot == p]
        L = s[s.looked == 1]
        out.append({'slot': p, 'n_trials': int(len(s)), 'looked_pct': float(100 * s.looked.mean()),
                    'fixations_median': float(L.fixations.median()), 'fixations_mean': float(L.fixations.mean()),
                    'dwell_ms_median': float(L.dwell_ms.median()),
                    'visits_mean': float(L.visits.mean()), 'first_pass_median': float(L.first_pass.median()),
                    'revisit_share_mean': float(L.revisit_share.mean()),
                    't_first_s_median': float(L.t_first_s.median()),
                    'mean_fix_ms_median': float(L.mean_fix_ms.median()),
                    'breadth3_deg_median': float(L.breadth3_deg.median()),
                    'share_organic': float((s.etype == 'organic').mean()),
                    'share_ad': float((s.etype == 'ad').mean()),
                    'ads_above_mean': float(s.ads_above.mean()),
                    'visible_at_load_pct': float(100 * s.visible_at_load.mean()),
                    'top_px_median': float(s.top_px.median()), 'height_px_median': float(s.height_px.median())})
    return out


def fit(formula, data, slot_term='slot'):
    m = smf.ols(formula, data=data).fit(cov_type='cluster', cov_kwds={'groups': data['pid']})
    b, se = m.params[slot_term], m.bse[slot_term]
    return {'formula': formula, 'n': int(m.nobs), 'r2': float(m.rsquared),
            'slot_b': float(b), 'slot_ci95': [float(b - 1.96 * se), float(b + 1.96 * se)],
            'terms': {k: [float(m.params[k]), float(m.bse[k])] for k in m.params.index if not k.startswith('C(pid)')}}


def forward_scan():
    """Forward-scan first visits: a result's first visit counts as forward when it
    is entered below every result entered so far in the trial (all positions,
    not only 0-7, set the frontier). Returns (n_trials, rows)."""
    out, n = [], 0
    for tid in dl.get_trial_ids():
        fixes = dl.load_fixations(tid)
        if not fixes or len(fixes) < 6:
            continue
        cards = dl.load_typed_gapfill_aois(tid)
        if not cards or not any(0 <= c.get('position', -1) < N_SLOT and c.get('y') is not None for c in cards):
            continue
        allc = [c for c in cards if c.get('x') is not None and c.get('y') is not None]

        def where(f):
            best, area = None, float('inf')
            for c in allc:
                if c['x'] <= f['x'] <= c['x'] + c['width'] and c['y'] <= f['y'] <= c['y'] + c['height']:
                    a = max(1.0, c['width'] * c['height'])
                    if a < area:
                        best, area = c, a
            return best['position'] if best is not None and best.get('position', -1) >= 0 else None

        n += 1
        runs, cur, run = [], None, []
        for f in fixes[1:]:
            p = where(f)
            if p is None:
                if run:
                    runs.append((cur, run))
                run, cur = [], None
            elif p != cur:
                if run:
                    runs.append((cur, run))
                cur, run = p, [f]
            else:
                run.append(f)
        if run:
            runs.append((cur, run))
        visited, frontier = set(), -1
        for p, r in runs:
            if p not in visited and p < N_SLOT:
                fwd = p > frontier
                out.append({'trial': tid, 'pid': tid.split('-')[0], 'slot': p, 'forward': int(fwd),
                            'fixations': len(r), 'dwell_ms': float(sum(f['d'] for f in r)),
                            'mean_fix_ms': float(np.mean([f['d'] for f in r])),
                            'breadth3_deg': float(np.ptp(deg([f['x'] for f in r[:3]]))) if len(r) >= 3 else np.nan})
            visited.add(p)
            frontier = max(frontier, p)
    return n, pd.DataFrame(out)


def transitions(A, PXD):
    """Does a narrower forward look make the move to the next result easier?
    Pairs each forward first look with a forward first look at the next rank that
    is the very next result entered. Exit saccade = last fixation of the look to the
    first fixation of the next; gap = time between them (often includes fixations
    outside any box). Within-trial (demeaned, trials with >= 2 pairs), pid-clustered.
    Order and depth cannot be separated here: for adjacent pairs they move together."""
    A = A.sort_values(['trial', 'order'])
    N = A.groupby('trial').shift(-1)
    ok = (N.order == A.order + 1) & (N.slot == A.slot + 1)
    P, Nn = A[ok].copy(), N[ok]
    P['last_dx'] = (P.x1 - P.box_x) / PXD
    P['exit_amp'] = np.hypot(Nn.x0 - P.x1, Nn.y0 - P.y1) / PXD
    P['exit_dy'] = (Nn.y0 - P.y1) / PXD
    P['gap_ms'] = Nn.t0 - P.t1
    P['box_gap'] = (Nn.box_y - (P.box_y + P.box_h)) / PXD
    P['next_land_dx'] = (Nn.x0 - Nn.box_x) / PXD
    P = P[(P.gap_ms >= 0) & (P.gap_ms < 2000)]
    W = P[P.groupby('trial').trial.transform('size') >= 2].copy()
    cols = ['last_dx', 'exit_amp', 'exit_dy', 'gap_ms', 'box_gap', 'next_land_dx', 'order']
    W[cols] = W[cols] - W.groupby('trial')[cols].transform('mean')

    def est(form, t):
        m = smf.ols(form, W).fit(cov_type='cluster', cov_kwds={'groups': W['pid']})
        return [float(m.params[t]), float(m.params[t] - 1.96 * m.bse[t]), float(m.params[t] + 1.96 * m.bse[t])]
    return {
        'n_pairs': int(len(P)), 'n_trials': int(P.trial.nunique()), 'n_pairs_within': int(len(W)),
        'median': {k: float(P[k].median()) for k in ['last_dx', 'exit_amp', 'gap_ms', 'box_gap', 'next_land_dx']},
        'share_gap_under_100ms': float((P.gap_ms < 100).mean()),
        'within_trial': {
            'order_to_exit_x_deg': est('last_dx ~ order - 1', 'order'),
            'order_to_exit_saccade_deg': est('exit_amp ~ order + box_gap - 1', 'order'),
            'order_to_gap_ms_given_spacing': est('gap_ms ~ order + box_gap + exit_dy - 1', 'order'),
            'exit_x_to_next_landing_x': est('next_land_dx ~ last_dx - 1', 'last_dx'),
            'exit_x_to_gap_ms_given_spacing': est('gap_ms ~ last_dx + box_gap + exit_dy - 1', 'last_dx'),
            'exit_x_to_gap_ms_given_spacing_order': est('gap_ms ~ last_dx + order + box_gap + exit_dy - 1', 'last_dx'),
        },
    }


def first_look_detail():
    """Forward first visits to ORGANIC results: where the look lands inside the box,
    how far right it reaches, and whether it changes with the number of results
    already entered (order) and with having already seen the result later clicked.
    Clicked results are excluded from the model rows. Degrees at 65 cm."""
    PXD = 1.0 / np.degrees(np.arctan(fs.PITCH_CM / D_CM))
    land, model = defaultdict(lambda: defaultdict(list)), []
    for tid in dl.get_trial_ids():
        fixes = dl.load_fixations(tid)
        if not fixes or len(fixes) < 6:
            continue
        cards = dl.load_typed_gapfill_aois(tid) or []
        allc = [c for c in cards if c.get('x') is not None and c.get('y') is not None]
        if not any(0 <= c.get('position', -1) < N_SLOT for c in allc):
            continue
        try:
            _, _, cl = dl.load_mouse_events(tid, space='screenshot')
            xy = dl.get_click_page_xy(cl)
            ca = dl.attribute_click_to_typed_gapfill(xy[0], xy[1], tid) if xy else None
        except Exception:
            ca = None
        clicked = ca[0] if ca else None

        def where(f):
            best, area = None, float('inf')
            for c in allc:
                if c['x'] <= f['x'] <= c['x'] + c['width'] and c['y'] <= f['y'] <= c['y'] + c['height']:
                    a = max(1.0, c['width'] * c['height'])
                    if a < area:
                        best, area = c, a
            return best if best is not None and best.get('position', -1) >= 0 else None

        runs, cur, run = [], None, []
        for f in fixes[1:]:
            c = where(f)
            if c is None:
                if run:
                    runs.append((cur, run))
                run, cur = [], None
            elif cur is None or c['position'] != cur['position']:
                if run:
                    runs.append((cur, run))
                cur, run = c, [f]
            else:
                run.append(f)
        if run:
            runs.append((cur, run))
        visited, frontier, k = set(), -1, 0
        for c, r in runs:
            p = c['position']
            if p not in visited and p < N_SLOT and p > frontier and c['type'] == 'organic':
                d = land[p]
                for f in r:
                    d['dx_deg'].append((f['x'] - c['x']) / PXD)
                    d['dy_px'].append(f['y'] - c['y'])
                d['reach_deg'].append((max(f['x'] for f in r) - c['x']) / PXD)
                d['box_w_deg'].append(c['width'] / PXD)
                if clicked is not None:
                    model.append({'trial': tid, 'pid': tid.split('-')[0], 'slot': p, 'order': k,
                                  'in_model': int(p != clicked and p >= 1),
                                  'x0': r[0]['x'], 'y0': r[0]['y'], 'x1': r[-1]['x'], 'y1': r[-1]['y'],
                                  't0': r[0]['t'], 't1': r[-1]['t'] + r[-1]['d'],
                                  'box_x': c['x'], 'box_y': c['y'], 'box_h': c['height'],
                                  'after_choice': int(clicked in visited),
                                  'reach_deg': (max(f['x'] for f in r) - c['x']) / PXD,
                                  'log_nfix': math.log(len(r)), 'log_dwell': math.log(sum(f['d'] for f in r)),
                                  'log_fixms': math.log(np.mean([f['d'] for f in r]))})
            if p not in visited:
                k += 1
            visited.add(p)
            frontier = max(frontier, p)
    by_slot = []
    for p in range(N_SLOT):
        d = land[p]
        dx, dy = np.array(d['dx_deg']), np.array(d['dy_px'])
        by_slot.append({'slot': p, 'n_looks': len(d['reach_deg']), 'box_width_deg_median': float(np.median(d['box_w_deg'])),
                        'x_from_box_left_deg_median': float(np.median(dx)),
                        'x_from_box_left_deg_iqr': [float(np.percentile(dx, 25)), float(np.percentile(dx, 75))],
                        'y_from_box_top_px_median': float(np.median(dy)), 'share_fix_top_25px': float(np.mean(dy < 25)),
                        'rightmost_reach_deg_median': float(np.median(d['reach_deg']))})
    ALL = pd.DataFrame(model)
    M = ALL[ALL.in_model == 1].copy()
    models = {}
    for y in ['reach_deg', 'log_nfix', 'log_dwell', 'log_fixms']:
        m = smf.ols(f'{y} ~ order + after_choice + C(slot) + C(pid)', M).fit(
            cov_type='cluster', cov_kwds={'groups': M['pid']})
        # within-trial: demean outcome and predictors by trial (trials with >= 2 looks)
        W = M[M.groupby('trial').trial.transform('size') >= 2].copy()
        cols = [y, 'order', 'after_choice'] + [f's{j}' for j in range(1, N_SLOT)]
        for j in range(1, N_SLOT):
            W[f's{j}'] = (W.slot == j).astype(float)
        cols = cols + ['slot']
        W[cols] = W[cols] - W.groupby('trial')[cols].transform('mean')
        mw = smf.ols(f'{y} ~ order + after_choice + ' + ' + '.join(f's{j}' for j in range(2, N_SLOT)) + ' - 1', W).fit(
            cov_type='cluster', cov_kwds={'groups': W['pid']})
        mo = smf.ols(f'{y} ~ order + after_choice - 1', W).fit(cov_type='cluster', cov_kwds={'groups': W['pid']})
        ms = smf.ols(f'{y} ~ slot + after_choice - 1', W).fit(cov_type='cluster', cov_kwds={'groups': W['pid']})
        ci = lambda mm, t: [float(mm.params[t]), float(mm.params[t] - 1.96 * mm.bse[t]), float(mm.params[t] + 1.96 * mm.bse[t])]
        models[y + '_within_no_slot_dummies'] = {'order': ci(mo, 'order'), 'slot_alone': ci(ms, 'slot')}
        models[y] = {t: {'between_trials_pid_fe': [float(m.params[t]), float(m.params[t] - 1.96 * m.bse[t]), float(m.params[t] + 1.96 * m.bse[t])],
                         'within_trial': [float(mw.params[t]), float(mw.params[t] - 1.96 * mw.bse[t]), float(mw.params[t] + 1.96 * mw.bse[t])]}
                     for t in ['order', 'after_choice']}
        models[y]['note'] = ('within_trial order here is conditional on slot dummies: it identifies only the '
                             'skip contrast (slot - order). Use <y>_within_no_slot_dummies for the order slope.')
        models[y]['n_rows'] = int(m.nobs)
        models[y]['n_rows_within'] = int(mw.nobs)
    trans = transitions(ALL, PXD)
    return {'by_slot': by_slot, 'models': models, 'transitions': trans,
            'definition': 'forward first visit to an organic box; model rows exclude the clicked result and slot 0; '
                          'order = results already entered; after_choice = clicked result already visited; '
                          'within_trial = outcome and predictors demeaned by trial'}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    g = gate(fs.load_trials())
    if not g['passed']:
        (OUT / 'summary.FAILED.json').write_text(json.dumps({'gate': g}, indent=2))
        print('GATE FAILED'); sys.exit(1)
    print('gate PASS')
    difficulty = json.loads((fs.ROOT / 'AdSERP/data/serp-difficulty-measures.json').read_text())
    df = build_rows(difficulty)
    df.to_csv(OUT / 'slot_rows.csv', index=False)
    print('rows', len(df), 'trials', df.trial.nunique(), 'participants', df.pid.nunique())
    desc = describe(df)

    base = 'C(pid)'
    steps = [('rank only', 'slot'),
             ('+ layout (type, height)', 'slot + C(etype) + np.log(height_px)'),
             ('+ depth (top, visible at load)', 'slot + C(etype) + np.log(height_px) + I(top_px/100) + visible_at_load'),
             ('+ choice (clicked, above click)', 'slot + C(etype) + np.log(height_px) + I(top_px/100) + visible_at_load'
                                                 ' + clicked + above_click'),
             ('+ SERP composition', 'slot + C(etype) + np.log(height_px) + I(top_px/100) + visible_at_load'
                                    ' + clicked + above_click + ads_above + widgets_above + page_ad_topped'
                                    ' + page_n_ads + page_right_rail_ads + page_knowledge_panel'),
             ('+ page and trial (difficulty, length)', 'slot + C(etype) + np.log(height_px) + I(top_px/100) + visible_at_load'
                                                       ' + clicked + above_click + ads_above + widgets_above + page_ad_topped'
                                                       ' + page_n_ads + page_right_rail_ads + page_knowledge_panel'
                                                       ' + jaccard + relevance_spread + log_trial_fix')]
    post_hoc = ' + entry_order + entry_time_s'
    known = df[(df.click_known == 1)].dropna(subset=['jaccard', 'relevance_spread'])
    outcomes = {'looked': (known, 'looked'),
                'log_fixations': (known[known.looked == 1], 'np.log(fixations)'),
                'log_dwell': (known[known.looked == 1], 'np.log(dwell_ms)'),
                'visits': (known[known.looked == 1], 'visits'),
                'log_first_pass': (known[known.looked == 1], 'np.log(first_pass)'),
                'breadth3_deg': (known[(known.looked == 1) & known.breadth3_deg.notna()], 'breadth3_deg'),
                'log_mean_fix_ms': (known[known.looked == 1], 'np.log(mean_fix_ms)')}
    models = {}
    for name, (data, y) in outcomes.items():
        res = []
        for label, rhs in steps:
            res.append({'step': label, **fit(f'{y} ~ {rhs} + {base}', data)})
        if name != 'looked':
            res.append({'step': '+ scan sequence (entry order, entry time; post hoc)',
                        **fit(f'{y} ~ {steps[-1][1]}{post_hoc} + {base}', data)})
        models[name] = res
        print(name, [(r['step'][:22], round(r['slot_b'], 4), round(r['r2'], 3)) for r in res])

    # ── forward scan ───────────────────────────────────────────────────────
    n_fw, fw = forward_scan()
    F = fw[fw.forward == 1]
    fwd_by_slot = []
    for p in range(N_SLOT):
        q, a_ = F[F.slot == p], fw[fw.slot == p]
        fwd_by_slot.append({'slot': p, 'forward_reach_pct': 100 * len(q) / n_fw,
                            'any_first_visit_pct': 100 * len(a_) / n_fw,
                            'late_first_visit_pct': 100 * (len(a_) - len(q)) / n_fw,
                            'fixations_mean': float(q.fixations.mean()), 'fixations_median': float(q.fixations.median()),
                            'dwell_ms_median': float(q.dwell_ms.median()), 'mean_fix_ms_median': float(q.mean_fix_ms.median()),
                            'breadth3_deg_median': float(q.breadth3_deg.median()),
                            'share_with_3plus_fix': float((q.fixations >= 3).mean())})
    F17 = F[F.slot >= 1]   # slot 0 carries the arrival and the ad block
    fwd_models = {
        'log_dwell_slots1_7': fit('np.log(dwell_ms) ~ slot + C(pid)', F17),
        'log_fixations_slots1_7': fit('np.log(fixations) ~ slot + C(pid)', F17),
        'log_mean_fix_ms_slots1_7': fit('np.log(mean_fix_ms) ~ slot + C(pid)', F17),
        'breadth3_deg_slots1_7': fit('breadth3_deg ~ slot + C(pid)', F17.dropna(subset=['breadth3_deg'])),
    }
    for k, m in fwd_models.items():
        print('forward', k, round(m['slot_b'], 4), [round(x, 4) for x in m['slot_ci95']], m['n'])
    for r in fwd_by_slot:
        print('forward', {k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})

    fl = first_look_detail()
    print('transitions', json.dumps(fl['transitions']))
    for r in fl['by_slot']:
        print('first-look', {k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})
    for y in ['reach_deg', 'log_nfix', 'log_dwell', 'log_fixms']:
        v = fl['models'][y]
        print('first-look within, no slot dummies', y, fl['models'][y + '_within_no_slot_dummies'])
        print('first-look model', y, {t: [[round(x, 3) for x in v[t][w]] for w in v[t]] for t in ('order', 'after_choice')}, v['n_rows'], v['n_rows_within'])

    corr = known[['slot', 'top_px', 'height_px', 'visible_at_load']].corr().round(3).to_dict()
    summary = {
        'generated_utc': datetime.now(timezone.utc).isoformat(),
        'producer': 'scripts/attention_by_rank.py',
        'regime': '[LAB, AdSERP, typed_gapfill]; gate [LAB, AdSERP, typed]',
        'gate': g, 'fold_px': FOLD_PX, 'n_rows': int(len(df)), 'n_trials': int(df.trial.nunique()),
        'n_rows_modelled_click_known': int(len(known)),
        'by_slot': desc, 'predictor_correlations': corr, 'models': models,
        'forward_scan': {'n_trials': n_fw, 'by_slot': fwd_by_slot, 'models_slots_1_7': fwd_models,
                         'definition': 'first visit entered below every result entered so far in the trial'},
        'first_look_detail': fl,
        'notes': ['fixation 1 dropped (under way before page appearance, NB39 K3)',
                  'log outcomes: slot_b is a log change per slot; exp(b)-1 is the proportional change',
                  'looked is a linear probability model',
                  'entry order and entry time are measured after the fact; they describe, not predict'],
    }
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2, default=float))
    for r in desc:
        print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})


if __name__ == '__main__':
    main()
