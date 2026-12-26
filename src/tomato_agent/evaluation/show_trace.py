"""Readable display of one execution trace, for the demo and the report.

A trace is one JSON event per line (written by the agent): the user's request, each tool call and
result, the policy decision, guardrails and the final answer. This module turns it into numbered,
readable steps.

Show a trace (from the project root):
    python -m tomato_agent.evaluation.show_trace logs/traces/<file>.jsonl
    python -m tomato_agent.evaluation.show_trace --latest
    python -m tomato_agent.evaluation.show_trace --latest --dir reports/eval/<run>/traces
"""

import argparse
import json
from pathlib import Path

TRACE_DIR = Path("logs/traces")
MAX_RESULT_CHARS = 300  # tool results are long; the report needs the gist, not every byte
MAX_ANSWER_CHARS = 700


def load_events(path: Path) -> list[dict]:
    """All events of a trace, in order. Blank lines are skipped."""
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def latest_trace(trace_dir: Path = TRACE_DIR) -> Path | None:
    """The most recent trace: file names start with a timestamp, so the last name sorts last."""
    files = sorted(trace_dir.glob("*.jsonl")) if trace_dir.is_dir() else []
    return files[-1] if files else None


def _short(value, limit: int = MAX_RESULT_CHARS) -> str:
    """One line, cut to a limit. Dicts and lists are shown as compact JSON."""
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit] + " …"


def _clock(event: dict) -> str:
    """HH:MM:SS from an ISO timestamp such as 2026-12-26T11:20:25+00:00."""
    return event.get("t", "")[11:19] or "--:--:--"


def _arguments(arguments) -> str:
    if isinstance(arguments, dict):
        return ", ".join(f"{k}={_short(v, 120)}" for k, v in arguments.items())
    return _short(arguments, 200)


def describe(event: dict) -> list[str]:
    """The readable lines for one event. Unknown kinds are shown, never dropped."""
    kind = event.get("kind", "?")
    if kind == "user_request":
        lines = [f"Demande de l'agriculteur : « {event.get('message', '')} »",
                 f"Photo : {event.get('image_path', '?')}"]
        if event.get("known_confusions"):
            lines.append(f"Confusions connues : {_short(event['known_confusions'], 200)}")
        return lines
    if kind == "tool_call":
        return [f"Appel d'outil : {event.get('name', '?')}({_arguments(event.get('arguments'))})"]
    if kind == "tool_result":
        return [f"Résultat ({event.get('name', '?')}) : {_short(event.get('result', ''))}"]
    if kind == "policy_decision":
        head = (f"Décision : régime {event.get('regime')}, diagnostic {event.get('diagnosis')}, "
                f"c_max {event.get('c_max')}, delta_c {event.get('delta_c')}, "
                f"traitement {event.get('allow_treatment')}")
        lines = [head]
        lines += [f"  - {reason}" for reason in event.get("reasons", [])]
        if event.get("healthy_rival") is not None:
            lines.append(f"  - feuille saine en second : {event['healthy_rival']}")
        return lines
    if kind == "guardrail":
        return [f"Garde-fou (tentative {event.get('attempt', '?')}) : "
                f"{_short(event.get('invalid_tool_call', ''), 200)}"]
    if kind == "final_answer":
        lines = [f"Réponse finale : {_short(event.get('text', ''), MAX_ANSWER_CHARS)}"]
        if event.get("warnings"):
            lines.append(f"Avertissements : {_short(event['warnings'], 300)}")
        if event.get("tools_called"):
            lines.append(f"Outils appelés : {', '.join(event['tools_called'])}")
        return lines
    return [f"{kind} : {_short(event, 300)}"]


def render(events: list[dict]) -> str:
    """The whole trace as numbered steps, with a short header."""
    if not events:
        return "Trace vide."
    tools = [e.get("name", "?") for e in events if e.get("kind") == "tool_call"]
    regimes = [e.get("regime") for e in events if e.get("kind") == "policy_decision"]
    header = [
        f"Trace : {len(events)} événements, {len(tools)} appel(s) d'outil"
        + (f", régime {regimes[-1]}" if regimes else ""),
        f"De {_clock(events[0])} à {_clock(events[-1])}",
        "",
    ]
    body = []
    for number, event in enumerate(events, start=1):
        first, *rest = describe(event)
        body.append(f"[{number:02d}] {_clock(event)}  {first}")
        body += [f"       {line}" for line in rest]
    return "\n".join(header + body)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Show one agent execution trace in readable steps.")
    parser.add_argument("trace", nargs="?", type=Path, help="path to a .jsonl trace")
    parser.add_argument("--latest", action="store_true", help="show the most recent trace")
    parser.add_argument("--dir", type=Path, default=TRACE_DIR, help="folder to search with --latest")
    args = parser.parse_args(argv)

    path = args.trace
    if path is None and args.latest:
        path = latest_trace(args.dir)
    if path is None or not path.is_file():
        print("Aucune trace à afficher : indiquez un fichier ou utilisez --latest.")
        return 1
    print(render(load_events(path)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
