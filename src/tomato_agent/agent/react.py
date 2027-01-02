"""The ReAct loop: the LLM reasons, calls MCP tools, reads the results, and repeats.

Turn 1 (perception) is done by code: YOLO runs, then the decision policy computes the
confidence regime. From then on the LLM leads, within guardrails:
    - it must call the tools the policy requires before it may answer;
    - flag_for_expert_review always receives the real photo path and YOLO output;
    - a malformed tool call rejected by the API is reported to the LLM, which retries;
    - a summary computed by code (confidence, treatment rule, rain timing) opens the answer;
    - the sheets' warnings and source links are appended to the answer by code;
    - the loop stops after max_turns, with a safe fallback answer.
Every step is recorded in a Trace (the spec's "journal des traces d'exécution").
"""

import json
import uuid
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

import openai

from tomato_agent.agent.policy import Thresholds, decide, expert_reason
from tomato_agent.agent.prompts import SYSTEM_PROMPT, clean_llm_text, computed_summary, policy_message

MAX_TURNS = 8
MAX_NUDGES = 2
MAX_INVALID_CALLS = 2
FALLBACK_ANSWER = ("**Diagnostic probable** : impossible à établir de façon fiable.\n\n"
                   "**Actions immédiates** : isoler le plant, retirer les feuilles les plus atteintes "
                   "(hors compost), arroser au pied. Aucun traitement n'est recommandé.\n\n"
                   "**Vérifications demandées** : reprendre une photo nette en lumière naturelle.")


class Tools(Protocol):
    """What the loop needs from the MCP side: tool schemas, and a way to call a tool."""

    schemas: list[dict]

    async def call(self, name: str, arguments: dict) -> str: ...


@dataclass
class Trace:
    """Ordered record of everything the agent did, saved as JSON Lines."""

    run_id: str = field(default_factory=lambda: datetime.now(UTC).strftime("%Y%m%d-%H%M%S-")
                        + uuid.uuid4().hex[:6])
    events: list[dict] = field(default_factory=list)

    def add(self, kind: str, **data) -> None:
        self.events.append({"t": datetime.now(UTC).isoformat(timespec="seconds"), "kind": kind, **data})

    def kinds(self) -> list[str]:
        return [e["kind"] for e in self.events]

    def save(self, folder: Path) -> Path:
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{self.run_id}.jsonl"
        path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in self.events) + "\n",
                        encoding="utf-8")
        return path


def to_openai_tools(mcp_tools) -> list[dict]:
    """MCP tool descriptions -> the 'tools' format of OpenAI-compatible APIs (Groq, Gemini)."""
    return [{"type": "function",
             "function": {"name": t.name, "description": t.description, "parameters": t.inputSchema}}
            for t in mcp_tools]


def kb_source_urls(kb_result: str) -> list[str]:
    """Source links from a query_agronomy_kb result (its last line: 'Sources : url ; url')."""
    for line in reversed(kb_result.splitlines()):
        if line.startswith("Sources : "):
            return [u.strip() for u in line.removeprefix("Sources : ").split(";") if u.strip()]
    return []


def kb_warnings(kb_result: str) -> list[str]:
    """Warnings from a query_agronomy_kb result (line 'Avertissements : w1 ; w2')."""
    for line in kb_result.splitlines():
        if line.startswith("Avertissements : "):
            return [w.strip() for w in line.removeprefix("Avertissements : ").split(" ; ") if w.strip()]
    return []


def with_warnings(answer: str, warnings: list[str]) -> str:
    """Append the sheets' warnings by code: the LLM tends to leave them out."""
    if not warnings:
        return answer
    return answer.rstrip() + "\n\n**Avertissements des fiches**\n" + "\n".join(f"- {w}" for w in warnings)


def with_source_links(answer: str, urls: list[str]) -> str:
    """Append the knowledge-base links by code: the LLM must not be trusted to copy URLs."""
    if not urls:
        return answer
    return answer.rstrip() + "\n\nLiens des fiches consultées : " + " ; ".join(urls)


def is_invalid_tool_call(error: openai.BadRequestError) -> bool:
    """True when the API rejected a malformed tool call (Groq: 'tool_use_failed')."""
    text = str(error).lower()
    return "tool call validation" in text or "tool_use_failed" in text


def _parse_json(text: str) -> dict:
    try:
        value = json.loads(text)
        return value if isinstance(value, dict) else {"status": "error", "error_type": "bad_output"}
    except json.JSONDecodeError:
        return {"status": "error", "error_type": "bad_output", "message": text[:200]}


def clean_history(history: list[dict] | None) -> list[dict]:
    """Keep only the plain text of earlier turns (user and assistant), in order."""
    kept = []
    for turn in history or []:
        if turn.get("role") in ("user", "assistant") and isinstance(turn.get("content"), str):
            kept.append({"role": turn["role"], "content": turn["content"]})
    return kept


async def run_agent(llm, model: str, tools: Tools, image_path: str, user_message: str,
                    thresholds: Thresholds | None = None, known_confusions: dict | None = None,
                    max_turns: int = MAX_TURNS, history: list[dict] | None = None) -> tuple[str, Trace]:
    """Diagnose one photo. Returns (final answer in French, trace).

    `history` holds the earlier turns of the same conversation (the agent's questions and the
    farmer's answers), so that a follow-up such as "Tunis, bio" is read in context.
    """
    thresholds = thresholds or Thresholds()
    trace = Trace()
    earlier = clean_history(history)
    trace.add("user_request", image_path=image_path, message=user_message, model=model,
              thresholds=asdict(thresholds), known_confusions=known_confusions or {},
              history_turns=len(earlier))

    # ---- Turn 1, perception: done by code so the policy sees the exact numbers ----
    detection_text = await tools.call("detect_tomato_diseases", {"image_path": image_path})
    detection = _parse_json(detection_text)
    trace.add("tool_call", name="detect_tomato_diseases", arguments={"image_path": image_path})
    trace.add("tool_result", name="detect_tomato_diseases", result=detection.get("summary", detection))

    decision = decide(detection, thresholds, known_confusions)
    trace.add("policy_decision", **decision.to_dict())

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *earlier,
        {"role": "user", "content": f"{user_message}\n(Photo: {image_path})"},
        # The perception call is shown to the LLM as if it had made it itself.
        {"role": "assistant", "content": "Je commence par analyser la photo.", "tool_calls": [{
            "id": "call_detect", "type": "function",
            "function": {"name": "detect_tomato_diseases",
                         "arguments": json.dumps({"image_path": image_path})}}]},
        {"role": "tool", "tool_call_id": "call_detect", "content": detection_text},
        {"role": "system", "content": policy_message(decision)},
    ]
    allowed = {s["function"]["name"] for s in tools.schemas}
    called = {"detect_tomato_diseases"}
    source_urls: list[str] = []
    warnings: list[str] = []
    weather: dict | None = None
    rain_noted = False
    weather_down_noted = False
    nudges = 0
    invalid_calls = 0

    # ---- Turns 2..n: the LLM investigates with the tools ----
    for _ in range(max_turns):
        try:
            response = llm.chat.completions.create(model=model, messages=messages, tools=tools.schemas,
                                                  tool_choice="auto", temperature=0)
        except openai.BadRequestError as error:
            if not is_invalid_tool_call(error):
                raise  # a real configuration problem: let it surface
            invalid_calls += 1
            trace.add("guardrail", invalid_tool_call=str(error)[:500], attempt=invalid_calls)
            if invalid_calls > MAX_INVALID_CALLS:
                break  # the LLM keeps failing: safe fallback below
            messages.append({"role": "system", "content":
                             f"Your last tool call was rejected by the API: {str(error)[:300]}. "
                             "Every tool call must include ALL required arguments, e.g. "
                             "query_agronomy_kb(disease=..., farming_mode=...). Try again."})
            continue
        msg = response.choices[0].message

        if msg.tool_calls:
            if msg.content:
                trace.add("reasoning", text=msg.content)
            messages.append({"role": "assistant", "content": msg.content or "", "tool_calls": [
                {"id": tc.id, "type": "function",
                 "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                for tc in msg.tool_calls]})
            for tc in msg.tool_calls:
                name = tc.function.name
                args = _parse_json(tc.function.arguments or "{}")
                if name == "flag_for_expert_review":  # never trust the LLM to copy these
                    args.update(image_path=image_path, yolo_output=detection,
                                reason=expert_reason(decision, str(args.get("reason", ""))))
                if name == "detect_tomato_diseases":
                    result = "Already done: use the detection result above."
                elif name not in allowed:
                    result = f"ERROR (unknown_tool): no tool named {name!r}."
                else:
                    result = await tools.call(name, args)
                    called.add(name)
                    if name == "query_agronomy_kb":
                        source_urls += [u for u in kb_source_urls(result) if u not in source_urls]
                        warnings += [w for w in kb_warnings(result) if w not in warnings]
                    if name == "get_weather_context":
                        weather = _parse_json(result)
                logged_args = {k: v for k, v in args.items() if k != "yolo_output"}
                trace.add("tool_call", name=name, arguments=logged_args)
                trace.add("tool_result", name=name, result=result[:1500])
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})
            rain_soon = (weather or {}).get("disease_pressure", {}).get("treatment_washoff_risk") == "élevé"
            if rain_soon and not rain_noted:  # said once, right after the weather result
                rain_noted = True
                messages.append({"role": "system", "content":
                                 "Computed from the weather: rain is expected within 12 h. Any spray "
                                 "must be planned AFTER the rain, on dry foliage."})
            if weather is not None and weather.get("status") != "ok" and not weather_down_noted:
                # Live run: with the weather down, the answer still gave rain-dependent spray timing.
                weather_down_noted = True
                messages.append({"role": "system", "content":
                                 "The weather service is UNAVAILABLE. Give NO spray timing and no advice "
                                 "that depends on rain or the forecast. Say that the timing must be "
                                 "checked against a weather forecast before any application."})
            continue

        # The LLM wants to answer: first check the policy's required tools were called.
        missing = [t for t in decision.required_tools if t not in called]
        if missing and nudges < MAX_NUDGES:
            nudges += 1
            trace.add("guardrail", missing_tools=missing, draft=msg.content)
            messages.append({"role": "assistant", "content": msg.content or ""})
            messages.append({"role": "system", "content":
                             f"You answered too early. The policy requires calling: {', '.join(missing)}. "
                             "Call them now, then write the final answer."})
            continue

        llm_text = clean_llm_text(msg.content) if msg.content else FALLBACK_ANSWER
        answer = computed_summary(decision, weather) + "\n\n" + llm_text
        answer = with_source_links(with_warnings(answer, warnings), source_urls)
        trace.add("final_answer", text=answer, tools_called=sorted(called), missing_tools=missing,
                  warnings=warnings)
        return answer, trace

    trace.add("final_answer", text=FALLBACK_ANSWER, tools_called=sorted(called),
              note=f"stopped after {max_turns} turns or {invalid_calls} rejected tool calls")
    return FALLBACK_ANSWER, trace
