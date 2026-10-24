"""Exact geometry checks use only temporary metadata, never the corpus or PNG decoder."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from allserp_coordinates import Coordinates, FORMAT, read_geometry


@pytest.fixture
def scratch_dir():
    # A real temporary directory also works under Windows SSH, where pytest's
    # convenience "current" symlinks cannot be traversed during cleanup.
    with tempfile.TemporaryDirectory(prefix='allserp-test-') as directory:
        yield Path(directory)


def fixture_manifest(scratch_dir, **overrides):
    raw = b'<trial><document>1000x2000</document></trial>'
    (scratch_dir / 'trial.xml').write_bytes(raw)
    geometry = {'document_width': 1000, 'document_height': 2000,
                'screenshot_width': 800, 'screenshot_height': 1800,
                'metadata_sha256': hashlib.sha256(raw).hexdigest()}
    geometry.update(overrides)
    path = scratch_dir / 'manifest.json'
    path.write_text(json.dumps({'format': FORMAT, 'trials': {'trial': geometry}}))
    return path


def test_nonuniform_scaling_and_document_space_passthrough(scratch_dir):
    manifest = fixture_manifest(scratch_dir)
    screen = Coordinates(geometry_path=manifest, metadata_dir=scratch_dir)
    assert screen.point(100, 200, 'trial') == pytest.approx((80, 180))
    document = Coordinates(space='document', metadata_dir=scratch_dir)
    assert document.point(100, 200, 'trial') == (100, 200)


def test_click_loader_is_document_space_and_converted_once(scratch_dir, monkeypatch):
    calls = []
    def loader(tid, space):
        calls.append((tid, space))
        return [], [], [(11, 100, 200), (12, 300, 400)]
    monkeypatch.setitem(sys.modules, 'data_loader', SimpleNamespace(load_mouse_events=loader))
    coords = Coordinates(geometry_path=fixture_manifest(scratch_dir), metadata_dir=scratch_dir)
    assert coords.clicks('trial') == [(11, 80, 180), (12, 240, 360)]
    assert calls == [('trial', 'document')]


def test_stale_metadata_fails_closed(scratch_dir):
    manifest = fixture_manifest(scratch_dir)
    (scratch_dir / 'trial.xml').write_text('<trial><document>999x2000</document></trial>')
    with pytest.raises(ValueError, match='metadata differs'):
        Coordinates(geometry_path=manifest, metadata_dir=scratch_dir).point(1, 1, 'trial')


@pytest.mark.parametrize('bad', [0, -1, 800.5, True])
def test_invalid_dimensions_fail_closed(scratch_dir, bad):
    manifest = fixture_manifest(scratch_dir, screenshot_width=bad)
    with pytest.raises(ValueError, match='invalid dimensions'):
        Coordinates(geometry_path=manifest, metadata_dir=scratch_dir).point(1, 1, 'trial')


def test_missing_trial_and_rounded_manifest_rejected(scratch_dir):
    manifest = fixture_manifest(scratch_dir)
    with pytest.raises(KeyError):
        Coordinates(geometry_path=manifest, metadata_dir=scratch_dir).point(1, 1, 'absent')
    manifest.write_text(json.dumps({'format': 'rounded-ratios', 'trials': {}}))
    with pytest.raises(ValueError, match='exact PNG dimensions'):
        Coordinates(geometry_path=manifest, metadata_dir=scratch_dir)


@pytest.mark.parametrize('geometry', [None, {'derived': 'fallback', 'ratio_x': .9, 'ratio_y': .9}])
def test_no_manifest_rejects_missing_or_fallback_geometry(monkeypatch, geometry):
    monkeypatch.setitem(sys.modules, 'data_loader', SimpleNamespace(get_trial_geometry=lambda tid: geometry))
    with pytest.raises(ValueError, match='exact screenshot geometry unavailable'):
        Coordinates().point(100, 200, 'trial')


def test_reads_exact_png_header_and_rejects_invalid_image(scratch_dir):
    fixture_manifest(scratch_dir)
    header = b'\x89PNG\r\n\x1a\n' + struct.pack('>I', 13) + b'IHDR' + struct.pack('>II', 800, 1800)
    (scratch_dir / 'trial.png').write_bytes(header)
    geometry = read_geometry('trial', scratch_dir, scratch_dir)
    assert (geometry['document_width'], geometry['document_height']) == (1000, 2000)
    assert (geometry['screenshot_width'], geometry['screenshot_height']) == (800, 1800)
    (scratch_dir / 'trial.png').write_bytes(b'not a PNG')
    with pytest.raises(ValueError, match='not a PNG'):
        read_geometry('trial', scratch_dir, scratch_dir)
