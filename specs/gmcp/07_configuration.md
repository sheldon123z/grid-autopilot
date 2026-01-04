# GMCP技术规范 - 配置管理规范

[返回目录](./00_README.md) | [上一章：算法模型规范](./06_algorithms.md)

---

## 7.1 配置文件结构

```
configs/
├── base/                    # 基础配置
│   ├── logging.yaml
│   ├── database.yaml
│   └── kafka.yaml
├── dev/                     # 开发环境
│   ├── services.yaml
│   └── overrides.yaml
├── test/                    # 测试环境
│   ├── services.yaml
│   └── overrides.yaml
├── prod/                    # 生产环境
│   ├── services.yaml
│   └── overrides.yaml
└── models/                  # 模型配置
    ├── temporal_transformer.yaml
    ├── symbol_detection.yaml
    ├── gnn.yaml
    └── ner.yaml
```

## 7.2 环境变量规范

```bash
# .env.example

# 数据库配置
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=gmcp
POSTGRES_USER=gmcp
POSTGRES_PASSWORD=

TIMESCALE_HOST=localhost
TIMESCALE_PORT=5432

NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=

REDIS_HOST=localhost
REDIS_PORT=6379

MILVUS_HOST=localhost
MILVUS_PORT=19530

# Kafka配置
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_SCHEMA_REGISTRY_URL=http://localhost:8081

# 模型服务配置
TRITON_SERVER_URL=localhost:8001
MODEL_REPOSITORY=/models

# 监控配置
PROMETHEUS_MULTIPROC_DIR=/tmp/prometheus
JAEGER_AGENT_HOST=localhost
JAEGER_AGENT_PORT=6831

# 日志配置
LOG_LEVEL=INFO
LOG_FORMAT=json

# 安全配置
JWT_SECRET_KEY=
API_KEY=
```

---

[下一章：部署运维规范](./08_deployment.md)
