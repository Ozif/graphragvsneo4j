-- Neo4j Index Setup for GraphRAG Benchmark
-- Run this script after importing GraphRAG data

-- Create constraints for unique IDs
CREATE CONSTRAINT entity_id IF NOT EXISTS
FOR (e:__Entity__)
REQUIRE e.id IS UNIQUE;

CREATE CONSTRAINT community_id IF NOT EXISTS
FOR (c:__Community__)
REQUIRE c.level IS NOT NULL;

-- Create indexes for entity properties
CREATE INDEX entity_name IF NOT EXISTS
FOR (e:__Entity__)
ON (e.name);

CREATE INDEX entity_type IF NOT EXISTS
FOR (e:__Entity__)
ON (e.entityType);

CREATE INDEX entity_embedding IF NOT EXISTS
FOR (e:__Entity__)
ON (e.embedding);

-- Create relationship indexes
CREATE INDEX rel_source IF NOT EXISTS
FOR ()-[r:__HAS_ENTITY__]-()
ON (r.source_id);

CREATE INDEX rel_target IF NOT EXISTS
FOR ()-[r:__HAS_ENTITY__]-()
ON (r.target_id);

CREATE INDEX rel_weight IF NOT EXISTS
FOR ()-[r:__HAS_RELATIONSHIP__]-()
ON (r.weight);

-- Create text index for full-text search
CREATE FULLTEXT INDEX entity_text IF NOT EXISTS
FOR (e:__Entity__)
ON EACH [e.name, e.description, e.entityType];

-- Create community report indexes
CREATE INDEX community_level IF NOT EXISTS
FOR (c:__Community__)
ON (c.level);

CREATE INDEX community_rank IF NOT EXISTS
FOR (c:__Community__)
ON (c.rank);

-- Vector index for embedding similarity search
CREATE VECTOR INDEX entity_vector_index IF NOT EXISTS
FOR (e:__Entity__)
ON (e.embedding)
OPTIONS {
    indexConfig: {
        `vector.dimensions`: 1024,
        `vector.similarity_function`: 'cosine'
    }
};

-- Time-based indexes for temporal queries
CREATE INDEX entity_created IF NOT EXISTS
FOR (e:__Entity__)
ON (e.createdAt);

CREATE INDEX rel_timestamp IF NOT EXISTS
FOR ()-[r:__HAS_RELATIONSHIP__]-()
ON (r.timestamp);

-- GDS native projection indexes
CALL gds.graph.exists('entity_graph') YIELD exists
RETURN exists;

-- Enable page cache warming
:CYPHER runtime=pipelined
