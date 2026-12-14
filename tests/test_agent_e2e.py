"""End-to-end: the real MCP server (subprocess, stdio) + the ReAct loop with a scripted LLM."""

import asyncio
import json

from test_react import FakeLLM, reply, tool_call

from tomato_agent.agent.mcp_client import connect_tools
from tomato_agent.agent.react import run_agent


def test_corrupted_photo_end_to_end(tmp_path):
    photo = tmp_path / "corrupted.jpg"
    photo.write_bytes(b"\xff\xd8\xff\xe0 not a real jpeg")
    queue = tmp_path / "queue"
    llm = FakeLLM(
        reply("Je vérifie la météo.", tool_call("get_weather_context", location="Pontoise")),
        reply(None, tool_call("flag_for_expert_review", reason="image illisible")),
        reply("**Diagnostic probable** : impossible, photo illisible."),
    )

    async def scenario():
        env = {"WEATHER_MODE": "simulated", "REVIEW_QUEUE_DIR": str(queue)}
        async with connect_tools(env) as tools:
            return await run_agent(llm, "fake-model", tools, str(photo), "Pontoise, bio.")

    answer, trace = asyncio.run(scenario())

    decision = next(e for e in trace.events if e["kind"] == "policy_decision")
    assert decision["regime"] == "low"  # corrupted image -> precautionary principle
    results = {e["name"]: e["result"] for e in trace.events if e["kind"] == "tool_result"}
    assert json.loads(results["get_weather_context"])["source"] == "simulated"  # env reached the server
    case = json.loads((queue / "queue.jsonl").read_text(encoding="utf-8"))
    assert case["reason"] == "image illisible"
    assert case["yolo_output"]["error_type"] == "invalid_image"  # the real YOLO output, not the LLM's
    assert answer.startswith("**Diagnostic probable**")
