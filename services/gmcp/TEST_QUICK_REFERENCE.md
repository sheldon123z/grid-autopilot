# GMCP Testing Quick Reference

## Quick Start

### Run Tests for a Service

```bash
cd services/gmcp/data_ingestion
pytest                           # Run all tests
pytest -v                        # Verbose output
pytest --cov=. --cov-report=html # With coverage
```

### Run Specific Tests

```bash
pytest tests/test_main.py                              # Single file
pytest tests/test_main.py::TestHealthEndpoints         # Single class
pytest tests/test_main.py::TestHealthEndpoints::test_health_check  # Single test
```

### Useful Flags

```bash
pytest -v              # Verbose
pytest -s              # Show print statements
pytest -x              # Stop on first failure
pytest -k "health"     # Run tests matching "health"
pytest --lf            # Run last failed tests
pytest --ff            # Failed first, then rest
pytest -n auto         # Run in parallel (requires pytest-xdist)
```

## Test Structure

```
service-name/
├── tests/
│   ├── __init__.py       # Package marker
│   ├── conftest.py       # Fixtures and mocks
│   ├── test_main.py      # API endpoint tests
│   └── test_core.py      # Core logic tests
```

## Common Fixtures (from conftest.py)

```python
def test_example(client, sample_data, mock_component):
    # client - FastAPI TestClient
    # sample_data - Service-specific test data
    # mock_component - Mocked external dependency
    pass
```

## Test Patterns

### Health Check Test

```python
def test_health_check(self, client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ["healthy", "degraded"]
```

### API Endpoint Test

```python
def test_api_endpoint(self, client, sample_request):
    response = client.post("/api/v1/analyze", json=sample_request)
    assert response.status_code == 200
    data = response.json()
    assert "result" in data
```

### Core Logic Test

```python
def test_business_logic(self, mock_dependency):
    from main import process_data
    result = process_data(input_data)
    assert result.is_valid
    assert result.score > 0.8
```

### Async Test

```python
@pytest.mark.asyncio
async def test_async_function(self, mock_publisher):
    await mock_publisher.start()
    mock_publisher.start.assert_called_once()
```

## Service-Specific Test Coverage

### data-ingestion
- Protocol adapters (IEC104, IEC61850, CDC)
- Data normalization and quality checking
- Kafka publishing

### time-series
- Statistical feature extraction
- Anomaly detection (z-score)
- Time series preprocessing

### vision
- YOLO symbol detection
- OCR text recognition
- Diagram parsing and label matching

### nlp
- Named entity recognition (NER)
- Intent classification
- Relation extraction

### topology
- Graph embedding generation
- Link prediction
- Topology change detection

### consistency
- Graph-diagram validation
- Discrepancy detection
- Label similarity computation

### knowledge
- Neo4j operations
- Entity/relation management
- Graph reasoning and inference

## Mocking Examples

### Mock External Service

```python
@pytest.fixture
def mock_kafka_publisher():
    publisher = MagicMock()
    publisher.state.value = "CONNECTED"
    publisher.publish = AsyncMock()
    return publisher
```

### Mock ML Model

```python
@pytest.fixture
def mock_yolo_detector():
    detector = MagicMock()
    detector.is_mock = True
    detector.detect = MagicMock(return_value=[mock_detection])
    return detector
```

### Use Mock in Test

```python
def test_with_mock(monkeypatch, mock_publisher):
    import main
    monkeypatch.setattr(main, "_publisher", mock_publisher)
    # Test code here
```

## Coverage Commands

```bash
# Generate HTML coverage report
pytest --cov=. --cov-report=html
open htmlcov/index.html

# Terminal coverage report
pytest --cov=. --cov-report=term-missing

# XML coverage for CI
pytest --cov=. --cov-report=xml
```

## Test Markers

```python
@pytest.mark.unit            # Unit test
@pytest.mark.integration     # Integration test
@pytest.mark.slow            # Slow test
@pytest.mark.requires_auth   # Needs auth setup
@pytest.mark.requires_db     # Needs database
@pytest.mark.skip(reason="") # Skip test
```

Run tests by marker:
```bash
pytest -m unit               # Only unit tests
pytest -m "not slow"         # Exclude slow tests
```

## Debugging Tests

### Show print output

```bash
pytest -s
```

### Set breakpoint in test

```python
def test_something():
    result = function_under_test()
    import pdb; pdb.set_trace()  # Debugger
    assert result == expected
```

### Run with detailed error info

```bash
pytest -vv --tb=long
```

## CI/CD Integration

### GitHub Actions Example

```yaml
- name: Run Tests
  run: |
    cd services/gmcp/data_ingestion
    pytest --cov=. --cov-report=xml

- name: Upload Coverage
  uses: codecov/codecov-action@v3
  with:
    file: ./coverage.xml
```

## Common Issues

### Import Error
```
Add service path to PYTHONPATH or in conftest.py:
sys.path.insert(0, str(Path(__file__).parent.parent))
```

### Authentication Error
```
Tests marked with @pytest.mark.skip(reason="Authentication needs to be mocked")
Implement JWT mocking in conftest.py to enable
```

### Mock Not Applied
```
Ensure mock is set before importing:
def test_example(monkeypatch, mock):
    import main
    monkeypatch.setattr(main, "component", mock)
```

## Best Practices

1. **Test Isolation** - Each test should be independent
2. **Mock External Dependencies** - Don't rely on external services
3. **Clear Test Names** - `test_feature_when_condition_expect_result`
4. **Arrange-Act-Assert** - Structure tests clearly
5. **Fast Tests** - Keep unit tests under 100ms
6. **Coverage Goals** - Unit: ≥80%, Integration: ≥60%

## Quick Reference by Service

| Service | Key Tests | Main Focus |
|---------|-----------|------------|
| data-ingestion | Protocol adapters, normalization, Kafka | Multi-source data flow |
| time-series | Feature extraction, anomaly detection | Statistical analysis |
| vision | YOLO detection, OCR, parsing | Image processing |
| nlp | NER, intent classification, relations | Text understanding |
| topology | Embeddings, link prediction | Graph modeling |
| consistency | Validation, discrepancy detection | Data quality |
| knowledge | Neo4j ops, reasoning, queries | Graph database |

## Useful Resources

- Full guide: `TESTING.md`
- Test summary: `TEST_SUMMARY.md`
- pytest docs: https://docs.pytest.org/
- FastAPI testing: https://fastapi.tiangolo.com/tutorial/testing/
