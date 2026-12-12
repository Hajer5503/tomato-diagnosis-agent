"""Tests for the training configuration loader."""

import pytest

from tomato_agent.training.config import ConfigError, load_config

VALID = """
data: data/processed/tomato/data.yaml
model: yolo11s.pt
epochs: 80
imgsz: 640
batch: 16
patience: 20
seed: 42
augment:
  fliplr: 0.5
"""


@pytest.fixture
def write_config(tmp_path):
    """Write YAML text to a temporary file and return its path."""
    def _write(text):
        path = tmp_path / "train.yaml"
        path.write_text(text)
        return path
    return _write


def test_real_project_config_is_valid():
    config = load_config("configs/train.yaml")
    assert config.epochs > 0


def test_valid_config_loads(write_config):
    config = load_config(write_config(VALID))
    assert config.model == "yolo11s.pt"
    assert config.augment == {"fliplr": 0.5}


def test_typo_in_key_is_rejected(write_config):
    with pytest.raises(ConfigError, match="unknown keys"):
        load_config(write_config(VALID.replace("epochs:", "epoch:")))


def test_missing_key_is_rejected(write_config):
    with pytest.raises(ConfigError, match="missing keys"):
        load_config(write_config(VALID.replace("seed: 42\n", "")))


@pytest.mark.parametrize(
    "old, new, message",
    [
        ("epochs: 80", "epochs: 0", "epochs"),
        ("imgsz: 640", "imgsz: 500", "multiple of 32"),
        ("batch: 16", "batch: 0", "batch"),
        ("model: yolo11s.pt", "model: yolo11s", ".pt"),
        ("fliplr: 0.5", "flip_lr: 0.5", "augment"),
    ],
)
def test_invalid_values_are_rejected(write_config, old, new, message):
    with pytest.raises(ConfigError, match=message):
        load_config(write_config(VALID.replace(old, new)))


def test_yolo_kwargs_flatten_augment(write_config):
    kwargs = load_config(write_config(VALID)).to_yolo_kwargs()
    assert kwargs["fliplr"] == 0.5
    assert "augment" not in kwargs
    assert "model" not in kwargs  # the model is loaded separately, not passed to train()


def test_mlflow_params_are_flat(write_config):
    params = load_config(write_config(VALID)).to_mlflow_params()
    assert params["augment.fliplr"] == 0.5
    assert params["model"] == "yolo11s.pt"
