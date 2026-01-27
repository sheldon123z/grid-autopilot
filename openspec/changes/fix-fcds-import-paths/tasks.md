# 任务清单: 微服务架构完善

## 1. FCDS 导入路径修复

- [ ] 1.1 修复 `execution/monitor.py` - 相对导入改绝对导入
- [ ] 1.2 修复 `execution/rollback.py` - 相对导入改绝对导入
- [ ] 1.3 修复 `execution/executor.py` - 相对导入改绝对导入
- [ ] 1.4 修复 `explanation/explainer.py` - 相对导入改绝对导入
- [ ] 1.5 修复 `explanation/reasoning_chain.py` - 相对导入改绝对导入
- [ ] 1.6 验证 execution 服务可启动
- [ ] 1.7 验证 explanation 服务可启动

## 2. FCDS situation 路径标准化

- [ ] 2.1 修复 `situation/main.py` - sys.path.append 改为 insert

## 3. ISDP 导入修复

- [ ] 3.1 修复 `risk-check/__init__.py` - 绝对导入改相对导入
- [ ] 3.2 验证 risk-check 服务可启动

## 4. 文档同步

- [ ] 4.1 更新 CLAUDE.md - FCDS 服务数量从 7 改为 6
- [ ] 4.2 更新 CLAUDE.md - 澄清 autopilot 架构（库 vs 服务）
- [ ] 4.3 更新 CLAUDE.md - 解决端口冲突描述
- [ ] 4.4 更新 TODO.md - 标记导入修复任务完成

## 5. 配置模式统一

- [ ] 5.1 更新 `gmcp/knowledge/config.py` - ServiceSettings → ServiceConfig
- [ ] 5.2 更新 `gmcp/data-ingestion/config.py` - ServiceSettings → ServiceConfig
- [ ] 5.3 验证配置变更不影响服务启动

## 6. 依赖文件补充

- [ ] 6.1 创建 `isdp/llm-engine/requirements.txt`
- [ ] 6.2 创建 `isdp/retrieval/requirements.txt`
- [ ] 6.3 创建 `isdp/risk-check/requirements.txt`
- [ ] 6.4 创建 `isdp/ticket-gen/requirements.txt`

## 7. 最终验证

- [ ] 7.1 批量验证所有 FCDS 服务可导入
- [ ] 7.2 批量验证所有 GMCP 服务可导入
- [ ] 7.3 批量验证所有 ISDP 服务可导入
