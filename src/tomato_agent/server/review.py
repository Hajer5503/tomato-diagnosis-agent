"""Human-in-the-loop: the queue of cases an agronomist must review.

When the agent stays uncertain, it does not guess: it saves the case here.
Each case = one line in review_queue/queue.jsonl + a copy of the photo.
Later, an expert labels the photo; labelled photos become new training data for YOLO
(active learning: the model improves exactly where it was unsure).

Show the queue (from the project root):
    python -m tomato_agent.server.review
"""

import hashlib
import json
import os
import shutil
import uuid
from datetime import UTC, datetime
from pathlib import Path

# Overridable so evaluation runs (Phase 6) can use their own queue instead of the real one.
REVIEW_DIR = Path(os.getenv("REVIEW_QUEUE_DIR", "review_queue"))
QUEUE_FILE = "queue.jsonl"


class ReviewError(Exception):
    """A problem the agent can reason about."""

    def __init__(self, error_type: str, message: str):
        super().__init__(message)
        self.error_type = error_type
        self.message = message


def new_case_id() -> str:
    """Sortable and unique: 20261214-191502-a1b2c3."""
    return datetime.now(UTC).strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]


def image_sha256(path: Path) -> str | None:
    """Content hash of a photo, or None when the file is missing."""
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def flag_case(image_path: str, yolo_output: dict, reason: str, review_dir: Path | None = None) -> dict:
    """Save one case for expert review. Returns the saved record.

    The same photo is queued once while its case is still pending: a retried evaluation run,
    or a farmer sending the same photo twice, returns the existing case instead of a duplicate.
    """
    if not reason or not reason.strip():
        raise ReviewError("invalid_reason", "A reason is required so the expert knows what to check.")
    review_dir = review_dir or REVIEW_DIR  # read at call time (tests replace REVIEW_DIR)
    sha = image_sha256(Path(image_path))
    if sha is not None:
        for existing in load_queue(review_dir):
            if existing.get("status") == "pending" and existing.get("image_sha256") == sha:
                return existing
    case_id = new_case_id()

    stored_image = None
    source = Path(image_path)
    try:
        (review_dir / "images").mkdir(parents=True, exist_ok=True)
        if source.is_file():  # keep a copy: the farmer may delete or move the original
            stored_image = review_dir / "images" / f"{case_id}{source.suffix.lower()}"
            shutil.copy2(source, stored_image)

        summary = (yolo_output or {}).get("summary", {})
        record = {
            "case_id": case_id,
            "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "status": "pending",
            "reason": reason.strip(),
            "image_path": str(image_path),
            "image_sha256": sha,
            "stored_image": stored_image.as_posix() if stored_image else None,
            "yolo_top_class": summary.get("top_class"),
            "yolo_c_max": summary.get("c_max"),
            "yolo_delta_c": summary.get("delta_c"),
            "yolo_output": yolo_output,
            "expert_label": None,  # filled in by the agronomist
        }
        with open(review_dir / QUEUE_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError as e:
        raise ReviewError("queue_unavailable", f"Could not save the case ({e}).") from e
    return record


def load_queue(review_dir: Path | None = None) -> list[dict]:
    """All saved cases, oldest first."""
    queue = (review_dir or REVIEW_DIR) / QUEUE_FILE
    if not queue.exists():
        return []
    return [json.loads(line) for line in queue.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    cases = load_queue()
    pending = [c for c in cases if c["status"] == "pending"]
    print(f"{len(cases)} cases in the review queue, {len(pending)} pending:")
    for c in pending:
        print(f"  {c['case_id']}  top={c['yolo_top_class']}  c_max={c['yolo_c_max']}  reason: {c['reason']}")


if __name__ == "__main__":
    main()
