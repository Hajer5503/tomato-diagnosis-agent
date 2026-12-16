"""Instructions given to the LLM: the fixed system prompt, and the per-photo policy message."""

from tomato_agent.agent.policy import Decision
from tomato_agent.classes import FRENCH_NAMES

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
6. A YOLO score is NOT a probability: never write it as a percentage. Say "confiance élevée /
   modérée / faible" and give the raw score (e.g. "score 0.74").
7. Report every warning found in the passages (e.g. "rare en France", "analyse en laboratoire
   nécessaire") in the diagnosis section.
8. Claim that the weather supports a disease ONLY if the weather's disease_pressure or a
   "Conditions favorables" passage explicitly says so; otherwise say the weather is not decisive.
9. You cannot see the photo: you only know YOLO's classes, scores and boxes. Never describe what
   the leaves look like ("taches brunes", "halo"...). Symptoms from the sheets are things to ASK
   the farmer to check, never observations.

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
    else:
        lines.append(
            "Instructions: precautionary principle. Do NOT recommend any chemical or biological "
            "treatment. Call flag_for_expert_review with a clear reason (the photo and YOLO output "
            "are attached automatically). Recommend only safe measures: isolate the plant, remove "
            "the worst leaves (not in the compost), water at the foot, ventilate.")
    if "flag_for_expert_review" in decision.required_tools and decision.regime != "low":
        lines.append("A virus is suspected: call flag_for_expert_review (lab confirmation needed) "
                     "and recommend no treatment, only the sanitary measures from the sheet.")
    if decision.questions_for_farmer:
        lines.append("Ask the farmer these questions in your answer:")
        lines += [f"  * {q}" for q in decision.questions_for_farmer]
    return "\n".join(lines)
