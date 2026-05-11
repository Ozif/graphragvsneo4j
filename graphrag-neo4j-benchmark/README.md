# GraphRAG vs Neo4j 检索性能基准测试

一套完整的知识图谱检索系统性能对比方案，支持 GraphRAG 与 Neo4j 的系统性量化评估。

## 项目结构

```
graphrag-neo4j-benchmark/
├── docker-compose.yml           # Docker 容器编排
├── SPEC.md                     # 测试规范文档
├── README.md                   # 本文件
│
├── config/                     # 配置文件
│   ├── graphrag/              # GraphRAG 配置
│   └── neo4j/                 # Neo4j 配置
│
├── services/                   # 服务实现
│   ├── graphrag/              # GraphRAG 服务
│   │   ├── Dockerfile
│   │   └── app.py
│   └── neo4j/                 # Neo4j 服务
│       └── Dockerfile
│
├── scripts/                    # 脚本工具
│   ├── setup.sh               # 环境初始化脚本
│   ├── build_index.py         # 索引构建脚本
│   ├── neo4j_queries.py       # Neo4j 查询执行器
│   └── generate_dataset.py    # 测试数据生成器
│
├── queries/                    # 黄金查询集
│   ├── S1_single_hop.json     # 单跳实体查询
│   ├── S2_multi_hop.json      # 多跳关系推理
│   ├── S3_hybrid_search.json   # 全文+图混合查询
│   ├── S4_weighted_ranking.json # 带权重排序推荐
│   └── S5_time_window.json    # 时间窗口过滤
│
├── tests/                      # 压测脚本
│   ├── graphrag_load_test.js  # GraphRAG k6 压测
│   ├── neo4j_load_test.js     # Neo4j k6 压测
│   └── benchmark_test.jmx     # JMeter 测试计划
│
├── monitoring/                 # 监控配置
│   ├── prometheus/            # Prometheus 配置
│   └── grafana/               # Grafana 配置
│
├── docs/                       # 文档模板
│   ├── technical_report.md    # 技术报告模板
│   └── meeting_template.md    # 评审会议纪要模板
│
└── data/                       # 数据目录 (运行时生成)
    ├── entities.csv
    ├── relationships.csv
    └── graphrag_input.json
```

## 快速开始

### 前置要求

- Docker & Docker Compose
- Python 3.11+
- k6 (用于负载测试)
- JMeter (可选)

### Step 1: 环境初始化

```bash
# 克隆仓库
git clone <repository-url>
cd graphrag-neo4j-benchmark

# 启动所有服务
./scripts/setup.sh all

# 或分步执行
./scripts/setup.sh setup    # 初始化环境
./scripts/setup.sh data     # 生成测试数据
./scripts/setup.sh import   # 导入数据到 Neo4j
```

### Step 2: 验证服务

```bash
# 检查 GraphRAG 健康状态
curl http://localhost:8000/health

# 检查 Neo4j
docker exec benchmark-neo4j cypher-shell -u neo4j -p password "MATCH (n) RETURN count(n)"
```

### Step 3: 运行压测

#### 使用 k6

```bash
# 安装 k6
brew install k6  # macOS
# 或: sudo apt install k6  # Ubuntu

# GraphRAG 压测
k6 run tests/graphrag_load_test.js \
    -e GRAPHRAG_URL=http://localhost:8000 \
    --out json=results/graphrag_results.json

# Neo4j 压测
k6 run tests/neo4j_load_test.js \
    -e NEO4J_URL=http://localhost:7474 \
    --out json=results/neo4j_results.json
```

#### 使用 JMeter

```bash
# 安装 JMeter
brew install jmeter  # macOS

# 运行测试
jmeter -n -t tests/benchmark_test.jmx \
    -l results/jmeter_results.jtl \
    -e -o results/html-report
```

### Step 4: 查看监控

- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 (admin/admin)

## 测试场景

| 场景ID | 场景名称 | 描述 |
|--------|----------|------|
| S1 | 单跳实体查询 | 查询实体的直接关联节点 |
| S2 | 多跳关系推理 | 查询实体间的多跳关系路径 |
| S3 | 全文+图混合查询 | 向量相似度 + 图结构混合检索 |
| S4 | 带权重排序推荐 | 基于边权重的实体重要性排序 |
| S5 | 时间窗口过滤 | 基于时间范围的关系筛选 |

## 量化指标

### 精度指标
- P@K (Top-K 准确率)
- MRR (平均倒数排名)
- NDCG@K (归一化折损累计增益)

### 性能指标
- P99 延迟
- QPS
- CPU/内存占用

### 可运维指标
- 索引构建耗时
- 增量更新延迟
- 水平扩展规模

## 配置参数

### GraphRAG
```yaml
embedding:
  dimension: 1024
similarity_threshold: 0.75
vector_cache_enabled: true
sparse_index_enabled: true
```

### Neo4j
```properties
dbms.memory.heap.max_size=8g
dbms.memory.pagecache.size=8g
vector.dimensions=1024
```

## 数据集

### 生成合成数据
```bash
python scripts/generate_dataset.py \
    --nodes 10000 \
    --edges-per-node 4 \
    --output ./data \
    --format all
```

### 使用 LDBC 基准
```bash
# 下载 LDBC 数据集
./scripts/download_ldbc.sh --scale 100 --output ./data/ldbc
```

## 输出报告

测试完成后，运行结果将保存到 `results/` 目录：

- `summary.json` - k6 测试摘要
- `neo4j_summary.json` - Neo4j 测试摘要
- `jmeter_results.jtl` - JMeter 原始结果
- `html-report/` - JMeter HTML 报告

## 技术报告

编辑 `docs/technical_report.md` 填写实际测试数据，导出为 PDF 格式提交评审。

## 常见问题

### Q: Neo4j 容器启动失败
A: 检查端口占用: `lsof -i :7474 -i :7687`

### Q: 压测结果显示 0 QPS
A: 确保服务已就绪: `curl http://localhost:8000/health`

### Q: 如何增加测试数据量?
A: 修改 `generate_dataset.py` 的 `--nodes` 参数

## License

MIT
