# 提案: 微服务架构完善与标准化

## Why

Grid AutoPilot 的 23 个微服务在经过全面架构审查后，发现以下核心问题需要解决：

1. **文档与实现不一致** - CLAUDE.md 描述的服务数量和端口与实际代码不符
2. **导入路径冲突** - Python 模块路径处理方式不统一，部分服务存在相对/绝对导入问题
3. **依赖声明缺失** - 4个 ISDP 服务缺少 requirements.txt
4. **配置模式混乱** - ServiceSettings vs ServiceConfig，@dataclass vs pydantic 混用
5. **测试覆盖不足** - 多个服务测试覆盖率远低于 80% 目标

## What Changes

### Phase 1: 文档修正与服务清理
- 修正 CLAUDE.md 中的服务数量（FCDS 从 7 改为 6）
- 解决 autopilot 的架构定位问题（库 vs 服务）
- 解决 chat/human-ai 端口冲突
- 更新 TODO.md 反映当前状态

### Phase 2: 导入路径标准化
- 修复 FCDS execution/explanation/fault-assistant 的相对导入
- 修复 ISDP risk-check 的绝对导入问题
- 标准化 situation 服务的 sys.path 处理

### Phase 3: 配置与依赖标准化
- 统一使用 ServiceConfig + get_config() 模式
- 为缺失服务添加 requirements.txt
- 标准化 pydantic BaseSettings 使用

### Phase 4: 质量保证
- 增加关键服务的单元测试
- 验证所有服务可正常启动

## Capabilities

### Modified Capabilities

- `fcds-*`: 所有 FCDS 服务导入问题修复，可正常启动
- `isdp-*`: 导入问题修复，依赖完整
- `gmcp-*`: 配置命名统一
- 文档准确性: CLAUDE.md 与代码保持同步

## Impact

### 高影响文件
- `CLAUDE.md` - 服务清单和端口更新
- `TODO.md` - 任务状态更新
- `services/fcds/execution/*.py` - 导入修复
- `services/fcds/explanation/*.py` - 导入修复
- `services/isdp/risk-check/__init__.py` - 导入修复

### 中影响文件
- `services/gmcp/knowledge/config.py` - 配置命名统一
- `services/gmcp/data-ingestion/config.py` - 配置命名统一
- `services/isdp/task-graph/config.py` - pydantic 迁移
- 4个 ISDP 服务的 requirements.txt

## Success Criteria

1. 所有 23 个服务可通过 `python -c "from main import app"` 验证导入
2. CLAUDE.md 与实际代码 100% 匹配
3. 所有服务有 requirements.txt
4. 配置模式 100% 统一

## Risk Assessment

- **低风险**: 文档更新、配置重命名
- **中风险**: 导入路径修改（需要测试验证）
- **高风险**: 无
