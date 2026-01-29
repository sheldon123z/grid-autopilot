# RAGFlow 知识库集成

Grid AutoPilot 使用 [RAGFlow](https://ragflow.io) 作为知识库引擎，提供文档管理、语义检索和 GraphRAG 功能。

## 快速开始

### 1. 启动 RAGFlow

```bash
cd infrastructure/docker/ragflow
./start.sh start
```

### 2. 获取 API Key

1. 访问 RAGFlow Web UI: http://localhost:9380
2. 注册/登录账号
3. 进入 **Settings > API Keys**
4. 创建新的 API Key

### 3. 配置环境变量

编辑 `.env` 文件:

```bash
cp .env.example .env
# 编辑 .env，填入 API Key
```

或设置系统环境变量:

```bash
export CHAT_RAGFLOW__API_KEY="your-ragflow-api-key"
export CHAT_RAGFLOW__API_URL="http://localhost:9380/api/v1"
```

## 管理命令

```bash
./start.sh start    # 启动服务
./start.sh stop     # 停止服务
./start.sh restart  # 重启服务
./start.sh status   # 查看状态
./start.sh health   # 健康检查
./start.sh logs     # 查看日志
./start.sh clean    # 清理数据 (慎用)
```

## 服务组件

| 服务 | 端口 | 说明 |
|------|------|------|
| RAGFlow | 9380 | Web UI & API |
| Elasticsearch | 9200 | 全文搜索 |
| MinIO | 9000/9001 | 文件存储 |
| Redis | 6379 | 任务队列 |

## 支持的文件类型

- **文档**: PDF, DOCX, DOC, TXT, MD, HTML
- **表格**: XLSX, XLS, CSV, JSON
- **演示**: PPTX, PPT
- **图片**: PNG, JPG, JPEG, GIF, BMP

## 分块方法

| 方法 | 适用场景 |
|------|---------|
| naive | 通用文档 |
| qa | 问答对格式 |
| paper | 学术论文 |
| book | 书籍/手册 |
| laws | 法规文件 |
| table | 表格数据 |
| knowledge-graph | 知识图谱 |

## 高级功能

### GraphRAG 知识图谱

创建知识库时选择 `knowledge-graph` 分块方法，可自动提取实体和关系。

### RAPTOR 层次检索

在 parser_config 中启用 `raptor.use_raptor=true`，实现跨文档层次化检索。

## 故障排查

### 服务无法启动

```bash
# 查看日志
docker logs ragflow

# 检查端口占用
lsof -i :9380
```

### API 认证失败

1. 确认 API Key 正确
2. 检查环境变量是否生效
3. 查看 Chat Service 日志

### Elasticsearch 错误

```bash
# 增加虚拟内存限制 (Linux)
sudo sysctl -w vm.max_map_count=262144
```

## 生产环境建议

1. **数据库**: 使用外部 MySQL/PostgreSQL 替代 SQLite
2. **存储**: 使用云存储替代本地 MinIO
3. **备份**: 定期备份数据卷
4. **监控**: 接入 Prometheus/Grafana

## 参考链接

- [RAGFlow 官方文档](https://ragflow.io/docs)
- [RAGFlow HTTP API](https://ragflow.io/docs/http_api_reference)
- [RAGFlow GitHub](https://github.com/infiniflow/ragflow)
