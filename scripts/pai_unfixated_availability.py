#!/usr/bin/env python3
"""Do results that never receive a fixation have high PAI availability?

Hypothesis under test (Andy, 2026-12-11): results the eyes never land on were
*available* to the periphery -- PAI delivered enough of them that a fixation
was not needed (peripheral screening / rejection). The rival account, which
`periphery_navigates.md` and `pai_kernel_validation.md` support, is guidance:
near-peripheral intake marks where the eyes go next, so high availability
predicts being fixated, not being skipped.

Why the census numbers do not settle it. Full-trial PAI mass on a fixated
result is collected over a different window than on a never-fixated one (the
fixated result stops being a peripheral target at first entry; the skipped one
stays one until the trial ends), and the census normalises by unequal
on-screen-unfixated time. Both tests below compare availability over the SAME
window, and only count fixations made while the result was on screen and
before it was first fixated, so a result's own reading never enters its own
availability.

(A) Matched-window pairs. Within a trial, pair every result F that is fixated
    (first fixation at t_F) with every result N that is never fixated and was
    on screen at least 500 ms. Availability of both is accrued over the
    fixations before t_F. Hypothesis predicts P(A_N > A_F) > 0.5. Reported
    pooled, per participant, and split by N above / below F and by display
    distance |pos_N - pos_F|, since position drives both.

(B) Discrete-time hazard. At every fixation i, every on-screen result not yet
    fixated is a row. Outcome: fixation i lands on it. Predictors: display
    position, current gaze distance (boundary distance from fixation i-1; the
    guidance channel) and PRIOR availability accrued from fixations 0..i-2
    (the screening channel). Screening predicts a negative prior-availability
    coefficient once current distance is held; guidance predicts positive or
    none. Also an "ever fixated later" outcome from the same rows.
    LOSO-by-participant AUC increments with a participant bootstrap.

GATE (reproduction, must pass before any number is reportable): recompute the
shipped full-trial PAI mass of every (trial, position) in
engagement_state_census/gate_200px/states.csv (published Eq. 2, rect-exterior,
OGD <= 200 px) and match it to 1e-6 relative, and reproduce its `fixated`
column exactly through the label producer's fixation assignment.

Kernels: published Eq. 2 ungated (as published), Eq. 2 gated at 200 px (the
census primary), boundary 1/(1 + E/2 deg) gated at 200 px (PROPOSAL, not the
published method; 43 px/deg derived AdSERP scale, 24 as sensitivity).

Regime [LAB, AdSERP, typed]. PAI is Duchowski, Gehrer & Svaldi's method; this
is an application to AdSERP, not a modification of it.
Output: scripts/output/pai_unfixated_availability/summary.json
Run: .venv/bin/python scripts/pai_unfixated_availability.py
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path('/Users/andyed/Documents/dev/attentional-foraging')
sys.path.insert(0, str(ROOT / 'notebooks-v2'))
sys.path.insert(0, str(ROOT / 'scripts'))
from data_loader import _RESULT_COL_X_MIN, _RESULT_COL_X_MAX  # noqa: E402
from m4_cursor_aoi_rerun import load_flavor_cards, main_cards  # noqa: E402
from deferred_dwell_carve import label_tops  # noqa: E402
from scroll_kinematics import scroll_stream, BUFFER_MS  # noqa: E402
from pai_spec import rect_alpha_grid  # noqa: E402
from peripheral_kernel import boundary_ogd  # noqa: E402

STATES = ROOT / 'scripts/output/engagement_state_census/gate_200px/states.csv'
OUT = ROOT / 'scripts/output/pai_unfixated_availability'
MIN_ONSCREEN_MS = 500.0
GATE_REL_TOL = 1e-6
SEED = 20261211


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def loso_proba(X, y, pid):
    X = np.asarray(X, float)
    proba = np.full(len(y), np.nan)
    for p in np.unique(pid):
        tr, te = pid != p, pid == p
        if len(set(y[tr])) < 2 or not te.any():
            continue
        m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=1.0))
        m.fit(X[tr], y[tr])
        proba[te] = m.predict_proba(X[te])[:, 1]
    return proba


def fold_aucs(proba, y, pid):
    out = {}
    for p in np.unique(pid):
        s = np.isfinite(proba) & (pid == p)
        if len(set(y[s])) == 2:
            out[p] = float(roc_auc_score(y[s], proba[s]))
    return out


def boot_mean(vals, n=10000):
    v = np.asarray(vals, float)
    rng = np.random.default_rng(SEED)
    m = rng.choice(v, size=(n, len(v)), replace=True).mean(axis=1)
    return {'n': int(len(v)), 'mean': float(v.mean()), 'median': float(np.median(v)),
            'ci95': [float(x) for x in np.quantile(m, [.025, .975])]}


def paired(a, b):
    ps = sorted(set(a) & set(b))
    return boot_mean([a[p] - b[p] for p in ps])


def std_coefs(X, y, names):
    m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=1.0)).fit(X, y)
    return {n: float(c) for n, c in zip(names, m[-1].coef_[0])}


def observation_cutoff(dl, tid):
    """Same boundary scroll_stream cuts at: final-click mousedown minus BUFFER_MS."""
    try:
        events, _s, clicks = dl.load_mouse_events(tid, space='screenshot')
    except Exception:
        return None
    if not clicks:
        return None
    click = max(clicks, key=lambda c: c[0])
    presses = [t for t, e, _x, _y in events if e == 'mousedown' and math.isfinite(t) and t <= click[0]]
    return (max(presses) - BUFFER_MS) if presses else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--px-per-deg', type=float, default=43.0)
    ap.add_argument('--limit', type=int, default=0, help='first N trials (smoke; gate not reportable)')
    ap.add_argument('--suffix', default='')
    args = ap.parse_args()
    import data_loader as dl

    shipped = {}
    for r in csv.DictReader(open(STATES)):
        shipped[(r['trial_id'], int(r['position']))] = r
    tids = sorted({k[0] for k in shipped})
    if args.limit:
        tids = tids[:args.limit]
    x0, x1 = float(_RESULT_COL_X_MIN), float(_RESULT_COL_X_MAX)
    kernels = ['eq2_ungated', 'eq2_gate200', 'bcm2deg_gate200']

    gate_mass_err, gate_mass_n, gate_fix_mismatch, gate_fix_n = 0.0, 0, 0, 0
    pairs = []      # (pid, tid, posF, posN, {kernel: (A_F, A_N)})
    hz = defaultdict(list)   # column -> values
    skips = defaultdict(int)

    for k_i, tid in enumerate(tids, 1):
        if k_i % 400 == 0:
            print(f'  trials {k_i}/{len(tids)}', flush=True)
        try:
            cards = main_cards(load_flavor_cards(dl, tid, 'typed'))
            tops_lbl = label_tops(dl, tid, cards)
        except Exception:
            skips['cards'] += 1
            continue
        bands = dl.typed_aoi_bands(tid)
        fixations = dl.load_fixations(tid)
        if not fixations or len(bands) < 2:
            skips['no_fix_or_bands'] += 1
            continue
        tops = np.asarray([b[0] for b in bands], float)
        bots = np.asarray([b[1] for b in bands], float)
        n_res = len(tops_lbl)
        fx = np.array([f['x'] for f in fixations], float)
        fy = np.array([f['y'] for f in fixations], float)
        fd = np.array([f.get('d', 200) or 200 for f in fixations], float)
        ft = np.array([float(f['t']) for f in fixations])
        assign = np.array([(lambda p: -1 if p is None else p)(dl.assign_fixation_to_position(f['y'], tops_lbl, n_res))
                           for f in fixations])
        ogd = boundary_ogd(fx, fy, x0, x1, tops, bots)
        inside = ogd == 0
        a_spec = rect_alpha_grid(fx, fy, x0, x1, tops, bots, weight_placement='eq2')
        a_cm = 1.0 / (1.0 + (ogd / args.px_per_deg) / 2.0)
        ext = ~inside
        alpha = {'eq2_ungated': np.where(ext, a_spec, 0.0),
                 'eq2_gate200': np.where(ext & (ogd <= 200.0), a_spec, 0.0),
                 'bcm2deg_gate200': np.where(ext & (ogd <= 200.0), a_cm, 0.0)}

        # ---- GATE: full-trial mass and fixated set vs the shipped census ----
        full = (fd[:, None] * alpha['eq2_gate200']).sum(axis=0)
        for p in range(len(bands)):
            s = shipped.get((tid, p))
            if s is None:
                continue
            ref = float(s['pai_mass'])
            gate_mass_err = max(gate_mass_err, abs(full[p] - ref) / max(abs(ref), 1e-9) if ref else abs(full[p]))
            gate_mass_n += 1
            gate_fix_n += 1
            gate_fix_mismatch += int((p in set(assign.tolist())) != (s['fixated'] == '1'))

        # ---- per-fixation viewport state ----
        stream = scroll_stream(tid, dl)
        geom = dl.get_trial_geometry(tid)
        _dh, scr_h, _ = dl.get_trial_meta(tid)
        cut = observation_cutoff(dl, tid)
        if stream is None or geom is None or not scr_h or cut is None:
            skips['no_scroll_stream'] += 1
            continue
        st, sy = stream
        vh = scr_h * geom['ratio_y']
        keep = ft < cut
        if keep.sum() < 3:
            skips['too_few_fixations_before_cutoff'] += 1
            continue
        fx, fy, fd, ft, assign, ogd = fx[keep], fy[keep], fd[keep], ft[keep], assign[keep], ogd[keep]
        alpha = {k: v[keep] for k, v in alpha.items()}
        idx = np.clip(np.searchsorted(st, ft, side='right') - 1, 0, len(st) - 1)
        vy = sy[idx]
        centres = np.array([c['y'] + c['height'] / 2.0 for c in sorted(cards, key=lambda c: c['position'])])
        if len(centres) != len(bands):
            skips['card_band_mismatch'] += 1
            continue
        onscr = (vy[:, None] <= centres[None, :]) & (centres[None, :] <= vy[:, None] + vh)
        # duration a fixation represents on screen: its own duration
        onscr_ms = (fd[:, None] * onscr).sum(axis=0)

        nF = len(ft)
        first = np.full(len(bands), -1)
        for i, p in enumerate(assign):
            if 0 <= p < len(bands) and first[p] < 0:
                first[p] = i
        # availability contributions: on screen, not the result's own fixation
        contrib = {k: fd[:, None] * v * onscr * (assign[:, None] != np.arange(len(bands))[None, :])
                   for k, v in alpha.items()}
        cum = {k: np.vstack([np.zeros((1, len(bands))), np.cumsum(v, axis=0)]) for k, v in contrib.items()}
        # cum[k][i, p] = availability from fixations 0..i-1
        cum_on = np.vstack([np.zeros((1, len(bands))), np.cumsum(fd[:, None] * onscr, axis=0)])

        pid = tid.split('-')[0]
        clicked = {p for p in range(len(bands)) if shipped.get((tid, p), {}).get('was_clicked') == '1'}

        # ---- (A) matched-window pairs ----
        never = [p for p in range(len(bands)) if first[p] < 0 and onscr_ms[p] >= MIN_ONSCREEN_MS]
        fixd = [p for p in range(len(bands)) if first[p] > 0]   # first fixation not the very first one
        for f in fixd:
            i = first[f]
            for n in never:
                d = {k: (float(cum[k][i, f]), float(cum[k][i, n])) for k in kernels}
                oF, oN = float(cum_on[i, f]), float(cum_on[i, n])
                if oF >= MIN_ONSCREEN_MS and oN >= MIN_ONSCREEN_MS:
                    # rate: availability per on-screen second inside the same window
                    for k in kernels:
                        d['rate_' + k] = (d[k][0] / oF * 1000.0, d[k][1] / oN * 1000.0)
                pairs.append((pid, tid, f, n, d))

        # ---- (B) discrete-time hazard rows ----
        for i in range(2, nF):
            prev = i - 1
            for p in range(len(bands)):
                if not onscr[i, p] or (0 <= first[p] < i):
                    continue
                hz['pid'].append(pid)
                hz['y_next'].append(int(assign[i] == p))
                hz['y_ever'].append(int(first[p] >= i))
                hz['pos'].append(p)
                hz['cur_dist'].append(float(ogd[prev, p]))
                hz['i'].append(i)
                hz['onscr_ms'].append(float((fd[:i] * onscr[:i, p]).sum()))
                hz['clicked'].append(int(p in clicked))
                for k in kernels:
                    hz['prior_' + k].append(float(cum[k][prev, p]))   # fixations 0..i-2

    if gate_mass_n == 0:
        raise SystemExit('no rows matched the shipped census')
    gate = {'target': 'engagement_state_census/gate_200px/states.csv pai_mass and fixated',
            'states_sha256': sha256(STATES), 'rows_checked': gate_mass_n,
            'max_rel_err_mass': gate_mass_err, 'fixated_mismatches': gate_fix_mismatch,
            'tolerance': GATE_REL_TOL,
            'pass': bool(gate_mass_err <= GATE_REL_TOL and gate_fix_mismatch == 0),
            'full_run': not args.limit}
    print(f"GATE mass max rel err {gate_mass_err:.2e} over {gate_mass_n:,} rows; fixated mismatches "
          f"{gate_fix_mismatch}/{gate_fix_n}  {'PASS' if gate['pass'] else 'FAIL'}")
    OUT.mkdir(parents=True, exist_ok=True)
    if not gate['pass']:
        json.dump({'gate': gate}, open(OUT / f'summary{args.suffix}.FAILED.json', 'w'), indent=1)
        raise SystemExit('GATE FAILED: no number from this run is reportable')

    # ================= (A) matched-window pairs =================
    resA = {'n_pairs': len(pairs), 'n_trials': len({p[1] for p in pairs}),
            'n_participants': len({p[0] for p in pairs}), 'by_kernel': {}}
    for k in kernels + ['rate_' + k for k in kernels]:
        def summarise(sel):
            sel = [q for q in sel if k in q[4]]
            pp = defaultdict(list)
            for pid, _t, _f, _n, d in sel:
                aF, aN = d[k]
                pp[pid].append(1.0 if aN > aF else (0.5 if aN == aF else 0.0))
            per = {p: float(np.mean(v)) for p, v in pp.items() if len(v) >= 10}
            allv = [x for v in pp.values() for x in v]
            ties = float(np.mean([d[k][0] == d[k][1] for *_x, d in sel])) if sel else None
            return {'pairs': len(sel), 'P(A_never > A_fixated) pooled': float(np.mean(allv)) if allv else None,
                    'tie_share': ties,
                    'per_participant': boot_mean(list(per.values())) if per else None}
        res = {'all': summarise(pairs),
               'never ABOVE fixated': summarise([q for q in pairs if q[3] < q[2]]),
               'never BELOW fixated': summarise([q for q in pairs if q[3] > q[2]]),
               'adjacent (|dpos| = 1)': summarise([q for q in pairs if abs(q[3] - q[2]) == 1]),
               '|dpos| = 2-3': summarise([q for q in pairs if 2 <= abs(q[3] - q[2]) <= 3]),
               '|dpos| >= 4': summarise([q for q in pairs if abs(q[3] - q[2]) >= 4])}
        # how much availability the never-fixated ones had at all
        aN = np.array([d[k][1] for *_x, d in pairs if k in d])
        aF = np.array([d[k][0] for *_x, d in pairs if k in d])
        res['zero_availability_share'] = {'never': float(np.mean(aN == 0)), 'fixated': float(np.mean(aF == 0))}
        resA['by_kernel'][k] = res
        a = res['all']
        print(f"(A) {k:21s} n={a['pairs']:,} P(A_N > A_F) {a['P(A_never > A_fixated) pooled']:.3f}  per-pid "
              f"{a['per_participant']['mean']:.3f} {a['per_participant']['ci95']}  "
              f"above {res['never ABOVE fixated']['P(A_never > A_fixated) pooled']:.3f}  "
              f"below {res['never BELOW fixated']['P(A_never > A_fixated) pooled']:.3f}  "
              f"adj {res['adjacent (|dpos| = 1)']['P(A_never > A_fixated) pooled']:.3f}")

    # ================= (B) discrete-time hazard =================
    pid = np.array(hz['pid'])
    yN = np.array(hz['y_next'])
    yE = np.array(hz['y_ever'])
    pos = np.array(hz['pos'], float)
    cur = np.log1p(np.array(hz['cur_dist'], float))
    onms = np.log1p(np.array(hz['onscr_ms'], float))
    fixi = np.log1p(np.array(hz['i'], float))
    resB = {'rows': int(len(yN)), 'events_next': int(yN.sum()), 'rows_ever_fixated_later': int(yE.sum()),
            'participants': int(len(set(pid))), 'by_kernel': {}}
    base_cols = [pos, cur, onms, fixi]
    base_names = ['position', 'log current distance', 'log on-screen ms so far', 'log fixation index']
    for outcome, y in (('next fixation lands here', yN), ('fixated at any later point', yE)):
        pb = loso_proba(np.c_[tuple(base_cols)], y, pid)
        fb = fold_aucs(pb, y, pid)
        resB.setdefault('baseline_auc', {})[outcome] = float(roc_auc_score(y[np.isfinite(pb)], pb[np.isfinite(pb)]))
    for k in kernels:
        prior = np.log1p(np.array(hz['prior_' + k], float))
        out_k = {'zero_prior_share': float(np.mean(prior == 0))}
        for outcome, y in (('next fixation lands here', yN), ('fixated at any later point', yE)):
            Xb = np.c_[tuple(base_cols)]
            Xf = np.c_[tuple(base_cols + [prior])]
            pb, pf = loso_proba(Xb, y, pid), loso_proba(Xf, y, pid)
            fb, ff = fold_aucs(pb, y, pid), fold_aucs(pf, y, pid)
            ok = np.isfinite(pf)
            coefs = std_coefs(Xf, y, base_names + ['log prior availability'])
            # per-participant sign of the prior-availability coefficient (fit within each)
            signs = []
            for p in np.unique(pid):
                s = pid == p
                if y[s].sum() >= 10 and (1 - y[s]).sum() >= 10:
                    signs.append(np.sign(std_coefs(Xf[s], y[s], base_names + ['prior'])['prior']))
            signs = np.array(signs)
            out_k[outcome] = {'auc_full': float(roc_auc_score(y[ok], pf[ok])),
                              'auc_gain_over_baseline_per_participant': paired(ff, fb),
                              'standardized_coefs_pooled': coefs,
                              'prior_coef_sign_per_participant': {'negative': int((signs < 0).sum()),
                                                                  'positive': int((signs > 0).sum()),
                                                                  'n': int(len(signs))}}
            c = coefs['log prior availability']
            g = out_k[outcome]['auc_gain_over_baseline_per_participant']
            print(f"(B) {k:16s} {outcome:28s} prior coef {c:+.3f}  neg/pos pids "
                  f"{(signs < 0).sum()}/{(signs > 0).sum()}  AUC gain {g['mean']:+.4f} {g['ci95']}")
        resB['by_kernel'][k] = out_k

    out = {'schema_version': 1, 'generated_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
           'regime': '[LAB, AdSERP, typed]', 'gate': gate,
           'hypothesis': 'never-fixated results had HIGH PAI availability (peripheral screening)',
           'kernels': {'eq2_ungated': 'published PAI Eq. 2, rect exterior, ungated',
                       'eq2_gate200': 'published PAI Eq. 2, rect exterior, OGD <= 200 px (census primary)',
                       'bcm2deg_gate200': f'PROPOSAL boundary 1/(1+E/2deg), {args.px_per_deg:g} px/deg, OGD <= 200 px'},
           'availability_rule': 'sum of fixation duration x alpha over fixations made while the result centre '
                                'was in the viewport, excluding fixations assigned to the result itself, '
                                'fixations before the observation cutoff (final mousedown - 500 ms) only',
           'min_onscreen_ms_never_fixated': MIN_ONSCREEN_MS, 'px_per_deg': args.px_per_deg,
           'skips': dict(skips), 'A_matched_window_pairs': resA, 'B_discrete_time_hazard': resB}
    json.dump(out, open(OUT / f'summary{args.suffix}.json', 'w'), indent=1)
    print(f'wrote {OUT}')


if __name__ == '__main__':
    main()
