"""Data validation: checks every label file of the processed dataset.

Skipped automatically when the dataset is not on disk (e.g. on GitHub Actions).
Run `python -m tomato_agent.data.prepare_dataset` first to enable it.
"""

import json
from pathlib import Path

import pytest
from PIL import Image

from tomato_agent.classes import CLASS_NAMES

DATASET = Path("data/processed/tomato")

pytestmark = pytest.mark.skipif(not DATASET.exists(), reason="processed dataset not found")


@pytest.mark.parametrize("split", ["train", "val"])
def test_every_image_has_a_label_and_vice_versa(split):
    images = {p.stem for p in (DATASET / "images" / split).iterdir()}
    labels = {p.stem for p in (DATASET / "labels" / split).glob("*.txt")}
    assert images, f"no images in {split}"
    assert images == labels


@pytest.mark.parametrize("split", ["train", "val"])
def test_label_lines_are_valid(split):
    errors = []
    for label_file in (DATASET / "labels" / split).glob("*.txt"):
        for n, line in enumerate(label_file.read_text().splitlines(), start=1):
            if not line.strip():
                continue
            parts = line.split()
            where = f"{label_file.name}:{n}"
            if len(parts) != 5:
                errors.append(f"{where} has {len(parts)} values instead of 5")
                continue
            cls_id = int(parts[0])
            cx, cy, w, h = map(float, parts[1:])
            if not 0 <= cls_id < len(CLASS_NAMES):
                errors.append(f"{where} unknown class id {cls_id}")
            if not (0 <= cx <= 1 and 0 <= cy <= 1 and 0 < w <= 1 and 0 < h <= 1):
                errors.append(f"{where} coordinates out of [0, 1]: {parts[1:]}")
    assert not errors, "\n".join(errors[:20])


def test_every_class_is_present_in_train():
    stats = json.loads((DATASET / "stats.json").read_text())
    missing = [c for c, n in stats["train"]["boxes_per_class"].items() if n == 0]
    assert not missing, f"classes with no training box: {missing}"


def test_stats_match_files_on_disk():
    stats = json.loads((DATASET / "stats.json").read_text())
    for split in ("train", "val"):
        n_images = len(list((DATASET / "images" / split).iterdir()))
        assert stats[split]["images"] == n_images


def test_data_yaml_lists_our_classes_in_order():
    text = (DATASET / "data.yaml").read_text()
    for i, name in enumerate(CLASS_NAMES):
        assert f"  {i}: {name}" in text


@pytest.mark.parametrize("split", ["train", "val"])
def test_images_are_safe_for_yolo(split):
    """No EXIF rotation (boxes would not match) and no truncated JPEG (YOLO would rewrite it)."""
    problems = []
    for img in (DATASET / "images" / split).iterdir():
        with Image.open(img) as im:
            if im.getexif().get(0x0112, 1) not in (0, 1):
                problems.append(f"{img.name}: EXIF rotation")
        if img.suffix == ".jpg" and not img.read_bytes().endswith(b"\xff\xd9"):
            problems.append(f"{img.name}: truncated JPEG")
    assert not problems, problems[:20]
