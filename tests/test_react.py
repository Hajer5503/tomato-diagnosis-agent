"""Tests for the ReAct loop, with a scripted fake LLM and fake tools (no API call, no model)."""

import asyncio
import json
from types import SimpleNamespace

import httpx
import openai

from tomato_agent.agent.react import (
    FALLBACK_ANSWER,
    kb_source_urls,
    kb_warnings,
    run_agent,
    to_openai_tools,
)

MODERATE = {"status": "ok", "summary": {"c_max": 0.61, "delta_c": 0.07, "classes_ranked": [
    {"class": "late_blight", "confidence": 0.61}, {"class": "early_blight", "confidence": 0.54}]}}
LOW = {"status": "error", "error_type": "invalid_image", "message": "corrupted"}


# ---------- fakes ----------

def tool_call(name, **arguments):
    function = SimpleNamespace(name=name, arguments=json.dumps(arguments))
    return SimpleNamespace(id=f"call_{name}", function=function)


def reply(content=None, *calls):
    """One fake LLM response: either tool calls, or a final text answer."""
    message = SimpleNamespace(content=content, tool_calls=list(calls) or None)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class FakeLLM:
    """Returns scripted responses in order and records what it was sent."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.sent = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.sent.append(kwargs["messages"][:])
        return self.responses.pop(0)


class FakeTools:
    NAMES = ["detect_tomato_diseases", "get_weather_context", "query_agronomy_kb", "flag_for_expert_review"]

    def __init__(self, detection):
        self.detection = detection
        self.calls = []
        self.schemas = [{"type": "function", "function": {"name": n}} for n in self.NAMES]

    async def call(self, name, arguments):
        self.calls.append((name, arguments))
        if name == "detect_tomato_diseases":
            return json.dumps(self.detection)
        return f"result of {name}"


def run(llm, tools, message="Photo prise près de Pontoise, je suis en bio."):
    return asyncio.run(run_agent(llm, "fake-model", tools, "leaf.jpg", message))


def test_earlier_turns_reach_the_llm_in_order():
    llm = FakeLLM(*[reply("Où se trouve votre champ ?") for _ in range(8)])  # one per allowed turn
    earlier = [{"role": "user", "content": "Bonjour"},
               {"role": "assistant", "content": "Où se trouve votre champ ?"},
               {"role": "system", "content": "this is not a conversation turn"}]
    asyncio.run(run_agent(llm, "fake-model", FakeTools(LOW), "leaf.jpg", "Tunis, bio.", history=earlier))
    sent = llm.sent[0]
    assert sent[1] == {"role": "user", "content": "Bonjour"}
    assert sent[2] == {"role": "assistant", "content": "Où se trouve votre champ ?"}
    assert "Tunis, bio." in sent[3]["content"]  # the new message comes after the history
    assert all("this is not a conversation turn" not in m["content"] for m in sent if "content" in m)


# ---------- scenarios ----------

def test_spec_scenario_pontoise():
    llm = FakeLLM(
        reply("Je vérifie la météo.", tool_call("get_weather_context", location="Pontoise")),
        reply(None, tool_call("query_agronomy_kb", disease="mildiou", farming_mode="bio")),
        reply("**Diagnostic probable** : mildiou ..."),
    )
    tools = FakeTools(MODERATE)
    answer, trace = run(llm, tools)

    assert answer.startswith("**Synthèse calculée")
    assert "**Diagnostic probable**" in answer
    assert [name for name, _ in tools.calls] == [
        "detect_tomato_diseases", "get_weather_context", "query_agronomy_kb"]
    decision = next(e for e in trace.events if e["kind"] == "policy_decision")
    assert decision["regime"] == "moderate"
    assert "reasoning" in trace.kinds()  # "Je vérifie la météo." is kept in the trace
    policy_text = llm.sent[0][-1]["content"]  # the last message before the first LLM call
    assert "regime: moderate" in policy_text and "duvet blanchâtre" in policy_text


def test_guardrail_forces_required_tools():
    llm = FakeLLM(
        reply("C'est du mildiou."),  # answers too early: no weather, no knowledge base
        reply(None, tool_call("get_weather_context", location="Pontoise"),
              tool_call("query_agronomy_kb", disease="mildiou", farming_mode="bio")),
        reply("**Diagnostic probable** : mildiou probable ..."),
    )
    answer, trace = run(llm, FakeTools(MODERATE))
    guardrail = next(e for e in trace.events if e["kind"] == "guardrail")
    assert guardrail["missing_tools"] == ["get_weather_context", "query_agronomy_kb"]
    assert "probable" in answer


def test_low_regime_review_gets_real_photo_and_yolo_output():
    llm = FakeLLM(
        reply(None, tool_call("flag_for_expert_review", reason="image illisible")),
        reply("**Diagnostic probable** : impossible ..."),
    )
    tools = FakeTools(LOW)
    run(llm, tools)
    name, args = tools.calls[-1]
    assert name == "flag_for_expert_review"
    assert args["image_path"] == "leaf.jpg" and args["yolo_output"] == LOW
    assert "image illisible" in args["reason"]  # the LLM's note is kept, after the code's facts
    assert "c_max=" in args["reason"]           # the facts come from the policy, not the LLM


def test_unknown_tool_is_refused_and_loop_continues():
    llm = FakeLLM(
        reply(None, tool_call("buy_pesticide", product="x")),
        reply(None, tool_call("flag_for_expert_review", reason="doute")),
        reply("**Diagnostic probable** : ..."),
    )
    _, trace = run(llm, FakeTools(LOW))
    refused = next(e for e in trace.events if e["kind"] == "tool_result" and e["name"] == "buy_pesticide")
    assert refused["result"].startswith("ERROR (unknown_tool)")


def test_detection_is_never_run_twice():
    llm = FakeLLM(
        reply(None, tool_call("detect_tomato_diseases", image_path="leaf.jpg")),
        reply(None, tool_call("flag_for_expert_review", reason="x")),
        reply("fin"),
    )
    tools = FakeTools(LOW)
    run(llm, tools)
    assert [n for n, _ in tools.calls].count("detect_tomato_diseases") == 1


def test_endless_loop_stops_with_safe_answer():
    looping = [reply(None, tool_call("get_weather_context", location="Pontoise")) for _ in range(8)]
    answer, trace = run(FakeLLM(*looping), FakeTools(MODERATE))
    assert answer == FALLBACK_ANSWER
    assert "stopped after 8 turns" in trace.events[-1]["note"]


def test_trace_is_saved_as_json_lines(tmp_path):
    llm = FakeLLM(reply(None, tool_call("flag_for_expert_review", reason="x")), reply("fin"))
    _, trace = run(llm, FakeTools(LOW))
    path = trace.save(tmp_path)
    events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert events[0]["kind"] == "user_request"
    assert events[-1]["kind"] == "final_answer"


def test_mcp_tools_are_converted_to_openai_format():
    mcp_tool = SimpleNamespace(name="get_weather_context", description="Weather.",
                               inputSchema={"type": "object", "properties": {}})
    assert to_openai_tools([mcp_tool]) == [{"type": "function", "function": {
        "name": "get_weather_context", "description": "Weather.",
        "parameters": {"type": "object", "properties": {}}}}]


def test_source_links_are_appended_by_code():
    class KbTools(FakeTools):
        async def call(self, name, arguments):
            if name == "query_agronomy_kb":
                self.calls.append((name, arguments))
                return "Fiches...\nSources : https://ephytia.inrae.fr/a ; https://eur-lex.europa.eu/b"
            return await super().call(name, arguments)

    llm = FakeLLM(
        reply(None, tool_call("get_weather_context", location="Pontoise"),
              tool_call("query_agronomy_kb", disease="mildiou", farming_mode="bio")),
        reply("**Diagnostic probable** : mildiou."),
    )
    answer, _ = run(llm, KbTools(MODERATE))
    assert answer.endswith("Liens des fiches consultées : https://ephytia.inrae.fr/a ; https://eur-lex.europa.eu/b")


def test_kb_source_urls_parsing():
    assert kb_source_urls("x\nSources : https://a ; https://b") == ["https://a", "https://b"]
    assert kb_source_urls("ERROR (unknown_disease): ...") == []


def test_sheet_warnings_are_appended_by_code():
    class KbTools(FakeTools):
        async def call(self, name, arguments):
            if name == "query_agronomy_kb":
                self.calls.append((name, arguments))
                return ("Fiches...\nAvertissements : Rare en France : à confirmer.\n"
                        "Sources : https://ephytia.inrae.fr/a")
            return await super().call(name, arguments)

    llm = FakeLLM(
        reply(None, tool_call("get_weather_context", location="Pontoise"),
              tool_call("query_agronomy_kb", disease="septoriose", farming_mode="bio")),
        reply("**Diagnostic probable** : septoriose."),
    )
    answer, trace = run(llm, KbTools(MODERATE))
    assert "**Avertissements des fiches**\n- Rare en France : à confirmer." in answer
    assert answer.index("Avertissements des fiches") < answer.index("Liens des fiches")
    assert trace.events[-1]["warnings"] == ["Rare en France : à confirmer."]


def test_kb_warnings_parsing():
    assert kb_warnings("x\nAvertissements : a ; b\nSources : https://a") == ["a", "b"]
    assert kb_warnings("x\nSources : https://a") == []


def invalid_tool_call_error() -> openai.BadRequestError:
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    return openai.BadRequestError(
        "Error code: 400 - Tool call validation failed: parameters for tool query_agronomy_kb "
        "did not match schema", response=httpx.Response(400, request=request), body=None)


class RejectingLLM:
    """Raises the Groq 'tool call validation failed' error n times, then behaves like `then`."""

    def __init__(self, failures: int, then=None):
        self.failures, self.then = failures, then
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        if self.failures:
            self.failures -= 1
            raise invalid_tool_call_error()
        return self.then.chat.completions.create(**kwargs)


def test_rejected_tool_call_is_retried():
    then = FakeLLM(
        reply(None, tool_call("get_weather_context", location="Pontoise"),
              tool_call("query_agronomy_kb", disease="mildiou", farming_mode="bio")),
        reply("**Diagnostic probable** : mildiou."),
    )
    answer, trace = run(RejectingLLM(1, then), FakeTools(MODERATE))
    assert "**Diagnostic probable** : mildiou." in answer
    assert any(e.get("invalid_tool_call") for e in trace.events)


def test_repeated_rejections_give_the_safe_fallback():
    answer, trace = run(RejectingLLM(10), FakeTools(MODERATE))
    assert answer == FALLBACK_ANSWER
    assert sum(1 for e in trace.events if e.get("invalid_tool_call")) == 3

def test_summary_opens_the_answer_and_rain_is_announced_to_the_llm():
    class RainyTools(FakeTools):
        async def call(self, name, arguments):
            if name == "get_weather_context":
                self.calls.append((name, arguments))
                return json.dumps({"status": "ok", "hours_until_next_rain": 6,
                                   "disease_pressure": {"treatment_washoff_risk": "élevé"}})
            return await super().call(name, arguments)

    llm = FakeLLM(
        reply(None, tool_call("get_weather_context", location="Pontoise"),
              tool_call("query_agronomy_kb", disease="mildiou", farming_mode="bio")),
        reply("**Diagnostic probable** : mildiou."),
    )
    answer, _ = run(llm, RainyTools(MODERATE))
    assert answer.startswith("**Synthèse calculée")
    assert "pluie attendue dans environ 6 h" in answer
    rain_notes = [m for m in llm.sent[-1] if m["role"] == "system" and "AFTER the rain" in m["content"]]
    assert len(rain_notes) == 1  # told once, right after the weather result
