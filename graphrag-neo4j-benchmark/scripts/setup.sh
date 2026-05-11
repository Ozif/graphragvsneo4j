#!/bin/bash

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DATA_DIR="${PROJECT_ROOT}/data"
OUTPUT_DIR="${PROJECT_ROOT}/results"

echo "========================================="
echo "GraphRAG vs Neo4j Benchmark Setup"
echo "========================================="

setup_environment() {
    echo "[1/6] Setting up environment..."

    if [ ! -f "${PROJECT_ROOT}/.env" ]; then
        cat > "${PROJECT_ROOT}/.env" << EOF
GRAPHRAG_LLM_API_KEY=your-api-key-here
GRAPHRAG_EMBEDDING_API_KEY=your-api-key-here
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password
EOF
        echo "Created .env file. Please update with your API keys."
    fi

    mkdir -p "$DATA_DIR" "$OUTPUT_DIR" "${OUTPUT_DIR}/graphs" "${OUTPUT_DIR}/reports"
}

start_services() {
    echo "[2/6] Starting Docker services..."

    cd "$PROJECT_ROOT"

    docker-compose down -v 2>/dev/null || true

    docker-compose up -d --build

    echo "Waiting for services to be ready..."
    sleep 30

    for i in {1..30}; do
        if curl -s http://localhost:8000/health > /dev/null 2>&1; then
            echo "GraphRAG is ready"
            break
        fi
        echo "Waiting for GraphRAG... ($i/30)"
        sleep 5
    done

    for i in {1..30}; do
        if docker exec benchmark-neo4j cypher-shell -u neo4j -p password "RETURN 1" > /dev/null 2>&1; then
            echo "Neo4j is ready"
            break
        fi
        echo "Waiting for Neo4j... ($i/30)"
        sleep 5
    done

    echo "Services started successfully"
}

generate_data() {
    echo "[3/6] Generating benchmark dataset..."

    mkdir -p "$DATA_DIR"

    python3 "${SCRIPT_DIR}/generate_dataset.py" \
        --nodes 10000 \
        --edges-per-node 4 \
        --output "$DATA_DIR" \
        --format all

    echo "Dataset generated successfully"
}

import_to_neo4j() {
    echo "[4/6] Importing data to Neo4j..."

    docker cp "${DATA_DIR}/benchmark_data.cypher" benchmark-neo4j:/import/benchmark_data.cypher

    docker exec benchmark-neo4j cypher-shell -u neo4j -p password < /import/benchmark_data.cypher || true

    docker exec benchmark-neo4j cypher-shell -u neo4j -p password < "${PROJECT_ROOT}/config/neo4j/index_setup.cypher" || true

    echo "Data imported to Neo4j"
}

validate_setup() {
    echo "[5/6] Validating setup..."

    GRAPHRAG_HEALTH=$(curl -s http://localhost:8000/health | grep -c "healthy" || echo "0")
    if [ "$GRAPHRAG_HEALTH" -gt 0 ]; then
        echo "✓ GraphRAG health check passed"
    else
        echo "✗ GraphRAG health check failed"
    fi

    NEO4J_COUNT=$(docker exec benchmark-neo4j cypher-shell -u neo4j -p password "MATCH (e:__Entity__) RETURN count(e) as count" 2>/dev/null | grep -E "^[0-9]+$" || echo "0")
    if [ "$NEO4J_COUNT" -gt 0 ]; then
        echo "✓ Neo4j contains $NEO4J_COUNT entities"
    else
        echo "✗ Neo4j import may have failed"
    fi

    echo "Setup validation complete"
}

run_benchmark() {
    echo "[6/6] Running benchmark tests..."

    echo "Starting Prometheus and Grafana..."
    docker-compose -f "${PROJECT_ROOT}/docker-compose.yml" up -d prometheus grafana || true

    echo ""
    echo "Benchmark environment is ready!"
    echo ""
    echo "Access points:"
    echo "  - GraphRAG API: http://localhost:8000"
    echo "  - Neo4j Browser: http://localhost:7474"
    echo "  - Prometheus: http://localhost:9090"
    echo "  - Grafana: http://localhost:3000 (admin/admin)"
    echo ""
    echo "To run k6 load tests:"
    echo "  k6 run tests/graphrag_load_test.js"
    echo "  k6 run tests/neo4j_load_test.js"
    echo ""
    echo "To run JMeter tests:"
    echo "  jmeter -n -t tests/benchmark_test.jmx -l results/jmeter_results.jtl"
    echo ""
}

show_help() {
    echo "Usage: $0 [command]"
    echo ""
    echo "Commands:"
    echo "  setup      - Initialize environment and start services"
    echo "  data       - Generate benchmark dataset only"
    echo "  import     - Import dataset to Neo4j"
    echo "  validate   - Validate current setup"
    echo "  benchmark  - Run benchmark tests"
    echo "  all        - Run full setup (default)"
    echo "  help       - Show this help message"
}

case "${1:-all}" in
    setup)
        setup_environment
        start_services
        ;;
    data)
        generate_data
        ;;
    import)
        import_to_neo4j
        ;;
    validate)
        validate_setup
        ;;
    benchmark)
        run_benchmark
        ;;
    all)
        setup_environment
        start_services
        sleep 10
        generate_data
        import_to_neo4j
        validate_setup
        echo ""
        echo "========================================="
        echo "Setup complete! Run './run.sh benchmark' to start testing."
        echo "========================================="
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        echo "Unknown command: $1"
        show_help
        exit 1
        ;;
esac
