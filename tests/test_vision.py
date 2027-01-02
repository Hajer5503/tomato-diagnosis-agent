"""Tests for the vision layer. Only the last test needs the trained model (models/best.pt)."""

import os
from pathlib import Path

import pytest
from PIL import Image

from tomato_agent.server.vision import (
    VisionError,
    check_image,
    detect,
    diseased_share_of_visible_leaves,
    load_model,
    summarize,
)


def det(cls, conf, area=0.1):
    """Build a fake detection, shaped like the ones detect() returns."""
    return {"class": cls, "confidence": conf, "area_ratio": area}


# ---------- summarize: c_max and delta_c ----------

def test_spec_scenario_pontoise():
    # The example from the spec: mildiou 0.61 vs alternariose 0.54 -> delta_c = 0.07
    s = summarize([det("late_blight", 0.61), det("early_blight", 0.54)])
    assert s["top_class"] == "late_blight"
    assert s["second_class"] == "early_blight"
    assert s["c_max"] == 0.61
    assert s["delta_c"] == pytest.approx(0.07)


def test_same_class_twice_is_not_ambiguity():
    # Two boxes of the same disease: the second CLASS is the one that counts
    s = summarize([det("late_blight", 0.9), det("late_blight", 0.85), det("healthy", 0.3)])
    assert s["second_class"] == "healthy"
    assert s["delta_c"] == pytest.approx(0.6)


def test_single_detection():
    s = summarize([det("septoria_leaf_spot", 0.82)])
    assert s["second_class"] is None
    assert s["delta_c"] == pytest.approx(0.82)


def test_no_detection():
    s = summarize([])
    assert s["top_class"] is None
    assert s["c_max"] == 0.0


def test_french_names_in_ranking():
    s = summarize([det("late_blight", 0.7)])
    assert s["classes_ranked"][0]["class_fr"] == "mildiou"


# ---------- diseased_share_of_visible_leaves ----------

def test_diseased_share_of_visible_leaves():
    detections = [det("late_blight", 0.8, area=0.3), det("healthy", 0.7, area=0.1)]
    assert diseased_share_of_visible_leaves(detections) == pytest.approx(0.75)


def test_diseased_share_without_detections():
    assert diseased_share_of_visible_leaves([]) == 0.0


# ---------- errors the agent must be able to handle ----------

def test_missing_image(tmp_path):
    with pytest.raises(VisionError) as e:
        check_image(tmp_path / "nope.jpg")
    assert e.value.error_type == "image_not_found"


def test_corrupted_image(tmp_path):
    bad = tmp_path / "corrupted.jpg"
    bad.write_bytes(b"\xff\xd8\xff\xe0 this is not really a jpeg")
    with pytest.raises(VisionError) as e:
        check_image(bad)
    assert e.value.error_type == "invalid_image"


def test_valid_image_returns_size(tmp_path):
    img = tmp_path / "leaf.jpg"
    Image.new("RGB", (64, 48), "green").save(img)
    assert check_image(img) == (64, 48)


def test_missing_weights():
    with pytest.raises(VisionError) as e:
        load_model("models/does_not_exist.pt")
    assert e.value.error_type == "model_unavailable"


# ---------- integration: the real trained model ----------

WEIGHTS = Path("models/best.pt")
VAL_IMAGES = Path("data/processed/tomato/images/val")


@pytest.mark.skipif(not (WEIGHTS.exists() and VAL_IMAGES.exists()),
                    reason="needs models/best.pt and the processed dataset")
def test_detect_on_a_real_leaf():
    image = sorted(VAL_IMAGES.glob("*.jpg"))[0]
    out = detect(image, weights=WEIGHTS)
    assert out["status"] == "ok"
    for d in out["detections"]:
        assert 0.0 <= d["confidence"] <= 1.0
        assert all(0.0 <= v <= 1.0 for v in d["bbox_norm"])
        assert d["class_fr"] != d["class"]  # every tomato class has a French name
    assert 0.0 <= out["diseased_share_of_visible_leaves"] <= 1.0


def test_loading_the_model_keeps_stdout_clean(tmp_path, monkeypatch, capsys):
    # live run in Docker: ultralytics printed its settings messages to stdout and broke the MCP protocol
    import sys
    import types

    from tomato_agent.server import vision

    class FakeYOLO:
        def __init__(self, path):
            print("Creating new Ultralytics Settings file")  # what the real library prints on first run

    fake = types.ModuleType("ultralytics")
    fake.YOLO = FakeYOLO
    monkeypatch.setitem(sys.modules, "ultralytics", fake)
    weights = tmp_path / "unit_test_weights.pt"
    weights.write_bytes(b"not real weights")
    vision.load_model(weights)
    out, err = capsys.readouterr()
    assert out == ""
    assert "Ultralytics Settings" in err


def test_output_at_file_descriptor_level_stays_off_stdout(tmp_path, monkeypatch, capfd):
    # the real library can write to fd 1 without going through Python's sys.stdout
    import sys
    import types

    from tomato_agent.server import vision

    class NoisyYOLO:
        def __init__(self, path):
            os.write(1, b"Creating new Ultralytics Settings file\n")

    fake = types.ModuleType("ultralytics")
    fake.YOLO = NoisyYOLO
    monkeypatch.setitem(sys.modules, "ultralytics", fake)
    weights = tmp_path / "unit_test_weights_fd.pt"
    weights.write_bytes(b"not real weights")
    vision.load_model(weights)
    out, err = capfd.readouterr()
    assert out == ""
    assert "Ultralytics Settings" in err
