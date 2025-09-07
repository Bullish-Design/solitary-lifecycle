# Solitary Lifecycle Testing

Test environment for the `solitary-lifecycle` library.

## Quick Start

1. **Install dependencies:**
   ```bash
   pip install -r requirements-dev.txt
   ```

2. **Install the library in development mode:**
   ```bash
   pip install -e .
   ```

3. **Run the test script:**
   ```bash
   python test_lifecycle.py
   ```

## Test Components

- **Dockerfile**: NixOS-based container with Python3 and health checks
- **docker-compose.yml**: Service definition for testing
- **test_lifecycle.py**: Comprehensive functionality tests

## Manual Testing

Test individual operations:

```python
from solitary_lifecycle import ContainerConfig, ContainerManager
from pathlib import Path

config = ContainerConfig(
    name="my-dev-container",
    compose_file=Path("docker-compose.yml")
)

with ContainerManager(config=config) as manager:
    # Check status
    status = manager.get_status()
    print(f"State: {status.state}")
    
    # Start container
    manager.ensure_running()
    
    # Stop when done
    manager.stop()
```

## Requirements

- Docker and docker-compose installed
- Python 3.11+
- Dependencies from requirements-dev.txt