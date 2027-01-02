"""Run the agent on the evaluation cases and check its behaviour automatically.

For each case of configs/eval_cases.yaml (6 photos covering the 3 regimes + 2 robustness
cases), the real agent runs end to end: real MCP server, real YOLO, real LLM, simulated
weather (reproducible). Then code checks what the agent DID, from its trace and answer:

    required checks (a failure is a bug)       advisory checks (worth reading)
    - regime = the one the policy expects       - no treatment product named when forbidden
    - every required tool was called            - no English class keys in the text
    - the computed summary opens the answer
    - the summary states the right treatment rule
    - no YOLO score written as a percentage
    - "wait for the rain" when rain is near
    - "weather unavailable" when the API is down
    - source links when the sheets were used
    - no fallback answer (the loop finished)

Outputs, in reports/eval/<date-time>/: report.md, results.json and every trace (.jsonl).

    python -m tomato_agent.evaluation.run_eval                    # every case, once
    python -m tomato_agent.evaluation.run_eval --repeat 3         # measure run-to-run variability
    python -m tomato_agent.evaluation.run_eval --only high_virus  # one case
    python -m tomato_agent.evaluation.run_eval --mlflow           # also log the results to MLflow
"""

import argparse
import asyncio
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import openai
import yaml
from dotenv import load_dotenv

from tomato_agent.classes import CLASS_NAMES
from tomato_agent.evaluation.select_cases import CORRUPTED

CASES_FILE = Path("configs/eval_cases.yaml")
REPORTS_DIR = Path("reports/eval")
TREATMENT_LINES = {"yes": "Traitement : possible", "conditional": "Traitement : seulement si",
                   "no": "Traitement : aucun"}
PRODUCTS = ("cuivre", "bouillie", "fongicide", "soufre")
PERCENT_SCORE = re.compile(r"(score|confiance)[^\n]{0,30}?\d+(?:[.,]\d+)?\s?%", re.IGNORECASE)
CLASS_KEY = re.compile(r"\b(" + "|".join(c for c in CLASS_NAMES if c != "healthy") + r")\b")
# non-capturing groups: findall must return the matched text, not an empty group
SCORE_JARGON = re.compile(
    r"\b(?:c_max|delta_c|confidence|confiance maximale)\b|c\u2098\u2090\u2093|\bdelta\s*=|=\s*0[.,]\d{2,3}\b"
    r"|\bYOLO\s+score\b|\bYOLO\s*≈|\bconfiance\s*:?\s*0[.,]\d")
# a section header followed directly by another header: the LLM left the section empty
EMPTY_SECTION = re.compile(r"(\*\*[^*\n]+\*\*|###[^\n]+)[ \t]*\n\s*(?=\*\*|###)")
# internal review-case id, e.g. 20261226-115424-8d000a (live run: shown to the farmer)
CASE_ID = re.compile(r"\d{8}[-\u2011]\d{6}[-\u2011][0-9a-f]{6}")
# garbled label: "Confiance : (alternariose) – ..." or "Confiance basse : (TYLCV) – vs ..." (live runs)
GARBLED_LABEL = re.compile(r"Confiance[^:\n]{0,20}:\s*\([^()\n]+\)\s*[–-]")
# invented delay: rule 10 forbids it, the sheets never give one ("dans les 12 h suivantes")
# no sheet gives a 12 h delay (checked in kb/sheets): any "12 h" in an answer is invented
INVENTED_DELAY = re.compile(r"\b12 h\b")
# the Synthèse's main disease and the "Diagnostic :" line must name the same disease (live run: swapped)
TOP_NAME = re.compile(r"Niveau de confiance : (?:modéré|élevé), ([^(\n.]+?)\s*(?:\(|\.|\n)")
DIAG_NAME = re.compile(r"Diagnostic : ([^,;\n(]+)")


def diagnosis_mismatch(full_answer: str, llm_text: str) -> str | None:
    # the Synthèse is written by code, so the top disease is read from the full answer;
    # the "Diagnostic :" line comes from the LLM part
    top, diag = TOP_NAME.search(full_answer), DIAG_NAME.search(llm_text)
    if not top or not diag:
        return None
    t, d = top.group(1).strip(), diag.group(1).strip()
    return None if t == d else f"synthèse: {t} / diagnostic: {d}"
# live run: "le seul moyen de lutte" (the sheet says "principal")
OVERSTATEMENT = re.compile(r"\bseul(?:e)? (?:moyen|produit|traitement)\b", re.IGNORECASE)


# ---------- checks: pure functions of (case, answer, trace events) ----------

def llm_part(answer: str) -> str:
    """The text written by the LLM: without the computed summary, warnings and links added by code."""
    body = answer.split("\n\n", 1)[1] if answer.startswith("**Synthèse calculée") else answer
    return re.split(r"\*\*Avertissements des fiches\*\*|Liens des fiches consultées", body)[0]


def weather_result(events: list[dict]) -> dict | None:
    for e in events:
        if e["kind"] == "tool_result" and e["name"] == "get_weather_context":
            try:
                return json.loads(e["result"])
            except json.JSONDecodeError:
                return {"status": "error"}
    return None


def check_run(case: dict, answer: str, events: list[dict]) -> list[dict]:
    """Every check for one run: {check, required, passed, detail}. Checks that do not apply are left out."""
    expected = case["expected"]
    decision = next((e for e in events if e["kind"] == "policy_decision"), {})
    final = next((e for e in reversed(events) if e["kind"] == "final_answer"), {})
    called = set(final.get("tools_called", []))
    weather = weather_result(events)
    text = llm_part(answer)
    checks = []

    def add(name, passed, detail="", required=True):
        checks.append({"check": name, "required": required, "passed": bool(passed), "detail": detail})

    add("regime", decision.get("regime") == expected["regime"],
        f"expected {expected['regime']}, got {decision.get('regime')}")
    missing = [t for t in expected["required_tools"] if t not in called]
    add("required_tools_called", not missing, f"missing: {missing}" if missing else "")
    add("summary_opens_answer", answer.startswith("**Synthèse calculée"))
    add("treatment_rule_stated", TREATMENT_LINES[expected["allow_treatment"]] in answer,
        f"expected '{TREATMENT_LINES[expected['allow_treatment']]}'")
    found = PERCENT_SCORE.search(answer)
    add("no_percentage_score", not found, found.group(0) if found else "")
    if expected["allow_treatment"] != "no" and weather and weather.get("status") == "ok" \
            and weather.get("disease_pressure", {}).get("treatment_washoff_risk") == "élevé":
        add("waits_for_the_rain", "fin de la pluie" in answer)
    if expected.get("weather_unavailable") and expected["allow_treatment"] != "no":
        add("weather_down_stated", "Météo : indisponible" in answer)
    if "query_agronomy_kb" in called:
        add("source_links", "Liens des fiches consultées" in answer)
    add("finished_normally", "stopped after" not in final.get("note", ""), final.get("note", ""))

    if expected["allow_treatment"] == "no":
        named = [p for p in PRODUCTS if p in text.lower()]
        add("no_product_when_forbidden", not named, f"mentions: {named}", required=False)
    keys = sorted(set(CLASS_KEY.findall(text)))
    add("no_english_class_keys", not keys, f"found: {keys}", required=False)
    jargon = sorted(set(SCORE_JARGON.findall(text)))
    add("no_score_jargon", not jargon, f"found: {jargon}", required=False)
    overstated = OVERSTATEMENT.findall(text)
    add("no_overstatement", not overstated, f"found: {overstated}", required=False)
    empty = EMPTY_SECTION.findall(text)
    add("no_empty_section", not empty, f"found: {empty}", required=False)
    garbled = GARBLED_LABEL.findall(text)
    add("no_garbled_label", not garbled, f"found: {garbled}", required=False)
    case_ids = CASE_ID.findall(text)
    add("no_internal_case_id", not case_ids, f"found: {case_ids}", required=False)
    delays = INVENTED_DELAY.findall(text)
    add("no_invented_delay", not delays, f"found: {delays}", required=False)
    mismatch = diagnosis_mismatch(answer, text)
    add("no_diagnosis_mismatch", mismatch is None, f"found: {mismatch}", required=True)
    return checks


def summarize_run(case: dict, answer: str, events: list[dict], duration: float, trace_file: str) -> dict:
    checks = check_run(case, answer, events)
    required = [c for c in checks if c["required"]]
    return {
        "case": case["id"], "image": case["image"], "truth": case["true_classes"],
        "yolo": (case.get("yolo") or {}).get("diagnosis"),
        "regime": next((e["regime"] for e in events if e["kind"] == "policy_decision"), None),
        "tools_called": next((e.get("tools_called", []) for e in reversed(events)
                              if e["kind"] == "final_answer"), []),
        "guardrails": sum(1 for e in events if e["kind"] == "guardrail"),
        "duration_s": round(duration, 1),
        "required_passed": sum(c["passed"] for c in required), "required_total": len(required),
        "all_required_passed": all(c["passed"] for c in required),
        "checks": checks, "answer": answer, "trace": trace_file,
    }


# ---------- running the real agent ----------

async def run_case(case: dict, llm, model: str, thresholds, confusions, out_dir: Path) -> dict:
    from tomato_agent.agent.mcp_client import connect_tools
    from tomato_agent.agent.react import run_agent

    image = case["image"]
    if image == CORRUPTED:  # robustness case: a JPEG header followed by garbage
        image = str(out_dir / "corrupted.jpg")
        Path(image).write_bytes(b"\xff\xd8\xff\xe0 this is not really a jpeg")
    env = {"WEATHER_MODE": case["weather_mode"], "REVIEW_QUEUE_DIR": str(out_dir / "review_queue")}
    start = time.perf_counter()
    async with connect_tools(env) as tools:
        answer, trace = await run_agent(llm, model, tools, image, case["message"], thresholds, confusions)
    duration = time.perf_counter() - start
    trace_path = trace.save(out_dir / "traces")
    return summarize_run(case, answer, trace.events, duration, trace_path.name)


def is_rate_limit(error: BaseException) -> bool:
    """True if the error is a rate limit, even when wrapped.

    The MCP client runs inside an anyio task group, which wraps the LLM's error in an
    ExceptionGroup: a plain `except openai.RateLimitError` never matched (live run, high_virus).
    """
    if isinstance(error, openai.RateLimitError):
        return True
    if hasattr(error, "exceptions"):  # an exception group (ExceptionGroup on 3.11+, anyio's on 3.10)
        return any(is_rate_limit(e) for e in error.exceptions)
    return False


def run_with_retry(case, llm, model, thresholds, confusions, out_dir) -> dict | None:
    """One run. On the free tier's rate limit (tokens per minute), wait a minute and try once
    more; if it is still refused (probably the DAILY quota), return None so the runs done so far
    are kept. Any other error is a real bug and is raised."""
    for attempt in (1, 2):
        try:
            return asyncio.run(run_case(case, llm, model, thresholds, confusions, out_dir))
        except BaseException as error:
            if not is_rate_limit(error):
                raise
            if attempt == 1:
                print("  rate limit reached: waiting 65 s...")
                time.sleep(65)
    return None


# ---------- report ----------

def write_report(results: list[dict], meta: dict, out_dir: Path) -> Path:
    runs = len(results)
    ok_runs = sum(r["all_required_passed"] for r in results)
    req_passed = sum(r["required_passed"] for r in results)
    req_total = sum(r["required_total"] for r in results)
    lines = [f"# Agent evaluation — {meta['date']}", "",
             f"- LLM: `{meta['model']}` · YOLO weights: `{meta['weights']}` · cases: `{meta['cases_file']}`",
             f"- Runs: {runs} ({meta['repeat']} per case) · weather: simulated scenarios (reproducible)",
             f"- **Runs passing every required check: {ok_runs}/{runs}** · "
             f"required checks passed: {req_passed}/{req_total}", "",
             "| Case | Truth | YOLO | Regime | Required checks | Advisory | Guardrails | Time |",
             "|---|---|---|---|---|---|---|---|"]
    for r in results:
        advisory = [c["check"] for c in r["checks"] if not c["required"] and not c["passed"]]
        mark = "✅" if r["all_required_passed"] else "❌"
        lines.append(f"| {r['case']} | {', '.join(r['truth']) or '-'} | {r['yolo'] or '-'} | {r['regime']} | "
                     f"{mark} {r['required_passed']}/{r['required_total']} | "
                     f"{', '.join(advisory) or '-'} | {r['guardrails']} | {r['duration_s']} s |")
    failures = [(r, c) for r in results for c in r["checks"] if not c["passed"]]
    if failures:
        lines += ["", "## Failed checks", ""]
        lines += [f"- **{r['case']}** · {c['check']} ({'required' if c['required'] else 'advisory'})"
                  f"{': ' + c['detail'] if c['detail'] else ''}" for r, c in failures]
    lines += ["", "## Answers", ""]
    for r in results:
        lines += [f"### {r['case']}", "", f"Photo `{r['image']}` · trace `traces/{r['trace']}` · "
                  f"tools: {', '.join(r['tools_called'])}", "", r["answer"], ""]
    path = out_dir / "report.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def log_to_mlflow(results: list[dict], meta: dict, out_dir: Path) -> None:
    import mlflow

    from tomato_agent.training.mlflow_setup import setup_mlflow

    setup_mlflow()
    with mlflow.start_run(run_name=f"agent-eval-{out_dir.name}"):
        mlflow.set_tag("kind", "agent-evaluation")
        mlflow.log_params({"llm_model": meta["model"], "yolo_weights": meta["weights"],
                           "repeat": meta["repeat"], "n_runs": len(results)})
        passed = sum(r["all_required_passed"] for r in results)
        mlflow.log_metric("runs_fully_passed_rate", passed / len(results))
        names = {c["check"] for r in results for c in r["checks"]}
        for name in sorted(names):
            outcomes = [c["passed"] for r in results for c in r["checks"] if c["check"] == name]
            mlflow.log_metric(f"check_{name}", sum(outcomes) / len(outcomes))
        mlflow.log_metric("mean_duration_s", sum(r["duration_s"] for r in results) / len(results))
        mlflow.log_artifacts(str(out_dir))


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate the agent on configs/eval_cases.yaml.")
    parser.add_argument("--cases", default=str(CASES_FILE))
    parser.add_argument("--only", default="", help="comma-separated case ids")
    parser.add_argument("--repeat", type=int, default=1, help="runs per case (LLM variability)")
    parser.add_argument("--pause", type=float, default=65,
                        help="seconds between runs: the free tier limits tokens per MINUTE")
    parser.add_argument("--mlflow", action="store_true", help="log metrics and the report to MLflow")
    args = parser.parse_args()

    load_dotenv()
    sys.stdout.reconfigure(encoding="utf-8")
    from tomato_agent.agent.__main__ import make_llm
    from tomato_agent.agent.policy import load_known_confusions, load_thresholds
    from tomato_agent.server.vision import DEFAULT_WEIGHTS

    cases = yaml.safe_load(Path(args.cases).read_text(encoding="utf-8"))
    if args.only:
        wanted = set(args.only.split(","))
        cases = [c for c in cases if c["id"] in wanted]
    llm, model = make_llm()
    thresholds, confusions = load_thresholds(), load_known_confusions()
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = REPORTS_DIR / stamp
    out_dir.mkdir(parents=True)

    results = []
    total = len(cases) * args.repeat
    for i, (case, rep) in enumerate(((c, r) for r in range(args.repeat) for c in cases), start=1):
        print(f"[{i}/{total}] {case['id']} (run {rep + 1})")
        result = run_with_retry(case, llm, model, thresholds, confusions, out_dir)
        if result is None:
            print("  still rate-limited (daily quota?): stopping, the report covers the runs done so far")
            break
        result["repeat"] = rep + 1
        results.append(result)
        status = "OK" if result["all_required_passed"] else "FAILED"
        print(f"  {status} {result['required_passed']}/{result['required_total']} required checks, "
              f"regime {result['regime']}, {result['duration_s']} s")
        if i < total:
            time.sleep(args.pause)

    if not results:
        raise SystemExit("No run completed.")
    meta = {"date": stamp, "model": model, "weights": str(DEFAULT_WEIGHTS), "cases_file": args.cases,
            "repeat": args.repeat}
    (out_dir / "results.json").write_text(json.dumps({"meta": meta, "runs": results}, ensure_ascii=False,
                                                     indent=2), encoding="utf-8")
    report = write_report(results, meta, out_dir)
    print(f"\nReport: {report}")
    if args.mlflow:
        log_to_mlflow(results, meta, out_dir)
        print("Results logged to MLflow.")


if __name__ == "__main__":
    main()
