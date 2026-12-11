# PAI click increment — does peripheral mass add to click prediction over point-in-AOI dwell?

**Tags:** `[LAB, AdSERP, typed]` · cursor-only row selection, gaze features added · press-anchored, buf500
**Producer:** `scripts/pai_click_increment.py` → `scripts/output/pai_click_increment/summary.json`
**Gate:** reproduces the shipped `m4_cursor_aoi_mousedown` buf500 M4-7 pooled AUC, 0.934750 shipped / 0.934750 reproduced (tolerance 1e-6).
**Generated:** 2026-12-11. Replaces `pai_exposure_validation.md` (2026-08-18/31, `[LAB, AdSERP, organic_hybrid]`, rows retired by the 09-04 lineage audit) for every click-prediction number about PAI.

## Question

Duchowski's 2026-08-17 ask: show that PAI provides information beyond
gaze-point-in-AOI metrics. The August answer (+0.006 AUC over position +
dwell, +0.003 over the cursor model, MRR@10 0.552 → 0.573) was computed on
gaze-selected rows. This note asks the same question on the rows every
post-fix producer uses.

## Design

- **Rows:** the cursor-only typed press-anchored cache, buf500: 34,328
  main-axis typed AOIs in 2,608 trials, one clicked AOI per trial
  (substrate AllSERP v1.1.0, commit `ab657a63`, typed-map hash
  `2cb789eb8febd234`). One trial has no fixation before its cutoff, leaving
  34,317 rows in 2,607 trials.
- **Window:** fixations clipped at press − 500 ms. The cutoff is one instant
  per trial, so every candidate in a trial accumulates over the same window.
- **Point-in-AOI dwell:** each fixation assigned to one band by
  `assign_fixation_to_position` on the typed tops; durations summed.
- **Peripheral mass:** Σ duration × alpha over fixations not assigned to the
  band, under two kernels:
  - published Eq. 2 (`spec_eq2`; bare "PAI" per the 2026-08-31 kernel policy);
  - `boundary_cm`, a proposal and not the published method:
    alpha = 1 / (1 + E / 2°) on rect-boundary distance, at 24 px/° (E2 = 48 px).
- **Controls:**
  - gaze distance: duration-weighted mean vertical distance from the
    peripheral fixations to the band centre, no kernel;
  - size/time: band height plus the trial's total fixation time before the
    cutoff, which is what the flat Eq. 2 kernel reduces to on wide bands.
- **Estimator:** LOSO by participant (47 folds), StandardScaler + balanced
  logistic regression, the harness's own `loso_proba` / `paired`. Deltas are
  mean per-participant AUC differences with a bootstrap 95 % CI and a
  two-sided Wilcoxon p; MRR@10 is per-trial rank of the clicked AOI.

Duration × alpha accumulation is this repo's construction. The PAI paper
defines a per-fixation alpha only.

## Result

| model | pooled AUC | fold-mean AUC | MRR@10 |
|---|---|---|---|
| position | 0.7918 | 0.7987 | 0.4471 |
| dwell alone | 0.8751 | 0.8985 | 0.6625 |
| Eq. 2 peripheral mass alone | 0.6250 | 0.6664 | 0.4279 |
| boundary peripheral mass alone | 0.6451 | 0.6814 | 0.3988 |
| position + dwell (M2) | 0.8757 | 0.8830 | 0.5878 |
| position + soft mass (dwell + Eq. 2 peripheral) | 0.8021 | 0.8075 | 0.4534 |
| M2 + Eq. 2 peripheral | 0.8883 | 0.8910 | 0.5993 |
| M2 + boundary peripheral | 0.8846 | 0.8875 | 0.5967 |
| M2 + gaze distance | 0.8833 | 0.8898 | 0.6338 |
| M2 + size/time | 0.8991 | 0.9023 | 0.6501 |
| M2 + size/time + Eq. 2 peripheral | 0.9003 | 0.9036 | 0.6494 |
| M2 + gaze distance + boundary peripheral | 0.8957 | 0.8970 | 0.6433 |
| seven cursor features (M4-7) | 0.9348 | 0.9365 | 0.7773 |
| M2 + seven cursor features (M3) | 0.9440 | 0.9491 | 0.8054 |
| M3 + Eq. 2 peripheral | 0.9487 | 0.9510 | 0.8001 |
| M3 + boundary peripheral | 0.9495 | 0.9516 | 0.7934 |
| M3 + gaze distance | 0.9442 | 0.9495 | 0.8022 |
| M3 + gaze distance + boundary peripheral | 0.9495 | 0.9516 | 0.7935 |

| paired comparison | Δ fold AUC [95 % CI] | Wilcoxon p | Δ pooled AUC | Δ MRR@10 |
|---|---|---|---|---|
| M2 + Eq. 2 peripheral vs M2 | +0.0080 [+0.0061, +0.0100] | 4.5e-10 | +0.0125 | +0.0115 |
| M2 + size/time vs M2 | +0.0193 [+0.0141, +0.0241] | 9.5e-09 | +0.0234 | +0.0623 |
| Eq. 2 peripheral over M2 + size/time | +0.0013 [−0.0000, +0.0027] | 0.011 | +0.0012 | −0.0007 |
| M2 + boundary peripheral vs M2 | +0.0045 [+0.0021, +0.0069] | 4.1e-04 | +0.0089 | +0.0089 |
| M2 + gaze distance vs M2 | +0.0068 [+0.0039, +0.0095] | 1.6e-06 | +0.0076 | +0.0461 |
| boundary peripheral over M2 + gaze distance | +0.0072 [+0.0040, +0.0103] | 1.8e-05 | +0.0123 | +0.0095 |
| soft mass replacing dwell vs M2 | −0.0755 [−0.0855, −0.0658] | 1.4e-14 | −0.0737 | −0.1344 |
| Eq. 2 peripheral alone vs dwell alone | −0.2321 [−0.2469, −0.2164] | 1.4e-14 | −0.2501 | −0.2346 |
| M3 vs M4-7 (dwell + position over cursor) | +0.0126 [+0.0093, +0.0161] | 2.5e-11 | +0.0092 | +0.0281 |
| Eq. 2 peripheral over M3 | +0.0019 [+0.0007, +0.0030] | 1.1e-03 | +0.0047 | −0.0053 |
| boundary peripheral over M3 | +0.0025 [+0.0009, +0.0040] | 1.4e-04 | +0.0056 | −0.0120 |
| gaze distance over M3 | +0.0004 [+0.0001, +0.0008] | 4.7e-03 | +0.0002 | −0.0032 |
| boundary peripheral over M3 + gaze distance | +0.0021 [+0.0005, +0.0035] | 1.1e-03 | +0.0053 | −0.0087 |

## Reading

1. **The published kernel's increment is mostly band size and viewing time.**
   Eq. 2 peripheral mass adds +0.008 over position + dwell. Band height and
   total fixation time, with no kernel, add +0.019. On top of that control
   Eq. 2 adds +0.001 with a CI that reaches zero and no MRR gain. This is
   the flat-kernel finding (`engagement_state_census.md` §Read-this-first)
   expressed in click prediction.
2. **The boundary-distance kernel carries a small increment that plain gaze
   distance does not.** +0.007 over position + dwell + gaze distance, with a
   +0.010 MRR@10 gain.
3. **Over the cursor model the increment is within noise for ranking.** Both
   kernels add about +0.002 fold AUC over M3, and MRR@10 falls (−0.005 and
   −0.012). The August MRR gain does not hold here.
4. **Peripheral mass complements point-in-AOI dwell and cannot replace it.**
   Swapping dwell for soft mass costs 0.076 AUC and 0.134 MRR@10. The
   direction of the August finding stands.

## Limits

- **buf500 only.** The August note's stronger claim was that the increment
  grows when the committed approach is excised (pre-decision information,
  not leakage). That excision has no post-fix equivalent, so the leakage
  profile of the peripheral channel is untested on these rows. Fixations in
  the last approach before press − 500 ms are in the window.
- **Pixels per degree.** The boundary kernel ran at 24 px/°, the repo's
  earlier convention; `px_per_deg_rerun.md` derives 43 px/°. Not rerun at
  43 px/° here.
- **Layout.** Result bands are about 540 × 80 px. Nothing here speaks to
  compact, well-separated AOIs, where the published kernel was designed to
  work.
- **Gaze features on cursor-only rows.** Row selection and the seven cursor
  features use no gaze; dwell, peripheral mass and both controls do. The M3
  rows are therefore LAB-only models, not a deployable ranker.
