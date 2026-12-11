#!/usr/bin/env python3
"""Build and execute 39_orientation_arrival.ipynb, then copy its printed Key Claims
table into the notebook's Key Claims cell. Rerun after the producer changes.

    .venv/bin/python notebooks-v2/build_key_claims_notebook_39.py
"""
from datetime import date
from pathlib import Path

import nbformat as nbf
from nbclient import NotebookClient

HERE = Path(__file__).resolve().parent
NB = HERE / '39_orientation_arrival.ipynb'

import sys  # noqa: E402
sys.path.insert(0, str(HERE))
import key_claims_39 as kc  # noqa: E402

INTRO = """# 39 — Orientation: where gaze is when the SERP appears, and how it arrives

**Question.** Where is the eye when the results page appears, what does it land
on first, and how long until it reaches an organic result?

**Regime:** `[LAB, AdSERP, typed_gapfill]`; the gate row is
`[LAB, AdSERP, absolute-band, legacy pre-2026-05-01]`.

**This is a reader notebook.** `scripts/orientation_arrival.py` produces the
numbers; this notebook asserts the summary's SHA256 and prints the Key Claims
from it. Note: `docs/ablations/orientation_arrival.md`.

**Supersedes NB06 K1–K10** (orientation block, verified 2026-04-12). NB06 put
fixations into ten equal bands from y = 200 and added the scroll offset to
page-space Y; its "90.7 % land on result 0 in 194 ms" is reproduced exactly by
the gate (K2) and is a property of those bands.
"""


def main():
    digest = kc.sha()
    nb = nbf.v4.new_notebook()
    nb.cells = [
        nbf.v4.new_markdown_cell(INTRO),
        nbf.v4.new_markdown_cell('## Key Claims (authoritative for paper writers)\n\n(filled by the builder)'),
        nbf.v4.new_code_cell(
            'import sys\nfrom pathlib import Path\nsys.path.insert(0, str(Path(".").resolve()))\n'
            'import key_claims_39 as kc\n'
            f'EXPECTED = "{digest}"\n'
            'assert kc.sha() == EXPECTED, "orientation_arrival summary changed since build; '
            'rerun build_key_claims_notebook_39.py"\nprint("input matches its build-time SHA256")'),
        nbf.v4.new_markdown_cell('## The Key Claims table, printed from the producer\n\n'
                                 'The markdown block above is a copy of this cell\'s output.'),
        nbf.v4.new_code_cell('print(kc.render(kc.rows(kc.load())))'),
    ]
    NotebookClient(nb, timeout=600, kernel_name='python3', resources={'metadata': {'path': str(HERE)}}).execute()
    table = ''.join(o.get('text', '') for o in nb.cells[4].outputs).strip()
    assert table.startswith('| ID |'), table[:200]
    nb.cells[1].source = (
        '## Key Claims (authoritative for paper writers)\n\n'
        f'*Last verified against executed notebook output: {date.today().isoformat()}.*\n'
        '*Regime `[LAB, AdSERP, typed_gapfill]`. Copied from the executed output of the last cell '
        'by `notebooks-v2/build_key_claims_notebook_39.py`; values are never hand-typed. '
        f'Input `scripts/output/orientation_arrival/summary.json` SHA256 `{digest[:16]}…`.*\n\n'
        '### Orientation, post-cascade\n\n' + table + '\n\n'
        '> **Orientation is not a no-op, and it is not a landing on result 0.** The first fixation is '
        'already under way when the page appears, usually near the top of the screen and often near its '
        'horizontal centre (K3, K4). Over the next four fixations gaze moves left to where result titles '
        'start, mostly through the block at the top of the page, which on AdSERP is usually ads (K5–K7). '
        'A main-column box is reached almost at once (K8); the first organic result takes a median of '
        'about three seconds (K9).')
    nbf.write(nb, NB)
    print(f'wrote {NB.name}')


if __name__ == '__main__':
    main()
