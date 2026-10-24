"""Gaze--click distance diagnostics in an explicit coordinate space.

(A) At-click distance uses the fixation containing the final click time, or
    the nearest fixation midpoint within one second when none contains it.
(B) Lead-window minimum distance uses fixation midpoints in the 1.5 seconds
    before the final click. Gaze and cursor need not move simultaneously.

Both are temporal-coupling diagnostics, not calibration-accuracy estimates.
250 px is a descriptive threshold, not a visual-angle tolerance. Historic
'pathological' field names remain only for output compatibility.

The producer first reproduces every archived document-space aggregate exactly,
then converts raw document clicks once to screenshot space. Output records
this gate and the exact geometry and producer hashes.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "notebooks-v2"))

from data_loader import (  # noqa: E402
    get_trial_ids, load_fixations, load_mouse_events,
)
from allserp_coordinates import Coordinates, sha256  # noqa: E402

WINDOW_MS = 1000          # ±W around click_t for metric (A) fallback
LEAD_WINDOW_MS = 1500     # [click_t − L, click_t] for metric (B)
PATHOLOGICAL_PX = 250


def best_fixation_at(fixations: list[dict], click_t: float) -> tuple[dict, str] | None:
    """Return (fixation, kind) where kind is 'concurrent' or 'window'.

    Concurrent: a fixation whose interval [t, t+d] contains click_t.
    Window: nearest fixation midpoint within ±WINDOW_MS of click_t.
    """
    if not fixations:
        return None

    concurrent = []
    for f in fixations:
        t0 = f["t"]
        t1 = t0 + f["d"]
        if t0 <= click_t <= t1:
            concurrent.append(f)
    if concurrent:
        return max(concurrent, key=lambda f: f["d"]), "concurrent"

    best = None
    best_dt = WINDOW_MS + 1
    for f in fixations:
        mid = f["t"] + f["d"] / 2.0
        dt = abs(mid - click_t)
        if dt < best_dt:
            best_dt = dt
            best = f
    if best is not None and best_dt <= WINDOW_MS:
        return best, "window"
    return None


def lead_window_min_distance(
    fixations: list[dict], click_t: float, click_x: float, click_y: float,
) -> tuple[float, int] | None:
    """Min Euclidean distance from any lead-window fixation to the click.

    Lead window: [click_t − LEAD_WINDOW_MS, click_t], by fixation midpoint.
    Returns (min_distance_px, n_fixations_in_window) or None if window empty.
    """
    in_window = []
    lo = click_t - LEAD_WINDOW_MS
    for f in fixations:
        mid = f["t"] + f["d"] / 2.0
        if lo <= mid <= click_t:
            in_window.append(f)
    if not in_window:
        return None
    best = min(
        np.hypot(f["x"] - click_x, f["y"] - click_y) for f in in_window
    )
    return float(best), len(in_window)


def percentiles(arr: np.ndarray) -> dict:
    if len(arr) == 0:
        return {"median": None, "p25": None, "p75": None, "p95": None}
    return {
        "median": float(np.median(arr)),
        "p25": float(np.percentile(arr, 25)),
        "p75": float(np.percentile(arr, 75)),
        "p95": float(np.percentile(arr, 95)),
    }


def measure(coordinates) -> dict:
    tids = get_trial_ids()
    n_total = len(tids)
    print(f"Auditing {n_total:,} trials", file=sys.stderr)

    n_with_click = 0
    n_concurrent = 0
    n_window = 0
    n_no_fixation = 0
    n_lead_window_empty = 0
    concurrent_distances: list[float] = []
    lead_min_distances: list[float] = []
    per_trial: list[dict] = []

    for i, tid in enumerate(tids):
        if i and i % 500 == 0:
            print(f"  {i:,}/{n_total:,}", file=sys.stderr)
        try:
            _, _, clicks = load_mouse_events(tid)
            fixations = load_fixations(tid)
        except FileNotFoundError:
            continue
        if not clicks:
            continue
        n_with_click += 1
        click_t, click_x, click_y = clicks[-1]
        click_x, click_y = coordinates.point(click_x, click_y, tid)
        record: dict = {
            "trial_id": tid,
            "click_xy": [click_x, click_y],
            "click_t": click_t,
        }

        # Metric (A) — concurrent at-click distance
        result = best_fixation_at(fixations, click_t)
        if result is None:
            n_no_fixation += 1
            record["concurrent_kind"] = "none"
        else:
            fix, kind = result
            if kind == "concurrent":
                n_concurrent += 1
            else:
                n_window += 1
            d = float(np.hypot(fix["x"] - click_x, fix["y"] - click_y))
            concurrent_distances.append(d)
            record.update({
                "concurrent_kind": kind,
                "concurrent_fix_xy": [fix["x"], fix["y"]],
                "concurrent_distance_px": d,
            })

        # Metric (B) — lead-window minimum distance
        lead = lead_window_min_distance(fixations, click_t, click_x, click_y)
        if lead is None:
            n_lead_window_empty += 1
            record["lead_min_distance_px"] = None
            record["lead_n_fixations"] = 0
        else:
            min_d, n_fix = lead
            lead_min_distances.append(min_d)
            record["lead_min_distance_px"] = min_d
            record["lead_n_fixations"] = n_fix
        per_trial.append(record)

    a_arr = np.array(concurrent_distances, dtype=float)
    b_arr = np.array(lead_min_distances, dtype=float)
    a_path = int((a_arr > PATHOLOGICAL_PX).sum())
    b_path = int((b_arr > PATHOLOGICAL_PX).sum())

    metric_a = {
        **percentiles(a_arr),
        "n_distances": int(len(a_arr)),
        "n_pathological": a_path,
        "pct_pathological": float(100.0 * a_path / len(a_arr)) if len(a_arr) else None,
    }
    metric_b = {
        **percentiles(b_arr),
        "n_distances": int(len(b_arr)),
        "n_pathological": b_path,
        "pct_pathological": float(100.0 * b_path / len(b_arr)) if len(b_arr) else None,
    }

    summary = {
        "regime": "[LAB, AdSERP, allserp-validity-2026-05-10]",
        "concurrent_window_ms": WINDOW_MS,
        "lead_window_ms": LEAD_WINDOW_MS,
        "pathological_threshold_px": PATHOLOGICAL_PX,
        "n_trials_total": n_total,
        "n_trials_with_click": n_with_click,
        "n_with_concurrent_fixation": n_concurrent,
        "n_with_window_fallback": n_window,
        "n_with_no_eligible_fixation": n_no_fixation,
        "n_lead_window_empty": n_lead_window_empty,
        "metric_a_concurrent_at_click": metric_a,
        "metric_b_lead_window_min": metric_b,
        "per_trial": per_trial,
    }

    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--space", choices=("screenshot", "document"), default="screenshot")
    ap.add_argument("--geometry", type=Path, default=ROOT / "scripts/output/allserp_coordinates/geometry.json")
    ap.add_argument("--out", type=Path, default=ROOT / "scripts/output/allserp/gaze_cursor_coverage.json")
    ap.add_argument("--baseline", type=Path, default=ROOT / "scripts/output/allserp_coordinates/legacy_baselines.json")
    args = ap.parse_args()
    baseline = json.loads(args.baseline.read_text())["registration"]
    legacy = measure(Coordinates("document"))
    mismatches = [key for key, value in baseline["values"].items() if legacy.get(key) != value]
    if mismatches:
        raise RuntimeError(f"Legacy reproduction gate failed: {mismatches}")
    coordinates = Coordinates(args.space, args.geometry)
    summary = measure(coordinates) if args.space == "screenshot" else legacy
    summary["regime"] = "[LAB, AdSERP, rank-type-N/A, click-lead-window coupling]"
    summary["coordinate_provenance"] = coordinates.provenance()
    summary["gate"] = {"status": "ok", "source": os.path.relpath(args.baseline, args.out.parent),
                       "source_path": "registration.values.metric_b_lead_window_min.median",
                       "shipped": baseline["values"]["metric_b_lead_window_min"]["median"],
                       "reproduced": legacy["metric_b_lead_window_min"]["median"],
                       "delta": 0.0, "tolerance": 0.0,
                       "verified_fields": list(baseline["values"]),
                       "baseline_sha256": sha256(args.baseline)}
    summary["producer_sha256"] = sha256(__file__)
    summary["interpretation"] = ("Temporal coupling diagnostic, not tracker calibration accuracy. "
                                 "250 px is a descriptive threshold, not a visual-angle tolerance.")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "per_trial"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
