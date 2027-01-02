# Tomato Diagnosis Agent

An agentic system that diagnoses tomato leaf diseases from a photo and answers the farmer's question in French.

```mermaid
flowchart LR
    P[Leaf photo + farmer's message] --> A[LLM ReAct agent]
    A -->|detect_tomato_diseases| M[MCP server]
    A -->|get_weather_context| M
    A -->|query_agronomy_kb| M
    A -->|flag_for_expert_review| M
    M --> Y[YOLO11m model]
    M --> W[Weather: Open-Meteo]
    M --> K[ChromaDB knowledge base<br/>French agronomy sheets]
    Y --> D[Decision policy<br/>high / moderate / low regime]
    D --> A
    A --> R[Answer + sources + trace]
```

- **Perception:** a YOLO11m model detects the disease classes on the leaf photo.
- **Tools:** an MCP server exposes four tools: detection, weather, agronomy knowledge base, and expert review.
- **Reasoning:** an LLM agent (ReAct loop) calls the tools, follows the decision policy, and writes the answer.
- **Decision policy:** the answer depends on the model's confidence. A high-confidence detection gives a diagnosis; a moderate one names competing hypotheses and asks for checks; a low one gives no diagnosis and asks for a new photo or an expert's review.
- **Trace:** every request writes a step-by-step trace (tool calls, results, policy decision, final answer).

## Model

The detector is **YOLO11m**, fine-tuned on the PlantDoc tomato subset, with 667 training images and 68 validation images.

| Model | mAP50 | mAP50-95 | Early blight recall |
|---|---|---|---|
| YOLO11s (baseline) | 0.589 | 0.393 | 0.33 |
| **YOLO11m (selected)** | **0.630** | **0.430** | **0.72** |

Both runs are tracked in MLflow on Databricks, experiment `tomato-yolo`: `colab-yolo11s` and `colab-yolo11m`.

The model recognises 8 classes: late blight (mildiou), early blight (alternariose), Septoria leaf spot (septoriose), leaf mold (cladosporiose), bacterial spot (gale bactérienne), mosaic virus (mosaïque), yellow leaf curl virus (TYLCV), and healthy leaves.

**Known gaps.** Powdery mildew and blossom-end rot are not in the dataset, so the agent cannot detect them. The test split is empty, so the numbers above come from the validation set. On a leaf showing a symptom the model was not trained on (for example, nutrient deficiency), the model can report "healthy"; the agent then says so with its confidence, but it cannot see what the model missed.

Weights are not stored in git. Download `weights/best.pt` from the `colab-yolo11m` run artifacts in MLflow and save it as `models/best.pt`.

## Roadmap

- [x] Phase 0 — Repository setup
- [x] Phase 1 — Data (PlantDoc → YOLO format, DVC)
- [x] Phase 2 — YOLO training (Colab + MLflow)
- [x] Phase 3 — MCP server (4 tools)
- [x] Phase 4 — Agronomy knowledge base (ChromaDB)
- [x] Phase 5 — ReAct agent + decision policy
- [x] Phase 6 — Evaluation with required checks and confidence regimes
- [x] Phase 7 — CI/CD (GitHub Actions, Docker), demo chatbot

## Installation

Requires Python 3.10 or newer.

```powershell
git clone https://github.com/Hajer5503/tomato-diagnosis-agent.git
cd tomato-diagnosis-agent
python -m venv .venv
.venv\Scripts\activate             # macOS/Linux: source .venv/bin/activate
pip install -e ".[dev,demo]"       # add ,train for the MLflow training helpers
copy .env.example .env             # then fill in your API key and model
pytest
```

In `.env`, set `LLM_API_KEY` (a Groq key, or a Gemini key with the matching `LLM_BASE_URL`), and `LLM_MODEL`. Set `WEATHER_MODE` to `auto` (live weather when available), `live`, `simulated` (fixed scenarios, useful for tests), or `down`. Never commit `.env`.

## Usage

**Command line**, one photo and one question:

```powershell
python -m tomato_agent.agent --image "data\processed\tomato\images\train\train_0000.jpg" --message "Je suis à Tunis, agriculture biologique."
```

The answer is printed and the full trace is saved in `logs/traces/`. To show a trace in readable steps:

```powershell
python -m tomato_agent.evaluation.show_trace --latest
```

**Chatbot demo**, in the browser:

```powershell
python -m tomato_agent.app
```

Open http://127.0.0.1:7860, upload a leaf photo, and write your message. The agent can ask follow-up questions (location, organic or conventional farming) and answer once it has them.

**Docker**, the same demo in a container (the `.env` file is passed at run time and is never copied into the image):

```powershell
docker build -t tomato-agent .
docker run --rm -p 7860:7860 --env-file .env -e DEMO_HOST=0.0.0.0 -v "${PWD}\logs:/app/logs" -v "${PWD}\kb\chroma:/app/kb/chroma" -v "${PWD}\data:/app/data" -v "${PWD}\models:/app/models:ro" tomato-agent python -m tomato_agent.app
```

Inside the container, photos are under `/app/data/...`.

## Evaluation

`python -m tomato_agent.evaluation.run_eval` runs the agent on a set of photos and checks each answer against required rules: the confidence regime, the tools called, the treatment rule, no percentage scores, no internal case IDs, no diagnosis that contradicts the computed summary, and source links. Reports are written to `reports/eval/`.

## Limitations

- The dataset is small (68 validation images, no test split), so the metrics are indicative, not a guarantee.
- The agent relies on the model's confidence. A confident wrong detection produces a confident wrong answer. Low-confidence cases are routed to a precautionary answer and an expert review.
- The knowledge base comes from a set of French agronomy sheets. It does not cover every product or local regulation.
- The answer is decision support for a farmer, not a replacement for an agronomist.

## Tests and CI

`pytest` runs the unit tests and an end-to-end test with the real MCP server. GitHub Actions runs ruff and the tests on Python 3.10 and 3.12. The Docker image runs the same tests with `docker run --rm tomato-agent pytest -q`.
