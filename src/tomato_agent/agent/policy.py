"""Decision policy: which confidence regime a YOLO result falls into, and what the agent must do.

This is plain Python, not the LLM's judgement: thresholds are applied exactly and
reproducibly, then given to the LLM as instructions. LLMs are unreliable at comparing
numbers; code is not.

Spec (section 4):
    high      c_max >= 0.80 and delta_c >= 0.20   -> direct diagnosis, weather + RAG, treatment
    moderate  0.45 <= c_max < 0.80 or delta_c < 0.20 -> investigate (weather, 1-2 questions)
    low       c_max < 0.45 or no detection         -> no treatment, new photo, expert review

Three refinements, explained in the code below:
    1. c_max and delta_c are computed on DISEASE classes: healthy leaves next to a sick
       one are not an "ambiguity", the plant is sick.
    2. A suspected virus always goes to expert review: only a lab test can confirm it,
       and no curative treatment exists.
    3. Known confusions measured on the validation set (configs/known_confusions.yaml):
       when YOLO proposes only one disease with moderate confidence, the disease it is
       often mistaken for becomes the competing hypothesis to investigate.
"""

from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml

from tomato_agent.classes import CLASS_NAMES, FRENCH_NAMES

VIRUSES = {"mosaic_virus", "yellow_leaf_curl_virus"}

# What the farmer can check with their own eyes to separate look-alike diseases
# (from the "Symptômes distinctifs" sections of the validated sheets).
VISUAL_CHECKS = {
    "late_blight": "Voyez-vous un duvet blanchâtre au revers des feuilles, en bordure des taches ?",
    "early_blight": "Les taches brunes présentent-elles des anneaux concentriques (aspect de cible) ?",
    "septoria_leaf_spot": "Voyez-vous de minuscules points noirs au centre des taches (à la loupe) ?",
    "leaf_mold": "Le revers des taches est-il couvert d'un duvet violacé à brun olive ?",
    "bacterial_spot": "Les taches sont-elles petites (2-3 mm), d'aspect graisseux, avec un halo jaune ?",
    "mosaic_virus": "Les feuilles ont-elles une marbrure vert clair / vert foncé et sont-elles déformées ?",
    "yellow_leaf_curl_virus": "Les feuilles sont-elles jaunies au bord et enroulées en cuillère ?",
}
WATERING_QUESTION = "Arrosez-vous par aspersion (sur les feuilles) ou au pied ?"
NEW_PHOTO_REQUEST = ("Reprenez une photo en lumière naturelle, en gros plan net, "
                     "de la face supérieure ET de la face inférieure de la feuille.")


@dataclass
class Thresholds:
    high_confidence: float = 0.80
    low_confidence: float = 0.45
    min_gap: float = 0.20


def load_thresholds(path: str | Path = "configs/policy.yaml") -> Thresholds:
    """Read thresholds from YAML; missing file -> the spec's values."""
    path = Path(path)
    if not path.exists():
        return Thresholds()
    values = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    t = Thresholds(**values)
    if not 0 < t.low_confidence < t.high_confidence <= 1:
        raise ValueError(f"invalid thresholds in {path}: need 0 < low < high <= 1, got {t}")
    return t


def load_known_confusions(path: str | Path = "configs/known_confusions.yaml") -> dict[str, str]:
    """Predicted class -> disease it is often mistaken for. Missing file -> no confusions."""
    path = Path(path)
    if not path.exists():
        return {}
    pairs = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    unknown = {name for pair in pairs.items() for name in pair} - set(CLASS_NAMES)
    if unknown:
        raise ValueError(f"unknown classes in {path}: {sorted(unknown)}")
    return pairs


@dataclass
class Decision:
    regime: str                      # "high" | "moderate" | "low"
    diagnosis: str | None            # best disease, "healthy", or None (unknown)
    second_candidate: str | None     # competing disease, if any
    c_max: float
    delta_c: float
    allow_treatment: str             # "yes" | "conditional" | "no"
    required_tools: list[str]        # tools the agent MUST call, in order
    questions_for_farmer: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)   # logged in the execution traces
    healthy_uncertain: bool = False  # no disease seen, healthy leaf possible but not certain
    healthy_rival: float | None = None  # healthy is the 2nd-ranked class: its score, shown to the farmer

    def to_dict(self) -> dict:
        return asdict(self)


def disease_scores(yolo_output: dict) -> list[tuple[str, float]]:
    """Best confidence per class, diseases only, highest first."""
    ranked = yolo_output.get("summary", {}).get("classes_ranked", [])
    return [(c["class"], c["confidence"]) for c in ranked if c["class"] != "healthy"]


def healthy_score(yolo_output: dict) -> float:
    ranked = yolo_output.get("summary", {}).get("classes_ranked", [])
    return next((c["confidence"] for c in ranked if c["class"] == "healthy"), 0.0)


def expert_reason(decision: Decision, agent_note: str = "") -> str:
    """The reason sent to the expert, built by code from the policy's numbers.

    In a live run the LLM wrote an incoherent reason for a healthy-but-uncertain leaf
    ("c_max=0.695 < 0.45 threshold not met"). The exact facts come first; the LLM's note,
    if any, is only appended.
    """
    base = (f"regime={decision.regime}, c_max={decision.c_max:.2f}, delta_c={decision.delta_c:.2f}: "
            + " ; ".join(decision.reasons))
    note = agent_note.strip()
    return f"{base} | note de l'agent : {note}" if note else base


def _decide_core(yolo_output: dict, thresholds: Thresholds | None = None,
                 known_confusions: dict[str, str] | None = None) -> Decision:
    """Apply the spec's decision matrix to one detect_tomato_diseases result."""
    t = thresholds or Thresholds()
    known_confusions = known_confusions or {}

    # Detection failed (corrupted image, missing model...): nothing to diagnose.
    if yolo_output.get("status") != "ok":
        return Decision(
            regime="low", diagnosis=None, second_candidate=None, c_max=0.0, delta_c=0.0,
            allow_treatment="no", required_tools=["flag_for_expert_review"],
            questions_for_farmer=[NEW_PHOTO_REQUEST],
            reasons=[f"detection failed ({yolo_output.get('error_type', 'unknown error')})"],
        )

    diseases = disease_scores(yolo_output)
    healthy = healthy_score(yolo_output)

    # Refinement 1: no disease at all -> confident "healthy" only if YOLO is confident about it.
    if not diseases:
        if healthy >= t.high_confidence:
            return Decision(
                regime="high", diagnosis="healthy", second_candidate=None, c_max=healthy,
                delta_c=healthy, allow_treatment="no", required_tools=["get_weather_context"],
                reasons=[f"only healthy leaves detected (c={healthy:.2f} >= {t.high_confidence})"],
            )
        return Decision(
            regime="low", diagnosis=None, second_candidate=None, c_max=healthy, delta_c=0.0,
            allow_treatment="no", required_tools=["flag_for_expert_review"],
            questions_for_farmer=[NEW_PHOTO_REQUEST],
            reasons=[f"no disease detected; healthy score {healthy:.2f} is below {t.high_confidence}: "
                     "not enough evidence to call the leaf healthy"],
            healthy_uncertain=healthy > 0,
        )

    (top, c_max), second = diseases[0], diseases[1] if len(diseases) > 1 else (None, 0.0)
    second_name, c_second = second
    delta_c = round(c_max - c_second, 3)
    reasons = [f"top disease {top} c_max={c_max:.2f}",
               f"delta_c={delta_c:.2f} vs {second_name or 'no other disease'}"]

    # --- low: precautionary principle ---
    if c_max < t.low_confidence:
        reasons.append(f"c_max < {t.low_confidence}: precautionary principle")
        return Decision(
            regime="low", diagnosis=None, second_candidate=None, c_max=c_max, delta_c=delta_c,
            allow_treatment="no", required_tools=["flag_for_expert_review"],
            questions_for_farmer=[NEW_PHOTO_REQUEST], reasons=reasons,
        )

    # --- high: direct diagnosis ---
    if c_max >= t.high_confidence and delta_c >= t.min_gap:
        reasons.append(f"c_max >= {t.high_confidence} and delta_c >= {t.min_gap}: direct diagnosis")
        decision = Decision(
            regime="high", diagnosis=top, second_candidate=second_name, c_max=c_max, delta_c=delta_c,
            allow_treatment="yes", required_tools=["get_weather_context", "query_agronomy_kb"],
            reasons=reasons,
        )
    # --- moderate / ambiguous: investigate ---
    else:
        why = (f"c_max < {t.high_confidence}" if c_max < t.high_confidence
               else f"delta_c < {t.min_gap} (two close hypotheses)")
        reasons.append(f"{why}: contextual investigation")
        # Refinement 3: YOLO proposed no competitor, but validation data shows a usual one.
        if second_name is None and top in known_confusions:
            second_name = known_confusions[top]
            reasons.append(f"no competing disease detected, but on validation data {top} is often "
                           f"predicted for {second_name}: investigate it too")
        questions = [VISUAL_CHECKS[top]]
        questions.append(VISUAL_CHECKS[second_name] if second_name in VISUAL_CHECKS else WATERING_QUESTION)
        decision = Decision(
            regime="moderate", diagnosis=top, second_candidate=second_name, c_max=c_max,
            delta_c=delta_c, allow_treatment="conditional",
            required_tools=["get_weather_context", "query_agronomy_kb"],
            questions_for_farmer=questions, reasons=reasons,
        )

    # Refinement 2: a virus is never confirmed from a photo.
    if top in VIRUSES:
        decision.allow_treatment = "no"
        decision.required_tools.append("flag_for_expert_review")
        decision.reasons.append(f"{FRENCH_NAMES[top]} is a virus: lab confirmation needed, no cure exists")
    return decision


def decide(yolo_output: dict, thresholds: Thresholds | None = None,
           known_confusions: dict[str, str] | None = None) -> Decision:
    """Apply the spec's decision matrix; also report a healthy rival ranked second.

    The regimes still use disease classes only (the spec's thresholds). A healthy score that
    ranks second is not used for the regime, but it is shown to the farmer: a leaf may be healthy.
    """
    decision = _decide_core(yolo_output, thresholds, known_confusions)
    ranked = yolo_output.get("summary", {}).get("classes_ranked", [])
    if decision.diagnosis not in (None, "healthy") and len(ranked) >= 2 and ranked[1]["class"] == "healthy":
        if ranked[1]["confidence"] > 0:  # a zero score is no rival
            decision.healthy_rival = ranked[1]["confidence"]
    return decision
