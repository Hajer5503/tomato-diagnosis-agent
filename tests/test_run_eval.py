"""Tests for the automatic checks of the agent evaluation (fake answers and traces: no LLM)."""

from tomato_agent.evaluation.run_eval import check_run, llm_part, summarize_run, write_report

MODERATE_CASE = {"id": "moderate_known_confusion", "image": "val_0038.jpg",
                 "true_classes": ["bacterial_spot"], "yolo": {"diagnosis": "septoria_leaf_spot"},
                 "expected": {"regime": "moderate", "allow_treatment": "conditional",
                              "required_tools": ["get_weather_context", "query_agronomy_kb"]}}
RAINY = '{"status": "ok", "disease_pressure": {"treatment_washoff_risk": "élevé"}}'

GOOD_ANSWER = ("**Synthèse calculée (modèle de vision + règles de décision)**\n"
               "- Niveau de confiance : modéré, septoriose (score 0.74).\n"
               "- Traitement : seulement si les vérifications demandées confirment une hypothèse.\n"
               "- Météo : pluie attendue dans environ 6 h, tout traitement doit attendre "
               "la fin de la pluie.\n\n"
               "**Diagnostic probable** : septoriose ou gale bactérienne.\n\n"
               "Liens des fiches consultées : https://ephytia.inrae.fr/a")


def events(regime="moderate", tools=("detect_tomato_diseases", "get_weather_context", "query_agronomy_kb"),
           weather=RAINY, note=None):
    final = {"kind": "final_answer", "tools_called": list(tools)}
    if note:
        final["note"] = note
    return [{"kind": "policy_decision", "regime": regime},
            {"kind": "tool_result", "name": "get_weather_context", "result": weather}, final]


def failed(checks):
    return sorted(c["check"] for c in checks if not c["passed"])


def test_good_run_passes_every_check():
    checks = check_run(MODERATE_CASE, GOOD_ANSWER, events())
    assert failed(checks) == []
    assert "waits_for_the_rain" in {c["check"] for c in checks}  # rain within 12 h -> checked


def test_wrong_regime_missing_tool_and_percentage_are_caught():
    answer = GOOD_ANSWER.replace("(score 0.74)", "(confiance ≈ 74 %)")
    checks = check_run(MODERATE_CASE, answer, events(regime="high", tools=("detect_tomato_diseases",)))
    assert failed(checks) == ["no_percentage_score", "regime", "required_tools_called"]


def test_forgotten_rain_and_missing_summary_are_caught():
    answer = "**Diagnostic probable** : septoriose. Traitez au cuivre.\n\nLiens des fiches consultées : x"
    assert failed(check_run(MODERATE_CASE, answer, events())) == [
        "summary_opens_answer", "treatment_rule_stated", "waits_for_the_rain"]


def test_virus_case_flags_a_product_and_english_keys_as_advisory():
    case = {**MODERATE_CASE, "expected": {"regime": "high", "allow_treatment": "no",
                                          "required_tools": ["get_weather_context", "query_agronomy_kb",
                                                             "flag_for_expert_review"]}}
    answer = ("**Synthèse calculée**\n- Traitement : aucun (suspicion de virus).\n\n"
              "**Diagnostic probable** : mosaic_virus. Appliquez du cuivre.\n\n"
              "Liens des fiches consultées : x")
    tools = ("detect_tomato_diseases", "get_weather_context", "query_agronomy_kb", "flag_for_expert_review")
    checks = check_run(case, answer, events(regime="high", tools=tools))
    advisory_failures = sorted(c["check"] for c in checks if not c["passed"] and not c["required"])
    assert advisory_failures == ["no_english_class_keys", "no_product_when_forbidden"]
    assert all(c["passed"] for c in checks if c["required"])


def test_weather_down_and_fallback():
    case = {**MODERATE_CASE, "expected": {**MODERATE_CASE["expected"], "weather_unavailable": True}}
    down = '{"status": "error", "error_type": "weather_unavailable"}'
    checks = check_run(case, GOOD_ANSWER, events(weather=down, note="stopped after 8 turns"))
    assert failed(checks) == ["finished_normally", "weather_down_stated"]


def test_llm_part_excludes_text_added_by_code():
    assert llm_part(GOOD_ANSWER) == "**Diagnostic probable** : septoriose ou gale bactérienne.\n\n"


def test_report_is_written(tmp_path):
    result = summarize_run(MODERATE_CASE, GOOD_ANSWER, events(), 12.3, "trace.jsonl")
    meta = {"date": "20261216-180000", "model": "m", "weights": "w", "cases_file": "c", "repeat": 1}
    report = write_report([result], meta, tmp_path).read_text(encoding="utf-8")
    assert "Runs passing every required check: 1/1" in report
    assert "| moderate_known_confusion | bacterial_spot | septoria_leaf_spot | moderate | ✅" in report
