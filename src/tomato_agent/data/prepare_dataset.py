"""Convert the PlantDoc dataset (CSV bounding boxes) to YOLO format, tomato classes only.

Usage (from the project root):
    python -m tomato_agent.data.prepare_dataset --src data/raw/plantdoc --out data/processed/tomato

Output:
    data/processed/tomato/images/{train,val}/*.jpg|png  exact copies of the originals
    data/processed/tomato/labels/{train,val}/*.txt   one line per box: class cx cy w h  (normalised 0-1)
    data/processed/tomato/data.yaml                  dataset description read by YOLO
    data/processed/tomato/stats.json                 number of images / boxes per class
"""

import argparse
import csv
import json
import shutil
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image

from tomato_agent.classes import CLASS_NAMES, PLANTDOC_TO_CANONICAL
from tomato_agent.data.download_plantdoc import safe_filename

MIN_BOX_PIXELS = 2  # boxes thinner than this are annotation errors
EXIF_ORIENTATION = 0x0112  # EXIF tag telling viewers to rotate the photo (1 = no rotation)
FORMAT_TO_EXT = {"JPEG": ".jpg", "PNG": ".png"}


def csv_box_to_yolo(row: dict, real_w: int, real_h: int) -> tuple[float, float, float, float] | None:
    """Convert one PlantDoc box (pixel corners) to YOLO (normalised centre + size).

    PlantDoc sometimes stores a wrong image size in the CSV, so the box is first
    rescaled to the REAL image size, then clipped to the image borders.
    Returns None for degenerate boxes.
    """
    sx = real_w / float(row["width"])
    sy = real_h / float(row["height"])
    x1, x2 = sorted((float(row["xmin"]) * sx, float(row["xmax"]) * sx))
    y1, y2 = sorted((float(row["ymin"]) * sy, float(row["ymax"]) * sy))
    x1, y1 = max(0.0, x1), max(0.0, y1)
    x2, y2 = min(float(real_w), x2), min(float(real_h), y2)
    if x2 - x1 < MIN_BOX_PIXELS or y2 - y1 < MIN_BOX_PIXELS:
        return None
    return (
        (x1 + x2) / 2 / real_w,
        (y1 + y2) / 2 / real_h,
        (x2 - x1) / real_w,
        (y2 - y1) / real_h,
    )


def load_tomato_annotations(csv_path: Path) -> dict[str, list[tuple[int, dict]]]:
    """Read a PlantDoc CSV and keep only tomato boxes, grouped by image file name."""
    boxes = defaultdict(list)
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = PLANTDOC_TO_CANONICAL.get(row["class"])
            if key is not None:
                boxes[row["filename"]].append((CLASS_NAMES.index(key), row))
    return boxes


def convert_split(src: Path, csv_name: str, img_dir: str, out: Path, split: str) -> dict:
    """Convert one split (train or val). Returns statistics for stats.json."""
    annotations = load_tomato_annotations(src / csv_name)
    (out / "images" / split).mkdir(parents=True, exist_ok=True)
    (out / "labels" / split).mkdir(parents=True, exist_ok=True)

    box_counts, skipped_images, skipped_rotated, dropped_boxes, n_images = Counter(), 0, 0, 0, 0
    for i, (fname, boxes) in enumerate(sorted(annotations.items())):
        stem = f"{split}_{i:04d}"
        src_path = src / img_dir / safe_filename(fname)
        try:
            with Image.open(src_path) as im:
                real_w, real_h = im.size
                img_format = im.format
                orientation = im.getexif().get(EXIF_ORIENTATION, 1)
        except (OSError, SyntaxError) as e:  # missing or corrupted image
            print(f"  skip {fname}: {e}")
            skipped_images += 1
            continue
        if orientation not in (0, 1):
            # Rotated phone photos: PlantDoc annotated some in raw orientation and some
            # in displayed orientation, so their boxes cannot be trusted -> excluded.
            skipped_rotated += 1
            continue
        if img_format not in FORMAT_TO_EXT:
            print(f"  skip {fname}: unsupported format {img_format}")
            skipped_images += 1
            continue
        if img_format == "JPEG" and not src_path.read_bytes().endswith(b"\xff\xd9"):
            # Truncated JPEG: YOLO would "repair" it by rewriting the file during training,
            # silently changing a DVC-tracked file -> excluded instead.
            print(f"  skip {fname}: truncated JPEG")
            skipped_images += 1
            continue
        # Byte-for-byte copy (no re-encoding): lossless and identical on every machine.
        shutil.copyfile(src_path, out / "images" / split / f"{stem}{FORMAT_TO_EXT[img_format]}")

        lines = []
        for cls_id, row in boxes:
            yolo_box = csv_box_to_yolo(row, real_w, real_h)
            if yolo_box is None:
                dropped_boxes += 1
                continue
            lines.append(f"{cls_id} " + " ".join(f"{v:.6f}" for v in yolo_box))
            box_counts[CLASS_NAMES[cls_id]] += 1
        (out / "labels" / split / f"{stem}.txt").write_text("\n".join(lines) + "\n")
        n_images += 1

    print(f"{split}: {n_images} images, {sum(box_counts.values())} boxes "
          f"({skipped_images} unreadable, {skipped_rotated} rotated excluded, {dropped_boxes} boxes dropped)")
    return {
        "images": n_images,
        "boxes": sum(box_counts.values()),
        "skipped_images": skipped_images,
        "skipped_rotated_images": skipped_rotated,
        "dropped_boxes": dropped_boxes,
        "boxes_per_class": {c: box_counts.get(c, 0) for c in CLASS_NAMES},
    }


def write_data_yaml(out: Path) -> None:
    """data.yaml tells YOLO where the images are and what each class id means.

    No 'path:' line on purpose: YOLO then uses the folder containing data.yaml,
    so the file is identical on every machine (Windows, Colab, CI).
    """
    lines = ["train: images/train", "val: images/val", "names:"]
    lines += [f"  {i}: {name}" for i, name in enumerate(CLASS_NAMES)]
    (out / "data.yaml").write_text("\n".join(lines) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--src", type=Path, default=Path("data/raw/plantdoc"))
    parser.add_argument("--out", type=Path, default=Path("data/processed/tomato"))
    args = parser.parse_args()

    if args.out.exists():
        shutil.rmtree(args.out)  # always rebuild from scratch: reproducible output
    stats = {
        "train": convert_split(args.src, "train_labels.csv", "TRAIN", args.out, "train"),
        "val": convert_split(args.src, "test_labels.csv", "TEST", args.out, "val"),
    }
    write_data_yaml(args.out)
    (args.out / "stats.json").write_text(json.dumps(stats, indent=2))
    print(f"Done -> {args.out / 'data.yaml'}")


if __name__ == "__main__":
    main()
