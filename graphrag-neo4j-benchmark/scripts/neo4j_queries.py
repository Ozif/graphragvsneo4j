#!/usr/bin/env python3
"""
Neo4j Query Executor for Benchmark Testing
Implements 5 scenario categories with optimized Cypher queries
"""

import os
import sys
import json
import time
import argparse
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta

try:
    from neo4j import GraphDatabase, Result
except ImportError:
    print("Installing neo4j driver...")
    os.system("pip install neo4j")
    from neo4j import GraphDatabase, Result

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")

@dataclass
class QueryResult:
    query_id: str
    scenario: str
    execution_time_ms: float
    results: List[Dict[str, Any]]
    record_count: int
    success: bool
    error: Optional[str] = None

class Neo4jQueryExecutor:
    def __init__(self, uri: str, user: str, password: str):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        self.metrics = {
            "total_queries": 0,
            "successful_queries": 0,
            "failed_queries": 0,
            "latencies": [],
            "query_types": {}
        }

    def close(self):
        self.driver.close()

    def execute_query(self, query: str, params: Optional[Dict] = None) -> QueryResult:
        query_id = params.get("query_id", "unknown") if params else "unknown"
        scenario = params.get("scenario", "unknown") if params else "unknown"

        start_time = time.time()
        self.metrics["total_queries"] += 1

        try:
            with self.driver.session() as session:
                result = session.run(query, params or {})
                records = [dict(record) for record in result]
                execution_time = (time.time() - start_time) * 1000

                self.metrics["successful_queries"] += 1
                self.metrics["latencies"].append(execution_time)

                if scenario not in self.metrics["query_types"]:
                    self.metrics["query_types"][scenario] = {"count": 0, "total_time": 0}
                self.metrics["query_types"][scenario]["count"] += 1
                self.metrics["query_types"][scenario]["total_time"] += execution_time

                return QueryResult(
                    query_id=query_id,
                    scenario=scenario,
                    execution_time_ms=execution_time,
                    results=records,
                    record_count=len(records),
                    success=True
                )

        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            self.metrics["failed_queries"] += 1

            return QueryResult(
                query_id=query_id,
                scenario=scenario,
                execution_time_ms=execution_time,
                results=[],
                record_count=0,
                success=False,
                error=str(e)
            )

    def scenario1_single_hop(self, entity_name: str, max_results: int = 10) -> QueryResult:
        """S1: Single-hop entity query"""
        query = """
        MATCH (e:__Entity__ {name: $entity_name})-[r:__HAS_RELATIONSHIP__]->(related)
        WHERE related.name IS NOT NULL
        RETURN related.name AS entity_name,
               labels(related) AS entity_types,
               r.weight AS relationship_weight,
               r.description AS relationship_description
        ORDER BY r.weight DESC
        LIMIT $max_results
        """
        return self.execute_query(query, {
            "entity_name": entity_name,
            "max_results": max_results,
            "query_id": f"S1_{entity_name}",
            "scenario": "S1_single_hop"
        })

    def scenario2_multi_hop(self, source_entity: str, target_entity: str, max_hops: int = 3) -> QueryResult:
        """S2: Multi-hop relationship inference"""
        query = """
        MATCH path = (source:__Entity__ {name: $source_name})-[*1..$max_hops]-(target:__Entity__ {name: $target_name})
        WITH path, relationships(path) AS rels
        WHERE all(r IN rels WHERE r.weight > 0.5)
        RETURN [node IN nodes(path) | node.name] AS path_entities,
               [r IN rels | {type: type(r), weight: r.weight}] AS relationships,
               length(path) AS path_length,
               reduce(totalWeight = 0.0, r IN rels | totalWeight + r.weight) / length(path) AS avg_weight
        ORDER BY avg_weight DESC
        LIMIT 5
        """
        return self.execute_query(query, {
            "source_name": source_entity,
            "target_name": target_entity,
            "max_hops": max_hops,
            "query_id": f"S2_{source_entity}_{target_entity}",
            "scenario": "S2_multi_hop"
        })

    def scenario3_hybrid_search(self, search_text: str, top_k: int = 10) -> QueryResult:
        """S3: Hybrid full-text + graph search"""
        query = """
        CALL db.index.fulltext.queryNodes('entity_text', $search_text) YIELD node, score
        MATCH (node)-[r:__HAS_RELATIONSHIP__]-(connected)
        WITH node, score, connected, r
        ORDER BY score DESC, r.weight DESC
        LIMIT $top_k
        RETURN node.name AS primary_entity,
               score AS text_score,
               collect({
                   name: connected.name,
                   relationship: type(r),
                   weight: r.weight
               })[0..5] AS connected_entities
        """
        return self.execute_query(query, {
            "search_text": search_text,
            "top_k": top_k,
            "query_id": f"S3_{search_text[:20]}",
            "scenario": "S3_hybrid_search"
        })

    def scenario4_weighted_ranking(self, entity_name: str, min_weight: float = 0.0) -> QueryResult:
        """S4: Weighted ranking for personalized recommendation"""
        query = """
        MATCH (e:__Entity__ {name: $entity_name})-[r:__HAS_RELATIONSHIP__]-(related)
        WITH related, r,
             r.weight AS base_weight,
             CASE WHEN related.entityType = 'Technology' THEN 1.5 ELSE 1.0 END AS type_boost,
             CASE WHEN related.entityType = 'Person' THEN 1.2 ELSE 1.0 END AS person_boost
        WITH related,
             base_weight * type_boost * person_boost AS final_weight,
             base_weight,
             type_boost,
             person_boost
        ORDER BY final_weight DESC
        RETURN related.name AS recommended_entity,
               related.entityType AS entity_type,
               base_weight AS original_weight,
               final_weight AS computed_score,
               round(final_weight * 100) / 100 AS score_rounded
        LIMIT 20
        """
        return self.execute_query(query, {
            "entity_name": entity_name,
            "min_weight": min_weight,
            "query_id": f"S4_{entity_name}",
            "scenario": "S4_weighted_ranking"
        })

    def scenario5_time_window(self, entity_name: str, days_back: int = 30) -> QueryResult:
        """S5: Time window filtered query"""
        cutoff_date = datetime.now() - timedelta(days=days_back)
        query = """
        MATCH (e:__Entity__ {name: $entity_name})-[r:__HAS_RELATIONSHIP__]-(related)
        WHERE r.timestamp >= datetime($cutoff_date)
           OR r.createdAt >= datetime($cutoff_date)
           OR related.createdAt >= datetime($cutoff_date)
        RETURN related.name AS entity_name,
               related.entityType AS entity_type,
               r.timestamp AS relationship_time,
               related.createdAt AS entity_created,
               r.weight AS weight,
               r.description AS description
        ORDER BY COALESCE(r.timestamp, related.createdAt) DESC
        LIMIT $max_results
        """
        return self.execute_query(query, {
            "entity_name": entity_name,
            "cutoff_date": cutoff_date.isoformat(),
            "max_results": 20,
            "query_id": f"S5_{entity_name}_{days_back}d",
            "scenario": "S5_time_window"
        })

    def get_metrics(self) -> Dict[str, Any]:
        latencies = sorted(self.metrics["latencies"])
        total = len(latencies)

        return {
            "total_queries": self.metrics["total_queries"],
            "successful": self.metrics["successful_queries"],
            "failed": self.metrics["failed_queries"],
            "success_rate": self.metrics["successful_queries"] / max(1, self.metrics["total_queries"]),
            "avg_latency_ms": sum(latencies) / max(1, total),
            "p50_latency_ms": latencies[int(total * 0.50)] if total > 0 else 0,
            "p95_latency_ms": latencies[int(total * 0.95)] if total > 0 else 0,
            "p99_latency_ms": latencies[int(total * 0.99)] if total > 0 else 0,
            "max_latency_ms": latencies[-1] if total > 0 else 0,
            "query_types": self.metrics["query_types"]
        }

def run_benchmark_suite(executor: Neo4jQueryExecutor, scenario: Optional[str] = None) -> List[QueryResult]:
    results = []

    scenario_queries = {
        "S1": [
            ("GraphRAG", 10),
            ("Neo4j", 10),
            ("knowledge graph", 10),
            ("AI system", 10),
            ("database", 10),
        ],
        "S2": [
            ("GraphRAG", "Neo4j", 3),
            ("database", "query", 2),
            ("AI", "machine learning", 3),
        ],
        "S3": [
            "graph retrieval",
            "knowledge indexing",
            "entity resolution",
            "relationship extraction",
            "semantic search",
        ],
        "S4": [
            "GraphRAG",
            "Neo4j",
            "AI system",
            "database",
            "knowledge graph",
        ],
        "S5": [
            ("GraphRAG", 7),
            ("Neo4j", 14),
            ("database", 30),
            ("AI system", 7),
            ("knowledge graph", 14),
        ]
    }

    if scenario and scenario in scenario_queries:
        selected = {scenario: scenario_queries[scenario]}
    else:
        selected = scenario_queries

    for scenario_id, queries in selected.items():
        for q in queries:
            try:
                if scenario_id == "S1":
                    result = executor.scenario1_single_hop(q[0], q[1])
                elif scenario_id == "S2":
                    result = executor.scenario2_multi_hop(q[0], q[1], q[2])
                elif scenario_id == "S3":
                    result = executor.scenario3_hybrid_search(q)
                elif scenario_id == "S4":
                    result = executor.scenario4_weighted_ranking(q)
                elif scenario_id == "S5":
                    result = executor.scenario5_time_window(q[0], q[1])
                results.append(result)
            except Exception as e:
                print(f"Error executing {scenario_id}: {e}")

    return results

def main():
    parser = argparse.ArgumentParser(description="Neo4j Query Benchmark Executor")
    parser.add_argument("--scenario", "-s", choices=["S1", "S2", "S3", "S4", "S5", "all"],
                        default="all", help="Scenario to run")
    parser.add_argument("--query", "-q", help="Single query to execute")
    parser.add_argument("--entity", "-e", help="Entity name for S1/S4/S5")
    parser.add_argument("--uri", default=NEO4J_URI, help="Neo4j URI")
    parser.add_argument("--user", default=NEO4J_USER, help="Neo4j user")
    parser.add_argument("--password", default=NEO4J_PASSWORD, help="Neo4j password")
    parser.add_argument("--output", "-o", help="Output JSON file")

    args = parser.parse_args()

    executor = Neo4jQueryExecutor(args.uri, args.user, args.password)

    try:
        if args.query:
            if args.entity:
                result = executor.scenario1_single_hop(args.entity)
            else:
                result = executor.execute_query(args.query)
            print(json.dumps({
                "success": result.success,
                "execution_time_ms": result.execution_time_ms,
                "record_count": result.record_count,
                "results": result.results
            }, indent=2))
        else:
            scenario = None if args.scenario == "all" else args.scenario
            results = run_benchmark_suite(executor, scenario)

            metrics = executor.get_metrics()

            output = {
                "timestamp": datetime.now().isoformat(),
                "query_results": [
                    {
                        "query_id": r.query_id,
                        "scenario": r.scenario,
                        "execution_time_ms": r.execution_time_ms,
                        "record_count": r.record_count,
                        "success": r.success,
                        "error": r.error
                    }
                    for r in results
                ],
                "metrics": metrics
            }

            print(json.dumps(output, indent=2))

            if args.output:
                with open(args.output, 'w') as f:
                    json.dump(output, f, indent=2)
                print(f"\nResults saved to: {args.output}")

    finally:
        executor.close()

if __name__ == "__main__":
    main()
