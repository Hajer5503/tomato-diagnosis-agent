"""Tests for the MCP server: tool registration, schemas, and a real stdio round trip."""

import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from tomato_agent.server.app import mcp


def list_tools():
    return asyncio.run(mcp.list_tools())


def call(tool, args):
    """Call a tool in-process and decode its JSON result."""
    content = asyncio.run(mcp.call_tool(tool, args))
    if isinstance(content, tuple):  # newer MCP versions return (content, structured)
        content = content[0]
    return json.loads(content[0].text)


def test_detect_tool_is_registered():
    assert "detect_tomato_diseases" in {t.name for t in list_tools()}


def test_every_tool_is_documented_for_the_llm():
    for tool in list_tools():
        assert tool.description and len(tool.description) > 100, f"{tool.name}: docstring too short"
        for name, prop in tool.inputSchema["properties"].items():
            assert prop.get("description"), f"{tool.name}.{name} has no description"


def test_missing_image_returns_structured_error():
    out = call("detect_tomato_diseases", {"image_path": "does/not/exist.jpg"})
    assert out == {"status": "error", "error_type": "image_not_found",
                   "message": "No image file at 'does/not/exist.jpg'."}


def test_corrupted_image_returns_structured_error(tmp_path):
    bad = tmp_path / "corrupted.jpg"
    bad.write_bytes(b"\xff\xd8\xff\xe0 not a real jpeg")
    out = call("detect_tomato_diseases", {"image_path": str(bad)})
    assert out["error_type"] == "invalid_image"


def test_stdio_round_trip():
    """Start the server as a separate process, exactly like the agent will, and call a tool."""
    async def scenario():
        params = StdioServerParameters(command=sys.executable, args=["-m", "tomato_agent.server"])
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            result = await session.call_tool("detect_tomato_diseases", {"image_path": "nope.jpg"})
            return {t.name for t in tools.tools}, json.loads(result.content[0].text)

    names, out = asyncio.run(scenario())
    assert "detect_tomato_diseases" in names
    assert out["error_type"] == "image_not_found"
def test_weather_tool_simulated(monkeypatch):
    monkeypatch.setenv("WEATHER_MODE", "simulated")
    out = call("get_weather_context", {"location": "Pontoise"})
    assert out["status"] == "ok"
    assert out["hours_until_next_rain"] == 6


def test_weather_tool_api_down(monkeypatch):
    monkeypatch.setenv("WEATHER_MODE", "down")
    out = call("get_weather_context", {"location": "Pontoise"})
    assert out["error_type"] == "weather_unavailable"

def test_review_tool(tmp_path, monkeypatch):
    from tomato_agent.server import review

    monkeypatch.setattr(review, "REVIEW_DIR", tmp_path)
    content = asyncio.run(mcp.call_tool("flag_for_expert_review", {
        "image_path": "nope.jpg", "yolo_output": {}, "reason": "test case"}))
    if isinstance(content, tuple):
        content = content[0]
    assert content[0].text.startswith("Case ")
    assert len(review.load_queue(tmp_path)) == 1


def test_server_exposes_the_four_tools_of_the_spec():
    assert {t.name for t in list_tools()} == {
        "detect_tomato_diseases", "get_weather_context", "query_agronomy_kb", "flag_for_expert_review"}
