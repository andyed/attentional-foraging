# Fraccaro et al. (BMC Med Inform Decis Mak 2018): Lab Results in Patient Portals

**Paper:** Presentation of laboratory test results in patient portals: influence of interface design on risk interpretation and visual search behaviour
**Authors:** Paolo Fraccaro, Markel Vigo, Panagiotis Balatsoukas, Sabine N. van der Veer, Lamiece Hassan, Richard Williams, Grahame Wood, Smeeta Sinha, Iain Buchan, Niels Peek
**Venue:** BMC Medical Informatics and Decision Making 18:11 (2018)
**DOI:** 10.1186/s12911-018-0589-7 (open access; read in full 2026-12-11)
**Role here:** F-pattern citing use, category *design advice*. Clinical stakes.

## Why this paper matters for our portfolio

It is the clearest case of the F's second claim (attention per item declines down
the page) turning into advice for a safety-relevant interface, and the advice is
drawn from the 2006 web article, not from the paper's own eye-tracking data.

## Study design

20 kidney-transplant patients, PatientView portal, three presentations × three risk
scenarios (28 lab tests each). 17-inch screen with an embedded eye tracker. Three
large AoIs per presentation (latest results summary, single-test graph, comparison
graphs), grouped because tile-level AoIs were too small for tracker precision.
Outcomes: risk-interpretation accuracy, fixation counts, dwell, search efficiency.

## Findings (own data)

- 65% of participants underestimated the need for action at least once.
- Gaze went mostly to the latest-results summary AoI (median 13 fixations vs. 3 and 0).
- Participants who judged risk correctly searched more efficiently.
- No analysis of fixation position within the page or within AoIs.

## How it uses the F

Discussion section: relevant information should go near the top-left because
attention "decreases from left to right and from the top to the bottom" of the
screen, following an F-shaped reading pattern [Nielsen 2006].

## Which half of the F it rests on

Both, unseparated. "Put critical results where most people will reach them" follows
from attrition and is supported. "Attention decreases toward the bottom", read as
patients reading lower items less carefully, is the claim the AdSERP width result
contradicts (on SERPs). The paper's own gaze data could have tested position and
did not: AoIs were content groups, not positions.

## What this paper is NOT

- Not evidence for the F: its eye tracking never measured position effects.
- Not a SERP or list study: dashboards of tiles and graphs.

## How to cite

As an example of operative design advice derived from the F in a clinical setting.
Quote the discussion recommendation; do not imply their data supported it.

## Open questions for our work

- Does the attrition-not-width split hold on tile dashboards, where "reaching" an item
  does not require scrolling? Dashboard reading-order work (arXiv 2608.06845) is the
  nearest test.
