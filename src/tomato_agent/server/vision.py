"""Vision layer: run the YOLO model on one leaf photo and summarise its confidence.

Kept separate from the MCP server so it can be tested without MCP, and so the
server file stays a thin, readable list of tools.
"""

import contextlib
import os
import sys
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from tomato_agent.classes import FRENCH_NAMES

DEFAULT_WEIGHTS = Path("models/best.pt")
MIN_CONFIDENCE = 0.10  # low on purpose: competing hypotheses must reach the agent


class VisionError(Exception):
    """A problem the agent can reason about (bad image, missing model...)."""

    def __init__(self, error_type: str, message: str):
        super().__init__(message)
        self.error_type = error_type
        self.message = message


def check_image(image_path: str | Path) -> tuple[int, int]:
    """Make sure the file exists and is a readable, complete image. Returns (width, height)."""
    path = Path(image_path)
    if not path.is_file():
        raise VisionError("image_not_found", f"No image file at '{image_path}'.")
    try:
        with Image.open(path) as im:
            im.verify()  # detects truncated / corrupted files
        with Image.open(path) as im:
            im.load()  # verify() is not enough for some damaged files: decode the pixels too
            return im.size
    except (UnidentifiedImageError, OSError, SyntaxError) as e:
        raise VisionError(
            "invalid_image", f"'{image_path}' is not a readable image ({type(e).__name__})."
        ) from e


def summarize(detections: list[dict]) -> dict:
    """Confidence summary used by the agent's decision policy.

    c_max is the best confidence, delta_c the gap between the two best DISTINCT
    classes: two boxes of the same disease on one photo are not an ambiguity.
    """
    best_per_class: dict[str, float] = {}
    for d in detections:
        best_per_class[d["class"]] = max(best_per_class.get(d["class"], 0.0), d["confidence"])
    ranked = sorted(best_per_class.items(), key=lambda kv: kv[1], reverse=True)

    c1 = ranked[0][1] if ranked else 0.0
    c2 = ranked[1][1] if len(ranked) > 1 else 0.0
    return {
        "top_class": ranked[0][0] if ranked else None,
        "second_class": ranked[1][0] if len(ranked) > 1 else None,
        "c_max": round(c1, 3),
        "c_second": round(c2, 3),
        "delta_c": round(c1 - c2, 3),
        "classes_ranked": [{"class": k, "class_fr": FRENCH_NAMES.get(k, k), "confidence": round(v, 3)}
                           for k, v in ranked],
    }


def diseased_share_of_visible_leaves(detections: list[dict]) -> float:
    """Share of the leaves VISIBLE ON THIS PHOTO that YOLO classifies as diseased (approximation).

    YOLO boxes surround whole leaves, not individual lesions, so this is
    (area of diseased leaf boxes) / (area of all leaf boxes). It says nothing about the
    rest of the plant or the field: a close-up of one sick leaf gives 1.0.
    """
    total = sum(d["area_ratio"] for d in detections)
    diseased = sum(d["area_ratio"] for d in detections if d["class"] != "healthy")
    return round(diseased / total, 3) if total > 0 else 0.0


_models: dict[str, object] = {}


@contextlib.contextmanager
def _stdout_to_stderr():
    """Send everything written to stdout, including by C-level code, to stderr.

    The MCP server talks to the client over stdout, so any stray output there breaks the protocol.
    Ultralytics prints first-run settings messages through paths that a Python-level redirect
    misses, so the file descriptor itself is redirected.
    """
    sys.stdout.flush()
    saved = os.dup(1)
    try:
        os.dup2(2, 1)
        with contextlib.redirect_stdout(sys.stderr):
            yield
    finally:
        sys.stdout.flush()
        os.dup2(saved, 1)
        os.close(saved)


def load_model(weights: str | Path):
    """Load YOLO weights once and keep them in memory (loading takes seconds)."""
    key = str(weights)
    if key not in _models:
        if not Path(weights).is_file():
            raise VisionError("model_unavailable", f"YOLO weights not found at '{weights}'.")
        with _stdout_to_stderr():
            from ultralytics import YOLO  # slow import: only when actually needed

            model = YOLO(key)
        _models[key] = model
    return _models[key]


def detect(image_path: str | Path, weights: str | Path | None = None) -> dict:
    """Run YOLO on one image and return detections + confidence summary.

    Raises VisionError for problems the agent should handle (see error_type).
    """
    width, height = check_image(image_path)
    weights = weights or os.getenv("YOLO_WEIGHTS", DEFAULT_WEIGHTS)
    model = load_model(weights)
    try:
        with _stdout_to_stderr():
            result = model.predict(str(image_path), conf=MIN_CONFIDENCE, verbose=False)[0]
    except Exception as e:  # noqa: BLE001 - any inference crash becomes a structured error
        raise VisionError("inference_failed", f"YOLO inference failed: {e}") from e

    detections = []
    boxes = result.boxes
    for cls_id, conf, box in zip(boxes.cls.tolist(), boxes.conf.tolist(), boxes.xyxyn.tolist(),
                                 strict=True):
        name = model.names[int(cls_id)]
        x1, y1, x2, y2 = (round(v, 4) for v in box)
        detections.append({
            "class": name,
            "class_fr": FRENCH_NAMES.get(name, name),
            "confidence": round(float(conf), 3),
            "bbox_norm": [x1, y1, x2, y2],
            "area_ratio": round((x2 - x1) * (y2 - y1), 4),
        })
    detections.sort(key=lambda d: d["confidence"], reverse=True)

    return {
        "status": "ok",
        "image_path": str(image_path),
        "image_size": [width, height],
        "n_detections": len(detections),
        "detections": detections,
        "diseased_share_of_visible_leaves": diseased_share_of_visible_leaves(detections),
        "summary": summarize(detections),
    }
