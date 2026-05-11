import http from 'k6/http';
import { check, sleep, group } from 'k6';
import { Rate, Trend } from 'k6/metrics';

const BASE_URL_GRAPHrag = __ENV.GRAPHRAG_URL || 'http://localhost:8000';
const BASE_URL_NEO4J = __ENV.NEO4J_URL || 'http://localhost:7474';

const errorRate = new Rate('errors');
const graphragLatency = new Trend('graphrag_latency');
const neo4jLatency = new Trend('neo4j_latency');

const scenarios = {
    S1: {
        name: 'Single-hop Entity Query',
        queries: [
            'GraphRAG', 'Neo4j', 'knowledge graph', 'machine learning',
            'database', 'vector search', 'embedding', 'LLM'
        ]
    },
    S2: {
        name: 'Multi-hop Relationship',
        sources: ['GraphRAG', 'LLM', 'database'],
        targets: ['Neo4j', 'knowledge graph', 'semantic search'],
        max_hops: [2, 3]
    },
    S3: {
        name: 'Hybrid Full-text + Graph',
        queries: [
            'graph retrieval', 'knowledge indexing', 'entity resolution',
            'semantic search', 'vector database'
        ]
    },
    S4: {
        name: 'Weighted Ranking',
        entities: ['GraphRAG', 'Neo4j', 'knowledge graph', 'machine learning', 'database']
    },
    S5: {
        name: 'Time Window Filter',
        entities: ['GraphRAG', 'Neo4j', 'database'],
        days_back: [7, 14, 30]
    }
};

export const options = {
    scenarios: {
        warmup: {
            executor: 'constant-vus',
            vus: 10,
            duration: '5m',
            tags: { phase: 'warmup' }
        },
        load_test: {
            executor: 'ramping-vus',
            startVUs: 0,
            stages: [
                { duration: '2m', target: 50 },
                { duration: '5m', target: 100 },
                { duration: '5m', target: 200 },
                { duration: '3m', target: 200 }
            ],
            tags: { phase: 'load' }
        },
        stress_test: {
            executor: 'per-vu-iterations',
            vus: 200,
            iterations: 5,
            maxDuration: '15m',
            tags: { phase: 'stress' }
        }
    },
    thresholds: {
        http_req_duration: ['p(99)<5000'],
        http_req_failed: ['rate<0.05'],
        errors: ['rate<0.1']
    }
};

export function setup() {
    const healthCheck = http.get(`${BASE_URL_GRAPHrag}/health`);
    if (healthCheck.status !== 200) {
        console.warn('GraphRAG health check failed, service may not be ready');
    }
    return {
        startTime: new Date().toISOString(),
        scenarios: Object.keys(scenarios)
    };
}

function testGraphRAGS1(entity) {
    const payload = JSON.stringify({
        query: entity,
        top_k: 10,
        similarity_threshold: 0.75,
        mode: 'local',
        community_level: 2
    });

    const params = {
        headers: { 'Content-Type': 'application/json' },
        tags: { scenario: 'S1', entity: entity }
    };

    const start = Date.now();
    const res = http.post(`${BASE_URL_GRAPHrag}/entity/query`, payload, params);
    const duration = Date.now() - start;

    graphragLatency.add(duration);

    const success = check(res, {
        'S1 GraphRAG status 200': (r) => r.status === 200,
        'S1 GraphRAG has results': (r) => {
            try {
                const body = JSON.parse(r.body);
                return body.results && body.results.length > 0;
            } catch (e) {
                return false;
            }
        },
        'S1 GraphRAG latency acceptable': () => duration < 5000
    });

    errorRate.add(!success);
    return success;
}

function testGraphRAGS2(source, target, max_hops) {
    const payload = JSON.stringify({
        entity_name: source,
        max_hops: max_hops,
        relationship_types: null
    });

    const params = {
        headers: { 'Content-Type': 'application/json' },
        tags: { scenario: 'S2', source: source, target: target }
    };

    const start = Date.now();
    const res = http.post(`${BASE_URL_GRAPHrag}/entity/query`, payload, params);
    const duration = Date.now() - start;

    graphragLatency.add(duration);

    const success = check(res, {
        'S2 GraphRAG status 200': (r) => r.status === 200,
        'S2 GraphRAG has results': (r) => {
            try {
                const body = JSON.parse(r.body);
                return body.results && body.results.length > 0;
            } catch (e) {
                return false;
            }
        },
        'S2 GraphRAG latency acceptable': () => duration < 5000
    });

    errorRate.add(!success);
    return success;
}

function testGraphRAGS3(query) {
    const payload = JSON.stringify({
        query: query,
        top_k: 10,
        include_community_reports: true
    });

    const params = {
        headers: { 'Content-Type': 'application/json' },
        tags: { scenario: 'S3', query: query }
    };

    const start = Date.now();
    const res = http.post(`${BASE_URL_GRAPHrag}/global/search`, payload, params);
    const duration = Date.now() - start;

    graphragLatency.add(duration);

    const success = check(res, {
        'S3 GraphRAG status 200': (r) => r.status === 200,
        'S3 GraphRAG has results': (r) => {
            try {
                const body = JSON.parse(r.body);
                return body.results && body.results.length > 0;
            } catch (e) {
                return false;
            }
        },
        'S3 GraphRAG latency acceptable': () => duration < 5000
    });

    errorRate.add(!success);
    return success;
}

function testGraphRAGS4(entity) {
    const payload = JSON.stringify({
        query: entity,
        top_k: 10,
        similarity_threshold: 0.75,
        mode: 'local',
        community_level: 2
    });

    const params = {
        headers: { 'Content-Type': 'application/json' },
        tags: { scenario: 'S4', entity: entity }
    };

    const start = Date.now();
    const res = http.post(`${BASE_URL_GRAPHrag}/search`, payload, params);
    const duration = Date.now() - start;

    graphragLatency.add(duration);

    const success = check(res, {
        'S4 GraphRAG status 200': (r) => r.status === 200,
        'S4 GraphRAG has results': (r) => {
            try {
                const body = JSON.parse(r.body);
                return body.results && body.results.length > 0;
            } catch (e) {
                return false;
            }
        },
        'S4 GraphRAG latency acceptable': () => duration < 5000
    });

    errorRate.add(!success);
    return success;
}

function testGraphRAGS5(entity, days_back) {
    const payload = JSON.stringify({
        query: entity,
        top_k: 20,
        similarity_threshold: 0.75,
        mode: 'local',
        community_level: 2
    });

    const params = {
        headers: { 'Content-Type': 'application/json' },
        tags: { scenario: 'S5', entity: entity, days: days_back }
    };

    const start = Date.now();
    const res = http.post(`${BASE_URL_GRAPHrag}/local/search`, payload, params);
    const duration = Date.now() - start;

    graphragLatency.add(duration);

    const success = check(res, {
        'S5 GraphRAG status 200': (r) => r.status === 200,
        'S5 GraphRAG has results': (r) => {
            try {
                const body = JSON.parse(r.body);
                return body.results && body.results.length > 0;
            } catch (e) {
                return false;
            }
        },
        'S5 GraphRAG latency acceptable': () => duration < 5000
    });

    errorRate.add(!success);
    return success;
}

export default function(data) {
    const scenarioKey = data.scenarios[Math.floor(Math.random() * data.scenarios.length)];
    const scenario = scenarios[scenarioKey];

    group(`GraphRAG ${scenario.name}`, () => {
        switch (scenarioKey) {
            case 'S1':
                const s1Entity = scenario.queries[Math.floor(Math.random() * scenario.queries.length)];
                testGraphRAGS1(s1Entity);
                break;
            case 'S2':
                const src = scenario.sources[Math.floor(Math.random() * scenario.sources.length)];
                const tgt = scenario.targets[Math.floor(Math.random() * scenario.targets.length)];
                const hops = scenario.max_hops[Math.floor(Math.random() * scenario.max_hops.length)];
                testGraphRAGS2(src, tgt, hops);
                break;
            case 'S3':
                const s3Query = scenario.queries[Math.floor(Math.random() * scenario.queries.length)];
                testGraphRAGS3(s3Query);
                break;
            case 'S4':
                const s4Entity = scenario.entities[Math.floor(Math.random() * scenario.entities.length)];
                testGraphRAGS4(s4Entity);
                break;
            case 'S5':
                const s5Entity = scenario.entities[Math.floor(Math.random() * scenario.entities.length)];
                const days = scenario.days_back[Math.floor(Math.random() * scenario.days_back.length)];
                testGraphRAGS5(s5Entity, days);
                break;
        }
    });

    sleep(Math.random() * 2 + 0.5);
}

export function handleSummary(data) {
    return {
        'stdout': textSummary(data, { indent: ' ', enableColors: true }),
        'summary.json': JSON.stringify(data, null, 2),
        'summary.csv': generateCSV(data)
    };
}

function textSummary(data, opts) {
    const indent = opts.indent || '';
    let output = `${indent}=== GraphRAG Benchmark Results ===\n\n`;

    output += `${indent}Test Duration: ${data.state.testRunDurationMs / 1000}s\n`;
    output += `${indent}Total Requests: ${data.metrics.http_reqs.values.count}\n`;
    output += `${indent}Failed Requests: ${data.metrics.http_req_failed.values.passes}\n\n`;

    output += `${indent}Latency Metrics:\n`;
    output += `${indent}  - Average: ${data.metrics.graphrag_latency.values.avg.toFixed(2)} ms\n`;
    output += `${indent}  - P50: ${data.metrics.graphrag_latency.values['p(50)'].toFixed(2)} ms\n`;
    output += `${indent}  - P95: ${data.metrics.graphrag_latency.values['p(95)'].toFixed(2)} ms\n`;
    output += `${indent}  - P99: ${data.metrics.graphrag_latency.values['p(99)'].toFixed(2)} ms\n`;
    output += `${indent}  - Max: ${data.metrics.graphrag_latency.values.max.toFixed(2)} ms\n\n`;

    output += `${indent}Throughput:\n`;
    output += `${indent}  - Requests/sec: ${data.metrics.http_reqs.values.rate.toFixed(2)}\n\n`;

    output += `${indent}Error Rate: ${(data.metrics.errors.values.rate * 100).toFixed(2)}%\n`;

    return output;
}

function generateCSV(data) {
    const headers = ['Metric', 'Value'];
    const rows = [
        ['Total Requests', data.metrics.http_reqs.values.count],
        ['Failed Requests', data.metrics.http_req_failed.values.passes],
        ['Error Rate', `${(data.metrics.errors.values.rate * 100).toFixed(2)}%`],
        ['Avg Latency (ms)', data.metrics.graphrag_latency.values.avg.toFixed(2)],
        ['P50 Latency (ms)', data.metrics.graphrag_latency.values['p(50)'].toFixed(2)],
        ['P95 Latency (ms)', data.metrics.graphrag_latency.values['p(95)'].toFixed(2)],
        ['P99 Latency (ms)', data.metrics.graphrag_latency.values['p(99)'].toFixed(2)],
        ['Max Latency (ms)', data.metrics.graphrag_latency.values.max.toFixed(2)],
        ['Requests/sec', data.metrics.http_reqs.values.rate.toFixed(2)]
    ];

    return [headers, ...rows].map(row => row.join(',')).join('\n');
}
