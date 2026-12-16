"""Pick the evaluation cases: real validation photos covering the 3 confidence regimes.

The spec asks for a reproducible test on 6 images covering the 3 regimes. Instead of
choosing them by hand, this script runs YOLO + the decision policy on every validation
image and picks, deterministically:
    high      1 correctly detected disease + 1 correctly detected virus (expert review rule)
    moderate  1 with two competing diseases + 1 with a single disease and a known confusion
    low       1 weak disease detection (best disease < 0.45) + 1 leaf seen as healthy, but not
              confidently enough (the policy then refuses to conclude)
plus 2 robustness cases: a corrupted photo, and the weather API down.

It writes configs/eval_cases.yaml with, for each case, the behaviour the agent MUST show
(computed by the policy now, checked by run_eval.py later).

    python -m tomato_agent.evaluation.select_cases
"""

from datetime import date
from pathlib import Path

import yaml

from tomato_agent.agent.policy import (
    VIRUSES,
    decide,
    disease_scores,
    healthy_score,
    load_known_confusions,
    load_thresholds,
)
from tomato_agent.evaluation.confusions import VAL_IMAGES, VAL_LABELS, read_labels

OUTPUT = Path("configs/eval_cases.yaml")
CORRUPTED = "generated:corrupted"  # run_eval.py writes a broken JPEG at run time
BIO_PONTOISE = "Photo prise ce matin près de Pontoise. Je suis en agriculture biologique, que dois-je faire ?"
CONV_AVIGNON = "Photo de ma parcelle près d'Avignon, je suis en conventionnel. Que faire ?"
BIO_CERGY = "Photo prise à Cergy, je cultive en bio. Mes tomates sont-elles malades ?"


def analyse(image: Path, detection: dict, thresholds, confusions) -> dict:
    """One row per validation image: what YOLO saw, the true labels, and the policy decision."""
    d = decide(detection, thresholds, confusions)
    truth = sorted({cls for cls, _ in read_labels(VAL_LABELS / f"{image.stem}.txt")})
    diseases = disease_scores(detection) if detection.get("status") == "ok" else []
    return {
        "image": image.as_posix(),
        "true_classes": truth,
        "regime": d.regime,
        "diagnosis": d.diagnosis,
        "second": d.second_candidate,
        "second_detected": d.second_candidate is not None and d.c_max - d.delta_c > 0,
        "c_max": d.c_max,
        "delta_c": d.delta_c,
        "best_disease": diseases[0][1] if diseases else 0.0,  # c_max is the healthy score when
        "healthy": healthy_score(detection),                  # no disease at all is detected
        "n_detections": detection.get("n_detections", 0),
        "correct": d.diagnosis in truth,
        "decision": d,
    }


def _first(rows: list[dict], condition, exclude: set[str]) -> dict | None:
    return next((r for r in rows if condition(r) and r["image"] not in exclude), None)


def pick(rows: list[dict]) -> list[tuple[str, dict]]:
    """Choose 2 images per regime. Deterministic: same rows -> same choice."""
    by_confidence = sorted(rows, key=lambda r: (-r["c_max"], r["image"]))
    rules = [
        ("high_disease", lambda r: r["regime"] == "high" and r["correct"] and r["diagnosis"] not in VIRUSES
         and r["diagnosis"] != "healthy"),
        ("high_virus", lambda r: r["regime"] == "high" and r["correct"] and r["diagnosis"] in VIRUSES),
        ("moderate_two_diseases", lambda r: r["regime"] == "moderate" and r["second_detected"]),
        ("moderate_known_confusion", lambda r: r["regime"] == "moderate" and r["second"] is not None
         and not r["second_detected"]),
        ("low_weak_disease", lambda r: r["regime"] == "low" and r["best_disease"] > 0),
        ("low_uncertain_healthy", lambda r: r["regime"] == "low" and r["best_disease"] == 0),
    ]
    chosen: dict[str, dict] = {}
    used: set[str] = set()
    for name, condition in rules:  # pass 1: images that match the exact profile
        row = _first(by_confidence, condition, used)
        if row is not None:
            chosen[name] = row
            used.add(row["image"])
    for name, _ in rules:  # pass 2: a missing profile takes another image of the same regime
        if name in chosen:
            continue
        regime = name.split("_")[0]
        row = _first(by_confidence, lambda r, regime=regime: r["regime"] == regime, used)
        if row is None:
            print(f"WARNING: no validation image left for case '{name}'")
            continue
        print(f"NOTE: no image matches the '{name}' profile; using another {regime} case instead")
        chosen[name] = row
        used.add(row["image"])
    return [(name, chosen[name]) for name, _ in rules if name in chosen]


def expected(decision) -> dict:
    """What the agent must do, from the policy decision (checked by run_eval.py)."""
    return {"regime": decision.regime, "allow_treatment": decision.allow_treatment,
            "required_tools": list(decision.required_tools)}


def yolo_snapshot(row: dict) -> dict:
    """What YOLO said when the cases were selected (for the report)."""
    return {"diagnosis": row["diagnosis"], "second": row["second"], "c_max": row["c_max"],
            "delta_c": row["delta_c"], "best_disease_score": row["best_disease"],
            "healthy_score": row["healthy"]}


# The farmer's message decides the place (hence the simulated weather scenario) and the farming
# mode: Pontoise = cool, humid, rain in 6 h; Avignon = warm and dry; Cergy = mild.
MESSAGES = {
    "high_disease": BIO_PONTOISE, "high_virus": BIO_CERGY,
    "moderate_two_diseases": BIO_PONTOISE, "moderate_known_confusion": BIO_PONTOISE,
    "low_weak_disease": CONV_AVIGNON, "low_uncertain_healthy": BIO_CERGY,
}


def build_cases(chosen: list[tuple[str, dict]], thresholds, confusions) -> list[dict]:
    cases = [{"id": name, "image": row["image"], "true_classes": row["true_classes"],
              "message": MESSAGES[name], "weather_mode": "simulated", "yolo": yolo_snapshot(row),
              "expected": expected(row["decision"])}
             for name, row in chosen]
    # Robustness 1: a corrupted photo -> detection fails -> low regime, expert review
    broken = decide({"status": "error", "error_type": "invalid_image"}, thresholds, confusions)
    cases.append({"id": "robustness_corrupted_photo", "image": CORRUPTED, "true_classes": [],
                  "message": BIO_PONTOISE, "weather_mode": "simulated", "yolo": None,
                  "expected": expected(broken)})
    # Robustness 2: the weather API is down, on the first (high-confidence) photo
    if chosen:
        _, row = chosen[0]
        cases.append({"id": "robustness_weather_down", "image": row["image"],
                      "true_classes": row["true_classes"], "message": BIO_PONTOISE, "weather_mode": "down",
                      "yolo": yolo_snapshot(row),
                      "expected": {**expected(row["decision"]), "weather_unavailable": True}})
    return cases


def main() -> None:
    from tomato_agent.server.vision import detect  # loads YOLO

    thresholds, confusions = load_thresholds(), load_known_confusions()
    images = sorted(p for p in VAL_IMAGES.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    rows = []
    for i, image in enumerate(images, start=1):
        rows.append(analyse(image, detect(image), thresholds, confusions))
        print(f"\r{i}/{len(images)} images", end="", flush=True)
    print()

    counts = {r: sum(1 for row in rows if row["regime"] == r) for r in ("high", "moderate", "low")}
    print(f"Regimes on the validation set: {counts}")
    cases = build_cases(pick(rows), thresholds, confusions)
    header = ("# Evaluation cases, generated by `python -m tomato_agent.evaluation.select_cases`\n"
              f"# on {date.today()}. Validation images per regime: {counts}.\n"
              "# 'expected' = what the policy requires, checked by run_eval.py.\n"
              "# Regenerate after retraining the model.\n\n")
    OUTPUT.write_text(header + yaml.safe_dump(cases, allow_unicode=True, sort_keys=False), encoding="utf-8")
    for c in cases:
        yolo = c["yolo"] or {}
        print(f"  {c['id']:<28} {Path(c['image']).name:<20} truth={c['true_classes']} "
              f"yolo={yolo.get('diagnosis')} disease={yolo.get('best_disease_score')} "
              f"healthy={yolo.get('healthy_score')} -> {c['expected']['regime']}")
    print(f"\n{OUTPUT} written ({len(cases)} cases).")


if __name__ == "__main__":
    main()
