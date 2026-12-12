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
