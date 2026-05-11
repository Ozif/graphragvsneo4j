FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    wget \
    git \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    graphrag \
    fastapi \
    uvicorn \
    pydantic \
    httpx \
    asyncio httpx

WORKDIR /home/graphrag

RUN mkdir -p data config queries

COPY config/graphrag/settings.yaml /home/graphrag/config/settings.yaml

RUN useradd -m -s /bin/bash graphrag && \
    chown -R graphrag:graphrag /home/graphrag

USER graphrag

EXPOSE 8000 8001

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
