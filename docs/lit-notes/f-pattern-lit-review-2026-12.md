# The F-pattern in 2026: who has challenged it, and who still uses it

*Compiled 2026-12-11. Prompted by A. Duchowski's suggestion to take the F-pattern
explainer to an academic venue. Companion notes: `nielsen2017-f-pattern-update.md`,
`lorigo2008-eye-tracking-online-search.md`, `abualsaud2019-query-to-first-action.md`.
Every academic source below was checked against its abstract (OpenAlex /
Semantic Scholar) or full text; practitioner sources are labelled as such.*

## Short answer

1. **No one has debunked it in the sense the explainer does.** Challenges exist on
   three fronts: scope (the F does not hold on grids, images, carousels and
   modern SERP layouts), status (the F is one pattern among several, and a
   fallback), and aggregation (individual scanpaths do not look like the
   aggregate). None takes the F apart over time or separates "fewer people
   got there" from "people read less there". The closest prior art for that
   split is Abualsaud & Smucker (CIKM 2019) and Cutrell & Guan (CHI 2007).
2. **Academia still treats it as a finding.** Semantic Scholar indexes 270
   citations of Nielsen's 2006 Alertbox, 5–12 a year every year since 2020
   (2020: 11, 2021: 12, 2022: 6, 2023: 9, 2024: 7, 2025: 5, 2026: 8). The
   citing sentences overwhelmingly state the F as established fact. The index
   undercounts a non-peer-reviewed web article, so these are lower bounds.
3. **SIGIR in particular is using it right now.** Three SIGIR papers in 2025–26
   use the F-pattern or golden triangle as their reference frame (below), one
   of them concluding the golden triangle "remains valid".

## The origin and its own retreat

- **Nielsen (2006), NN/g Alertbox.** Aggregate heatmaps from 232 users; the F
  as the dominant reading pattern. A practitioner article, not peer reviewed,
  yet the most-cited source for the claim.
- **Pernice (2017, revised 2024), NN/g.** The F is the default *only* with
  unformatted text, an efficiency-seeking user and low commitment; five other
  patterns (layer-cake, spotted, marking, bypassing, commitment). Frames
  F-scanning as a failure mode and users as "globally rational". Still asserts
  the pattern itself is unchanged since 2006. Does not discuss SERPs or what
  heatmaps discard. See `nielsen2017-f-pattern-update.md`.

The originators narrowed the claim; the citing literature did not follow.

## Challenges, by kind

### Scope: it fails outside text lists

- **Xie et al., SIGIR 2017**, *Investigating Examination Behavior of Image
  Search Users* (10.1145/3077136.3080799). On grid image SERPs, "instead of the
  traditional 'Golden Triangle'... we observe a middle-position bias."
- **Kang, de Rijke & Oosterhuis, SIGIR 2026**, *Following the Eye-Tracking
  Evidence: Established Web-Search Assumptions Fail in Carousel Interfaces*
  (10.1145/3805712.3809657). On RecGaze: the F holds only for vertical
  examination, not horizontal swiping; conditioned on a click, an L-pattern.
  Note the framing: the F is the *established assumption* being tested for
  transfer, not itself questioned for web search.
- **Mediative (2014)**, Google SERP eye-tracking, 53 participants, 43 tasks
  (industry report; we have only secondary write-ups, e.g. Search Engine Land,
  "the downfall of the golden triangle"). With ads, maps and knowledge panels
  the golden triangle "has all but disappeared"; scanning is more vertical and
  query-dependent. Secondary analyses note it persists on all-text SERPs.
- **Sultanum & Setlur, IEEE VIS 2026** (arXiv 2608.06845), *Not Always
  Top-Left*. Dashboard reading order depends on layout, saliency and semantics,
  not a fixed top-left start. Mixed-methods, not eye tracking.

### Status: one strategy among several

- **Dumais, Buscher & Cutrell, IIiX 2010** (10.1145/1840784.1840812).
  Clustering finds groups of searchers who differ in how exhaustively they
  examine results and where they look (organics vs ads). An aggregate pattern
  is a mixture.
- **Lorigo et al., JASIST 2008.** About two thirds of SERP scanpaths are
  non-linear (see `lorigo2008-eye-tracking-online-search.md`).
- **Namoun, HCII 2018** (10.1007/978-3-319-91803-7_20), n = 16. Notes the
  F-claim "is yet to be investigated carefully"; participants "did not strictly
  follow the F-shaped scanning pattern" on column or grid layouts.
- **Buscher, Cutrell & Morris, CHI 2009** (10.1145/1518701.1518705). Attention
  on web pages depends on task and demographics; models element-level
  salience rather than a page-level shape.

### Aggregation: the heatmap is the artifact

- **EyeQuant (vendor blog, undated)**, *Does the Famous F-shape Pattern Really
  Exist?* 157,498 scan-phase fixations on 99 websites: bias toward the centre,
  slightly left, and no individual heatmap that resembled an F. Industry
  analysis, first ~15 s only; not peer reviewed.
- **Duchowski et al., ETRA 2012** (10.1145/2168556.2168657), real-time
  aggregate heatmaps. Cited in the explainer for the point that heatmaps
  discard temporal order; not re-read for this note. A methodological point,
  not an F-specific test.

### Rank decline: the closest to our argument

- **Cutrell & Guan, CHI 2007** (10.1145/1240624.1240690), Figure 3: time for
  gaze to arrive rises with rank while fixation time per result falls, pooled
  over all pages visited. Figure 5: on second and later visits, gaze shifts
  toward lower-ranked results. They do not separate arrival from dwell.
- **Abualsaud & Smucker, CIKM 2019** (10.1145/3357384.3358041). Once the
  correct result has been seen for at least 1 s, P(click) is 0.7–1.0 at every
  rank 1–10: the rank effect lives in P(seen), not in how a seen result is
  judged. This is the strongest published support for the survival reading.
  It is not framed as an F-pattern critique.

## Who still uses it, and how

From the 2020–26 citing sentences of Nielsen (2006) (Semantic Scholar contexts):

- **Stated as fact for design.** Cartography (*Cartographic Journal* 2020,
  209 citations: scrolling "may result in skimming, producing an F-pattern"),
  political-science slide design (*PS* 2020), hospitality search behaviour
  (2022), volcanic bulletins (2026), food-delivery UI (2026).
- **As a prior in ranking and recommendation.** RecSys 2022 and follow-ups
  ("dominant browsing pattern looks like the letter F or a 'golden triangle'"),
  news-homepage layout at EMNLP 2025 (top-left placement as importance).
- **As an input to AI systems.** An arXiv 2026 autonomous web-navigation
  agent grounds its browsing theory in the F; a 2025 LLM writing-workflow
  paper designs block order "to address the F-shaped pattern". The claim is
  now being written into machines, not only into page layouts.
- **In IR eye-tracking itself.**
  - de León-Martínez et al., SIGIR 2025 (RecGaze, 10.1145/3726302.3730301):
    first carousel gaze analysis "reveals a golden triangle or F-pattern".
  - Kang et al., SIGIR 2026 (above): tests the F's transfer to carousels.
  - **Al Lawati, McKay, Sanderson, Thomas & Trippas, SIGIR 2026**
    (10.1145/3805712.3809530), *Are AI Overviews Changing Search Behavior?*:
    "the 'golden triangle' remains valid, where the top-left section of the
    search page attracts the most attention." This is the AI-Overview corpus
    we already replicate against (`docs/methodology/adserp-vs-ao-corpus-differences.md`);
    Sara Allawati is a data collaborator. Any critique has to be framed with
    that in mind.

Practitioner use is everywhere and largely uncritical (UX Magazine, Smashing,
agency blogs; several 2025 posts claim "recent studies confirm" without naming
one).

## What is open for us

No paper found does any of:

1. decompose the F over time (survey vs evaluate phases);
2. show that per-result reading width is constant with depth while
   attendance falls (reach vs read, in visual angle);
3. show that the hot top of the F is mostly return traffic.

(1) and (3) are new. (2) has a predecessor in Abualsaud & Smucker's
P(click | seen) and a visual ancestor in Cutrell & Guan's Figure 3; a SIGIR
short would cite both as the thread it extends. Given that SIGIR 2025–26
papers use the golden triangle / F as an accepted examination prior, SIGIR is
the venue where the correction matters most.

## Not yet checked

- Granka, Joachims & Gay, SIGIR 2004 and Joachims et al. 2005/2007 (position
  bias; the golden-triangle precursors).
- Shrestha & Lenz (2007) and Shrestha et al. (Wichita State usability
  newsletter) — cited as F-pattern *support*; not located in the indices.
- Mediative's original 2014 report (we have only coverage).
- Scott & Hand, *Computers in Human Behavior* 2016 (Facebook viewing strategy;
  abstract unavailable).
- Mobile SERP eye tracking (Kim et al.; Lagun et al.).

## Sources

- Nielsen 2006: https://www.nngroup.com/articles/f-shaped-pattern-reading-web-content-discovered/
- Pernice 2017/2024: https://www.nngroup.com/articles/f-shaped-pattern-reading-web-content/
- Kang et al. 2026: https://arxiv.org/abs/2604.21019
- RecGaze 2025: https://arxiv.org/abs/2504.20792
- EyeQuant: https://www.eyequant.com/resources/eye-tracking-studies-does-the-famous-f-shape-pattern-really-exist
- Mediative 2014 coverage: https://searchengineland.com/new-google-eye-tracking-study-shows-downfall-golden-triangle-205274
- Dumais et al. 2010: https://www.microsoft.com/en-us/research/publication/individual-differences-in-gaze-patterns-for-web-search/
- Citation counts and contexts: Semantic Scholar paper b50c385d3fb9dd1d1d5e63d3d218da37dbf56b57, pulled 2026-12-11.

## Per-paper notes on citing uses (added 2026-12-11)

How recent papers use the F, one note each, read in full:
`welsh2025-newshomepages.md` (labels), `jiang2025-deepnews-workflow.md` (LLM system),
`mostafa2026-runagent-superbrowser.md` (agent, citation drift),
`fraccaro2018-patient-portal-lab-results.md` (clinical advice),
`gaspar2018-intrs-recommended-items.md` (stated assumption),
`usman2018-hospital-website-template.md`, `zheng2026-meituan-ui-coupons.md`,
`sherburn2026-volcanic-bulletins.md`, `pole2020-slideware-design.md`.
Counts and the harm argument: `~/Documents/dev/f-pattern-paper/lit/citation-uses.md`.
