# GMCP技术规范 - 质量保证规范

[返回目录](./00_README.md) | [上一章：部署运维规范](./08_deployment.md)

---

## 9.1 代码质量标准

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.4.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-json
      - id: check-added-large-files
        args: ['--maxkb=1000']

  - repo: https://github.com/psf/black
    rev: 23.3.0
    hooks:
      - id: black
        language_version: python3.10

  - repo: https://github.com/pycqa/isort
    rev: 5.12.0
    hooks:
      - id: isort
        args: ["--profile", "black"]

  - repo: https://github.com/pycqa/flake8
    rev: 6.0.0
    hooks:
      - id: flake8
        args: ['--max-line-length=120']

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.3.0
    hooks:
      - id: mypy
        additional_dependencies: [types-all]
```

## 9.2 AI模型KPI指标

**设计决策**：分级KPI（不同设备类型设置不同准确率要求）

| 设备类别 | 识别准确率目标 | 说明 |
|---------|--------------|------|
| 关键设备（主变、断路器） | >= 99% | 关键设备识别错误可能导致严重后果 |
| 重要设备（母线、电抗器） | >= 97% | 重要设备需较高识别精度 |
| 一般设备 | >= 95% | 标准准确率要求 |

### 模型验证策略

**设计决策**：渐进式验证

1. **试点阶段**：选择1-2个代表性变电站，收集真实数据
2. **扩展阶段**：逐步扩大到区域范围，持续积累标注数据
3. **全量阶段**：覆盖全网，建立持续验证机制

## 9.3 测试覆盖要求

| 测试类型 | 覆盖率要求 | 说明 |
|---------|----------|------|
| 单元测试 | >= 80% | 核心业务逻辑 |
| 集成测试 | >= 60% | 服务间交互 |
| E2E测试 | 关键路径100% | 核心业务流程 |
| 性能测试 | 所有API | 延迟和吞吐量基准 |

## 9.4 CI/CD流水线

```yaml
# .github/workflows/ci.yml
name: CI Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      - name: Install dependencies
        run: |
          pip install pre-commit
          pre-commit install
      - name: Run pre-commit
        run: pre-commit run --all-files

  test:
    runs-on: ubuntu-latest
    needs: lint
    services:
      postgres:
        image: postgres:14
        env:
          POSTGRES_DB: test_db
          POSTGRES_USER: test_user
          POSTGRES_PASSWORD: test_pass
        ports:
          - 5432:5432
      redis:
        image: redis:7
        ports:
          - 6379:6379
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      - name: Install dependencies
        run: |
          pip install -e ".[test]"
      - name: Run tests
        run: |
          pytest tests/ -v --cov=gmcp --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml

  build:
    runs-on: ubuntu-latest
    needs: test
    steps:
      - uses: actions/checkout@v3
      - name: Build Docker images
        run: |
          docker build -t gmcp-topology:${{ github.sha }} ./services/gmcp/topology
          docker build -t gmcp-vision:${{ github.sha }} ./services/gmcp/vision
      - name: Push to registry
        if: github.ref == 'refs/heads/main'
        run: |
          docker push registry.example.com/gmcp/topology:${{ github.sha }}
          docker push registry.example.com/gmcp/vision:${{ github.sha }}
```

---

[下一章：附录](./10_appendix.md)
