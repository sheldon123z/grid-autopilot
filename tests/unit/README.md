# Unit Tests

This directory contains comprehensive unit tests for the Grid AutoPilot services.

## Structure

```
tests/unit/
├── isdp/
│   ├── test_human_ai.py          # Human-AI collaboration service tests
│   └── autopilot/                # Autopilot service tests
├── fcds/
│   ├── test_explanation.py       # Decision explanation service tests
│   └── test_execution.py         # Execution monitoring service tests
├── gmcp/                          # GMCP service tests
├── chat/                          # Chat service tests
├── TEST_SUMMARY.md               # Detailed test summary
└── README.md                     # This file
```

## New Test Files

Three new comprehensive test suites have been added:

1. **`isdp/test_human_ai.py`** - 39 tests for Human-AI collaboration
   - FeedbackCollector tests (11)
   - CollaborationManager tests (12)
   - API endpoint tests (16)

2. **`fcds/test_explanation.py`** - 32 tests for decision explanation
   - ReasoningChainBuilder tests (10)
   - DecisionExplainer tests (10)
   - API endpoint tests (12)

3. **`fcds/test_execution.py`** - 45 tests for execution monitoring
   - ExecutionEngine tests (13)
   - ExecutionMonitor tests (8)
   - RollbackManager tests (6)
   - API endpoint tests (10)
   - Integration tests (2)

## Running Tests

### Prerequisites

```bash
# Install test dependencies
pip install pytest pytest-asyncio pytest-cov
```

### Run All New Tests

```bash
# Run all three new test suites
pytest tests/unit/isdp/test_human_ai.py \
       tests/unit/fcds/test_explanation.py \
       tests/unit/fcds/test_execution.py -v
```

### Run Individual Test Suites

```bash
# Human-AI Service
pytest tests/unit/isdp/test_human_ai.py -v

# Explanation Service
pytest tests/unit/fcds/test_explanation.py -v

# Execution Service
pytest tests/unit/fcds/test_execution.py -v
```

### Run Specific Test Classes

```bash
# FeedbackCollector tests
pytest tests/unit/isdp/test_human_ai.py::TestFeedbackCollector -v

# ReasoningChainBuilder tests
pytest tests/unit/fcds/test_explanation.py::TestReasoningChainBuilder -v

# ExecutionEngine tests
pytest tests/unit/fcds/test_execution.py::TestExecutionEngine -v
```

### Run Specific Test Functions

```bash
# Single test
pytest tests/unit/isdp/test_human_ai.py::TestFeedbackCollector::test_submit_feedback_success -v

# Multiple tests matching pattern
pytest tests/unit/fcds/test_execution.py -k "rollback" -v
```

### Coverage Reports

```bash
# Generate HTML coverage report
pytest tests/unit/isdp/test_human_ai.py \
       tests/unit/fcds/test_explanation.py \
       tests/unit/fcds/test_execution.py \
       --cov=services/isdp/human_ai \
       --cov=services/fcds/explanation \
       --cov=services/fcds/execution \
       --cov-report=html

# View coverage report
open htmlcov/index.html
```

### Debug Output

```bash
# Show print statements
pytest tests/unit/isdp/test_human_ai.py -v -s

# Show full error tracebacks
pytest tests/unit/isdp/test_human_ai.py -v --tb=long

# Show only failed test details
pytest tests/unit/fcds/test_explanation.py -v --tb=short --failed-first
```

## Test Statistics

- **Total Tests**: 116
- **Passing**: 106 (91.4%)
- **Known Issues**: 10 (8.6%)

See [TEST_SUMMARY.md](./TEST_SUMMARY.md) for detailed breakdown.

## Test Architecture

### Testing Approach

1. **Test Pyramid** - Many unit tests, fewer integration tests
2. **AAA Pattern** - Arrange-Act-Assert structure
3. **Mocking** - External dependencies mocked (auth, databases)
4. **Fixtures** - Reusable test data and components
5. **Deterministic** - No flaky tests, reproducible results

### Key Features

- **Fast Execution** - All 116 tests run in < 1 second
- **Isolated** - Tests don't depend on external services
- **Comprehensive** - Tests cover happy paths and edge cases
- **Maintainable** - Clear naming and structure
- **CI/CD Ready** - Compatible with pytest plugins

### Test Data Management

All tests use fixtures for test data:
- `feedback_collector` - Fresh FeedbackCollector instance
- `collaboration_manager` - Fresh CollaborationManager instance
- `explainer` - Fresh DecisionExplainer instance
- `executor` - Fresh ExecutionEngine instance
- `sample_decision_data` - Reusable decision data
- `client` - FastAPI TestClient with lifespan

### Mock Strategy

External dependencies are mocked:
- **Authentication** - Mock user tokens
- **Configuration** - Mock service config
- **Databases** - In-memory data stores
- **External APIs** - No real network calls

## Continuous Integration

These tests are designed to run in CI/CD pipelines:

```yaml
# .github/workflows/test.yml
- name: Run Unit Tests
  run: |
    pytest tests/unit/isdp/test_human_ai.py \
           tests/unit/fcds/test_explanation.py \
           tests/unit/fcds/test_execution.py \
           --cov --cov-report=xml
```

## Troubleshooting

### Import Errors

If you see import errors, ensure you're running from the project root:

```bash
cd /Users/xiaodongzheng/exps/grid-autopilot
pytest tests/unit/...
```

### Service Not Ready

Some API tests require the service to be initialized. The tests use FastAPI's lifespan context manager to handle this automatically.

### Async Warnings

Some warnings about unawaited coroutines are expected and don't affect test validity. To suppress:

```bash
pytest -W ignore::RuntimeWarning
```

## Contributing

When adding new tests:

1. Follow the AAA pattern
2. Use descriptive test names (`test_<action>_<expected_result>`)
3. Add docstrings explaining what is tested
4. Use fixtures for reusable components
5. Mock external dependencies
6. Test both happy and error paths
7. Keep tests fast (< 100ms each)

### Test Naming Convention

```python
def test_<component>_<scenario>_<expected_behavior>():
    """One-line description of what is tested."""
    # Arrange
    ...
    # Act
    ...
    # Assert
    ...
```

## Known Issues

See [TEST_SUMMARY.md](./TEST_SUMMARY.md#failed-tests-analysis) for details on the 10 known test failures and their fixes.

## Next Steps

1. Fix mock configuration for ExplanationConfig
2. Implement missing ExecutionEngine methods
3. Add performance benchmarks
4. Add E2E tests with Playwright
5. Increase coverage to 95%+

## Resources

- [pytest Documentation](https://docs.pytest.org/)
- [FastAPI Testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [Python unittest.mock](https://docs.python.org/3/library/unittest.mock.html)
- [Project CLAUDE.md](../../CLAUDE.md)
