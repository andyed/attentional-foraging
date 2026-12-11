# Orientation on AdSERP: fixation 1 and the arrival path

**Generated:** 2026-12-11. Producer `scripts/orientation_arrival.py`, output
`scripts/output/orientation_arrival/summary.json`, Key Claims in NB39
(`notebooks-v2/39_orientation_arrival.ipynb`). Regime `[LAB, AdSERP, typed_gapfill]`.

## Why

NB06 (verified 2026-04-12) reported that 90.7 % of trials land the first
fixation on result 0 after a median 194 ms, and called orientation "nearly a
no-op". The gate in this producer reproduces those numbers exactly (2,773
trials, 194 ms, 2,516 on position 0) with NB06's method, which:

- used ten equal bands from y = 200 to doc_h − 400 (`result_bands`) in place of
  the result boxes;
- clamped fixation Y to the screen and added the scroll offset, though FPOGY is
  already page space;
- counted the page header, ads and widgets as results.

NB06 K1–K10 and K19 are retired in favour of NB39. NB06 K13–K17 (per-result
evaluation) use the same bands and have not been re-derived.

## Method

Fixations are placed in typed_gapfill boxes by X+Y containment (smallest box
wins). Groups: organic; ad (`native_ad`, `dd_top`); right-rail ad (`dd_right`);
widget (image pack, PAA, places, other); page header (`chrome`); page top with no
box (above the first main box); between boxes. Page appearance is the evtrack
`load` event (else `pageshow`; all 2,763 trials have one).

## Findings

| | value |
|---|---|
| fixation 1 begins at page appearance | 94.6 % of trials; duration median 226 ms |
| fixation 1 position | median x 571, y 173 px; 39.7 % within 60 px of the screen's centre x |
| fixation 1 lands on | page top, no box 43.0 %; ad 36.7 %; organic 12.4 %; widget 3.7 % |
| median x, fixations 1 → 5 | 571 → 506 → 428 → 322 → 286 (title column starts near 280) |
| fixation 2 lands on | ad 54.9 %, page top 18.8 %, organic 14.6 % |
| load → first main-column box | fixation 1 (median), 87 ms |
| load → first organic result | fixation 12 (median), 2.92 s [0.79, 6.58]; 116 trials never |

## Reading

The eye is already fixating when the SERP appears, near the top of the screen
and often near its horizontal centre, where it was before the page loaded.
Over about four fixations it moves left to the title column, mostly across the
block at the top of the page, which on AdSERP is usually an ad block
(`docs/ablations/survey_above_fold.md`). A box in the main column is reached at
once; organic results come about three seconds later.

This is a description of where fixations land, not of saccade direction. The
2026-06-03 retraction (survey "verticality" was a coordinate artifact) stands.

## Open

- What was on screen immediately before the SERP (query screen, start button)
  and where; this decides whether fixation 1's centre bias is a carry-over.
- Whether the arrival path replicates on the AI-Overview corpus (needs Sara
  Allawati's agreement and the RMIT permissions; no AO number in this tree).
- Pre-appearance gaze: 5.4 % of trials start fixation 1 after page appearance.
