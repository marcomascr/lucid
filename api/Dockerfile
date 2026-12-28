# Build from the repository root: docker build -f api/Dockerfile .
FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv
WORKDIR /app/api
COPY ml/pyproject.toml ml/README.md /app/ml/
COPY ml/lucid_ml /app/ml/lucid_ml
COPY api/pyproject.toml api/uv.lock ./
RUN uv sync --frozen --no-dev --no-cache
COPY api/lucid_api ./lucid_api
RUN useradd --system lucid
USER lucid
ENV MODEL_PATH=/model/model.joblib PATH=/app/api/.venv/bin:$PATH
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=30s CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health')"
CMD ["uvicorn", "lucid_api.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
