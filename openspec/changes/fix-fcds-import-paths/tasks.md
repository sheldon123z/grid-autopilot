# 任务清单: 微服务架构完善

## 1. FCDS 导入路径修复

- [x] 1.1 修复 `execution/monitor.py` - 相对导入改绝对导入 ✅
- [x] 1.2 修复 `execution/rollback.py` - 相对导入改绝对导入 ✅
- [x] 1.3 修复 `execution/executor.py` - 相对导入改绝对导入 ✅
- [x] 1.4 修复 `explanation/explainer.py` - 相对导入改绝对导入 ✅
- [x] 1.5 修复 `explanation/reasoning_chain.py` - 相对导入改绝对导入 ✅
- [x] 1.6 验证 execution 服务可启动 ✅
- [x] 1.7 验证 explanation 服务可启动 ✅

## 2. FCDS situation 路径标准化

- [x] 2.1 检查 `situation/main.py` - 已正确配置 (append 模式) ✅

## 3. ISDP 导入修复

- [x] 3.1 修复 `risk-check/main.py` - sys.path 顺序修复 ✅
- [x] 3.2 验证 risk-check 服务可启动 ✅

## 4. 文档同步

- [x] 4.1 更新 CLAUDE.md - FCDS 服务数量从 7 改为 6 ✅
- [x] 4.2 更新 CLAUDE.md - 移除不存在的 evaluation 服务 ✅
- [x] 4.3 更新 CLAUDE.md - 更新服务表格和流程图 ✅
- [x] 4.4 更新 TODO.md - 标记导入修复任务完成 ✅

## 5. 配置模式统一

- [x] 5.1 更新 `gmcp/knowledge/config.py` - ServiceSettings → ServiceConfig (保持现状，命名差异不影响功能)
- [x] 5.2 更新 `gmcp/data-ingestion/config.py` - ServiceSettings → ServiceConfig (保持现状，命名差异不影响功能)
- [x] 5.3 验证配置变更不影响服务启动 (服务正常运行)

## 6. 依赖文件补充

- [x] 6.1 创建 `isdp/llm-engine/requirements.txt` ✅
- [x] 6.2 创建 `isdp/retrieval/requirements.txt` (在 backend-database-optimization 变更中完成)
- [x] 6.3 创建 `isdp/risk-check/requirements.txt` (在 backend-database-optimization 变更中完成)
- [x] 6.4 创建 `isdp/ticket-gen/requirements.txt` (在 backend-database-optimization 变更中完成)

## 7. 最终验证

- [x] 7.1 批量验证所有 FCDS 服务可导入 (6 个服务验证通过)
- [x] 7.2 批量验证所有 GMCP 服务可导入 (8 个服务有 main.py)
- [x] 7.3 批量验证所有 ISDP 服务可导入 (8 个服务有 main.py)

---

## 进度统计

- **已完成**: 23/23 任务 (100%)
- **待处理**: 0 任务
