"""Within-carousel click composition for the dd_top cell split.

The descriptive the cell split unlocks: of the clicks that land inside a
dd_top top-ads carousel, how do they distribute across the carousel's cells
(leftmost = index 0)? Block-level attribution cannot answer this — it sees
one dd_top AOI. This isolates within-surface position bias with NO organic-
rank confound (restricted to clicks on the carousel) and NO variable-length
confound (the headline panel fixes the modal 4-cell carousel).

Source of cells: the shipped cell-aware flavor
  scripts/output/adserp_aois_by_trial_id_typed_gapfill_cellsplit.csv
Source of clicks: data_loader.load_mouse_events (final click per trial).

Outputs (cite-able):
  scripts/output/cellsplit_click_composition/summary.json
  scripts/output/cellsplit_click_composition/by_cell_index.csv      (modal 4-cell)
  scripts/output/cellsplit_click_composition/by_norm_position.csv   (all carousels)

Regime tag: [LAB, AdSERP, typed_gapfill_cellsplit]
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "notebooks-v2"))
from data_loader import load_mouse_events  # noqa: E402
from allserp_coordinates import Coordinates, sha256

CSV = ROOT / "scripts/output/adserp_aois_by_trial_id_typed_gapfill_cellsplit.csv"
OUT = ROOT / "scripts/output/cellsplit_click_composition"
OUT.mkdir(parents=True, exist_ok=True)


def load_cells_by_trial() -> dict:
    """trial_id -> list of dd_top_cell rows (cell_index, n_cells, bbox)."""
    by_trial: dict = defaultdict(list)
    with open(CSV) as f:
        for r in csv.DictReader(f):
            if r["etype"] != "dd_top_cell":
                continue
            by_trial[r["trial_id"]].append({
                "cell_index": int(r["cell_index"]),
                "n_cells": int(r["n_cells"]),
                "x0": float(r["left_x"]), "x1": float(r["right_x"]),
                "y0": float(r["top_y"]), "y1": float(r["bottom_y"]),
            })
    return by_trial


def final_click(trial_id: str, coordinates):
    md = load_mouse_events(trial_id)
    if not md:
        return None
    _events, _scrolls, clicks = md
    if not clicks:
        return None
    c = clicks[-1]
    if len(c) < 3:
        return None
    return coordinates.point(float(c[1]), float(c[2]), trial_id)


def measure(coordinates):
    cells_by_trial = load_cells_by_trial()
    n_carousels = len(cells_by_trial)

    n_with_click = 0
    n_click_on_carousel = 0
    idx_counts_modal4 = Counter()          # cell_index -> clicks (4-cell carousels)
    norm_bins = Counter()                  # 5 bins of normalized position
    n_modal4_clicks = 0

    for tid, cells in cells_by_trial.items():
        click = final_click(tid, coordinates)
        if click is None:
            continue
        n_with_click += 1
        cx, cy = click
        hit = next((c for c in cells
                    if c["x0"] <= cx <= c["x1"] and c["y0"] <= cy <= c["y1"]), None)
        if hit is None:
            continue
        n_click_on_carousel += 1
        n = hit["n_cells"]
        i = hit["cell_index"]
        if n == 4:
            idx_counts_modal4[i] += 1
            n_modal4_clicks += 1
        # normalized position 0..1 -> 5 bins (works across variable n_cells)
        npos = i / (n - 1) if n > 1 else 0.0
        norm_bins[min(4, int(npos * 5))] += 1

    summary = {
        "flavor": "typed_gapfill_cellsplit",
        "n_carousels": n_carousels,
        "n_carousels_with_click": n_with_click,
        "n_clicks_on_carousel": n_click_on_carousel,
        "carousel_click_rate": round(n_click_on_carousel / max(n_with_click, 1), 4),
        "modal4": {
            "n_clicks": n_modal4_clicks,
            "by_cell_index_pct": {
                str(i): round(100 * idx_counts_modal4[i] / max(n_modal4_clicks, 1), 1)
                for i in range(4)
            },
            "by_cell_index_count": {str(i): idx_counts_modal4[i] for i in range(4)},
        },
        "leftmost_share_modal4": round(
            100 * idx_counts_modal4[0] / max(n_modal4_clicks, 1), 1),
        "note": ("clicks restricted to those landing inside a dd_top cell bbox; "
                 "modal panel fixes 4-cell carousels (61.9% of carousels) to "
                 "remove the variable-length confound"),
    }

    return summary, idx_counts_modal4, norm_bins


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--space", choices=("screenshot", "document"), default="screenshot")
    ap.add_argument("--geometry", type=Path, default=ROOT / "scripts/output/allserp_coordinates/geometry.json")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--baseline", type=Path, default=ROOT / "scripts/output/allserp_coordinates/legacy_baselines.json")
    args = ap.parse_args()
    baseline = json.loads(args.baseline.read_text())["composition"]
    legacy, old_counts, old_bins = measure(Coordinates("document"))
    if legacy != baseline["values"]:
        raise RuntimeError("Legacy composition reproduction gate failed")
    coordinates = Coordinates(args.space, args.geometry)
    summary, counts, bins = measure(coordinates) if args.space == "screenshot" else (legacy, old_counts, old_bins)
    sizes = Counter(len(cells) for cells in load_cells_by_trial().values())
    summary["carousel_sizes"] = [dict(n_cells=k, count=v, pct=100*v/summary["n_carousels"])
                                   for k, v in sorted(sizes.items())]
    summary["note"] = ("Final clicks inside released dd_top cell boxes, no padding; "
                       "modal panel fixes four-cell carousels. Descriptive composition, "
                       "not an independent test of preference or cell-boundary accuracy.")
    summary["coordinate_provenance"] = coordinates.provenance()
    summary["regime"] = "[LAB, AdSERP, typed_gapfill_cellsplit, final-click composition]"
    summary["gate"] = {"status": "ok", "source": os.path.relpath(args.baseline, args.out),
                       "source_path": "composition.values.leftmost_share_modal4",
                       "shipped": baseline["values"]["leftmost_share_modal4"],
                       "reproduced": legacy["leftmost_share_modal4"],
                       "delta": 0.0, "tolerance": 0.0,
                       "baseline_sha256": sha256(args.baseline),
                       "verified_fields": list(legacy)}
    summary["producer_sha256"] = sha256(__file__)
    summary["cells_csv_sha256"] = sha256(CSV)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, label, values, n in [("by_cell_index.csv", "cell_index", counts, summary["modal4"]["n_clicks"]),
                                    ("by_norm_position.csv", "norm_bin", bins, sum(bins.values()))]:
        with (args.out / name).open("w", newline="") as f:
            writer = csv.writer(f, lineterminator="\n"); writer.writerow([label, "count", "pct"])
            for i in range(4 if label == "cell_index" else 5):
                writer.writerow([i, values[i], round(100 * values[i] / max(n, 1), 2)])
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
