FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/model_cache \
    TOKENIZERS_PARALLELISM=false

WORKDIR /app

# System dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        libgomp1 \
        ca-certificates && \
    rm -rf /var/lib/apt/lists/*

# Install dependencies before application code
# to benefit from Docker layer caching.
COPY requirements.txt .

# CPU-only PyTorch avoids unnecessary CUDA packages.
RUN python -m pip install --upgrade pip && \
    python -m pip install torch \
        --index-url https://download.pytorch.org/whl/cpu && \
    python -m pip install -r requirements.txt && \
    python -m pip check

# Application source
COPY agentic ./agentic
COPY api ./api
COPY data ./data
COPY scripts ./scripts
COPY tests ./tests
COPY evaluation ./evaluation
COPY utils.py cli.py ./

COPY docker-entrypoint.sh /app/docker-entrypoint.sh

# Normalize Windows line endings.
RUN sed -i 's/\r$//' /app/docker-entrypoint.sh && \
    chmod +x /app/docker-entrypoint.sh && \
    mkdir -p /app/logs /app/model_cache

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).close()"

ENTRYPOINT ["/app/docker-entrypoint.sh"]

CMD ["python", "-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]