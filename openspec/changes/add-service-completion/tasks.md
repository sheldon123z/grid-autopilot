# Implementation Tasks

## 1. 创建缺失服务 (P0)

### 1.1 Human-AI 服务
- [ ] 1.1.1 创建服务目录结构 `services/isdp/human-ai/`
- [ ] 1.1.2 编写 `config.py` 配置模块
- [ ] 1.1.3 编写 `models.py` 数据模型
- [ ] 1.1.4 实现 `feedback_collector.py` 反馈收集器
- [ ] 1.1.5 实现 `collaboration_manager.py` 协同管理器
- [ ] 1.1.6 编写 `main.py` FastAPI 应用
- [ ] 1.1.7 创建 `requirements.txt`
- [ ] 1.1.8 编写单元测试 `tests/unit/isdp/test_human_ai.py`
- [ ] 1.1.9 验证服务启动和健康检查

### 1.2 Explanation 服务
- [ ] 1.2.1 创建服务目录结构 `services/fcds/explanation/`
- [ ] 1.2.2 编写 `config.py` 配置模块
- [ ] 1.2.3 编写 `models.py` 数据模型
- [ ] 1.2.4 实现 `explainer.py` 解释生成器
- [ ] 1.2.5 实现 `reasoning_chain.py` 推理链构建
- [ ] 1.2.6 编写 `main.py` FastAPI 应用
- [ ] 1.2.7 创建 `requirements.txt`
- [ ] 1.2.8 编写单元测试 `tests/unit/fcds/test_explanation.py`
- [ ] 1.2.9 验证服务启动和健康检查

### 1.3 Execution 服务
- [ ] 1.3.1 创建服务目录结构 `services/fcds/execution/`
- [ ] 1.3.2 编写 `config.py` 配置模块
- [ ] 1.3.3 编写 `models.py` 数据模型
- [ ] 1.3.4 实现 `executor.py` 执行引擎
- [ ] 1.3.5 实现 `monitor.py` 状态监控器
- [ ] 1.3.6 编写 `main.py` FastAPI 应用
- [ ] 1.3.7 创建 `requirements.txt`
- [ ] 1.3.8 编写单元测试 `tests/unit/fcds/test_execution.py`
- [ ] 1.3.9 验证服务启动和健康检查

## 2. 依赖配置补全 (P1)

### 2.1 GMCP 服务依赖
- [ ] 2.1.1 创建 `services/gmcp/data-ingestion/requirements.txt`
- [ ] 2.1.2 创建 `services/gmcp/time-series/requirements.txt`
- [ ] 2.1.3 创建 `services/gmcp/topology/requirements.txt`
- [ ] 2.1.4 创建 `services/gmcp/consistency/requirements.txt`
- [ ] 2.1.5 创建 `services/gmcp/knowledge/requirements.txt`
- [ ] 2.1.6 验证依赖安装 `pip install -r requirements.txt`

## 3. 测试覆盖补全 (P1)

### 3.1 GMCP 服务测试
- [ ] 3.1.1 创建 `services/gmcp/data-ingestion/tests/` 目录和基础测试
- [ ] 3.1.2 创建 `services/gmcp/time-series/tests/` 目录和基础测试
- [ ] 3.1.3 创建 `services/gmcp/vision/tests/` 目录和基础测试
- [ ] 3.1.4 创建 `services/gmcp/nlp/tests/` 目录和基础测试
- [ ] 3.1.5 创建 `services/gmcp/topology/tests/` 目录和基础测试
- [ ] 3.1.6 创建 `services/gmcp/consistency/tests/` 目录和基础测试
- [ ] 3.1.7 创建 `services/gmcp/knowledge/tests/` 目录和基础测试
- [ ] 3.1.8 运行测试验证覆盖率 `pytest --cov`

## 4. 文档更新 (P2)

### 4.1 项目文档
- [ ] 4.1.1 更新 `TODO.md` 中的完成度百分比
- [ ] 4.1.2 更新 `CLAUDE.md` 添加新服务描述
- [ ] 4.1.3 更新各服务的 README.md

## 5. 验收测试

- [ ] 5.1 所有新服务通过健康检查
- [ ] 5.2 `make test` 全部通过
- [ ] 5.3 代码覆盖率 >= 80%
- [ ] 5.4 文档与代码一致性验证
