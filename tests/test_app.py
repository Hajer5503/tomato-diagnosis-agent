"""The demo chatbot: it builds, keeps the conversation, and shows errors instead of crashing."""

from pathlib import Path

import pytest

gr = pytest.importorskip("gradio")  # the demo extra is optional: skip these tests without it

from tomato_agent import app  # noqa: E402


def test_the_interface_builds():
    assert isinstance(app.build_app(), gr.Blocks)


def test_asks_for_a_photo_first():
    chat, box, trace = app.respond("bonjour", app.fresh_chat(), None)
    assert chat[-1]["content"] == app.NO_PHOTO
    assert chat[-2] == {"role": "user", "content": "bonjour"}
    assert box == "" and trace == ""


def test_an_empty_message_changes_nothing():
    chat, box, _ = app.respond("   ", app.fresh_chat(), "leaf.jpg")
    assert chat == app.fresh_chat()


def test_a_configuration_error_is_shown_in_the_chat(monkeypatch):
    async def missing_key(*args, **kwargs):
        raise SystemExit("LLM_API_KEY is missing")

    monkeypatch.setattr(app, "diagnose", missing_key)
    chat, _, _ = app.respond("bonjour", app.fresh_chat(), "leaf.jpg")
    assert "LLM_API_KEY is missing" in chat[-1]["content"]


def test_an_agent_error_is_shown_in_the_chat(monkeypatch):
    async def broken(*args, **kwargs):
        raise RuntimeError("tool server stopped")

    monkeypatch.setattr(app, "diagnose", broken)
    chat, _, _ = app.respond("bonjour", app.fresh_chat(), "leaf.jpg")
    assert "RuntimeError" in chat[-1]["content"] and "tool server stopped" in chat[-1]["content"]


def test_the_earlier_turns_are_sent_with_each_follow_up(monkeypatch, tmp_path):
    trace_file = tmp_path / "trace.jsonl"
    trace_file.write_text("", encoding="utf-8")
    seen = {}

    async def fake_diagnose(image, message, policy, history=None):
        seen["history"] = history
        seen["message"] = message
        return "Réponse : feuille saine.", Path(trace_file)

    monkeypatch.setattr(app, "diagnose", fake_diagnose)
    monkeypatch.setattr(app, "load_events", lambda path: [])
    monkeypatch.setattr(app, "render", lambda events: "1. étape de test")

    # first message: the agent's question comes back
    chat, box, trace = app.respond("Que faire ?", app.fresh_chat(), "leaf.jpg")
    assert "feuille saine" in chat[-1]["content"]
    assert "1. étape de test" in trace and box == ""
    # follow-up: the whole conversation so far is sent to the agent, with the new message last
    before = list(chat)
    chat, _, _ = app.respond("Tunis, agriculture biologique", chat, "leaf.jpg")
    assert seen["history"] == before
    assert seen["message"] == "Tunis, agriculture biologique"
    assert len(chat) == len(before) + 2


def test_a_new_photo_starts_a_new_conversation():
    chat, box, trace = app.new_conversation()
    assert chat == app.fresh_chat() and box == "" and trace == ""
