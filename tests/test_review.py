"""Tests for the human-in-the-loop review queue."""

import json

import pytest
from PIL import Image

from tomato_agent.server.review import ReviewError, flag_case, load_queue

YOLO_OUTPUT = {"status": "ok", "summary": {"top_class": "late_blight", "c_max": 0.31, "delta_c": 0.04}}


@pytest.fixture
def photo(tmp_path):
    path = tmp_path / "leaf.JPG"
    Image.new("RGB", (32, 32), "green").save(path, format="JPEG")
    return path


def test_case_is_saved_with_a_copy_of_the_photo(tmp_path, photo):
    queue_dir = tmp_path / "queue"
    record = flag_case(str(photo), YOLO_OUTPUT, "c_max=0.31 < 0.45", review_dir=queue_dir)
    assert record["status"] == "pending"
    assert record["yolo_c_max"] == 0.31
    assert record["expert_label"] is None
    copy = queue_dir / "images" / f"{record['case_id']}.jpg"  # extension normalised to lowercase
    assert copy.read_bytes() == photo.read_bytes()


def test_queue_is_one_json_line_per_case(tmp_path, photo):
    queue_dir = tmp_path / "queue"
    flag_case(str(photo), YOLO_OUTPUT, "first", review_dir=queue_dir)
    flag_case(str(photo), YOLO_OUTPUT, "second", review_dir=queue_dir)
    lines = (queue_dir / "queue.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["reason"] for line in lines] == ["first", "second"]
    assert len(load_queue(queue_dir)) == 2


def test_case_ids_are_unique(tmp_path, photo):
    ids = {flag_case(str(photo), YOLO_OUTPUT, "x", review_dir=tmp_path)["case_id"] for _ in range(20)}
    assert len(ids) == 20


def test_missing_photo_still_saves_the_case(tmp_path):
    # e.g. the photo was corrupted or deleted: the YOLO output and reason are still worth keeping
    record = flag_case("gone.jpg", {}, "image unreadable", review_dir=tmp_path)
    assert record["stored_image"] is None
    assert record["yolo_top_class"] is None


@pytest.mark.parametrize("reason", ["", "   "])
def test_reason_is_required(tmp_path, reason):
    with pytest.raises(ReviewError) as e:
        flag_case("leaf.jpg", YOLO_OUTPUT, reason, review_dir=tmp_path)
    assert e.value.error_type == "invalid_reason"


def test_empty_queue(tmp_path):
    assert load_queue(tmp_path) == []
