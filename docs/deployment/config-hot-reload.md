

# Configuration Hot Reload Guide

## Overview

The configuration hot reload system allows Grid AutoPilot services to update their configuration without restarting. This enables:

- **Zero-downtime configuration updates**: Change settings without service interruption
- **Rapid iteration**: Test configuration changes quickly in development
- **Dynamic scaling**: Adjust resource limits and thresholds on the fly
- **Feature toggles**: Enable/disable features without deployments

## Features

- ✅ **File watching**: Automatic detection of configuration file changes
- ✅ **Multiple formats**: Support for YAML and JSON configuration files
- ✅ **Validation**: Validate new configuration before applying changes
- ✅ **Rollback**: Automatically reject invalid configurations
- ✅ **Event notifications**: Subscribe to configuration change events
- ✅ **FastAPI integration**: Drop-in integration for FastAPI services
- ✅ **Manual reload**: Trigger reload via API endpoint
- ✅ **Multiple configs**: Manage multiple configuration files per service

## Quick Start

### Basic Usage

```python
from shared.config import load_config, subscribe_to_changes, start_watching

# Load configuration with hot reload enabled
config = load_config("config.yaml")

# Subscribe to configuration changes
def on_config_change(event):
    print(f"Configuration changed: {event.changed_keys}")
    # Update service state based on new config

subscribe_to_changes(on_config_change)

# Start watching for changes
start_watching()

# Access current configuration
from shared.config import get_config
current_config = get_config("config")
```

### FastAPI Integration

```python
from fastapi import FastAPI
from shared.config.fastapi_integration import create_app_with_hot_reload

# Define configuration validator
def validate_config(config):
    required_fields = ["port", "log_level"]
    return all(field in config for field in required_fields)

# Define reload handler
def on_reload(event):
    print(f"Config reloaded: {event.changed_keys}")
    # Update application state

# Create app with hot reload
app, config_integration, config = create_app_with_hot_reload(
    "config.yaml",
    validator=validate_config,
    on_reload=on_reload,
    title="My Service",
    version="1.0.0"
)

@app.get("/")
def root():
    current_config = config_integration.get_config("service_config")
    return {"port": current_config["port"]}
```

## Configuration File Formats

### YAML Format (Recommended)

```yaml
# config.yaml
service_name: isdp-llm-engine
port: 8000

# Database configuration
database:
  host: localhost
  port: 5432
  name: grid_autopilot
  pool_size: 20

# Logging configuration
logging:
  level: INFO
  format: json
  outputs:
    - console
    - file

# Feature flags
features:
  enable_caching: true
  enable_streaming: true
  max_tokens: 2048

# Resource limits
resources:
  max_concurrent_requests: 100
  timeout_seconds: 30
```

### JSON Format

```json
{
  "service_name": "isdp-llm-engine",
  "port": 8000,
  "database": {
    "host": "localhost",
    "port": 5432
  },
  "logging": {
    "level": "INFO"
  }
}
```

## Advanced Usage

### Configuration Validation

Validators ensure new configuration is valid before applying changes:

```python
from shared.config import ConfigManager, load_config

manager = ConfigManager()
config = manager.load_config("config.yaml")

# Add validator
def validate_config(config):
    # Check required fields
    if "port" not in config:
        return False

    # Validate ranges
    if not (1024 <= config["port"] <= 65535):
        return False

    # Validate types
    if not isinstance(config.get("timeout", 30), int):
        return False

    return True

manager.add_validator("config", validate_config)
```

### Event Handling

React to configuration changes with event handlers:

```python
from shared.config import subscribe_to_changes, ConfigChangeEvent

def handle_config_change(event: ConfigChangeEvent):
    print(f"Configuration file: {event.config_file}")
    print(f"Changed at: {event.timestamp}")
    print(f"Changed keys: {', '.join(event.changed_keys)}")

    # Update specific components based on changed keys
    if "database.host" in event.changed_keys:
        # Reconnect to database
        reconnect_database(event.new_config["database"])

    if "logging.level" in event.changed_keys:
        # Update log level
        import logging
        logging.getLogger().setLevel(event.new_config["logging"]["level"])

    if "features.enable_caching" in event.changed_keys:
        # Toggle caching
        if event.new_config["features"]["enable_caching"]:
            enable_cache()
        else:
            disable_cache()

subscribe_to_changes(handle_config_change)
```

### Managing Multiple Configurations

```python
from shared.config import ConfigManager

manager = ConfigManager()

# Load multiple config files
app_config = manager.load_config("app_config.yaml", "app")
db_config = manager.load_config("database_config.yaml", "database")
cache_config = manager.load_config("cache_config.yaml", "cache")

# Add validators for each
manager.add_validator("app", validate_app_config)
manager.add_validator("database", validate_db_config)
manager.add_validator("cache", validate_cache_config)

# Start watching all configs
manager.start_watching()
```

### Manual Reload Trigger

```python
from shared.config import get_config_manager

manager = get_config_manager()

# Manually reload specific configuration
success = manager.reload_config("app_config")
if success:
    print("Configuration reloaded successfully")
else:
    print("Configuration reload failed (validation error)")
```

## FastAPI Admin Endpoints

When using `FastAPIConfigIntegration`, the following admin endpoints are automatically added:

### POST /api/admin/config/reload

Manually trigger configuration reload.

**Request body** (optional):
```json
{
  "config_name": "service_config"
}
```

**Response**:
```json
{
  "status": "success",
  "message": "Configuration 'service_config' reloaded",
  "config": { ... }
}
```

### GET /api/admin/config/{config_name}

Get current configuration.

**Response**:
```json
{
  "status": "success",
  "config_name": "service_config",
  "config": {
    "port": 8000,
    "log_level": "INFO",
    ...
  }
}
```

### GET /api/admin/config

List all loaded configurations.

**Response**:
```json
{
  "status": "success",
  "configs": ["service_config", "database_config"],
  "watched_files": {
    "service_config": "/path/to/config.yaml",
    "database_config": "/path/to/db_config.yaml"
  },
  "watching": true
}
```

## Best Practices

### 1. Always Validate Configuration

```python
def validate_config(config):
    """Comprehensive configuration validation."""
    errors = []

    # Check required fields
    required = ["port", "service_name", "log_level"]
    for field in required:
        if field not in config:
            errors.append(f"Missing required field: {field}")

    # Validate port range
    if "port" in config:
        port = config["port"]
        if not isinstance(port, int) or not (1024 <= port <= 65535):
            errors.append(f"Invalid port: {port}")

    # Validate log level
    valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
    if "log_level" in config and config["log_level"] not in valid_levels:
        errors.append(f"Invalid log level: {config['log_level']}")

    if errors:
        print(f"Validation errors: {', '.join(errors)}")
        return False

    return True
```

### 2. Handle Changes Gracefully

```python
def handle_config_change(event):
    """Graceful configuration change handling."""
    try:
        # Log change
        logger.info(f"Configuration changed: {', '.join(event.changed_keys)}")

        # Apply changes incrementally
        for key in event.changed_keys:
            if key.startswith("database"):
                # Reconnect database
                reconnect_database(event.new_config["database"])
            elif key.startswith("logging"):
                # Update logging
                update_logging(event.new_config["logging"])
            elif key.startswith("cache"):
                # Reconfigure cache
                reconfigure_cache(event.new_config["cache"])

        logger.info("Configuration applied successfully")

    except Exception as e:
        logger.error(f"Failed to apply configuration changes: {e}", exc_info=True)
        # Consider alerting or rollback
```

### 3. Test Configuration Changes

```bash
# Test configuration changes in non-production first
cp config.yaml config.yaml.backup

# Make changes
vim config.yaml

# Check logs for validation errors
tail -f logs/service.log

# If errors, rollback
cp config.yaml.backup config.yaml
```

### 4. Use Feature Flags for Gradual Rollout

```yaml
# config.yaml
features:
  enable_new_algorithm: false  # Start disabled
  enable_caching: true
  max_batch_size: 32
```

```python
def process_request(request):
    config = get_config("service_config")

    if config["features"]["enable_new_algorithm"]:
        return new_algorithm(request)
    else:
        return legacy_algorithm(request)
```

Enable gradually:
```bash
# Test on single instance first
# Edit config.yaml: enable_new_algorithm: true
# Monitor metrics, then roll out to more instances
```

### 5. Document Configuration Schema

```yaml
# config.yaml - Configuration schema
# Service identification
service_name: string  # Required. Name of the service
port: integer  # Required. Port number (1024-65535)

# Database connection
database:
  host: string  # Required. Database host
  port: integer  # Required. Database port (default: 5432)
  name: string  # Required. Database name
  pool_size: integer  # Optional. Connection pool size (default: 10)

# Logging configuration
logging:
  level: enum  # Required. One of: DEBUG, INFO, WARNING, ERROR, CRITICAL
  format: enum  # Optional. One of: json, text (default: json)

# Feature flags
features:
  enable_caching: boolean  # Optional. Enable response caching (default: true)
  max_tokens: integer  # Optional. Maximum tokens per request (default: 2048)
```

## Troubleshooting

### Configuration Not Reloading

**Problem**: File changes not detected.

**Solutions**:
1. Check if watching is enabled:
   ```python
   manager = get_config_manager()
   print(f"Watching: {manager._watching}")
   ```

2. Verify file is being watched:
   ```python
   print(f"Watched files: {manager._watched_files}")
   ```

3. Check file system events (Linux):
   ```bash
   inotifywait -m /path/to/config.yaml
   ```

4. Try manual reload:
   ```bash
   curl -X POST http://localhost:8000/api/admin/config/reload
   ```

### Validation Failing

**Problem**: Configuration changes rejected.

**Solutions**:
1. Check validation errors in logs:
   ```bash
   grep "Validation failed" logs/service.log
   ```

2. Test validator separately:
   ```python
   import yaml

   with open("config.yaml") as f:
       config = yaml.safe_load(f)

   is_valid = validate_config(config)
   print(f"Valid: {is_valid}")
   ```

3. Temporarily disable validation for debugging:
   ```python
   # Remove validator
   manager._validators.pop("config_name", None)
   ```

### File Permission Issues

**Problem**: "Permission denied" when reading config file.

**Solutions**:
```bash
# Check file permissions
ls -l config.yaml

# Make readable by service user
chmod 644 config.yaml

# Verify service can read
sudo -u service-user cat config.yaml
```

### Multiple Reload Events

**Problem**: Single file change triggers multiple reloads.

**Cause**: Some editors save files multiple times (write, delete, rename).

**Solution**: Built-in debouncing (1 second) handles this automatically. If issues persist:
```python
# Increase debounce time
handler._debounce_seconds = 2.0
```

## Performance Considerations

### File Watching Overhead

- **Minimal CPU impact**: Watchdog uses OS-level file system events (inotify on Linux)
- **Memory per watched file**: ~1KB
- **Typical overhead**: < 0.1% CPU for 100 watched files

### Reload Performance

- **Parsing time**: YAML ~1ms, JSON ~0.5ms per file
- **Validation time**: Depends on validator complexity (typically < 10ms)
- **Total reload time**: Usually < 50ms

### Optimization Tips

1. **Avoid frequent changes**: Batch configuration updates when possible
2. **Keep validators fast**: Avoid expensive operations in validators
3. **Use appropriate file formats**: JSON is faster to parse than YAML
4. **Minimize watched files**: Only watch files that change frequently

## Security Considerations

### File Access Control

```bash
# Restrict config file access
chown root:service-group config.yaml
chmod 640 config.yaml

# Prevent unauthorized modifications
chattr +i config.yaml  # Immutable (root only can modify)
```

### Sensitive Data

```yaml
# DO NOT put secrets in hot-reload configs
# Use environment variables or secret management instead
database:
  host: localhost
  port: 5432
  # ❌ BAD: password: "secretpassword"
  # ✅ GOOD: Read from environment or vault
```

```python
import os

config = get_config("database")
config["password"] = os.environ.get("DB_PASSWORD")
```

### Validation for Security

```python
def validate_config_security(config):
    """Security-focused validation."""

    # Prevent directory traversal
    if "file_path" in config:
        if ".." in config["file_path"]:
            return False

    # Validate URLs
    if "api_endpoint" in config:
        from urllib.parse import urlparse
        parsed = urlparse(config["api_endpoint"])
        if parsed.scheme not in ["http", "https"]:
            return False

    # Prevent command injection
    if "command" in config:
        import shlex
        try:
            shlex.split(config["command"])
        except ValueError:
            return False

    return True
```

## Production Deployment

### Kubernetes ConfigMap Integration

```yaml
# kubernetes/configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: service-config
data:
  config.yaml: |
    service_name: isdp-llm-engine
    port: 8000
    log_level: INFO
```

```yaml
# kubernetes/deployment.yaml
spec:
  template:
    spec:
      containers:
      - name: service
        volumeMounts:
        - name: config
          mountPath: /app/config
      volumes:
      - name: config
        configMap:
          name: service-config
```

Update config without pod restart:
```bash
# Edit ConfigMap
kubectl edit configmap service-config

# Config auto-reloads in pods (may take up to 60s for kubelet sync)
```

### Docker Integration

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Config volume mount point
VOLUME /app/config

CMD ["python", "main.py", "--config", "/app/config/config.yaml"]
```

```bash
# Run with config volume
docker run -v $(pwd)/config:/app/config:ro my-service
```

## Examples

See `shared/config/fastapi_integration.py` for complete FastAPI integration example.

## Dependencies

```
watchdog>=3.0.0  # File system event monitoring
PyYAML>=6.0      # YAML configuration files
```

Install:
```bash
pip install watchdog pyyaml
```

## References

- [Watchdog Documentation](https://python-watchdog.readthedocs.io/)
- [FastAPI Lifespan Events](https://fastapi.tiangolo.com/advanced/events/)
- [12-Factor App: Config](https://12factor.net/config)
