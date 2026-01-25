# GMCP Services Testing Guide

## Overview

This document describes the testing strategy and setup for GMCP (Grid Multi-modal Cognition Platform) services.

## Test Structure

Each GMCP service has a dedicated `tests/` directory with the following structure:

```
service-name/
├── tests/
│   ├── __init__.py          # Test package marker
│   ├── conftest.py          # Pytest fixtures and test configuration
│   ├── test_main.py         # Tests for API endpoints and health checks
│   └── test_core.py         # Tests for core business logic
```

## Services Covered

1. **data-ingestion** - Multi-source data ingestion (SCADA, PMU, CDC)
2. **time-series** - Time series analysis and anomaly detection
3. **vision** - Symbol detection and OCR for electrical diagrams
4. **nlp** - Named entity recognition and intent classification
5. **topology** - Graph neural network topology modeling
6. **consistency** - Graph-diagram consistency validation
7. **knowledge** - Knowledge graph construction and reasoning
8. **digital-twin** - Digital twin visualization (already has tests)

## Running Tests

### Run All Tests for a Service

```bash
cd services/gmcp/data-ingestion
pytest
```

### Run Specific Test File

```bash
pytest tests/test_main.py
```

### Run Specific Test Class or Function

```bash
pytest tests/test_main.py::TestHealthEndpoints
pytest tests/test_main.py::TestHealthEndpoints::test_health_check
```

### Run with Coverage

```bash
pytest --cov=. --cov-report=html
```

### Run Only Unit Tests

```bash
pytest -m unit
```

### Run Tests in Parallel

```bash
pytest -n auto  # Requires pytest-xdist
```

## Test Categories

### 1. Health Check Tests (`test_main.py`)

Test Kubernetes health probes:
- `/health` - Detailed health status
- `/health/live` - Liveness probe
- `/health/ready` - Readiness probe

**Example:**
```python
def test_health_check(self, client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ["healthy", "degraded"]
```

### 2. API Endpoint Tests (`test_main.py`)

Test service-specific API endpoints with mocked authentication.

**Example:**
```python
@pytest.mark.skip(reason="Authentication needs to be mocked")
def test_analyze_time_series(self, client, sample_request_data):
    response = client.post("/api/v1/analyze", json=sample_request_data)
    assert response.status_code == 200
```

### 3. Core Business Logic Tests (`test_core.py`)

Test core algorithms and data processing without HTTP layer.

**Service-Specific Examples:**

#### Data Ingestion
- Protocol adapter connection (IEC104, IEC61850, CDC)
- Data normalization
- Quality checking
- Kafka publishing

#### Time-Series
- Statistical feature extraction
- Anomaly detection (z-score, isolation forest)
- Data preprocessing

#### Vision
- YOLO symbol detection
- OCR text recognition
- Diagram parsing and label matching

#### NLP
- Named entity recognition
- Relation extraction
- Intent classification

#### Topology
- Graph embedding generation
- Link prediction
- Change detection

#### Consistency
- Graph-diagram validation
- Discrepancy detection
- Label similarity computation

#### Knowledge
- Neo4j client operations
- Graph construction
- Reasoning and inference

## Fixtures and Mocking

### Common Fixtures (`conftest.py`)

Each service provides:

1. **Environment Setup**
```python
@pytest.fixture(scope="session", autouse=True)
def setup_test_env():
    os.environ["DEBUG"] = "true"
    os.environ["JWT_SECRET_KEY"] = "test-secret-key"
```

2. **Test Client**
```python
@pytest.fixture
def client():
    from main import app
    return TestClient(app)
```

3. **Mock Data**
```python
@pytest.fixture
def sample_time_series():
    return [10.0, 12.0, 11.5, 13.0, 150.0, 12.5]
```

4. **Mock External Dependencies**
```python
@pytest.fixture
def mock_kafka_publisher():
    publisher = MagicMock()
    publisher.state = MagicMock()
    return publisher
```

## Mocking Strategy

### External Services

Mock all external dependencies:
- **Databases**: PostgreSQL, Neo4j, Redis, Milvus
- **Message Queues**: Kafka
- **ML Models**: YOLO, NER, Intent classifiers
- **Authentication**: JWT tokens

### Example Mock

```python
@pytest.fixture
def mock_yolo_detector():
    from yolo_detector import Detection, BBox

    detector = MagicMock()
    detector.is_mock = True
    mock_detection = Detection(
        class_name="transformer",
        confidence=0.95,
        bbox=BBox(x1=100, y1=100, x2=200, y2=200)
    )
    detector.detect = MagicMock(return_value=[mock_detection])
    return detector
```

## Test Markers

Use pytest markers to categorize tests:

```python
@pytest.mark.unit
def test_statistical_features():
    pass

@pytest.mark.integration
def test_kafka_integration():
    pass

@pytest.mark.slow
def test_model_training():
    pass

@pytest.mark.requires_auth
def test_protected_endpoint():
    pass
```

## Coverage Goals

| Test Type | Target Coverage |
|-----------|----------------|
| Unit Tests | ≥ 80% |
| Integration Tests | ≥ 60% |
| E2E Tests | Critical paths 100% |

## CI/CD Integration

Tests run automatically in CI pipeline:

```yaml
# .github/workflows/test.yml
- name: Run Tests
  run: |
    pytest --cov=. --cov-report=xml

- name: Upload Coverage
  uses: codecov/codecov-action@v3
```

## Common Patterns

### Testing FastAPI Endpoints

```python
def test_endpoint(client):
    response = client.post("/api/v1/analyze", json={"data": [1, 2, 3]})
    assert response.status_code == 200
    data = response.json()
    assert "result" in data
```

### Testing Async Functions

```python
@pytest.mark.asyncio
async def test_async_function(mock_publisher):
    await mock_publisher.start()
    mock_publisher.start.assert_called_once()
```

### Testing Error Handling

```python
def test_invalid_input(client):
    response = client.post("/api/v1/detect", files={"file": ("test.txt", b"text")})
    assert response.status_code == 400
```

## Troubleshooting

### Import Errors

If you get import errors, ensure the service path is added:

```python
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parents[4] / "shared"))
```

### Authentication Errors

Many tests are skipped pending proper auth mocking:

```python
@pytest.mark.skip(reason="Authentication needs to be mocked")
def test_protected_endpoint(client):
    pass
```

To enable, implement JWT token mocking in `conftest.py`.

### Mock Not Working

Ensure mocks are applied before importing the module:

```python
def test_with_mock(monkeypatch, mock_component):
    import main
    monkeypatch.setattr(main, "_component", mock_component)
    # Now test
```

## Next Steps

1. **Enable Authentication Tests**: Implement proper JWT mocking
2. **Add Integration Tests**: Test service-to-service communication
3. **Performance Tests**: Add load and stress testing
4. **E2E Tests**: Test complete user workflows
5. **Contract Tests**: Add API contract validation

## Resources

- [pytest documentation](https://docs.pytest.org/)
- [FastAPI testing guide](https://fastapi.tiangolo.com/tutorial/testing/)
- [pytest-asyncio](https://pytest-asyncio.readthedocs.io/)
- [pytest-cov](https://pytest-cov.readthedocs.io/)
