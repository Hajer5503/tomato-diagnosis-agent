"""Tests for the decision policy: every boundary of the spec's decision matrix."""

import pytest

from tomato_agent.agent.policy import Thresholds, decide, load_known_confusions, load_thresholds


def yolo(*scores, status="ok"):
    """Fake detect_tomato_diseases output from (class, confidence) pairs."""
    ranked = sorted(({"class": c, "confidence": v} for c, v in scores), key=lambda d: -d["confidence"])
    return {"status": status, "summary": {"classes_ranked": ranked}}


# ---------- the three regimes of the spec ----------

def test_spec_scenario_pontoise_is_moderate():
    # mildiou 0.61 vs alternariose 0.54: c_max < 0.80 and delta_c = 0.07
    d = decide(yolo(("late_blight", 0.61), ("early_blight", 0.54)))
    assert d.regime == "moderate"
    assert (d.diagnosis, d.second_candidate) == ("late_blight", "early_blight")
    assert d.delta_c == pytest.approx(0.07)
    assert d.required_tools == ["get_weather_context", "query_agronomy_kb"]
    assert d.allow_treatment == "conditional"
    assert "duvet blanchâtre" in d.questions_for_farmer[0]    # the spec's verification question
    assert "anneaux concentriques" in d.questions_for_farmer[1]


def test_high_confidence_direct_diagnosis():
    d = decide(yolo(("septoria_leaf_spot", 0.91), ("early_blight", 0.30)))
    assert d.regime == "high"
    assert d.allow_treatment == "yes"
    assert d.questions_for_farmer == []


def test_low_confidence_precaution():
    d = decide(yolo(("late_blight", 0.31)))
    assert d.regime == "low"
    assert d.diagnosis is None
    assert d.allow_treatment == "no"
    assert d.required_tools == ["flag_for_expert_review"]
    assert "lumière naturelle" in d.questions_for_farmer[0]


def test_no_detection_is_low():
    d = decide(yolo())
    assert d.regime == "low"
    assert d.required_tools == ["flag_for_expert_review"]


def test_failed_detection_is_low():
    d = decide({"status": "error", "error_type": "invalid_image"})
    assert d.regime == "low"
    assert "invalid_image" in d.reasons[0]


# ---------- exact boundaries (>= vs <) ----------

@pytest.mark.parametrize(
    "c1, c2, regime",
    [
        (0.80, 0.60, "high"),       # c_max exactly 0.80 and delta exactly 0.20 -> high
        (0.80, 0.61, "moderate"),   # delta 0.19 < 0.20 -> ambiguous even with high c_max
        (0.95, 0.80, "moderate"),   # very confident but two close diseases
        (0.79, 0.10, "moderate"),   # just below 0.80
        (0.45, 0.10, "moderate"),   # c_max exactly 0.45 -> still moderate
        (0.44, 0.10, "low"),        # just below 0.45
    ],
)
def test_boundaries(c1, c2, regime):
    assert decide(yolo(("late_blight", c1), ("early_blight", c2))).regime == regime


# ---------- refinement 1: healthy leaves are not a competing hypothesis ----------

def test_sick_leaf_next_to_healthy_leaves_is_not_ambiguous():
    # Raw spec arithmetic would say delta_c = 0.90 - 0.85 = 0.05 -> ambiguous. But the photo
    # simply shows several leaves: one sick, others healthy. The plant IS sick.
    d = decide(yolo(("late_blight", 0.90), ("healthy", 0.85)))
    assert d.regime == "high"
    assert d.diagnosis == "late_blight"


def test_confident_healthy_photo():
    d = decide(yolo(("healthy", 0.92)))
    assert (d.regime, d.diagnosis, d.allow_treatment) == ("high", "healthy", "no")


def test_unsure_healthy_photo_is_low():
    assert decide(yolo(("healthy", 0.50))).regime == "low"


# ---------- refinement 2: viruses always go to an expert ----------

def test_confident_virus_still_goes_to_expert():
    d = decide(yolo(("yellow_leaf_curl_virus", 0.93)))
    assert d.regime == "high"
    assert d.allow_treatment == "no"
    assert "flag_for_expert_review" in d.required_tools


# ---------- thresholds come from the config file ----------

def test_project_config_matches_the_spec():
    assert load_thresholds("configs/policy.yaml") == Thresholds(0.80, 0.45, 0.20)


def test_custom_thresholds_change_the_regime():
    strict = Thresholds(high_confidence=0.95, low_confidence=0.45, min_gap=0.20)
    assert decide(yolo(("late_blight", 0.90)), strict).regime == "moderate"


def test_inconsistent_thresholds_are_rejected(tmp_path):
    bad = tmp_path / "policy.yaml"
    bad.write_text("high_confidence: 0.40\nlow_confidence: 0.45\nmin_gap: 0.2\n")
    with pytest.raises(ValueError):
        load_thresholds(bad)
# ---------- refinement 3: known confusions measured on validation data ----------

def test_first_live_run_case_septoria_alone():
    # Real case: val_0000.jpg is bacterial spot, YOLO said septoria 0.74 and nothing else.
    confusions = load_known_confusions("configs/known_confusions.yaml")
    d = decide(yolo(("septoria_leaf_spot", 0.74)), known_confusions=confusions)
    assert d.regime == "moderate"
    assert d.second_candidate == "bacterial_spot"
    assert "2-3 mm" in d.questions_for_farmer[1]  # the bacterial spot check
    assert any("often predicted" in r for r in d.reasons)


def test_known_confusion_does_not_replace_a_real_competitor():
    d = decide(yolo(("septoria_leaf_spot", 0.70), ("early_blight", 0.60)),
               known_confusions={"septoria_leaf_spot": "bacterial_spot"})
    assert d.second_candidate == "early_blight"


def test_known_confusion_does_not_change_a_high_confidence_regime():
    d = decide(yolo(("septoria_leaf_spot", 0.92)), known_confusions={"septoria_leaf_spot": "bacterial_spot"})
    assert d.regime == "high"


def test_confusions_file_only_uses_known_classes(tmp_path):
    bad = tmp_path / "c.yaml"
    bad.write_text("septoria_leaf_spot: oidium\n")
    with pytest.raises(ValueError):
        load_known_confusions(bad)
