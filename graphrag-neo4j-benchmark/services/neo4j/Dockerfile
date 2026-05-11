FROM neo4j:5.15-community

ENV NEO4J_EDITION=community \
    NEO4J_HOME=/var/lib/neo4j

USER root

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    wget \
    python3 \
    python3-pip \
    python3-venv \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install --no-cache-dir \
    neo4j \
    py2neo \
    pandas \
    tqdm

COPY config/neo4j/neo4j.conf /etc/neo4j/neo4j.conf

RUN mkdir -p /import /logs && \
    chown -R neo4j:neo4j /import /logs

USER neo4j

EXPOSE 7474 7687 20074

HEALTHCHECK --interval=30s --timeout=10s --retries=5 \
    CMD cypher-shell -u neo4j -p password "RETURN 1" || exit 1
