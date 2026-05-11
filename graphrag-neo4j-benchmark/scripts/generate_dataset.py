#!/usr/bin/env python3
"""
Dataset Generator and Loader
Generates synthetic benchmark data for GraphRAG and Neo4j
"""

import os
import sys
import json
import random
import argparse
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple

random.seed(42)

ENTITY_TYPES = ["Technology", "Organization", "Person", "Location", "Event", "Concept"]

TECHNOLOGIES = [
    "GraphRAG", "Neo4j", "Knowledge Graph", "Machine Learning", "Database",
    "Vector Search", "Embedding", "LLM", "Neural Network", "NLP",
    "Semantic Search", "Entity Extraction", "Graph Database", "Query Engine",
    "Data Pipeline", "Knowledge Base", "Text Analysis", "Relationship Graph",
    "Indexing", "Information Retrieval", "Deep Learning", "Transformer",
    "BERT", "GPT", "LangChain", "Vector Database", "Pinecone", "Weaviate",
    "Milvus", "ChromaDB", "Faiss", "HNSW", "ANN Algorithm", "Graph Embedding"
]

ORGANIZATIONS = [
    "Microsoft", "Google", "Meta", "Amazon", "OpenAI", "Anthropic", "Neo4j",
    "DataStax", "Vercel", "Netlify", "AWS", "Azure", "Snowflake", "Databricks"
]

PERSONS = [
    "Dr. Smith", "Prof. Johnson", "Dr. Chen", "Dr. Williams", "Dr. Brown",
    "Dr. Davis", "Dr. Miller", "Dr. Wilson", "Dr. Moore", "Dr. Taylor"
]

CONCEPTS = [
    "Artificial Intelligence", "Machine Learning", "Deep Learning", "Knowledge Graph",
    "Natural Language Processing", "Information Retrieval", "Semantic Search",
    "Graph Theory", "Vector Space Model", "Attention Mechanism"
]

LOCATIONS = [
    "Silicon Valley", "Seattle", "Boston", "San Francisco", "New York",
    "London", "Berlin", "Tokyo", "Singapore", "Shanghai"
]

EVENTS = [
    "AI Conference 2024", "Graph Summit", "Tech Innovation Expo", "ML Workshop",
    "Database Conference", "Semantic Web Symposium", "Neural Networks Workshop"
]

RELATIONSHIP_TYPES = [
    "USES", "IMPLEMENTS", "SUPPORTS", "INTEGRATES_WITH", "DEPENDS_ON",
    "ENHANCES", "REPLACES", "RELATED_TO", "PART_OF", "LOCATED_AT"
]

class DatasetGenerator:
    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_entities(self, count: int) -> List[Dict[str, Any]]:
        entities = []
        for i in range(count):
            entity_type = random.choice(ENTITY_TYPES)

            if entity_type == "Technology":
                name = random.choice(TECHNOLOGIES)
            elif entity_type == "Organization":
                name = random.choice(ORGANIZATIONS)
            elif entity_type == "Person":
                name = random.choice(PERSONS)
            elif entity_type == "Concept":
                name = random.choice(CONCEPTS)
            elif entity_type == "Location":
                name = random.choice(LOCATIONS)
            else:
                name = random.choice(EVENTS)

            name = f"{name}_{i}" if i >= len(TECHNOLOGIES) else name

            created_days_ago = random.randint(1, 365)
            created_at = datetime.now() - timedelta(days=created_days_ago)

            embedding = [random.uniform(-1, 1) for _ in range(1024)]

            entity = {
                "id": f"entity_{i:08d}",
                "name": name,
                "entityType": entity_type,
                "description": f"This is a {entity_type.lower()} named {name}",
                "embedding": embedding,
                "createdAt": created_at.isoformat(),
                "properties": {
                    "popularity": random.randint(1, 100),
                    "confidence": round(random.uniform(0.5, 1.0), 3)
                }
            }
            entities.append(entity)

        return entities

    def generate_relationships(self, entities: List[Dict[str, Any]], edges_per_node: int = 4) -> List[Dict[str, Any]]:
        relationships = []
        relationship_count = min(len(entities) * edges_per_node, len(entities) * (len(entities) - 1) // 2)

        created_pairs = set()

        for i in range(relationship_count):
            source_idx = random.randint(0, len(entities) - 1)
            target_idx = random.randint(0, len(entities) - 1)

            if source_idx == target_idx:
                continue

            pair = (min(source_idx, target_idx), max(source_idx, target_idx))
            if pair in created_pairs:
                continue
            created_pairs.add(pair)

            source = entities[source_idx]
            target = entities[target_idx]

            rel_type = random.choice(RELATIONSHIP_TYPES)
            weight = round(random.uniform(0.1, 1.0), 3)

            created_days_ago = random.randint(1, 90)
            timestamp = datetime.now() - timedelta(days=created_days_ago)

            relationship = {
                "source_id": source["id"],
                "source_name": source["name"],
                "target_id": target["id"],
                "target_name": target["name"],
                "relationship_type": rel_type,
                "weight": weight,
                "description": f"{source['name']} {rel_type.lower().replace('_', ' ')} {target['name']}",
                "timestamp": timestamp.isoformat()
            }
            relationships.append(relationship)

        return relationships

    def generate_community_reports(self, entities: List[Dict[str, Any]], num_communities: int = 100) -> List[Dict[str, Any]]:
        reports = []
        for i in range(num_communities):
            community_entities = random.sample(entities, min(random.randint(5, 20), len(entities)))
            level = random.randint(0, 3)

            report = {
                "community_id": f"community_{i:06d}",
                "level": level,
                "rank": i + 1,
                "title": f"Community Report {i + 1}",
                "summary": f"Analysis of {len(community_entities)} related entities including: " +
                          ", ".join([e["name"] for e in community_entities[:5]]) + "...",
                "entities": [e["id"] for e in community_entities],
                "size": len(community_entities),
                "createdAt": datetime.now().isoformat()
            }
            reports.append(report)

        return reports

    def export_to_csv(self, entities: List[Dict], relationships: List[Dict], filename: str):
        import csv

        with open(self.output_dir / "entities.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["id", "name", "entityType", "description", "createdAt"])
            writer.writeheader()
            for entity in entities:
                row = {k: v for k, v in entity.items() if k in ["id", "name", "entityType", "description", "createdAt"]}
                row["embedding"] = str(entity.get("embedding", [])[:10]) + "..."
                writer.writerow(row)

        with open(self.output_dir / "relationships.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["source_id", "source_name", "target_id", "target_name",
                                                    "relationship_type", "weight", "description", "timestamp"])
            writer.writeheader()
            writer.writerows(relationships)

        print(f"CSV files exported to {self.output_dir}")

    def export_to_cypher(self, entities: List[Dict], relationships: List[Dict], filename: str):
        cypher_statements = []

        cypher_statements.append("// Create entities")
        for entity in entities:
            props = {
                "id": entity["id"],
                "name": entity["name"],
                "entityType": entity["entityType"],
                "description": entity.get("description", ""),
                "createdAt": entity.get("createdAt", datetime.now().isoformat())
            }
            props_str = ", ".join([f"{k}: '{v}'" if isinstance(v, str) else f"{k}: {v}"
                                   for k, v in props.items()])
            cypher_statements.append(f"CREATE (e{entity['id']}:__Entity__ {{{props_str}}})")

        cypher_statements.append("\n// Create relationships")
        for rel in relationships:
            cypher_statements.append(
                f"MATCH (s{{id: '{rel['source_id']}'}}), (t{{id: '{rel['target_id']}'}}) "
                f"CREATE (s)-[r:__HAS_RELATIONSHIP__ {{relationship_type: '{rel['relationship_type']}', "
                f"weight: {rel['weight']}, description: '{rel['description']}', "
                f"timestamp: datetime('{rel['timestamp']}')}}]->(t)"
            )

        with open(self.output_dir / filename, "w", encoding="utf-8") as f:
            f.write(";\n".join(cypher_statements))

        print(f"Cypher file exported to {self.output_dir / filename}")

    def export_to_graphrag_format(self, entities: List[Dict], relationships: List[Dict],
                                   reports: List[Dict], filename: str):
        graphrag_data = {
            "entities": entities,
            "relationships": relationships,
            "communities": reports,
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "total_entities": len(entities),
                "total_relationships": len(relationships),
                "total_communities": len(reports)
            }
        }

        with open(self.output_dir / filename, "w", encoding="utf-8") as f:
            json.dump(graphrag_data, f, indent=2, ensure_ascii=False)

        print(f"GraphRAG format exported to {self.output_dir / filename}")

    def generate_full_dataset(self, node_count: int, edges_per_node: int) -> Dict[str, Any]:
        print(f"Generating dataset with {node_count} nodes...")

        entities = self.generate_entities(node_count)
        print(f"Generated {len(entities)} entities")

        relationships = self.generate_relationships(entities, edges_per_node)
        print(f"Generated {len(relationships)} relationships")

        num_communities = max(50, node_count // 100)
        reports = self.generate_community_reports(entities, num_communities)
        print(f"Generated {len(reports)} community reports")

        stats = {
            "nodes": len(entities),
            "edges": len(relationships),
            "communities": len(reports),
            "node_types": {},
            "edge_types": {}
        }

        for entity in entities:
            etype = entity["entityType"]
            stats["node_types"][etype] = stats["node_types"].get(etype, 0) + 1

        for rel in relationships:
            rtype = rel["relationship_type"]
            stats["edge_types"][rtype] = stats["edge_types"].get(rtype, 0) + 1

        return {
            "entities": entities,
            "relationships": relationships,
            "communities": reports,
            "stats": stats
        }

def main():
    parser = argparse.ArgumentParser(description="Generate benchmark dataset")
    parser.add_argument("--nodes", "-n", type=int, default=1000,
                       help="Number of nodes (default: 1000)")
    parser.add_argument("--edges-per-node", "-e", type=int, default=4,
                       help="Average edges per node (default: 4)")
    parser.add_argument("--output", "-o", default="./data",
                       help="Output directory (default: ./data)")
    parser.add_argument("--format", "-f", choices=["all", "csv", "cypher", "graphrag"],
                       default="all", help="Export format")

    args = parser.parse_args()

    generator = DatasetGenerator(args.output)

    dataset = generator.generate_full_dataset(args.nodes, args.edges_per_node)

    print("\nDataset Statistics:")
    print(json.dumps(dataset["stats"], indent=2))

    if args.format in ["all", "csv"]:
        generator.export_to_csv(dataset["entities"], dataset["relationships"], "benchmark_data.csv")

    if args.format in ["all", "cypher"]:
        generator.export_to_cypher(dataset["entities"], dataset["relationships"], "benchmark_data.cypher")

    if args.format in ["all", "graphrag"]:
        generator.export_to_graphrag_format(
            dataset["entities"],
            dataset["relationships"],
            dataset["communities"],
            "graphrag_input.json"
        )

    metadata = {
        "generated_at": datetime.now().isoformat(),
        "parameters": {
            "nodes": args.nodes,
            "edges_per_node": args.edges_per_node,
            "output_dir": str(args.output)
        },
        "stats": dataset["stats"]
    }

    with open(Path(args.output) / "metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)

    print(f"\nDataset generation complete!")
    print(f"Output directory: {args.output}")

if __name__ == "__main__":
    main()
