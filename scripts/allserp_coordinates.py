"""Exact, explicit coordinates for AllSERP paper measurements.

The optional manifest caches PNG dimensions, not rounded scale factors. Build it
from the original screenshots and trial XML, then reuse it without the mounted
volume. Missing or stale metadata fails closed; there is no 0.9 fallback.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import struct
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "notebooks-v2"))
FORMAT = "allserp-exact-geometry-v1"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_geometry(tid, metadata_dir, screenshot_dir):
    raw = (Path(metadata_dir) / f"{tid}.xml").read_bytes()
    xml = ET.fromstring(raw)
    dw, dh = map(int, xml.find(".//document").text.split("x"))
    # PNG signature + IHDR length/type + width/height; never decode the image.
    with (Path(screenshot_dir) / f"{tid}.png").open("rb") as f:
        header = f.read(24)
    if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError(f"{tid}: not a PNG with an IHDR header")
    sw, sh = struct.unpack(">II", header[16:24])
    if min(dw, dh, sw, sh) <= 0:
        raise ValueError(f"{tid}: nonpositive geometry")
    return dict(document_width=dw, document_height=dh,
                screenshot_width=sw, screenshot_height=sh,
                metadata_sha256=hashlib.sha256(raw).hexdigest(),
                png_header_sha256=hashlib.sha256(header).hexdigest())


class Coordinates:
    def __init__(self, space="screenshot", geometry_path=None, metadata_dir=None):
        if space not in ("document", "screenshot"):
            raise ValueError(f"Unknown coordinate space: {space}")
        self.space = space
        self.geometry_path = Path(geometry_path) if geometry_path else None
        self.metadata_dir = Path(metadata_dir or ROOT / "AdSERP/data/trial-metadata")
        self.manifest = None
        if self.geometry_path:
            self.manifest = json.loads(self.geometry_path.read_text())
            if self.manifest.get("format") != FORMAT:
                raise ValueError("Expected exact PNG dimensions, not rounded harness ratios")

    @lru_cache(maxsize=None)
    def ratios(self, tid):
        if self.manifest is not None:
            g = self.manifest["trials"][tid]
            if sha256(self.metadata_dir / f"{tid}.xml") != g["metadata_sha256"]:
                raise ValueError(f"{tid}: metadata differs from the geometry manifest")
            dims = [g[k] for k in ("document_width", "document_height", "screenshot_width", "screenshot_height")]
            if any(not isinstance(v, int) or isinstance(v, bool) or v <= 0 for v in dims):
                raise ValueError(f"{tid}: invalid dimensions")
            return dims[2] / dims[0], dims[3] / dims[1]
        from data_loader import get_trial_geometry
        g = get_trial_geometry(tid)
        if g is None or g["derived"] != "screenshot":
            raise ValueError(f"{tid}: exact screenshot geometry unavailable; build/pass --geometry")
        return g["ratio_x"], g["ratio_y"]

    def point(self, x, y, tid):
        if self.space == "document":
            return x, y
        rx, ry = self.ratios(tid)
        return x * rx, y * ry

    def clicks(self, tid):
        from data_loader import load_mouse_events
        _, _, clicks = load_mouse_events(tid, space="document")
        return [(t, *self.point(x, y, tid)) for t, x, y in clicks]

    def provenance(self):
        return {"click_space": self.space,
                "geometry_source": "exact PNG dimensions / XML document dimensions",
                "geometry_manifest_sha256": sha256(self.geometry_path) if self.geometry_path else None,
                "coordinate_helper_sha256": sha256(__file__)}


def build_manifest(metadata_dir, screenshot_dir, output, workers=8):
    metadata_dir, screenshot_dir, output = map(Path, (metadata_dir, screenshot_dir, output))
    tids = sorted(p.stem for p in metadata_dir.glob("*.xml"))
    if not tids:
        raise ValueError("No trial metadata")
    output.parent.mkdir(parents=True, exist_ok=True)
    progress = output.with_suffix(".progress.json")
    rows = json.loads(progress.read_text()) if progress.exists() else {}
    rows = {tid: g for tid, g in rows.items() if tid in tids and
            g["metadata_sha256"] == sha256(metadata_dir / f"{tid}.xml")}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        tasks = {pool.submit(read_geometry, tid, metadata_dir, screenshot_dir): tid
                 for tid in tids if tid not in rows}
        for job in as_completed(tasks):
            tid = tasks[job]
            rows[tid] = job.result()
            if len(rows) % 100 == 0:
                progress.write_text(json.dumps(rows, sort_keys=True))
                print(f"Exact PNG dimensions: {len(rows)}/{len(tids)}", flush=True)
    result = {"format": FORMAT, "n_trials": len(tids),
              "source": "AdSERP full-page PNG IHDR and trial-metadata XML",
              "trials": {tid: rows[tid] for tid in tids}}
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(f"Wrote {output}: {len(rows)} exact geometries", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--metadata", type=Path, default=ROOT / "AdSERP/data/trial-metadata")
    ap.add_argument("--screenshots", type=Path, default=ROOT / "AdSERP/data/full-page-screenshots")
    ap.add_argument("--out", type=Path, default=ROOT / "scripts/output/allserp_coordinates/geometry.json")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    build_manifest(args.metadata, args.screenshots, args.out, args.workers)
