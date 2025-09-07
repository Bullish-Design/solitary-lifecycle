# src/solitary_lifecycle/__init__.py
"""
Solitary Lifecycle - Docker container lifecycle management library.

This library provides a clean, Pythonic interface for managing Docker container
lifecycles in development environments. It handles starting, stopping, status
checking, and health monitoring of containers.
"""
from __future__ import annotations

from .exceptions import (
    ContainerConnectionError,
    ContainerNotFoundError,
    ContainerOperationError,
    LifecycleError,
    TimeoutError,
)
from .manager import ContainerManager
from .models import ContainerConfig, ContainerInfo, ContainerStatus
from .types import ContainerState

__version__ = "0.1.0"
__all__ = [
    # Main interface
    "ContainerManager",
    # Models
    "ContainerConfig",
    "ContainerInfo", 
    "ContainerStatus",
    # Types
    "ContainerState",
    # Exceptions
    "LifecycleError",
    "ContainerNotFoundError",
    "ContainerConnectionError",
    "ContainerOperationError",
    "TimeoutError",
]