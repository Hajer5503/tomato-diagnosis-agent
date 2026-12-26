"""Guards added after the Phase 6.3 baseline: code fixes what the LLM got wrong in live runs."""

from tomato_agent.agent.policy import decide, expert_reason
from tomato_agent.agent.prompts import clean_llm_text, computed_summary, policy_message
from tomato_agent.evaluation.run_eval import check_run


def healthy_only(score: float) -> dict:
    """YOLO saw no disease, only a healthy leaf with this confidence (val_0029 in the baseline)."""
    return {"status": "ok", "summary": {"c_max": score, "delta_c": score, "top_class": "healthy",
                                        "second_class": None, "classes_ranked": [
                                            {"class": "healthy", "confidence": score}]}}


def test_healthy_uncertain_when_healthy_score_is_below_threshold():
    d = decide(healthy_only(0.695))
    assert d.regime == "low" and d.healthy_uncertain is True
    assert "0.70" in d.reasons[0] or "0.69" in d.reasons[0]  # the number is in the reason


def test_no_detection_at_all_is_not_healthy_uncertain():
    d = decide(healthy_only(0.0))
    assert d.regime == "low" and d.healthy_uncertain is False


def test_healthy_uncertain_instruction_forbids_removing_leaves():
    msg = policy_message(decide(healthy_only(0.695)))
    assert "Do NOT advise removing any leaf" in msg
    assert "the worst leaves" not in msg


def test_healthy_uncertain_summary_does_not_claim_a_disease_score():
    text = computed_summary(decide(healthy_only(0.695)), None)
    assert "feuille saine possible (score 0.70)" in text or "feuille saine possible (score 0.69)" in text
    assert "score maximal" not in text


def test_expert_reason_is_built_from_policy_numbers_and_keeps_the_note():
    d = decide(healthy_only(0.695))
    reason = expert_reason(d, "photo floue")
    assert reason.startswith("regime=low, c_max=0.70") or reason.startswith("regime=low, c_max=0.69")
    assert "healthy score" in reason
    assert reason.endswith("| note de l'agent : photo floue")


def test_expert_reason_without_note():
    d = decide(healthy_only(0.695))
    assert "note de l'agent" not in expert_reason(d, "   ")


def test_clean_llm_text_replaces_english_keys_by_french_names():
    text = "Le mildiou (late_blight) et bacterial_spot ont été vus."
    assert clean_llm_text(text) == "Le mildiou et gale bactérienne ont été vus."


def test_clean_llm_text_leaves_french_text_alone():
    text = "**Diagnostic probable** : gale bactérienne, cuivre autorisé en bio."
    assert clean_llm_text(text) == text


def test_run_eval_flags_score_jargon_as_advisory():
    case = {"id": "x", "image": "a.jpg", "true_classes": [], "message": "m", "weather_mode": "simulated",
            "expected": {"regime": "low", "required_tools": ["flag_for_expert_review"],
                         "allow_treatment": "no"}}
    answer = ("**Synthèse calculée (modèle)**\n- Niveau de confiance : faible.\n\n"
              "Le score c_max = 0.31 est bas.")
    events = [{"kind": "policy_decision", "regime": "low"},
              {"kind": "final_answer", "tools_called": ["flag_for_expert_review"], "note": ""}]
    checks = {c["check"]: c for c in check_run(case, answer, events)}
    assert checks["no_score_jargon"]["passed"] is False
    assert checks["no_score_jargon"]["required"] is False


def test_rate_limit_is_recognised_inside_an_exception_group():
    import httpx
    import openai

    from tomato_agent.evaluation.run_eval import is_rate_limit

    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    response = httpx.Response(429, request=request)
    rate_error = openai.RateLimitError("429", response=response, body=None)


    class FakeGroup(Exception):  # stands in for ExceptionGroup, which is not a builtin on Python 3.10
        def __init__(self, *errors):
            super().__init__("group")
            self.exceptions = errors

    wrapped = FakeGroup(FakeGroup(rate_error))
    assert is_rate_limit(rate_error)
    assert is_rate_limit(wrapped)
    assert not is_rate_limit(FakeGroup(ValueError("bug")))


def test_clean_llm_text_removes_english_confidence_and_regime_tags():
    text = "Classe concurrente : mosaïque (confidence = 0.33). Aucune donnée (régime = low)."
    assert clean_llm_text(text) == "Classe concurrente : mosaïque. Aucune donnée (niveau faible)."


def test_low_regime_instruction_forbids_mentioning_weather():
    msg = policy_message(decide(healthy_only(0.695)))
    assert "do not mention weather" in msg


def test_clean_llm_text_removes_score_parentheses_and_bare_regime_word():
    text = "Confiance haute (c_max = 0.912, delta_c = 0.649) ; aucun indice (régime low)."
    assert clean_llm_text(text) == "Confiance haute ; aucun indice (niveau faible)."


def test_overstatement_check_flags_seul_moyen():
    case = {"id": "x", "image": "a.jpg", "true_classes": [], "message": "m", "weather_mode": "simulated",
            "expected": {"regime": "high", "required_tools": [], "allow_treatment": "yes"}}
    answer = ("**Synthèse calculée (modèle)**\n- Niveau de confiance : élevé.\n\n"
              "Le cuivre est le seul moyen de lutte.")
    events = [{"kind": "policy_decision", "regime": "high"},
              {"kind": "final_answer", "tools_called": [], "note": ""}]
    checks = {c["check"]: c for c in check_run(case, answer, events)}
    assert checks["no_overstatement"]["passed"] is False


def test_clean_llm_text_bare_score_assignments_and_seul_moyen():
    assert clean_llm_text("Régime : low – c_max = 0.69, aucune maladie.") == "niveau faible – aucune maladie."
    assert clean_llm_text("Le cuivre est le seul moyen de lutte autorisé.") == (
        "Le cuivre est le principal moyen de lutte autorisé.")


def _checks_for(answer: str) -> dict:
    case = {"id": "x", "image": "a.jpg", "true_classes": [], "message": "m", "weather_mode": "simulated",
            "expected": {"regime": "moderate", "required_tools": [], "allow_treatment": "conditional"}}
    events = [{"kind": "policy_decision", "regime": "moderate"},
              {"kind": "final_answer", "tools_called": [], "note": ""}]
    return {c["check"]: c for c in check_run(case, answer, events)}


def test_score_jargon_check_flags_delta_and_confidence_equations():
    checks = _checks_for("**Synthèse calculée**\n- Niveau de confiance : faible.\n\n"
                         "Le meilleur score « feuille saine » = 0.69, delta = 0.11.")
    assert checks["no_score_jargon"]["passed"] is False


def test_score_jargon_check_ignores_computed_summary_score():
    checks = _checks_for("**Synthèse calculée**\n- Niveau de confiance : élevé, mildiou (score 0.91).\n\n"
                         "Diagnostic probable : mildiou.")
    assert checks["no_score_jargon"]["passed"] is True


def test_invented_delay_check_flags_12_hours_next():
    checks = _checks_for("**Synthèse calculée**\n- Niveau de confiance : modéré.\n\n"
                         "reporter l'application tant que la pluie est prévue dans les 12 h suivantes.")
    assert checks["no_invented_delay"]["passed"] is False


def test_invented_delay_check_passes_without_delay():
    checks = _checks_for("**Synthèse calculée**\n- Niveau de confiance : modéré.\n\n"
                         "ne pas traiter si une pluie est attendue dans les heures qui suivent.")
    assert checks["no_invented_delay"]["passed"] is True


def test_known_confusion_summary_does_not_mention_validation_data():
    ranked = [{"class": "septoria_leaf_spot", "confidence": 0.755}]
    summary = {"c_max": 0.755, "delta_c": 0.755, "top_class": "septoria_leaf_spot",
               "second_class": None, "classes_ranked": ranked}
    d = decide({"status": "ok", "summary": summary},
               known_confusions={"septoria_leaf_spot": "bacterial_spot"})
    text = computed_summary(d, {"status": "ok"})
    assert "données de validation" not in text
    assert "confusion connue du modèle" in text


def test_score_jargon_detail_shows_matched_text():
    checks = _checks_for("**Synthèse calculée**\n- Niveau de confiance : faible.\n\n"
                         "scores : maladie = 0.441, mosaïque = 0.33.")
    assert checks["no_score_jargon"]["passed"] is False
    assert "= 0.441" in checks["no_score_jargon"]["detail"]


def test_score_jargon_catches_yolo_score_and_confiance_number():
    checks = _checks_for("**Synthèse calculée**\n- Niveau de confiance : modéré.\n\n"
                         "Régime modéré, confiance 0.755 (septoriose), YOLO score 0.755.")
    assert checks["no_score_jargon"]["passed"] is False


def test_empty_section_check_flags_header_followed_by_header():
    checks = _checks_for("**Synthèse calculée**\n- Niveau de confiance : modéré.\n\n"
                         "**Diagnostic probable**  \n\n**Actions immédiates**  \n- Isoler le plant.")
    assert checks["no_empty_section"]["passed"] is False


def test_empty_section_check_passes_filled_sections():
    checks = _checks_for("**Synthèse calculée**\n- Niveau de confiance : modéré.\n\n"
                         "**Diagnostic probable**  \nConfiance modérée.\n\n"
                         "**Actions immédiates**  \n- Isoler.")
    assert checks["no_empty_section"]["passed"] is True


def test_clean_llm_text_removes_heading_with_no_text_under_it():
    from tomato_agent.agent.prompts import clean_llm_text as clean
    out = clean("**Diagnostic probable**  \n\n**Actions immédiates**  \n- Isoler le plant.")
    assert "**Diagnostic probable**" not in out
    assert "**Actions immédiates**" in out and "- Isoler le plant." in out


def test_clean_llm_text_keeps_headings_that_have_text():
    from tomato_agent.agent.prompts import clean_llm_text as clean
    text = "**Diagnostic probable**  \nConfiance modérée.\n\n**Actions immédiates**  \n- Isoler."
    assert clean(text) == text


def test_clean_llm_text_regime_tag_with_capital_letter_does_not_crash():
    from tomato_agent.agent.prompts import clean_llm_text as clean
    assert "niveau faible" in clean("Régime : Low – aucune recommandation.")


def test_clean_llm_text_removes_yolo_score_assignment():
    from tomato_agent.agent.prompts import clean_llm_text as clean
    out = clean("confiance modérée, YOLO score = 0.755, humidité moyenne = 93 %")
    assert "score =" not in out and "humidité moyenne = 93 %" in out


def test_clean_llm_text_removes_bare_delta_assignment():
    from tomato_agent.agent.prompts import clean_llm_text as clean
    out = clean("Confiance : (alternariose) – delta = 0.65 vs. gale bactérienne (0.141).")
    assert "delta =" not in out and "0.65" not in out


def test_clean_llm_text_removes_delta_with_comma_decimal_and_narrow_space():
    from tomato_agent.agent.prompts import clean_llm_text as clean
    out = clean("septoriose – delta\u202f= 0,755 – aucune autre classe")
    assert "delta" not in out and "0,755" not in out


def test_invented_delay_check_flags_au_dela_de_12_h_with_non_breaking_hyphen():
    checks = _checks_for(
        "Il faut attendre que la pluie soit passée (au\u2011delà de 12 h)."
    )
    assert checks["no_invented_delay"]["passed"] is False


def test_garbled_label_check_flags_class_name_in_brackets():
    answer = "**Diagnostic probable**\nConfiance : (alternariose) – vs gale bactérienne."
    checks = _checks_for(answer)
    assert checks["no_garbled_label"]["passed"] is False


def test_garbled_label_check_flags_low_regime_form():
    checks = _checks_for("Confiance basse : (TYLCV) – vs mosaïque. Le modèle ne permet pas de trancher.")
    assert checks["no_garbled_label"]["passed"] is False


def test_garbled_label_check_passes_plain_wording():
    answer = "Diagnostic : alternariose, confiance modérée ; hypothèse concurrente : gale bactérienne."
    checks = _checks_for(answer)
    assert checks["no_garbled_label"]["passed"] is True


def _yolo(*ranked):
    return {"status": "ok", "summary": {"classes_ranked": [{"class": c, "confidence": s} for c, s in ranked]}}


def test_healthy_second_is_reported_to_the_farmer():
    decision = decide(_yolo(("early_blight", 0.795), ("healthy", 0.406), ("bacterial_spot", 0.141)))
    assert decision.healthy_rival == 0.406
    assert "Feuille saine aussi possible (score 0.41)" in computed_summary(decision)


def test_healthy_not_second_is_not_reported():
    decision = decide(_yolo(("septoria_leaf_spot", 0.755), ("healthy", 0.0)))
    assert decision.healthy_rival is None
    assert "Feuille saine aussi possible" not in computed_summary(decision)


def test_diagnosis_mismatch_is_a_required_failure():
    answer = ("**Synthèse calculée**\n- Niveau de confiance : modéré, alternariose (score 0.80).\n\n"
              "**Diagnostic probable**  \nDiagnostic : gale bactérienne, confiance modérée.")
    checks = _checks_for(answer)
    assert checks["no_diagnosis_mismatch"]["passed"] is False
    assert checks["no_diagnosis_mismatch"]["required"] is True


def test_matching_diagnosis_passes():
    answer = ("**Synthèse calculée**\n- Niveau de confiance : modéré, alternariose (score 0.80).\n\n"
              "**Diagnostic probable**  \nDiagnostic : alternariose, confiance modérée.")
    assert _checks_for(answer)["no_diagnosis_mismatch"]["passed"] is True


def test_twelve_hours_in_any_wording_is_invented():
    checks = _checks_for("Il faut attendre la fin de la pluie (au moins 12 h d'absence de pluie).")
    assert checks["no_invented_delay"]["passed"] is False


def test_c_max_subscript_notation_is_stripped_and_flagged():
    text = "Confiance modérée : septoriose (c\u2098\u2090\u2093 = 0,755). Suite."
    from tomato_agent.agent.prompts import clean_llm_text as clean
    out = clean(text)
    assert "\u2098" not in out and "()" not in out and "septoriose" in out
    assert _checks_for(text)["no_score_jargon"]["passed"] is False


def test_clean_llm_text_removes_internal_case_ids_in_both_forms():
    from tomato_agent.agent.prompts import clean_llm_text as clean
    out = clean("Attendre la validation du cas 20261226\u2011115424\u20118d000a avant toute application.\n"
                "Le cas a été transmis (case 20261226\u2011115424\u20118d000a). En attente.")
    assert "20261226" not in out and "()" not in out
    assert "Attendre la validation avant toute application." in out


def test_internal_case_id_check_flags_the_id_in_the_answer():
    checks = _checks_for("Le cas a été transmis (case 20261226\u2011115424\u20118d000a).")
    assert checks["no_internal_case_id"]["passed"] is False


def test_reference_left_empty_after_id_removal_is_cleaned():
    from tomato_agent.agent.prompts import clean_llm_text as clean
    out = clean("Le cas a été transmis (référence : 20261226\u2011121417\u2011fdfe24). Suite.")
    assert "référence" not in out and "()" not in out and "Suite." in out
    out2 = clean("Le cas a été transmis à l'expert agronome (référence :). En attente.")
    assert "référence" not in out2 and "()" not in out2 and "En attente." in out2


def test_bare_score_notations_in_parentheses_are_stripped_and_flagged():
    from tomato_agent.agent.prompts import clean_llm_text as clean
    out = clean("mosaïque (c = 0,33). Suite. septoriose (confidence 0,755) ; YOLO (YOLO ≈ 0.14).")
    assert "0,33" not in out and "0,755" not in out and "0.14" not in out and "confidence" not in out
    assert _checks_for("Confiance : mosaïque (confidence 0,755).")["no_score_jargon"]["passed"] is False
    assert _checks_for("Hypothèse : gale bactérienne (YOLO ≈ 0.14).")["no_score_jargon"]["passed"] is False
