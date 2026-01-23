# Change: Add Phased Code Quality Scanning System

## Why

Grid AutoPilot 项目已增长至 446 个 Python 文件、130K+ 行代码，分布在 21+ 个微服务中。现有的技术债务扫描工具（`shared/debt/`）功能完善但缺乏：
- 分阶段执行能力（无法中断恢复）
- 服务级别的扫描配置
- 可复用的扫描模板
- 进度追踪和报告聚合

需要建立可复用、可中断、可追踪的分阶段代码质量扫描体系。

## What Changes

### 新增功能
- 分阶段扫描脚本 `scripts/run_phase_scan.sh`
- 阶段配置文件 `configs/quality/phases.yaml`
- 扫描报告模板和聚合器
- CI workflow 增强（矩阵式服务扫描）

### 增强功能
- `scripts/debt_scan.py` 增加阶段参数支持
- `shared/debt/reporter.py` 增加阶段报告生成
- `.github/workflows/tech-debt.yml` 增加服务矩阵扫描

## Impact

- **Affected specs**: 新增 `code-quality` 规范
- **Affected code**:
  - `scripts/debt_scan.py`
  - `scripts/run_phase_scan.sh` (新增)
  - `shared/debt/reporter.py`
  - `configs/quality/` (新增)
  - `.github/workflows/tech-debt.yml`

## Success Criteria

1. 可通过 `./scripts/run_phase_scan.sh 1` 执行单个阶段扫描
2. 扫描可中断，下次继续从中断点恢复
3. 生成标准化 JSON/Markdown 报告
4. CI 中实现服务级别并行扫描
5. 健康分数追踪和趋势分析
