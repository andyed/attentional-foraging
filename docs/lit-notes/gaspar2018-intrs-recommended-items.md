# Gaspar, Kompan, Simko & Bielikova (IntRS@RecSys 2018): Gaze in Recommended-Item Interfaces

**Paper:** Analysis of User Behavior in Interfaces with Recommended Items: An Eye-tracking Study
**Authors:** Peter Gaspar, Michal Kompan, Jakub Simko, Maria Bielikova (Slovak University of Technology)
**Venue:** IntRS Workshop at RecSys 2018, Vancouver. CEUR-WS Vol-2225, paper 5. 5 pages.
**Open access:** https://ceur-ws.org/Vol-2225/paper5.pdf (read in full 2026-12-11)
**Role here:** F-pattern citing use, category *stated modelling assumption* (reclassified from "built into a model").

## Why this paper matters for our portfolio

It shows the F entering recommender-system bias modelling as a default assumption:
for vertical text lists one can "rather safely assume" F-ordered gaze sequences, with
position bias the main effect.

## Study design

Movie-choice task; items shown as titles or posters in a circular layout, chosen
specifically to remove the position ordering a list or grid imposes. Gaze sequences
compared between text and image presentations, random vs. preferred-genre content.

## Findings (own data)

- With posters, participants skipped more items and made larger transitions.
- With preferred-genre content, transitions were smaller.
- The study does not test the F; its circular layout was built to avoid list ordering.

## How it uses the F

Related work: Nielsen's F for text reading [16, 19], then the assumption that vertical
one-dimensional text lists produce F-ordered sequences driven by position bias.
The sentence that participants "did not follow the F-pattern" summarises Shrestha &
Lenz's image-heavy e-commerce study, **not** this paper's data. (Earlier note in
`f-pattern-paper/lit/citation-uses.md` flagged this as unclear; now resolved.)

## Which half of the F it rests on

Claim (1) mostly: position bias in examination order, which the attrition account
keeps. The F adds nothing that a position-bias examination model does not already say.

## What this paper is NOT

- Not a test of the F in lists.
- Not evidence that list users read lower items less.

## How to cite

As an example of the F stated as a safe default in recommender modelling. Do not cite
it as reporting F-violating data of its own.
