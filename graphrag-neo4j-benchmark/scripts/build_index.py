#!/usr/bin/env python3
"""
GraphRAG Index Builder
Builds knowledge graph index from input data
"""

import os
import sys
import json
import time
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

try:
    from neo4j import GraphDatabase
except ImportError:
    print("Installing neo4j driver...")
    os.system("pip install neo4j")
    from neo4j import GraphDatabase

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")

class IndexBuilder:
    def __init__(self, uri: str, user: str, password: str):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def build_from_cypher(self, cypher_file: str) -> Dict[str, Any]:
        start_time = time.time()
        stats = {
            "nodes_created": 0,
            "relationships_created": 0,
            "indexes_created": 0,
            "constraints_created": 0
        }

        with self.driver.session() as session:
            with open(cypher_file, 'r') as f:
                queries = f.read().split(';')

            for query in queries:
                query = query.strip()
                if not query:
                    continue

                if "CREATE" in query.upper() and "(:Node" in query:
                    result = session.run(query)
                    stats["nodes_created"] += result.consume().counters.nodes_created
                elif "CREATE" in query.upper() and "-[" in query:
                    result = session.run(query)
                    stats["relationships_created"] += result.consume().counters.relationships_created
                elif "CREATE INDEX" in query.upper():
                    session.run(query)
                    stats["indexes_created"] += 1
                elif "CREATE CONSTRAINT" in query.upper():
                    session.run(query)
                    stats["constraints_created"] += 1

        stats["total_time_seconds"] = time.time() - start_time
        return stats

    def import_from_csv(self, csv_path: str, node_type: str) -> Dict[str, Any]:
        start_time = time.time()

        with self.driver.session() as session:
            result = session.run(f"""
                LOAD CSV WITH HEADERS FROM 'file:///{csv_path}' AS row
                CALL {{
                    WITH row
                    CREATE (n:{node_type})
                    SET n = row
                }} IN TRANSACTIONS
                RETURN count(*) as imported
            """)
            records = list(result)
            imported = records[0]["imported"] if records else 0

        return {
            "nodes_imported": imported,
            "total_time_seconds": time.time() - start_time
        }

    def create_vector_index(self, label: str, property: str, dimension: int) -> Dict[str, Any]:
        start_time = time.time()

        with self.driver.session() as session:
            result = session.run(f"""
                CREATE VECTOR INDEX {label}_vector_index
                FOR (n:{label})
                ON (n.{property})
                OPTIONS {{indexConfig:{{`vector.dimensions`: {dimension}, `vector.similarity_function`: 'cosine'}}}}
            """)

        return {
            "index_name": f"{label}_vector_index",
            "dimension": dimension,
            "created": True,
            "total_time_seconds": time.time() - start_time
        }

    def verify_index(self) -> List[Dict[str, Any]]:
        with self.driver.session() as session:
            result = session.run("""
                SHOW INDEXES YIELD name, type, labelsOrTypes, properties, state
                RETURN name, type, labelsOrTypes, properties, state
            """)
            return [dict(record) for record in result]

def main():
    parser = argparse.ArgumentParser(description="GraphRAG Index Builder")
    parser.add_argument("--mode", choices=["cypher", "csv", "verify"], default="verify",
                        help="Build mode")
    parser.add_argument("--input", "-i", help="Input file (Cypher or CSV)")
    parser.add_argument("--node-type", "-t", help="Node type for CSV import")
    parser.add_argument("--uri", default=NEO4J_URI, help="Neo4j URI")
    parser.add_argument("--user", default=NEO4J_USER, help="Neo4j user")
    parser.add_argument("--password", default=NEO4J_PASSWORD, help="Neo4j password")
    parser.add_argument("--vector-dim", type=int, default=1024, help="Vector dimension")
    parser.add_argument("--output", "-o", help="Output JSON file for stats")

    args = parser.parse_args()

    builder = IndexBuilder(args.uri, args.user, args.password)

    try:
        if args.mode == "cypher" and args.input:
            print(f"Building index from Cypher file: {args.input}")
            stats = builder.build_from_cypher(args.input)
        elif args.mode == "csv" and args.input and args.node_type:
            print(f"Importing from CSV: {args.input}")
            stats = builder.import_from_csv(args.input, args.node_type)
        elif args.mode == "verify":
            print("Verifying existing indexes...")
            stats = {"indexes": builder.verify_index()}
        else:
            print("No action specified. Use --mode with appropriate options.")
            return

        print(f"\nBuild Statistics:")
        print(json.dumps(stats, indent=2))

        if args.output:
            with open(args.output, 'w') as f:
                json.dump(stats, f, indent=2)
            print(f"\nStatistics saved to: {args.output}")

    finally:
        builder.close()

if __name__ == "__main__":
    main()
