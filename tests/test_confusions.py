"""Tests for the confusion measurement (no model needed: boxes are written by hand)."""

from collections import Counter

import pytest
import yaml

from tomato_agent.agent.policy import load_known_confusions
from tomato_agent.evaluation.confusions import (
    MISSED,
    confusion_counts,
    iou,
    known_confusions,
    match_boxes,
    read_labels,
    to_yaml,
    yolo_to_xyxy,
)

LEFT = [0.0, 0.0, 0.5, 0.5]
RIGHT = [0.5, 0.5, 1.0, 1.0]


def test_iou():
    assert iou(LEFT, LEFT) == 1.0
    assert iou(LEFT, RIGHT) == 0.0
    assert iou([0, 0, 1, 1], [0, 0, 0.5, 1]) == pytest.approx(0.5)


def test_yolo_label_to_corners(tmp_path):
    assert yolo_to_xyxy(0.5, 0.5, 0.2, 0.4) == pytest.approx([0.4, 0.3, 0.6, 0.7])
    label = tmp_path / "img.txt"
    label.write_text("4 0.25 0.25 0.5 0.5\n", encoding="utf-8")  # 4 = bacterial_spot
    assert read_labels(label) == [("bacterial_spot", pytest.approx(LEFT))]
    assert read_labels(tmp_path / "none.txt") == []


def test_confusion_and_miss():
    truth = [("bacterial_spot", LEFT), ("late_blight", RIGHT)]
    predicted = [("septoria_leaf_spot", LEFT)]  # right box not found at all
    assert match_boxes(truth, predicted) == [("bacterial_spot", "septoria_leaf_spot"),
                                             ("late_blight", MISSED)]


def test_one_prediction_cannot_match_two_true_boxes():
    truth = [("late_blight", LEFT), ("late_blight", [0.0, 0.0, 0.5, 0.45])]
    pairs = match_boxes(truth, [("late_blight", LEFT)])
    assert sorted(p for _, p in pairs) == ["late_blight", MISSED]


def test_known_confusions_thresholds():
    counts = {
        "bacterial_spot": Counter({"septoria_leaf_spot": 5, "bacterial_spot": 3, MISSED: 2}),  # 50 %
        "mosaic_virus": Counter({"leaf_mold": 2, "mosaic_virus": 2}),  # 50 % but only 2 boxes: noise
        "early_blight": Counter({"healthy": 6, "early_blight": 4}),    # healthy is ignored
    }
    assert known_confusions(counts) == {"septoria_leaf_spot": {
        "mistaken_for": "bacterial_spot", "share": 0.5, "boxes": 5, "true_boxes": 10}}


def test_counts_and_yaml_round_trip(tmp_path):
    counts = confusion_counts([("bacterial_spot", "septoria_leaf_spot")] * 4 + [("bacterial_spot", MISSED)])
    text = to_yaml(known_confusions(counts), "test-model")
    assert yaml.safe_load(text) == {"septoria_leaf_spot": "bacterial_spot"}
    path = tmp_path / "known_confusions.yaml"
    path.write_text(text, encoding="utf-8")
    assert load_known_confusions(path) == {"septoria_leaf_spot": "bacterial_spot"}  # the policy can read it
