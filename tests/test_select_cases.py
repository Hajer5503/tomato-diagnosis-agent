"""Tests for the choice of evaluation cases (fake rows: no model needed)."""

import yaml

from tomato_agent.agent.policy import Thresholds, decide
from tomato_agent.evaluation.select_cases import CORRUPTED, build_cases, pick


def row(image, regime, diagnosis=None, c_max=0.0, second=None, second_detected=False, correct=True,
        best_disease=None, healthy=0.0):
    yolo = {"status": "ok", "summary": {"classes_ranked": []}}
    return {"image": image, "true_classes": [diagnosis] if diagnosis else [], "regime": regime,
            "diagnosis": diagnosis, "second": second, "second_detected": second_detected,
            "c_max": c_max, "delta_c": c_max, "correct": correct, "n_detections": 1,
            "best_disease": c_max if best_disease is None else best_disease, "healthy": healthy,
            "decision": decide(yolo)}


ROWS = [
    row("a.jpg", "high", "late_blight", 0.95),
    row("b.jpg", "high", "late_blight", 0.90, correct=False),  # wrong diagnosis: not a showcase
    row("c.jpg", "high", "mosaic_virus", 0.85),
    row("d.jpg", "moderate", "late_blight", 0.61, second="early_blight", second_detected=True),
    row("e.jpg", "moderate", "septoria_leaf_spot", 0.74, second="bacterial_spot"),
    row("f.jpg", "low", None, 0.30),                                 # weak disease detection
    row("g.jpg", "low", None, 0.69, best_disease=0.0, healthy=0.69),  # healthy, but not sure enough
]


def test_two_cases_per_regime_with_the_intended_profiles():
    chosen = dict(pick(ROWS))
    assert {name: r["image"] for name, r in chosen.items()} == {
        "high_disease": "a.jpg", "high_virus": "c.jpg",
        "moderate_two_diseases": "d.jpg", "moderate_known_confusion": "e.jpg",
        "low_weak_disease": "f.jpg", "low_uncertain_healthy": "g.jpg",
    }


def test_choice_is_deterministic():
    assert pick(ROWS) == pick(list(reversed(ROWS)))


def test_missing_profile_falls_back_to_the_same_regime():
    rows = [r for r in ROWS if r["image"] != "c.jpg"]  # no virus detected with high confidence
    chosen = dict(pick(rows))
    assert chosen["high_virus"]["image"] == "b.jpg"


def test_robustness_cases_are_added_and_yaml_is_valid():
    cases = build_cases(pick(ROWS), Thresholds(), {})
    ids = [c["id"] for c in cases]
    assert ids[-2:] == ["robustness_corrupted_photo", "robustness_weather_down"]
    corrupted = cases[-2]
    assert corrupted["image"] == CORRUPTED
    assert corrupted["expected"]["regime"] == "low"
    assert "flag_for_expert_review" in corrupted["expected"]["required_tools"]
    assert cases[-1]["weather_mode"] == "down" and cases[-1]["expected"]["weather_unavailable"]
    assert yaml.safe_load(yaml.safe_dump(cases, allow_unicode=True)) == cases


def test_uncertain_healthy_leaf_is_not_taken_as_a_weak_disease():
    # Live case: val_0029 (truly healthy) has c_max 0.695 = its HEALTHY score, no disease at all
    rows = [r for r in ROWS if r["image"] != "f.jpg"]
    chosen = dict(pick(rows))
    assert chosen["low_uncertain_healthy"]["image"] == "g.jpg"
    assert "low_weak_disease" not in chosen or chosen["low_weak_disease"]["best_disease"] > 0
