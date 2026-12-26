"""Tests for the readable trace display (Phase 6.4)."""

import json

from tomato_agent.evaluation.show_trace import describe, latest_trace, load_events, main, render

SAMPLE = [
    {"t": "2026-12-26T11:20:25+00:00", "kind": "user_request", "image_path": "val_0044.jpg",
     "message": "Que dois-je faire ?", "known_confusions": {"septoria_leaf_spot": "bacterial_spot"}},
    {"t": "2026-12-26T11:20:35+00:00", "kind": "tool_call", "name": "detect_tomato_diseases",
     "arguments": {"image_path": "val_0044.jpg"}},
    {"t": "2026-12-26T11:20:35+00:00", "kind": "tool_result", "name": "detect_tomato_diseases",
     "result": {"top_class": "early_blight", "c_max": 0.795}},
    {"t": "2026-12-26T11:20:35+00:00", "kind": "policy_decision", "regime": "moderate",
     "diagnosis": "early_blight", "c_max": 0.795, "delta_c": 0.654, "allow_treatment": "conditional",
     "reasons": ["c_max < 0.8: contextual investigation"], "healthy_rival": 0.406},
    {"t": "2026-12-26T11:21:01+00:00", "kind": "guardrail", "attempt": 1,
     "invalid_tool_call": "missing properties: 'disease'"},
    {"t": "2026-12-26T11:21:10+00:00", "kind": "final_answer", "text": "**Synthèse calculée**",
     "tools_called": ["detect_tomato_diseases", "query_agronomy_kb"], "warnings": []},
]


def _write(tmp_path, events, name="20261226-112025-aaaaaa.jsonl"):
    path = tmp_path / name
    path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in events) + "\n", encoding="utf-8")
    return path


def test_render_numbers_each_step_and_shows_the_header():
    text = render(SAMPLE)
    assert text.splitlines()[0] == "Trace : 6 événements, 1 appel(s) d'outil, régime moderate"
    assert "[01] 11:20:25  Demande de l'agriculteur : « Que dois-je faire ? »" in text
    assert "[06] 11:21:10  Réponse finale : **Synthèse calculée**" in text


def test_tool_call_and_result_are_readable():
    assert describe(SAMPLE[1]) == ["Appel d'outil : detect_tomato_diseases(image_path=val_0044.jpg)"]
    assert "early_blight" in describe(SAMPLE[2])[0]


def test_policy_decision_lists_reasons_and_healthy_rival():
    lines = describe(SAMPLE[3])
    assert lines[0].startswith("Décision : régime moderate, diagnostic early_blight")
    assert "  - c_max < 0.8: contextual investigation" in lines
    assert "  - feuille saine en second : 0.406" in lines


def test_long_tool_results_are_cut():
    event = {"kind": "tool_result", "name": "query_agronomy_kb", "result": "mot " * 200}
    line = describe(event)[0]
    assert line.endswith("…") and len(line) < 400


def test_guardrail_is_shown_with_its_attempt_number():
    assert describe(SAMPLE[4])[0].startswith("Garde-fou (tentative 1)")


def test_unknown_kind_is_shown_not_dropped():
    lines = describe({"t": "2026-12-26T11:30:00+00:00", "kind": "new_kind", "x": 1})
    assert lines[0].startswith("new_kind :")


def test_empty_trace_does_not_crash():
    assert render([]) == "Trace vide."


def test_latest_trace_picks_the_last_name(tmp_path):
    _write(tmp_path, SAMPLE, "20261226-100000-aaaaaa.jsonl")
    newest = _write(tmp_path, SAMPLE, "20261226-120000-bbbbbb.jsonl")
    assert latest_trace(tmp_path) == newest


def test_latest_trace_is_none_for_an_empty_folder(tmp_path):
    assert latest_trace(tmp_path) is None


def test_main_prints_a_trace_file(tmp_path, capsys):
    path = _write(tmp_path, SAMPLE)
    assert main([str(path)]) == 0
    assert "Réponse finale" in capsys.readouterr().out


def test_main_with_latest_and_dir(tmp_path, capsys):
    _write(tmp_path, SAMPLE)
    assert main(["--latest", "--dir", str(tmp_path)]) == 0
    assert "Trace :" in capsys.readouterr().out


def test_main_without_a_trace_returns_an_error(tmp_path, capsys):
    assert main(["--latest", "--dir", str(tmp_path)]) == 1
    assert "Aucune trace" in capsys.readouterr().out


def test_load_events_skips_blank_lines(tmp_path):
    path = tmp_path / "t.jsonl"
    path.write_text(json.dumps(SAMPLE[0]) + "\n\n" + json.dumps(SAMPLE[1]) + "\n", encoding="utf-8")
    assert len(load_events(path)) == 2
