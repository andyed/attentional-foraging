# Cell snapshot (aoi-snapshot-v1)

Frozen cell source for the `typed_gapfill_cellsplit` flavour: one JSON per trial
(2,776 files, written 2026-05-24). `scripts/probe_cellsplit_features.py` reads it and
`scripts/export_aois_by_trial_id.py --attribution typed_gapfill_cellsplit` joins its cells
to the current gap-fill parent boxes.

It has no public producer. It is a snapshot, aligned to the parent carousel box and not
verified card by card; see the cell-layer limits in `docs/releases/allserp-v1.1.1.md`.

Content hash `3b00bdce9524c71a`: first 16 hex characters of a SHA-256 over the sorted
`p*.json` files, feeding each file's name then its bytes (the method used for the typed maps).

With this directory present, `scripts/build_aois.py --all --flavor typed_gapfill_cellsplit`
reproduces the released CSV, sha256
`fbc1ff3499dd5f0f043013966204c7753bf87287da8b9c65773c154840184e26`.
Without it the export now raises instead of writing a file with no cells.

Derived data, CC-BY-4.0, from the AdSERP corpus (Latifzadeh, Gwizdka & Leiva, SIGIR 2025).
