"""Measure which diseases the vision model confuses, and update configs/known_confusions.yaml.

For every validation image, the true boxes (YOLO label files) are matched one-to-one with
the boxes predicted by the SAME detect() the MCP server uses. A true box matched by a box
of another class is a confusion; a true box matched by nothing is "missed".

    python -m tomato_agent.evaluation.confusions            # measure + rewrite the YAML
    python -m tomato_agent.evaluation.confusions --dry-run  # measure only

The decision policy reads the YAML: when YOLO proposes a disease with moderate confidence
and nothing else, the agent also investigates the disease it is often mistaken for.
"""

import argparse
import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from tomato_agent.classes import CLASS_NAMES, FRENCH_NAMES

VAL_IMAGES = Path("data/processed/tomato/images/val")
VAL_LABELS = Path("data/processed/tomato/labels/val")
OUTPUT_YAML = Path("configs/known_confusions.yaml")
REPORT_JSON = Path("reports/confusions.json")
IOU_THRESHOLD = 0.5    # a prediction "covers" a true box above this overlap
CONF_THRESHOLD = 0.25  # predictions kept for the matrix (the usual YOLO value)
MIN_SHARE = 0.30       # a confusion is "known" if it concerns at least 30 % of the true boxes...
MIN_SUPPORT = 3        # ...and at least 3 boxes (fewer is noise on a 68-image validation set)
MISSED = "missed"


def yolo_to_xyxy(xc: float, yc: float, w: float, h: float) -> list[float]:
    """YOLO label box (centre, width, height) -> corners, all normalised to [0, 1]."""
    return [xc - w / 2, yc - h / 2, xc + w / 2, yc + h / 2]


def iou(a: list[float], b: list[float]) -> float:
    """Intersection over union of two [x1, y1, x2, y2] boxes."""
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def read_labels(label_file: Path) -> list[tuple[str, list[float]]]:
    """True boxes of one image: [(class name, [x1, y1, x2, y2]), ...]. No file = no box."""
    if not label_file.exists():
        return []
    boxes = []
    for line in label_file.read_text(encoding="utf-8").split("\n"):
        if line.strip():
            cls, *xywh = line.split()
            boxes.append((CLASS_NAMES[int(cls)], yolo_to_xyxy(*map(float, xywh))))
    return boxes


def match_boxes(truth: list[tuple[str, list[float]]], predicted: list[tuple[str, list[float]]],
                iou_threshold: float = IOU_THRESHOLD) -> list[tuple[str, str]]:
    """Pair each true box with at most one predicted box (best overlaps first).

    Returns (true class, predicted class or "missed") for every true box. The class is
    ignored when matching: that is what lets a confusion show up.
    """
    overlaps = [(iou(t[1], p[1]), ti, pi) for ti, t in enumerate(truth) for pi, p in enumerate(predicted)]
    matched: dict[int, str] = {}
    used: set[int] = set()
    for overlap, ti, pi in sorted(overlaps, reverse=True):
        if overlap < iou_threshold:
            break
        if ti not in matched and pi not in used:
            matched[ti] = predicted[pi][0]
            used.add(pi)
    return [(cls, matched.get(i, MISSED)) for i, (cls, _) in enumerate(truth)]


def confusion_counts(pairs: list[tuple[str, str]]) -> dict[str, Counter]:
    """True class -> Counter of predicted classes."""
    counts: dict[str, Counter] = defaultdict(Counter)
    for true_cls, pred_cls in pairs:
        counts[true_cls][pred_cls] += 1
    return dict(counts)


def healthy_or_self(true_cls: str, pred_cls: str) -> bool:
    """Not a confusion between two diseases: same class, or a healthy leaf involved."""
    return true_cls == pred_cls or "healthy" in (true_cls, pred_cls)


def known_confusions(counts: dict[str, Counter], min_share: float = MIN_SHARE,
                     min_support: int = MIN_SUPPORT) -> dict[str, dict]:
    """Predicted disease -> the disease it is most often mistaken for (with the numbers).

    'healthy' is left out on both sides: the policy only reasons about diseases.
    """
    found: dict[str, dict] = {}
    for true_cls, row in counts.items():
        total = sum(row.values())
        for pred_cls, n in row.items():
            if healthy_or_self(true_cls, pred_cls) or pred_cls == MISSED:
                continue
            share = n / total
            if share >= min_share and n >= min_support:
                best = found.get(pred_cls)
                if best is None or share > best["share"]:
                    found[pred_cls] = {"mistaken_for": true_cls, "share": round(share, 2),
                                       "boxes": n, "true_boxes": total}
    return dict(sorted(found.items()))


def measure(images_dir: Path = VAL_IMAGES, labels_dir: Path = VAL_LABELS,
            conf_threshold: float = CONF_THRESHOLD) -> list[tuple[str, str]]:
    """Run the real model on every validation image and match its boxes with the truth."""
    from tomato_agent.server.vision import detect  # loads YOLO: only when really measuring

    pairs = []
    images = sorted(p for p in images_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    for i, image in enumerate(images, start=1):
        truth = read_labels(labels_dir / f"{image.stem}.txt")
        predicted = [(d["class"], d["bbox_norm"]) for d in detect(image)["detections"]
                     if d["confidence"] >= conf_threshold]
        pairs += match_boxes(truth, predicted)
        print(f"\r{i}/{len(images)} images", end="", flush=True)
    print()
    return pairs


def to_yaml(confusions: dict[str, dict], model_name: str) -> str:
    """The YAML read by the policy, with the measured numbers as comments."""
    lines = ["# Diseases the vision model often confuses, MEASURED on the validation set.",
             f"# Generated by `python -m tomato_agent.evaluation.confusions` on {date.today()}",
             f"# for {model_name}: a true box counts as confused when a box of another class covers",
             f"# it (IoU >= {IOU_THRESHOLD}, confidence >= {CONF_THRESHOLD}); kept if >= {MIN_SHARE:.0%} "
             f"of the true boxes and >= {MIN_SUPPORT} boxes.",
             "# Format: predicted class -> disease it is often mistaken for.", ""]
    for pred_cls, c in confusions.items():
        lines.append(f"{pred_cls}: {c['mistaken_for']}  # {c['boxes']}/{c['true_boxes']} true "
                     f"{FRENCH_NAMES[c['mistaken_for']]} boxes were predicted {FRENCH_NAMES[pred_cls]} "
                     f"({c['share']:.0%})")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure the model's confusions on the validation set.")
    parser.add_argument("--dry-run", action="store_true", help="print the result, do not rewrite the YAML")
    parser.add_argument("--model-name", default="models/best.pt (yolo11m, run colab-yolo11m)")
    args = parser.parse_args()

    counts = confusion_counts(measure())
    confusions = known_confusions(counts)

    print("\nTrue class -> what the model predicted on its boxes:")
    for true_cls in CLASS_NAMES:
        row = counts.get(true_cls, Counter())
        total = sum(row.values())
        detail = ", ".join(f"{p} {n}" for p, n in row.most_common())
        print(f"  {true_cls:<24} {total:>3} boxes: {detail}")
    print("\nKnown confusions kept:", json.dumps(confusions, indent=2) if confusions else "none")

    REPORT_JSON.parent.mkdir(exist_ok=True)
    REPORT_JSON.write_text(json.dumps({"counts": {k: dict(v) for k, v in counts.items()},
                                       "known_confusions": confusions}, indent=2), encoding="utf-8")
    if not args.dry_run:
        OUTPUT_YAML.write_text(to_yaml(confusions, args.model_name), encoding="utf-8")
        print(f"\n{OUTPUT_YAML} rewritten. Review it with: git diff {OUTPUT_YAML}")


if __name__ == "__main__":
    main()
