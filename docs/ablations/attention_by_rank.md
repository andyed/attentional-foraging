# Attention by rank: several measures, and what predicts the decline

**Generated:** 2026-12-11. Producer `scripts/attention_by_rank.py`, output
`scripts/output/attention_by_rank/summary.json` (row table `slot_rows.csv`,
not committed). Regime `[LAB, AdSERP, typed_gapfill]`; gate `[LAB, AdSERP, typed]`
(reproduces f_width_per_participant full-window reach and fixations per
reaching trial exactly).

22,025 (trial, slot 0–7) rows, 2,756 trials, 47 participants. Fixations placed
by X+Y containment in typed_gapfill boxes; fixation 1 dropped (under way before
the page appears, NB39 K3). Fold = box top < 1024 px (project convention).

## Measures by slot

| slot | looked | fixations (median) | dwell ms | visits | first-pass fix | revisit share | first look (s) | mean fix ms | breadth, first 3 (°) | ad share | visible at load |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 97.9 % | 14 | 2,679 | 4.9 | 3 | 0.63 | 0.24 | 196 | 4.37 | 77 % | 100 % |
| 1 | 91.6 % | 8 | 1,700 | 4.3 | 2 | 0.60 | 2.83 | 209 | 2.34 | 33 % | 100 % |
| 2 | 85.5 % | 6 | 1,330 | 3.5 | 2 | 0.52 | 5.58 | 217 | 2.02 | 23 % | 97 % |
| 3 | 76.5 % | 5 | 1,218 | 3.2 | 2 | 0.47 | 7.78 | 220 | 1.78 | 11 % | 87 % |
| 4 | 66.7 % | 5 | 1,163 | 2.9 | 2 | 0.46 | 9.56 | 221 | 1.74 | 0 % | 61 % |
| 5 | 54.6 % | 4 | 923 | 2.6 | 2 | 0.39 | 11.61 | 220 | 1.57 | 0 % | 30 % |
| 6 | 46.2 % | 4 | 819 | 2.3 | 2 | 0.35 | 13.57 | 215 | 1.34 | 1 % | 8 % |
| 7 | 40.2 % | 3 | 661 | 2.1 | 1 | 0.32 | 14.19 | 221 | 1.40 | 2 % | 1 % |

Visits, first-pass and revisit share are means or medians as labelled in the
summary; fixation measures are given looked.

## What absorbs the rank effect

Nested OLS, participant fixed effects, participant-clustered 95 % CIs. Slot
coefficient per slot (log outcomes: log change; looked: probability).

| step added | log fixations | visits | looked | breadth, first 3 (°) |
|---|---|---|---|---|
| rank only | −0.202 [−0.225, −0.179] | −0.48 | −0.088 | −0.26 |
| + layout (element type, box height) | −0.175 | −0.50 | −0.089 | −0.27 |
| + depth (box top, visible at load) | −0.138 | −0.35 | −0.056 | −0.12 |
| + choice (clicked, above the click) | −0.089 | −0.25 | −0.035 | −0.11 |
| + SERP composition | −0.049 [−0.084, −0.014] | −0.21 | −0.023 | −0.09 [−0.19, +0.02] |
| + difficulty, trial length | −0.050 | −0.21 | −0.021 [−0.030, −0.011] | −0.08 |
| + entry order and time (post hoc) | +0.011 [−0.021, +0.042] | −0.04 | — | +0.21 |

Full-model terms (log fixations, before the post-hoc step): clicked +1.14
(×3.1); above the click +0.25; box height +0.65 per log px; box top −0.078 per
100 px; ads above +0.064 and widgets above +0.233 per box; right-rail ads on
the page −0.15; ads on the page −0.019 each; ad-topped page, knowledge panel,
difficulty ≈ 0; trial length +0.75.

## Reading

- **The first look is about the same size at every rank.** First-pass fixations
  are 2–3 at slots 0–6 and flat once layout is in the model. Mean fixation
  duration is flat (196–221 ms). What falls is the number of returns: visits
  4.9 → 2.1, revisit share 0.63 → 0.32.
- **About three quarters of the per-slot fall in fixations is accounted for**
  by box size, depth on the page, the click, and what sits above the slot. The
  remainder (−5 % per slot) disappears once entry order and entry time are
  known: results entered later get fewer returns. That step is descriptive,
  not a cause; entry time is itself downstream of rank.
- **Composition:** at a given slot and depth, each ad or widget above it raises
  attention to it. Attention follows the slot's place among results more than
  its display index. Right-rail ads lower attention to every main-column slot.
- **Reading width** (breadth of the first 3 fixations) falls with depth on the
  page, not with rank: the slot term is not distinguishable from zero once box
  top and visibility at load are in.
- **Slot 0** is an ad in 77 % of trials, which inflates its numbers; the
  element-type terms take some of that, but the top slot is not a clean
  organic rank-1.

## Caveats

- Slot and box top correlate at 0.91; their separate terms rest on variation
  in box heights and ads, and should be read as a pair.
- Looked is a linear probability model.
- One task (forced-choice product search), one lab.
