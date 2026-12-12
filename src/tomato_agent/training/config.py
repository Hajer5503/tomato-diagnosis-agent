"""Load and validate the training configuration (configs/train.yaml).

Validation happens BEFORE training starts, so a typo like `epoch: 80` fails in
one second on your laptop instead of after 10 minutes of GPU setup on Colab.
"""

from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

import yaml

ALLOWED_AUGMENT_KEYS = {"hsv_v", "degrees", "fliplr", "flipud", "mosaic", "close_mosaic"}


class ConfigError(ValueError):
    """Raised when configs/train.yaml is invalid."""


@dataclass
class TrainConfig:
    data: str
    model: str
    epochs: int
    imgsz: int
    batch: int
    patience: int
    seed: int
    augment: dict = field(default_factory=dict)

    def validate(self) -> None:
        if self.epochs < 1:
            raise ConfigError(f"epochs must be >= 1, got {self.epochs}")
        if self.imgsz % 32 != 0:
            raise ConfigError(f"imgsz must be a multiple of 32, got {self.imgsz}")
        if self.batch < 1:
            raise ConfigError(f"batch must be >= 1, got {self.batch}")
        if not self.model.endswith(".pt"):
            raise ConfigError(f"model must be a .pt weights file, got {self.model!r}")
        unknown = set(self.augment) - ALLOWED_AUGMENT_KEYS
        if unknown:
            raise ConfigError(f"unknown augment keys: {sorted(unknown)}")

    def to_yolo_kwargs(self) -> dict:
        """Arguments for ultralytics `model.train(...)`: augment keys are passed at top level."""
        kwargs = {k: v for k, v in asdict(self).items() if k not in ("model", "augment")}
        return {**kwargs, **self.augment}

    def to_mlflow_params(self) -> dict:
        """Flat dict for mlflow.log_params: augment.hsv_v instead of a nested dict."""
        params = {k: v for k, v in asdict(self).items() if k != "augment"}
        params.update({f"augment.{k}": v for k, v in self.augment.items()})
        return params


def load_config(path: str | Path) -> TrainConfig:
    """Read a YAML config, reject unknown or missing keys, then validate values."""
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    expected = {f.name for f in fields(TrainConfig)}
    unknown = set(raw) - expected
    if unknown:
        raise ConfigError(f"unknown keys in {path}: {sorted(unknown)} (typo?)")
    missing = expected - set(raw) - {"augment"}
    if missing:
        raise ConfigError(f"missing keys in {path}: {sorted(missing)}")
    config = TrainConfig(**raw)
    config.validate()
    return config
