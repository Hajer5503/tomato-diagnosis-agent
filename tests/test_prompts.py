"""Tests for the code-computed summary that opens every answer."""

from tomato_agent.agent.policy import decide
from tomato_agent.agent.prompts import SYSTEM_PROMPT, computed_summary

RAIN_SOON = {"status": "ok", "hours_until_next_rain": 6,
             "disease_pressure": {"treatment_washoff_risk": "élevé"}}
DRY = {"status": "ok", "hours_until_next_rain": None,
       "disease_pressure": {"treatment_washoff_risk": "faible"}}


def yolo(*classes):
    ranked = [{"class": c, "confidence": v} for c, v in classes]
    return {"status": "ok", "summary": {"classes_ranked": ranked}}


def test_live_run_case_moderate_with_known_confusion():
    # val_0000.jpg: septoria 0.74 alone; the LLM once called this "confiance élevée"
    d = decide(yolo(("septoria_leaf_spot", 0.74)), known_confusions={"septoria_leaf_spot": "bacterial_spot"})
    text = computed_summary(d, RAIN_SOON)
    assert "Niveau de confiance : modéré, septoriose (score 0.74)" in text
    assert "gale bactérienne, non détectée" in text
    assert "attendre la fin de la pluie" in text
    assert "%" not in text


def test_spec_scenario_pontoise_shows_both_scores():
    text = computed_summary(decide(yolo(("late_blight", 0.61), ("early_blight", 0.54))), DRY)
    assert "mildiou (score 0.61)" in text
    assert "alternariose (score 0.54)" in text
    assert "pas de pluie annoncée" in text


def test_weather_down_is_stated():
    text = computed_summary(decide(yolo(("late_blight", 0.92))), {"status": "error"})
    assert "Météo : indisponible" in text


def test_virus_gets_no_treatment_and_an_expert():
    text = computed_summary(decide(yolo(("mosaic_virus", 0.91))), DRY)
    assert "suspicion de virus" in text
    assert "Examen par un expert demandé" in text
    assert "Météo" not in text  # no spray, so no spray timing


def test_corrupted_photo():
    text = computed_summary(decide({"status": "error", "error_type": "invalid_image"}))
    assert "faible, aucune maladie reconnue" in text
    assert "aucun traitement recommandé" in text


def test_prompt_forbids_invented_observations_and_contradictions():
    assert "You cannot see the photo" in SYSTEM_PROMPT
    assert "Never contradict it" in SYSTEM_PROMPT
