# Did never-fixated results have high PAI availability?

**Tags:** `[LAB, AdSERP, typed]` · PAI = Duchowski, Gehrer & Svaldi's method, applied here, not modified · 43 px/° for the boundary proposal
**Producer:** `scripts/pai_unfixated_availability.py` → `scripts/output/pai_unfixated_availability/summary.json`
**Gate:** PASS. It reproduces the shipped census `pai_mass` (Eq. 2, gated at 200 px) on all 34,317 (trial, position) rows, with a maximum relative error of 0, and the `fixated` column with 0 mismatches.
**Generated:** 2026-12-11.

## Hypothesis

Results the eyes never land on were *available* to the periphery: PAI delivered enough of them that no fixation was needed (screening). The rival account is guidance: near-peripheral intake marks where the eyes go next (`periphery_navigates.md`, `pai_kernel_validation.md`).

## Why the census cannot answer it

The census compares full-trial mass per unfixated second. A fixated result stops being a peripheral target at first entry, while a skipped one remains a target until the trial ends, so the two are accrued over different windows. This producer only counts fixations that meet three conditions:

- made while the result's centre was in the viewport,
- made before the result's first fixation,
- made before the observation cutoff (the final mousedown minus 500 ms).

A result's own reading therefore never enters its own availability.

## (A) Matched-window pairs

Within each trial, every fixated result F is paired with every never-fixated result N that was on screen for at least 500 ms. Both are scored over the fixations before F's first fixation. That gives 19,458 pairs from 1,518 trials and 46 participants (457 trials have no usable scroll stream). Screening predicts P(A_N > A_F) > 0.5.

| kernel | raw availability | rate per on-screen s (both ≥ 500 ms in window, n = 4,016) | per participant, rate [95% CI] |
|---|---|---|---|
| published Eq. 2, ungated | 0.240 | 0.504 | 0.503 [0.471, 0.537] |
| published Eq. 2, gated at 200 px (≈ 5°) | 0.238 | **0.320** | 0.293 [0.262, 0.323] |
| boundary 1/(1 + E/2°), gated at 200 px (proposal) | 0.227 | 0.308 | 0.286 [0.254, 0.315] |

Splitting the gated-rate pairs by where N sits relative to F:

| N relative to F | P(A_N > A_F) |
|---|---|
| N above F | 0.504 |
| N below F | 0.192 |
| adjacent | 0.324 |

The raw split is far larger (0.79 above, 0.11 below) because results higher on the page had been on screen longer. The rate removes most of that gap, and even in the "N above F" cell, where the window favours N, N only ties F.

Over the same window, never-fixated results had **less** availability than the results that were then fixated. Under the published kernel without a distance cap they had the same amount (0.50): its weight barely changes with distance on wide bands (`engagement_state_census.md` §Read-this-first), so it cannot tell the two classes apart. Under the gated kernels, 35% of the never-fixated pair members received no availability at all inside the window, against 10% of the fixated ones.

## (B) Discrete-time hazard

Each row is one on-screen, not-yet-fixated result at one fixation step i: 256,747 rows, 13,961 next-fixation events, 46 participants. The baseline predictors are:

- position,
- log current gaze distance (from fixation i−1),
- log on-screen ms so far,
- log fixation index.

The test adds log *prior* availability, accrued from fixations 0..i−2.

| kernel | outcome | standardised prior coefficient | participants −/+ | LOSO AUC gain over baseline [95% CI] |
|---|---|---|---|---|
| Eq. 2, gated at 200 px | next fixation lands here (baseline 0.814) | **+0.367** | 2 / 44 | +0.002 [−0.000, +0.004] |
| Eq. 2, gated at 200 px | fixated at any later point (baseline 0.687) | −0.237 | 35 / 11 | +0.001 [−0.003, +0.005] |
| boundary, gated at 200 px | next | +0.390 | 1 / 45 | +0.002 [−0.000, +0.004] |
| boundary, gated at 200 px | later | −0.237 | 36 / 10 | +0.001 [−0.003, +0.005] |
| Eq. 2, ungated | next / later | +0.121 / −0.067 | 12/34 · 29/17 | +0.0004 / −0.0001 |

Holding current distance fixed, availability that has already accrued pulls the *next* fixation toward the result, in 44 of 46 participants. Its coefficient on *eventual* fixation is negative in 35 of 46 participants. That is the only result here in the direction the hypothesis predicts, and it adds no prediction: the AUC gain is about +0.001, with a CI that crosses zero.

## Verdict

**Not supported.** PAI availability does not mark the results that go unfixated:

- Over matched windows, never-fixated results had less near-peripheral availability than fixated ones (0.29–0.32 per participant under the gated kernels), not more.
- The published Eq. 2 kernel without a distance cap cannot separate the two classes on SERP bands (0.50).
- In the hazard model, prior availability predicts the *next* fixation (guidance) and adds nothing to eventual fixation beyond position, distance and time on screen.

The direction agrees with the census (skipped results receive less near-peripheral intake, AUC 0.33) and with the guidance account in `periphery_navigates.md`. The census's peripheral tier, the quarter of on-screen skips that received read-level intake, still stands as a description. It is not the general mechanism behind skipping.

**What this does not test.**
- Compact AOIs, where the shape of the kernel can be identified.
- Content: crowding removes letter identity at these eccentricities (`findings-result-evaluation-states.md`).
- The negative coefficient on eventual fixation may be a selection effect. Results that stay near gaze for long without being fixated are passed-over neighbours, and that coefficient alone should not be read as screening.
