"""tomato_agronomist_server: the MCP server exposing the agronomist tools.

Each tool is a thin wrapper: it documents itself for the LLM (docstring + argument
descriptions = the MCP schema), calls the logic module, and turns problems into
structured errors instead of crashing.

Run it:      python -m tomato_agent.server
Inspect it:  npx @modelcontextprotocol/inspector python -m tomato_agent.server   (needs Node.js)
"""

import logging
from pathlib import Path
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from tomato_agent import knowledge
from tomato_agent.server import review, vision, weather

LOG_FILE = Path("logs/server.log")

mcp = FastMCP("tomato_agronomist_server")
log = logging.getLogger("tomato_server")


def setup_logging() -> None:
    """Log tool calls to logs/server.log.

    stdout is reserved for the MCP protocol messages (stdio transport), and FastMCP
    already configures the root logger, so we attach our own file handler.
    """
    LOG_FILE.parent.mkdir(exist_ok=True)
    handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(handler)
    log.setLevel(logging.INFO)
    log.propagate = False  # keep tool logs out of the console


def error_result(error_type: str, message: str) -> dict:
    """Uniform error shape for every tool, so the agent always parses errors the same way."""
    log.warning("error %s: %s", error_type, message)
    return {"status": "error", "error_type": error_type, "message": message}


@mcp.tool()
def detect_tomato_diseases(
    image_path: Annotated[str, Field(
        description="Path to a JPG or PNG photo of tomato leaves, e.g. 'images/parcelle_nord_04.jpg'."
    )],
) -> dict:
    """Detect tomato leaf diseases on a photo with the YOLO vision model.

    Call this FIRST for every new photo. The model only sees pixels: it knows nothing
    about weather or farming mode, and close scores between two diseases mean the
    visual evidence is ambiguous (mildiou and alternariose are often confused).

    Returns a dict:
      - status: "ok" or "error"
      - detections: list sorted by confidence, each with
          class (english key), class_fr (french name), confidence in [0, 1],
          bbox_norm [x1, y1, x2, y2] normalised to [0, 1], area_ratio (share of the image)
      - diseased_share_of_visible_leaves: area of the boxes classified diseased / area of all
          leaf boxes, in [0, 1]. It covers ONLY the leaves visible on this photo, not the whole
          plant or field: a close-up of one sick leaf gives 1.0. Never present it as the
          extent of the disease on the plant.
      - summary: top_class, second_class, c_max (best confidence),
          delta_c = c_max - confidence of the best DIFFERENT class, classes_ranked
    Classes: late_blight (mildiou), early_blight (alternariose), septoria_leaf_spot
    (septoriose), leaf_mold (cladosporiose), bacterial_spot (tache bactérienne),
    mosaic_virus (mosaïque), yellow_leaf_curl_virus (TYLCV), healthy (feuille saine).
    Detections down to confidence 0.10 are kept so competing hypotheses stay visible.
    An empty detections list means nothing was recognised: do not conclude "healthy".

    On error, returns {"status": "error", "error_type": ..., "message": ...} with
    error_type one of: image_not_found, invalid_image (ask the farmer for a new photo),
    model_unavailable, inference_failed.
    """
    log.info("detect_tomato_diseases(image_path=%r)", image_path)
    try:
        result = vision.detect(image_path)
    except vision.VisionError as e:
        return error_result(e.error_type, e.message)
    log.info("detect -> c_max=%s delta_c=%s top=%s", result["summary"]["c_max"],
             result["summary"]["delta_c"], result["summary"]["top_class"])
    return result

@mcp.tool()
def get_weather_context(
    location: Annotated[str, Field(
        description="Town or place name of the field, e.g. 'Pontoise'. Ask the farmer if unknown."
    )],
) -> dict:
    """Get the weather at the field: last 48 hours and rain forecast for the next 24 hours.

    Call this when YOLO hesitates between diseases with different climate profiles
    (mildiou likes cool, saturated air; alternariose likes warmer weather), and ALWAYS
    before recommending a spray: rain soon after spraying washes the product off.

    Returns a dict:
      - status: "ok" or "error"
      - source: "open-meteo" (real data) or "simulated" (test scenario)
      - location, temperature_now_c, temperature_mean_48h_c, humidity_mean_48h_pct,
        hours_humidity_above_90_48h, rain_last_48h_mm, rain_next_24h_mm,
        max_rain_probability_next_24h_pct, hours_until_next_rain (null = no rain in 24 h)
      - disease_pressure: late_blight_pressure and early_blight_pressure (faible/moyen/élevé),
        treatment_washoff_risk (élevé if rain is expected within 12 h, else faible)
    The pressures are rules of thumb that support the visual diagnosis; they never
    replace it.

    On error, returns {"status": "error", "error_type": ..., "message": ...} with
    error_type one of: weather_unavailable (continue WITHOUT weather and tell the farmer;
    give no spray timing advice that depends on rain), unknown_location (ask the farmer
    for a nearby town), invalid_location, invalid_mode.
    """
    log.info("get_weather_context(location=%r)", location)
    try:
        result = weather.get_weather(location)
    except weather.WeatherError as e:
        return error_result(e.error_type, e.message)
    log.info("weather -> source=%s pressure=%s", result["source"], result["disease_pressure"])
    return result
@mcp.tool()
def query_agronomy_kb(
    disease: Annotated[str, Field(
        description="Disease identified, english key or french name: 'late_blight' or 'mildiou'."
    )],
    farming_mode: Annotated[str, Field(
        description="'bio' (organic farming) or 'conventionnel'. Ask the farmer if unknown."
    )],
    question: Annotated[str, Field(
        description="Optional focus, e.g. 'traiter avant la pluie' or 'symptômes distinctifs'."
    )] = "",
) -> str:
    """Search the validated technical sheets for one disease and one farming mode.

    Call this once the disease is identified with reasonable confidence, to get the
    prevention and treatment protocols; or, when YOLO hesitates between two diseases,
    call it for each with question='symptômes distinctifs' to learn what to ask the farmer
    to check (e.g. white down under the leaf for mildiou).

    Returns plain text: every passage that applies to this disease and farming mode
    (plus general precaution rules), most relevant first, each labelled with its sheet and
    section, then the list of source links. Passages are FILTERED by farming mode:
    organic farmers only get organic-compatible advice.

    Base the recommendation ONLY on these passages: never invent a product, a dose or a
    regulation, and quote the sources at the end of your answer.

    On error, returns a line starting with "ERROR (error_type):" where error_type is one of:
    unknown_disease, invalid_farming_mode (ask the farmer), kb_unavailable.
    """
    log.info("query_agronomy_kb(disease=%r, farming_mode=%r, question=%r)", disease, farming_mode, question)
    try:
        passages = knowledge.search(disease, farming_mode, question)
    except knowledge.KnowledgeError as e:
        log.warning("error %s: %s", e.error_type, e.message)
        return f"ERROR ({e.error_type}): {e.message}"
    log.info("kb -> %d passages, top: %s", len(passages), passages[0]["section"] if passages else None)
    return knowledge.format_passages(disease, farming_mode, passages)

@mcp.tool()
def flag_for_expert_review(
    image_path: Annotated[str, Field(description="Path of the photo that could not be diagnosed reliably.")],
    yolo_output: Annotated[dict, Field(
        description="The full dict returned by detect_tomato_diseases for this photo ({} if it failed)."
    )],
    reason: Annotated[str, Field(
        description="Why a human is needed, with the numbers, e.g. 'c_max=0.31 < 0.45, no clear disease'."
    )],
) -> str:
    """Send a case to the human expert validation queue (human-in-the-loop).

    Call this when the diagnosis stays unreliable after investigation: very low
    confidence (c_max < 0.45), no detection on a photo that shows symptoms, visual and
    weather evidence that contradict each other, or a suspected virus (only a laboratory
    test can confirm it). Never invent a diagnosis instead of calling this tool.

    The photo is copied and saved with the YOLO output; an agronomist will label it, and
    labelled photos are used to retrain YOLO later (active learning).

    Returns a confirmation text with the case id: tell the farmer the case is under expert
    review, give only the safe precautionary measures meanwhile (isolate the plant, remove
    the worst leaves, no treatment at random), and do NOT recommend a treatment.
    On error, returns a line starting with "ERROR (error_type):" (invalid_reason,
    queue_unavailable).
    """
    log.info("flag_for_expert_review(image_path=%r, reason=%r)", image_path, reason)
    try:
        record = review.flag_case(image_path, yolo_output, reason)
    except review.ReviewError as e:
        log.warning("error %s: %s", e.error_type, e.message)
        return f"ERROR ({e.error_type}): {e.message}"
    log.info("review -> case %s saved", record["case_id"])
    photo = "photo saved" if record["stored_image"] else "photo NOT found, only the YOLO output was saved"
    return (f"Case {record['case_id']} added to the expert review queue ({photo}). "
            f"Reason: {record['reason']}. An agronomist will examine it; until then, no treatment "
            f"should be applied on the basis of this photo alone.")


def main() -> None:
    setup_logging()
    log.info("starting tomato_agronomist_server (stdio)")
    mcp.run(transport="stdio")
