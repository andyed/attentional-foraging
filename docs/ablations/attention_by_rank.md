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

## Forward scan only (added 2026-12-11)

A result's first visit counts as forward when it is entered below every result
entered so far in the trial (positions beyond 7 also move that frontier).
2,756 trials.

| slot | reached by forward scan | first visited at all | first visited late (after something below) | fixations, mean (median) | dwell ms (median) | fixation ms | breadth, first 3 (°) | looks with ≥ 3 fixations |
|---|---|---|---|---|---|---|---|---|
| 0 | 86.8 % | 97.9 % | 11.0 % | 5.08 (3) | 540 | 181 | 4.16 | 58 % |
| 1 | 76.3 % | 91.6 % | 15.3 % | 2.94 (2) | 402 | 207 | 1.75 | 38 % |
| 2 | 71.1 % | 85.5 % | 14.4 % | 3.06 (2) | 448 | 221 | 1.49 | 37 % |
| 3 | 64.6 % | 76.5 % | 11.9 % | 2.91 (2) | 435 | 222 | 1.32 | 37 % |
| 4 | 58.9 % | 66.7 % | 7.8 % | 2.95 (2) | 461 | 227 | 1.38 | 36 % |
| 5 | 46.7 % | 54.5 % | 7.8 % | 2.60 (2) | 434 | 221 | 1.23 | 32 % |
| 6 | 38.6 % | 46.1 % | 7.4 % | 2.65 (2) | 433 | 223 | 1.16 | 33 % |
| 7 | 34.1 % | 40.1 % | 6.0 % | 2.34 (2) | 394 | 221 | 1.27 | 28 % |

Within participant, slots 1–7 (participant fixed effects, clustered 95 % CI),
per slot: dwell −0.2 % [−1.6, +1.3]; fixations −1.8 % [−2.8, −0.9]; fixation
duration +1.7 % [+0.8, +2.5]; breadth of the first 3 fixations −0.09° [−0.13,
−0.05] (n = 3,812 looks with ≥ 3 fixations, about a third).

Reading: in the forward scan, each newly reached result from slot 1 down gets
one look of about 0.4–0.46 s, and its length does not change with rank. What
changes is whether the forward scan gets there (76 % → 34 %). Slot 0 differs:
it holds the arrival and, in 77 % of trials, the ad block. The rank decline in
the all-gaze measures comes from returns, which go mostly to the top results.
Forward-only is a filter on the scan, not a full account of attention: returns
are most of the fixations on the top slots and most of what an F heatmap shows.

### Where the first look lands (organic results only; `first_look_detail()`, gated run 2026-12-13)

Forward first visits to organic boxes (box 13.6° wide at 65 cm). Fixation
position inside the box:

| slot | looks | box height px | x from box left, median [IQR] (°) | y from box top, median px | fixations in top 25 px | rightmost x reached, median (°) |
|---|---|---|---|---|---|---|
| 1 | 1,243 | 152 | 3.2 [1.9, 6.6] | 49 | 25 % | 4.9 |
| 3 | 1,456 | 134 | 2.9 [1.8, 5.7] | 48 | 25 % | 3.5 |
| 5 | 1,189 | 131 | 2.6 [1.7, 4.7] | 48 | 26 % | 3.0 |
| 7 | 845 | 118 | 2.6 [1.7, 4.3] | 47 | 26 % | 2.8 |

So "the same first look" holds for time and fixation count only. The look sits
in the left fifth of the result at every rank, and how far right it gets
shrinks from about 5° to about 3°. It is a glance at the start of the result's
lines, not a read of them, at every rank.

### Narrowing within a trial, and the move to the next result (2026-12-13)

[LAB, AdSERP, typed_gapfill containment; forward first looks at organic results,
clicked result and slot 0 excluded; outcome and predictors demeaned by trial,
participant-clustered 95% CI.]

Correction: the 2026-12-12 within-trial figures (reach −0.89°, fixations +13%,
dwell +21% per result already entered) controlled for slot. Within a trial, results
already entered and slot correlate at r = 0.96, so that coefficient measured only
the skip contrast (slot minus results entered), not the effect of entering more
results. Without slot dummies:

| per result already entered | estimate [95% CI] |
|---|---|
| rightmost reach | −0.30° [−0.41, −0.19] |
| fixations | −1.3% [−3.1, +0.4] |
| dwell | +0.3% [−2.0, +2.5] |
| mean fixation duration | +1.6% [+0.6, +2.6] |

Later looks get narrower; their length does not change.

Transition test (Andy's hypothesis: a narrower look makes the saccade to the next
result easier). 2,675 cases where a forward first look is followed directly by one at
the next rank (1,460 trials):

| within trial | estimate [95% CI] |
|---|---|
| exit x in box, per result entered | −0.21° [−0.32, −0.09] |
| exit saccade size, per result entered (given box spacing) | −0.28° [−0.37, −0.19] |
| time to next look, per result entered (given spacing, vertical distance) | −25 ms [−45, −6] |
| next look's landing x, per degree of exit x | +0.30 [+0.22, +0.38] |
| time to next look, per degree of exit x (given spacing, vertical distance) | +8 ms [−3, +18] |

Medians: exit 2.4° from the box's left edge, exit saccade 3.3°, time to next look
335 ms (20% under 100 ms, so the gap usually holds fixations outside any box).
Geometry supports the hypothesis: narrower looks end further left and the next look
starts where the last ended. The hand-off also gets faster, but exit position does
not measurably carry that speed-up, and a 0.3° shorter saccade saves about 1 ms of
movement. For consecutive results, entry order and page depth cannot be separated.

