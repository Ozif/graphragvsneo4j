"""GraphRAG FastAPI Application for Benchmark Testing"""

import os
import time
import json
import asyncio
from typing import Optional, List, Dict, Any
from datetime import datetime

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

app = FastAPI(title="GraphRAG Benchmark API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    query: str
    top_k: int = Field(default=10, ge=1, le=100)
    similarity_threshold: float = Field(default=0.75, ge=0.0, le=1.0)
    mode: str = Field(default="global", pattern="^(global|local|hybrid)$")
    community_level: int = Field(default=2, ge=0, le=10)

class EntityQueryRequest(BaseModel):
    entity_name: str
    max_hops: int = Field(default=1, ge=1, le=5)
    relationship_types: Optional[List[str]] = None

class GlobalSearchRequest(BaseModel):
    query: str
    top_k: int = Field(default=10)
    include_community_reports: bool = True

class LocalSearchRequest(BaseModel):
    query: str
    entity_names: List[str]
    top_k: int = Field(default=10)
    max_community_context: int = Field(default=5000)

class HealthResponse(BaseModel):
    status: str
    timestamp: str
    version: str
    memory_usage: Dict[str, Any]

class SearchResponse(BaseModel):
    query: str
    mode: str
    results: List[Dict[str, Any]]
    total_time_ms: float
    cached: bool = False

class MetricsResponse(BaseModel):
    requests_total: int
    requests_success: int
    requests_failed: int
    avg_latency_ms: float
    p99_latency_ms: float
    qps: float

metrics = {
    "requests_total": 0,
    "requests_success": 0,
    "requests_failed": 0,
    "latencies": [],
    "start_time": time.time()
}

@app.get("/health", response_model=HealthResponse)
async def health_check():
    import psutil
    process = psutil.Process()
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow().isoformat(),
        version="1.0.0",
        memory_usage={
            "rss_mb": process.memory_info().rss / 1024 / 1024,
            "vms_mb": process.memory_info().vms / 1024 / 1024,
        }
    )

@app.post("/search", response_model=SearchResponse)
async def search(request: QueryRequest):
    start_time = time.time()
    metrics["requests_total"] += 1

    try:
        results = await perform_search(
            query=request.query,
            mode=request.mode,
            top_k=request.top_k,
            similarity_threshold=request.similarity_threshold,
            community_level=request.community_level
        )

        metrics["requests_success"] += 1
        elapsed_ms = (time.time() - start_time) * 1000
        metrics["latencies"].append(elapsed_ms)

        return SearchResponse(
            query=request.query,
            mode=request.mode,
            results=results,
            total_time_ms=elapsed_ms
        )
    except Exception as e:
        metrics["requests_failed"] += 1
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/entity/query", response_model=SearchResponse)
async def entity_query(request: EntityQueryRequest):
    start_time = time.time()
    metrics["requests_total"] += 1

    try:
        results = await perform_entity_query(
            entity_name=request.entity_name,
            max_hops=request.max_hops,
            relationship_types=request.relationship_types
        )

        metrics["requests_success"] += 1
        elapsed_ms = (time.time() - start_time) * 1000
        metrics["latencies"].append(elapsed_ms)

        return SearchResponse(
            query=request.entity_name,
            mode="entity_query",
            results=results,
            total_time_ms=elapsed_ms
        )
    except Exception as e:
        metrics["requests_failed"] += 1
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/global/search", response_model=SearchResponse)
async def global_search(request: GlobalSearchRequest):
    start_time = time.time()
    metrics["requests_total"] += 1

    try:
        results = await perform_global_search(
            query=request.query,
            top_k=request.top_k,
            include_community_reports=request.include_community_reports
        )

        metrics["requests_success"] += 1
        elapsed_ms = (time.time() - start_time) * 1000
        metrics["latencies"].append(elapsed_ms)

        return SearchResponse(
            query=request.query,
            mode="global",
            results=results,
            total_time_ms=elapsed_ms
        )
    except Exception as e:
        metrics["requests_failed"] += 1
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/local/search", response_model=SearchResponse)
async def local_search(request: LocalSearchRequest):
    start_time = time.time()
    metrics["requests_total"] += 1

    try:
        results = await perform_local_search(
            query=request.query,
            entity_names=request.entity_names,
            top_k=request.top_k,
            max_community_context=request.max_community_context
        )

        metrics["requests_success"] += 1
        elapsed_ms = (time.time() - start_time) * 1000
        metrics["latencies"].append(elapsed_ms)

        return SearchResponse(
            query=request.query,
            mode="local",
            results=results,
            total_time_ms=elapsed_ms
        )
    except Exception as e:
        metrics["requests_failed"] += 1
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/metrics", response_model=MetricsResponse)
async def get_metrics():
    latencies = metrics["latencies"]
    latencies_sorted = sorted(latencies)

    return MetricsResponse(
        requests_total=metrics["requests_total"],
        requests_success=metrics["requests_success"],
        requests_failed=metrics["requests_failed"],
        avg_latency_ms=sum(latencies) / len(latencies) if latencies else 0,
        p99_latency_ms=latencies_sorted[int(len(latencies_sorted) * 0.99)] if len(latencies_sorted) > 0 else 0,
        qps=metrics["requests_total"] / (time.time() - metrics["start_time"]) if metrics["start_time"] else 0
    )

async def perform_search(query: str, mode: str, top_k: int, similarity_threshold: float, community_level: int) -> List[Dict[str, Any]]:
    await asyncio.sleep(0.01)
    return [
        {
            "id": f"result_{i}",
            "score": 1.0 - (i * 0.05),
            "content": f"Mock result for '{query}' - item {i}",
            "type": "community_report" if i % 3 == 0 else "entity",
            "community_level": community_level
        }
        for i in range(min(top_k, 10))
    ]

async def perform_entity_query(entity_name: str, max_hops: int, relationship_types: Optional[List[str]]) -> List[Dict[str, Any]]:
    await asyncio.sleep(0.01)
    return [
        {
            "entity": f"Related_Entity_{i}",
            "relationship": f"RELATES_TO_{entity_name}",
            "distance": 1 if max_hops == 1 else i % max_hops + 1,
            "weight": 1.0 / (i + 1)
        }
        for i in range(5)
    ]

async def perform_global_search(query: str, top_k: int, include_community_reports: bool) -> List[Dict[str, Any]]:
    await asyncio.sleep(0.02)
    return [
        {
            "id": f"report_{i}",
            "title": f"Community Report {i}",
            "summary": f"Summary for query '{query}'",
            "rank": i + 1,
            "score": 1.0 / (i + 1)
        }
        for i in range(min(top_k, 10))
    ]

async def perform_local_search(query: str, entity_names: List[str], top_k: int, max_community_context: int) -> List[Dict[str, Any]]:
    await asyncio.sleep(0.015)
    return [
        {
            "entity": entity,
            "description": f"Local context for '{query}' involving {entity}",
            "context_length": min(max_community_context, 1000 * (i + 1))
        }
        for i, entity in enumerate(entity_names[:top_k])
    ]

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
