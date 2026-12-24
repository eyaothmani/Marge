# docker/Dockerfile — API FastAPI (build context : racine du dépôt)

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/.cache/huggingface

WORKDIR /app

# PyTorch CPU d'abord : évite les ~4 Go de dépendances CUDA
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu

COPY backend/pyproject.toml ./
COPY backend/src ./src
COPY backend/apps ./apps
RUN pip install ".[rag]"

RUN useradd --create-home appuser && mkdir -p storage .cache && chown -R appuser /app
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=120s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/docs')" || exit 1

CMD ["uvicorn", "apps.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
