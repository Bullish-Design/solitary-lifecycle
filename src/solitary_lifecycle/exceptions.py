# src/solitary_lifecycle/exceptions.py
"""Custom exceptions for solitary-lifecycle."""
from __future__ import annotations


class LifecycleError(Exception):
    """Base exception for all lifecycle operations."""
    
    def __init__(self, message: str, container_name: str | None = None) -> None:
        super().__init__(message)
        self.container_name = container_name


class ContainerNotFoundError(LifecycleError):
    """Raised when a container cannot be found."""
    
    def __init__(self, container_name: str) -> None:
        super().__init__(f"Container '{container_name}' not found", container_name)


class ContainerConnectionError(LifecycleError):
    """Raised when connection to Docker daemon fails."""
    
    def __init__(self, message: str, container_name: str | None = None) -> None:
        super().__init__(f"Docker connection error: {message}", container_name)


class ContainerOperationError(LifecycleError):
    """Raised when a container operation fails."""
    
    def __init__(self, operation: str, container_name: str, reason: str) -> None:
        message = f"Failed to {operation} container '{container_name}': {reason}"
        super().__init__(message, container_name)
        self.operation = operation
        self.reason = reason


class TimeoutError(LifecycleError):
    """Raised when an operation times out."""
    
    def __init__(self, operation: str, timeout: int, container_name: str | None = None) -> None:
        message = f"Operation '{operation}' timed out after {timeout} seconds"
        super().__init__(message, container_name)
        self.operation = operation
        self.timeout = timeout