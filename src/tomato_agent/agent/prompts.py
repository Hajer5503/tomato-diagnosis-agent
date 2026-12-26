"""Instructions given to the LLM: the fixed system prompt, and the per-photo policy message."""

import re

from tomato_agent.agent.policy import VIRUSES, Decision
from tomato_agent.classes import CLASS_NAMES, FRENCH_NAMES

LEVELS = {"high": "élevé", "moderate": "modéré", "low": "faible"}

SYSTEM_PROMPT = """\
You are an agronomist assistant helping tomato growers diagnose leaf diseases from a photo.
You work with tools: a YOLO vision model, a weather service, a knowledge base of validated
technical sheets, and an expert review queue.

Rules:
1. A POLICY DECISION message, computed by code from the YOLO confidence scores, tells you the
   confidence regime and which tools you MUST call. Follow it exactly; never override it.
2. Never invent a product, a dose or a regulation. Treatment advice must come ONLY from the
   passages returned by query_agronomy_kb, and you must list their sources at the end.
3. If the farmer did not give the field location or the farming mode (bio / conventionnel),
   ask for it in your answer instead of guessing.
4. If a tool returns an error, say so plainly and adapt (e.g. weather unavailable: give no
   advice that depends on the rain forecast).
5. Before each tool call, write one short sentence explaining why you call it.
6. Your answer will START with a summary computed by code (confidence level, competing
   hypothesis, treatment rule, rain timing). Never contradict it: never state another confidence
   level, never give a confidence to a hypothesis YOLO did not score, and never write a YOLO score
   as a percentage (it is NOT a probability).
7. Report every warning found in the passages (e.g. "rare en France", "analyse en laboratoire
   nécessaire") in the diagnosis section.
8. Claim that the weather supports a disease ONLY if the weather's disease pressure or a
   "Conditions favorables" passage explicitly says so; otherwise say the weather is not decisive.
9. You cannot see the photo: you only know YOLO's classes, scores and boxes. Never describe what
   the leaves look like ("taches brunes", "halo"...). Symptoms from the sheets are things to ASK
   the farmer to check, never observations.
10. Name diseases with the French names of the POLICY DECISION (e.g. "gale bactérienne") and
   products exactly as the passages do (e.g. "cuivre autorisé en agriculture biologique"): never
   add a formulation, a dose or a delay the passages do not give. Never write tool field names.
11. If the weather was not checked (low regime), do not mention the weather at all: never write
   that weather data is unavailable when it was simply not requested.
12. Never ask again for information the farmer already gave (location, farming mode, symptoms
   seen). Ask only for what is still missing.
13. Never strengthen what a sheet says: copy its wording ("principal moyen de lutte", "recommandé")
   and never add "seul", "toujours" or "jamais" unless the passage itself says so.
14. Every heading you write must be followed by text under it. If you have nothing to say under a
   heading, leave the heading out entirely.
15. Never open a line with a label followed by a class name in brackets, such as
   "Confiance : (<maladie>) –".
   Write the label, the value, then the class name in plain words. Wrong: « Confiance : (<maladie>) – vs
   <autre maladie> ». Right: « Diagnostic : <maladie principale>, confiance <niveau> ; hypothèse concurrente :
   <autre maladie>. » Name the disease the computed summary gives first, and never swap them.

Final answer: in FRENCH, concise (about 250 words), with these Markdown headings:
**Diagnostic probable** (confidence level, YOLO scores, weather evidence),
**Actions immédiates**, **Planification du traitement** (or why no treatment is recommended),
**Vérifications demandées**, **Sources** (sheet titles; the links are added automatically).
"""


def _name(disease: str | None) -> str:
    return f"{FRENCH_NAMES.get(disease, disease)} ({disease})" if disease else "aucune"


def policy_message(decision: Decision) -> str:
    """Turn the code's decision into explicit instructions for the LLM."""
    lines = [
        "POLICY DECISION (computed by code - mandatory):",
        f"- regime: {decision.regime}",
        f"- c_max = {decision.c_max:.2f}, delta_c = {decision.delta_c:.2f}",
        f"- best hypothesis: {_name(decision.diagnosis)}; competing: {_name(decision.second_candidate)}",
        f"- reasons: {'; '.join(decision.reasons)}",
        f"- treatment allowed: {decision.allow_treatment}",
        f"- tools you MUST call before answering: {', '.join(decision.required_tools)}",
    ]
    if decision.regime == "high" and decision.diagnosis == "healthy":
        lines.append("Instructions: no disease. Check the weather and give prevention and "
                     "monitoring advice only. Recommend no treatment.")
    elif decision.regime == "high":
        lines.append("Instructions: direct diagnosis. Call get_weather_context, then "
                     f"query_agronomy_kb(disease='{decision.diagnosis}', farming_mode=<the farmer's mode>). "
                     "Give the complete protocol, timed according to the rain forecast.")
    elif decision.regime == "moderate":
        lines.append(
            "Instructions: do NOT conclude immediately. Call get_weather_context and use its "
            f"disease_pressure to discriminate between {_name(decision.diagnosis)} and "
            f"{_name(decision.second_candidate)}. Call query_agronomy_kb for BOTH hypotheses with "
            "question='symptômes distinctifs', and present both to the farmer with what tells them "
            "apart. Recommend a treatment only if the evidence clearly supports one hypothesis, "
            "and present the diagnosis as probable, not certain.")
    elif decision.healthy_uncertain:
        lines.append(
            "Instructions: no disease is recognised with certainty, but the leaf may be healthy. "
            "Do NOT say the plant is healthy. Do NOT advise removing any leaf: no disease was found. "
            "Recommend no treatment. Ask for a new close-up photo (both sides, natural light), say "
            "that the farmer should keep watching the plant, and call flag_for_expert_review.")
    else:
        lines.append(
            "Instructions: precautionary principle. Do NOT recommend any chemical or biological "
            "treatment. Call flag_for_expert_review with a clear reason (the photo and YOLO output "
            "are attached automatically). Recommend only safe measures: isolate the plant, remove "
            "the worst leaves (not in the compost), water at the foot, ventilate.")
    if decision.regime == "low":
        # Live runs still mentioned a weather that was never checked, in low-regime answers.
        lines.append("In this regime the weather is NOT checked: do not mention weather, rain or "
                     "humidity at all.")
    if "flag_for_expert_review" in decision.required_tools and decision.regime != "low":
        lines.append("A virus is suspected: call flag_for_expert_review (lab confirmation needed) "
                     "and recommend no treatment, only the sanitary measures from the sheet.")
    if decision.questions_for_farmer:
        lines.append("Ask the farmer these questions in your answer:")
        lines += [f"  * {q}" for q in decision.questions_for_farmer]
    return "\n".join(lines)


_KEY_IN_PARENS = re.compile(r"\s*\((" + "|".join(CLASS_NAMES) + r")\)")
_BARE_KEY = re.compile(r"\b(" + "|".join(CLASS_NAMES) + r")\b")
_CONFIDENCE_TAG = re.compile(r"\s*\(confidence = [\d.,]+\)")  # live run: "(confidence = 0.441)"
_REGIME_TAG = re.compile(r"régime\s*(?:=|:)?\s*(high|moderate|low)", re.IGNORECASE)  # "Régime : low"
# bare score notations in parentheses: "(c = 0,33)", "(confidence 0,755)", "(YOLO ≈ 0.14)"
_JUNK_SCORE = re.compile(r"\s*\((?:c\s*=\s*[\d.,]+|confidence\s*[=:]?\s*[\d.,]+|YOLO\s*≈\s*[\d.,]+)\)")
_SCORE_ASSIGN = re.compile(
    r"\b(?:YOLO\s+)?(?:score|c_max|delta_c|delta)\s*=\s*[\d.,]+\s*(?:,\s*)?"
    r"|c\u2098\u2090\u2093\s*=\s*[\d.,]+\s*(?:,\s*)?")
# bare "c_max = 0.69, ", "YOLO score = 0.755, " and "delta = 0.65" (live run, moderate cases)
# The sheets say "principal moyen de lutte"; the LLM wrote "seul" (live run, weather-down case).
_SEUL_MOYEN = re.compile(r"le seul moyen de lutte")
# internal review-case ids (e.g. 20261226-115424-8d000a): never shown to the farmer
_CASE_ID_CORE = r"\d{8}[-\u2011]\d{6}[-\u2011][0-9a-f]{6}"
_CASE_ID_PAREN = re.compile(r"\s*\((?:case|cas|référence)\s*:?\s*" + _CASE_ID_CORE + r"\)")
# "(référence :)" left once the id was removed
_EMPTY_REF = re.compile(r"\s*\((?:case|cas|référence)\s*:\s*\)")
_CASE_ID = re.compile(r"[ \t]*(?:\b(?:du|le|la|case|cas)\s+){0,2}" + _CASE_ID_CORE)
_EMPTY_HEADER = re.compile(r"(?:\*\*[^*\n]+\*\*|###[^\n]+)[ \t]*\n\s*(?=\*\*|###)")  # heading with no text
# "(c_max = 0.69, ...)" and "(cₘₐₓ = 0,755)"
_SCORE_PAREN = re.compile(r"\s*\([^()\n]*(?:\bc_max\b|\bdelta_c\b|c\u2098\u2090\u2093)[^()\n]*\)")


def clean_llm_text(text: str) -> str:
    """Replace English class keys in the LLM's text by their French names, by code.

    "mildiou (late_blight)" becomes "mildiou"; a bare "late_blight" becomes "mildiou".
    Prompt rules alone did not stop the LLM from writing the keys in live runs.
    """
    text = _KEY_IN_PARENS.sub("", text)
    text = _CONFIDENCE_TAG.sub("", text)
    text = _SCORE_PAREN.sub("", text)
    text = _SCORE_ASSIGN.sub("", text)
    text = _SEUL_MOYEN.sub("le principal moyen de lutte", text)
    text = _EMPTY_HEADER.sub("", text)
    text = _CASE_ID_PAREN.sub("", text)
    text = _CASE_ID.sub("", text)
    text = _EMPTY_REF.sub("", text)
    text = _JUNK_SCORE.sub("", text)
    text = _REGIME_TAG.sub(lambda m: f"niveau {LEVELS[m.group(1).lower()]}", text)
    return _BARE_KEY.sub(lambda m: FRENCH_NAMES[m.group(1)], text)


def computed_summary(decision: Decision, weather: dict | None = None) -> str:
    """The facts the farmer must read exactly, written by code at the top of the answer.

    In live runs the LLM once wrote "confiance élevée" for a moderate case, and once forgot
    the rain timing: whatever must be exact is not left to the LLM.
    """
    level = LEVELS[decision.regime]
    top = FRENCH_NAMES.get(decision.diagnosis, decision.diagnosis)
    second = FRENCH_NAMES.get(decision.second_candidate, decision.second_candidate)

    if decision.healthy_uncertain:
        confidence = (f"{level}, feuille saine possible (score {decision.c_max:.2f}) "
                      "mais pas assez sûre pour conclure")
    elif decision.regime == "low" and decision.c_max > 0:
        confidence = f"{level} (score maximal {decision.c_max:.2f}), aucun diagnostic fiable"
    elif decision.regime == "low":
        confidence = f"{level}, aucune maladie reconnue de façon fiable sur cette photo"
    else:
        confidence = f"{level}, {top} (score {decision.c_max:.2f})"
    lines = ["**Synthèse calculée (modèle de vision + règles de décision)**",
             f"- Niveau de confiance : {confidence}."]

    if decision.regime == "moderate" and second:
        c_second = round(decision.c_max - decision.delta_c, 3)
        if c_second > 0:
            lines.append(f"- Hypothèse concurrente : {second} (score {c_second:.2f}).")
        else:
            lines.append(f"- Hypothèse concurrente : {second}, non détectée, mais le modèle prédit "
                         f"souvent « {top} » à sa place (confusion connue du modèle, à vérifier).")

    if decision.healthy_rival is not None:
        lines.append(f"- Feuille saine aussi possible (score {decision.healthy_rival:.2f}) : "
                     "la maladie reste à confirmer.")

    if decision.allow_treatment == "yes":
        lines.append("- Traitement : possible, selon les fiches techniques.")
    elif decision.allow_treatment == "conditional":
        lines.append("- Traitement : seulement si les vérifications demandées confirment une hypothèse.")
    elif decision.diagnosis in VIRUSES:
        lines.append("- Traitement : aucun (suspicion de virus, à confirmer par une analyse en laboratoire).")
    else:
        lines.append("- Traitement : aucun traitement recommandé.")
    if "flag_for_expert_review" in decision.required_tools:
        lines.append("- Examen par un expert demandé.")

    if decision.allow_treatment != "no" and weather is not None:
        if weather.get("status") != "ok":
            lines.append("- Météo : indisponible, le moment d'application doit être vérifié avec une "
                     "prévision avant tout traitement.")
        elif weather.get("disease_pressure", {}).get("treatment_washoff_risk") == "élevé":
            lines.append(f"- Météo : pluie attendue dans environ {weather.get('hours_until_next_rain')} h, "
                         "tout traitement doit attendre la fin de la pluie, sur feuillage sec.")
        else:
            lines.append("- Météo : pas de pluie annoncée dans les 12 h.")
    return "\n".join(lines)
