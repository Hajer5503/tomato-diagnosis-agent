# Image for the tomato diagnosis agent: code, dependencies and the knowledge-base sheets.
#
# Not baked into the image, on purpose (see .dockerignore):
#   - models/best.pt       the YOLO weights   -> mounted with -v
#   - kb/chroma/           the vector database -> mounted (built once by the knowledge step)
#   - .env                 the API keys        -> passed with --env-file, never copied
#
# Build:   docker build -t tomato-agent .
# Tests:   docker run --rm tomato-agent pytest -q
# Diagnose one photo (the photo folder is mounted, the answer and trace are written to logs/):
#   docker run --rm --env-file .env \
#     -v "$PWD/models:/app/models" -v "$PWD/kb/chroma:/app/kb/chroma" -v "$PWD/logs:/app/logs" \
#     -v "$PWD/data:/app/data" \
#     tomato-agent python -m tomato_agent.agent --image data/processed/tomato/images/val/val_0044.jpg

FROM python:3.12-slim

# OpenCV (pulled in by ultralytics) needs these shared libraries on a slim image.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# A non-root user; the runtime folders must be writable by it.
RUN useradd --create-home --uid 1000 agent \
    && mkdir -p /app/logs /app/review_queue /app/models /app/kb/chroma \
    && chown -R agent:agent /app

# CPU-only PyTorch first: the GPU build is several GB and the agent runs on CPU.
# ultralytics finds torch already installed, so it does not pull the big build.
RUN pip install --index-url https://download.pytorch.org/whl/cpu torch

# Dependencies change less often than the code, so they are installed before the source.
COPY pyproject.toml README.md ./
COPY src ./src
COPY tests ./tests
COPY configs ./configs
COPY kb/sheets ./kb/sheets
RUN pip install -e ".[dev,train,demo]"

EXPOSE 7860
USER agent

CMD ["python", "-m", "tomato_agent.agent", "--help"]
