"""Regression checks for the historical gaze-selection and Y-only label errors."""
import csv
import json
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from allserp_rank_inventory import inventory, read_aois, reproduce_organic_count


@pytest.fixture
def scratch_dir():
    # A real temporary directory also works under Windows SSH, where pytest's
    # convenience "current" symlinks cannot be traversed during cleanup.
    with tempfile.TemporaryDirectory(prefix='allserp-test-') as directory:
        yield Path(directory)


def aoi(rank, etype, left, top, right, bottom):
    return {'rank': rank, 'etype': etype, 'box': [left, top, right, bottom]}


def test_all_aois_stay_in_denominator_and_only_final_xy_click_counts():
    rows = [aoi(0, 'dd_top', 0, 0, 100, 40), aoi(1, 'organic', 0, 50, 100, 90)]
    trials = {tid: rows for tid in ('hit', 'off_axis', 'no_click')}
    events = {'hit': [(1, 20, 20), (2, 20, 60)],
              'off_axis': [(1, 300, 60)], 'no_click': []}
    result = inventory(trials, events)
    hybrid = result['flavors']['organic_hybrid']
    organic = result['flavors']['organic']
    assert hybrid['n_aois'] == 6
    assert hybrid['by_position'][0]['n_clicks'] == 0
    assert hybrid['by_position'][1]['n_clicks'] == 1
    assert hybrid['by_position'][1]['click_rate'] == pytest.approx(1/3)
    assert organic['by_position'][0]['position'] == 0
    assert organic['by_position'][0]['n_aois'] == 3
    assert organic['by_position'][0]['n_clicks'] == 1
    assert hybrid['trial_outcomes'] == {'attributed': 1, 'outside_boxes': 1, 'no_click': 1}


def test_overlapping_boxes_do_not_double_count_or_choose_arbitrary_match():
    result = inventory({'x': [aoi(0, 'organic', 0, 0, 20, 20),
                              aoi(1, 'organic', 10, 10, 30, 30)]}, {'x': [(1, 15, 15)]})
    data = result['flavors']['organic']
    assert data['trial_outcomes'] == {'ambiguous_overlap': 1}
    assert sum(row['n_clicks'] for row in data['by_position']) == 0


def test_missing_recording_cannot_become_no_click():
    with pytest.raises(ValueError, match='exactly'):
        inventory({'x': [aoi(0, 'organic', 0, 0, 20, 20)]}, {})


def test_export_order_and_duplicate_positions(scratch_dir):
    path = scratch_dir / 'aois.csv'
    fields = ['trial_id', 'rank', 'etype', 'left_x', 'top_y', 'right_x', 'bottom_y']
    rows = [['x', 1, 'organic', 0, 30, 20, 50], ['x', 0, 'dd_top', 0, 0, 20, 20]]
    with path.open('w', newline='') as f:
        w = csv.writer(f); w.writerow(fields); w.writerows(rows)
    assert [r['rank'] for r in read_aois(path)['x']] == [0, 1]
    with path.open('a', newline='') as f:
        csv.writer(f).writerow(rows[0])
    with pytest.raises(ValueError, match='Duplicate'):
        read_aois(path)


def test_reproduction_gate_reads_published_source_and_aborts_on_drift(scratch_dir):
    baseline = scratch_dir / 'published-summary.json'
    baseline.write_text(json.dumps({'phase_a_consistency': {'n_organic_bboxes_total': 1}}))
    trials = {'x': [aoi(0, 'dd_top', 0, 0, 20, 20), aoi(1, 'organic', 0, 30, 20, 50)]}
    gate = reproduce_organic_count(trials, baseline, scratch_dir)
    assert gate['shipped'] == gate['reproduced'] == 1
    assert gate['delta'] == gate['tolerance'] == 0
    assert gate['source'] == 'published-summary.json'
    assert gate['source_path'] == 'phase_a_consistency.n_organic_bboxes_total'
    baseline.write_text(json.dumps({'phase_a_consistency': {'n_organic_bboxes_total': 2}}))
    with pytest.raises(ValueError, match='reproduction failed'):
        reproduce_organic_count(trials, baseline, scratch_dir)
