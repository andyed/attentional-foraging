# Welsh, Kaz, Vu, Zhou & Spangher (EMNLP 2025): News Homepage Layouts as Prioritisation Labels

**Paper (arXiv, read):** NewsHomepages: Homepage Layouts Capture Information Prioritization Decisions (arXiv 2501.00004, 2024)
**Paper (EMNLP 2025):** Spatial Layouts in News Homepages Capture Human Preferences, DOI 10.18653/v1/2025.emnlp-main.1695 [CHECK: same content as the arXiv version; only the arXiv text was read]
**Authors:** Ben Welsh, Arda Kaz, Michael Vu, Naitian Zhou, Alexander Spangher
**Role here:** F-pattern citing use, category *built into labels*. Lead example for the paper.

## Why this paper matters for our portfolio

The F (via Nielsen & Pernice 2009 and Nielsen 2006) becomes a training label. Reading
patterns are used to say which homepage positions are "more favorable", and a
classifier is trained to predict those pairwise preferences from article text.

## Study design

Over 3,000 homepages, collected twice daily over three years, articles extracted with bounding boxes. Three pairwise
preference labels: size-based (more area wins), position-based ("higher up or more
to the left, based on common reading patterns"), and combined. A DistilBERT pair
classifier learns each label per outlet; learned preferences are then used to compare
outlets and to rank city-council policies by newsworthiness.

## How it uses the F

The position label equates layout position with editorial priority on the grounds that
readers attend more to the top and left. No human annotation validates the label.

## Which half of the F it rests on

Mostly claim (1): editors put stories where more readers will reach them, and the
label models the editor, not the reader. "More to the left" is the part with weakest
support; nothing in the attrition account says left-column readers read more of an item.
The harm is modest here because the label is about editorial intent.

## What this paper is NOT

- Not a reader-attention study; no gaze or click data.
- Not a claim that lower stories are read less carefully.

## How to cite

As the clearest case of the F used as ground truth for a learned model. Frame it fairly:
the label targets editorial decisions, and the attrition half of the F is enough for that.
