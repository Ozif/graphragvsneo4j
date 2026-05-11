#!/bin/bash

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

show_usage() {
    cat << EOF
GraphRAG vs Neo4j Benchmark Test Runner

Usage: $0 [command] [options]

Commands:
    all         Run complete benchmark suite
    graphrag    Run GraphRAG load tests only
    neo4j       Run Neo4j load tests only
    validate    Validate test results
    report      Generate final report

Options:
    --threads N     Number of concurrent threads (default: 200)
    --duration M    Test duration in minutes (default: 15)
    --warmup N      Warmup duration in minutes (default: 5)
    --output DIR    Results output directory (default: ./results)

Examples:
    $0 all --threads 200 --duration 15
    $0 graphrag --warmup 5
    $0 validate --output ./results

EOF
}

run_graphrag_test() {
    local output="${1:-./results}"
    local threads="${2:-200}"
    local duration="${3:-15}"

    echo "Running GraphRAG load tests..."
    echo "  Threads: $threads"
    echo "  Duration: ${duration}m"
    echo "  Output: $output"

    k6 run "${PROJECT_ROOT}/tests/graphrag_load_test.js" \
        -e GRAPHRAG_URL=http://localhost:8000 \
        --out json="${output}/graphrag_results.json" \
        --out prometheus

    echo "GraphRAG tests completed"
}

run_neo4j_test() {
    local output="${1:-./results}"
    local threads="${2:-200}"
    local duration="${3:-15}"

    echo "Running Neo4j load tests..."
    echo "  Threads: $threads"
    echo "  Duration: ${duration}m"
    echo "  Output: $output"

    k6 run "${PROJECT_ROOT}/tests/neo4j_load_test.js" \
        -e NEO4J_URL=http://localhost:7474 \
        --out json="${output}/neo4j_results.json" \
        --out prometheus

    echo "Neo4j tests completed"
}

validate_results() {
    local output="${1:-./results}"

    echo "Validating results from $output..."

    python3 "${SCRIPT_DIR}/validate_results.py" --results "$output"
}

generate_report() {
    local output="${1:-./results}"

    echo "Generating final report..."

    python3 "${SCRIPT_DIR}/generate_report.py" --results "$output"

    echo "Report generated at ${output}/report.html"
}

ARGS=()
THREADS=200
DURATION=15
WARMUP=5
OUTPUT="./results"

while [[ $# -gt 0 ]]; do
    case $1 in
        --threads)
            THREADS="$2"
            shift 2
            ;;
        --duration)
            DURATION="$2"
            shift 2
            ;;
        --warmup)
            WARMUP="$2"
            shift 2
            ;;
        --output)
            OUTPUT="$2"
            shift 2
            ;;
        all|graphrag|neo4j|validate|report)
            COMMAND="$1"
            shift
            ;;
        *)
            ARGS+=("$1")
            shift
            ;;
    esac
done

mkdir -p "$OUTPUT"

case "${COMMAND:-all}" in
    all)
        run_graphrag_test "$OUTPUT" "$THREADS" "$DURATION"
        run_neo4j_test "$OUTPUT" "$THREADS" "$DURATION"
        validate_results "$OUTPUT"
        generate_report "$OUTPUT"
        ;;
    graphrag)
        run_graphrag_test "$OUTPUT" "$THREADS" "$DURATION"
        ;;
    neo4j)
        run_neo4j_test "$OUTPUT" "$THREADS" "$DURATION"
        ;;
    validate)
        validate_results "$OUTPUT"
        ;;
    report)
        generate_report "$OUTPUT"
        ;;
    *)
        show_usage
        exit 1
        ;;
esac

echo "Done!"
