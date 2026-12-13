# Tomato Diagnosis Agent

Agentic system for tomato leaf disease diagnosis:
**YOLO11** (visual perception) → **MCP server** (business tools) → **LLM ReAct agent** (reasoning, uncertainty handling, recommendations).

> 🚧 Work in progress — built phase by phase.

## Roadmap

- [x] Phase 0 — Repository setup
- [ ] Phase 1 — Data (PlantDoc → YOLO format, DVC)
- [ ] Phase 2 — YOLO training (Colab + MLflow)
- [ ] Phase 3 — MCP server (4 tools)
- [ ] Phase 4 — Agronomy knowledge base (ChromaDB)
- [ ] Phase 5 — ReAct agent + decision policy
- [ ] Phase 6 — Evaluation on 6 images / 3 confidence regimes
- [ ] Phase 7 — CI/CD (GitHub Actions, Docker)

## Model

Selected model: **YOLO11m** fine-tuned on PlantDoc tomato (667 train / 68 val images).

| Model | mAP50 | mAP50-95 | Early blight recall |
|---|---|---|---|
| YOLO11s (baseline) | 0.589 | 0.393 | 0.33 |
| **YOLO11m (selected)** | **0.630** | **0.430** | **0.72** |

Both runs are tracked in MLflow (Databricks, experiment `tomato-yolo`): `colab-yolo11s`, `colab-yolo11m`.
Weights are not stored in git: download `weights/best.pt` from the `colab-yolo11m` run artifacts into `models/best.pt`.


## Installation

```bash
git clone https://github.com/Hajer5503/tomato-diagnosis-agent.git
cd tomato-diagnosis-agent
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env               # then put your Groq API key in .env
pytest
```
