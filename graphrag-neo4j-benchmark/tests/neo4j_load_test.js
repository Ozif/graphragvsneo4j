import http from 'k6/http';
import { check, sleep, group } from 'k6';
import { Rate, Trend } from 'k6/metrics';

const NEO4J_BOLT = __ENV.NEO4J_BOLT || 'bolt://localhost:7687';
const NEO4J_HTTP = __ENV.NEO4J_HTTP || 'http://localhost:7474';

const errorRate = new Rate('errors');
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

const cypherQueries = {
    S1: (entity) => `
        MATCH (e:__Entity__ {name: '${entity}'})-[r:__HAS_RELATIONSHIP__]->(related)
        WHERE related.name IS NOT NULL
        RETURN related.name AS entity_name,
               labels(related) AS entity_types,
               r.weight AS relationship_weight,
               r.description AS relationship_description
        ORDER BY r.weight DESC
        LIMIT 10
    `,
    S2: (source, target, hops) => `
        MATCH path = (source:__Entity__ {name: '${source}'})-[*1..${hops}]-(target:__Entity__ {name: '${target}'})
        WITH path, relationships(path) AS rels
        WHERE all(r IN rels WHERE r.weight > 0.5)
        RETURN [node IN nodes(path) | node.name] AS path_entities,
               [r IN rels | {type: type(r), weight: r.weight}] AS relationships,
               length(path) AS path_length
        LIMIT 5
    `,
    S3: (query) => `
        CALL db.index.fulltext.queryNodes('entity_text', '${query}') YIELD node, score
        MATCH (node)-[r:__HAS_RELATIONSHIP__]-(connected)
        WITH node, score, connected, r
        ORDER BY score DESC, r.weight DESC
        LIMIT 10
        RETURN node.name AS primary_entity,
               score AS text_score,
               collect({name: connected.name, relationship: type(r), weight: r.weight})[0..5] AS connected_entities
    `,
    S4: (entity) => `
        MATCH (e:__Entity__ {name: '${entity}'})-[r:__HAS_RELATIONSHIP__]-(related)
        WITH related, r,
             r.weight AS base_weight,
             CASE WHEN related.entityType = 'Technology' THEN 1.5 ELSE 1.0 END AS type_boost
        WITH related, base_weight * type_boost AS final_weight
        ORDER BY final_weight DESC
        RETURN related.name AS recommended_entity,
               related.entityType AS entity_type,
               final_weight AS computed_score
        LIMIT 20
    `,
    S5: (entity, days) => `
        MATCH (e:__Entity__ {name: '${entity}'})-[r:__HAS_RELATIONSHIP__]-(related)
        WHERE r.timestamp >= datetime() - duration('P${days}D')
           OR related.createdAt >= datetime() - duration('P${days}D')
        RETURN related.name AS entity_name,
               related.entityType AS entity_type,
               r.timestamp AS relationship_time,
               related.createdAt AS entity_created,
               r.weight AS weight
        ORDER BY COALESCE(r.timestamp, related.createdAt) DESC
        LIMIT 20
    `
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
    const healthCheck = http.get(`${NEO4J_HTTP}/`);
    if (healthCheck.status !== 200) {
        console.warn('Neo4j health check failed, service may not be ready');
    }
    return {
        startTime: new Date().toISOString(),
        scenarios: Object.keys(scenarios)
    };
}

function executeNeo4jQuery(cypher, scenario, tags = {}) {
    const payload = JSON.stringify({
        statements: [{ statement: cypher }]
    });

    const params = {
        headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        },
        tags: { scenario: scenario, ...tags }
    };

    const start = Date.now();
    const res = http.post(`${NEO4J_HTTP}/db/neo4j/tx/commit`, payload, params);
    const duration = Date.now() - start;

    neo4jLatency.add(duration);

    const success = check(res, {
        'Neo4j status 200': (r) => r.status === 200,
        'Neo4j has results': (r) => {
            try {
                const body = JSON.parse(r.body);
                return body.results && body.results.length > 0;
            } catch (e) {
                return false;
            }
        },
        'Neo4j latency acceptable': () => duration < 5000,
        'Neo4j no errors': (r) => {
            try {
                const body = JSON.parse(r.body);
                return !body.errors || body.errors.length === 0;
            } catch (e) {
                return false;
            }
        }
    });

    errorRate.add(!success);
    return success;
}

function testNeo4jS1(entity) {
    const cypher = cypherQueries.S1(entity);
    return executeNeo4jQuery(cypher, 'S1', { entity: entity });
}

function testNeo4jS2(source, target, max_hops) {
    const cypher = cypherQueries.S2(source, target, max_hops);
    return executeNeo4jQuery(cypher, 'S2', { source: source, target: target, hops: max_hops });
}

function testNeo4jS3(query) {
    const cypher = cypherQueries.S3(query);
    return executeNeo4jQuery(cypher, 'S3', { query: query });
}

function testNeo4jS4(entity) {
    const cypher = cypherQueries.S4(entity);
    return executeNeo4jQuery(cypher, 'S4', { entity: entity });
}

function testNeo4jS5(entity, days_back) {
    const cypher = cypherQueries.S5(entity, days_back);
    return executeNeo4jQuery(cypher, 'S5', { entity: entity, days: days_back });
}

export default function(data) {
    const scenarioKey = data.scenarios[Math.floor(Math.random() * data.scenarios.length)];
    const scenario = scenarios[scenarioKey];

    group(`Neo4j ${scenario.name}`, () => {
        switch (scenarioKey) {
            case 'S1':
                const s1Entity = scenario.queries[Math.floor(Math.random() * scenario.queries.length)];
                testNeo4jS1(s1Entity);
                break;
            case 'S2':
                const src = scenario.sources[Math.floor(Math.random() * scenario.sources.length)];
                const tgt = scenario.targets[Math.floor(Math.random() * scenario.targets.length)];
                const hops = scenario.max_hops[Math.floor(Math.random() * scenario.max_hops.length)];
                testNeo4jS2(src, tgt, hops);
                break;
            case 'S3':
                const s3Query = scenario.queries[Math.floor(Math.random() * scenario.queries.length)];
                testNeo4jS3(s3Query);
                break;
            case 'S4':
                const s4Entity = scenario.entities[Math.floor(Math.random() * scenario.entities.length)];
                testNeo4jS4(s4Entity);
                break;
            case 'S5':
                const s5Entity = scenario.entities[Math.floor(Math.random() * scenario.entities.length)];
                const days = scenario.days_back[Math.floor(Math.random() * scenario.days_back.length)];
                testNeo4jS5(s5Entity, days);
                break;
        }
    });

    sleep(Math.random() * 2 + 0.5);
}

export function handleSummary(data) {
    return {
        'stdout': textSummary(data, { indent: ' ', enableColors: true }),
        'neo4j_summary.json': JSON.stringify(data, null, 2),
        'neo4j_summary.csv': generateCSV(data)
    };
}

function textSummary(data, opts) {
    const indent = opts.indent || '';
    let output = `${indent}=== Neo4j Benchmark Results ===\n\n`;

    output += `${indent}Test Duration: ${data.state.testRunDurationMs / 1000}s\n`;
    output += `${indent}Total Requests: ${data.metrics.http_reqs.values.count}\n`;
    output += `${indent}Failed Requests: ${data.metrics.http_req_failed.values.passes}\n\n`;

    output += `${indent}Latency Metrics:\n`;
    output += `${indent}  - Average: ${data.metrics.neo4j_latency.values.avg.toFixed(2)} ms\n`;
    output += `${indent}  - P50: ${data.metrics.neo4j_latency.values['p(50)'].toFixed(2)} ms\n`;
    output += `${indent}  - P95: ${data.metrics.neo4j_latency.values['p(95)'].toFixed(2)} ms\n`;
    output += `${indent}  - P99: ${data.metrics.neo4j_latency.values['p(99)'].toFixed(2)} ms\n`;
    output += `${indent}  - Max: ${data.metrics.neo4j_latency.values.max.toFixed(2)} ms\n\n`;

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
        ['Avg Latency (ms)', data.metrics.neo4j_latency.values.avg.toFixed(2)],
        ['P50 Latency (ms)', data.metrics.neo4j_latency.values['p(50)'].toFixed(2)],
        ['P95 Latency (ms)', data.metrics.neo4j_latency.values['p(95)'].toFixed(2)],
        ['P99 Latency (ms)', data.metrics.neo4j_latency.values['p(99)'].toFixed(2)],
        ['Max Latency (ms)', data.metrics.neo4j_latency.values.max.toFixed(2)],
        ['Requests/sec', data.metrics.http_reqs.values.rate.toFixed(2)]
    ];

    return [headers, ...rows].map(row => row.join(',')).join('\n');
}
