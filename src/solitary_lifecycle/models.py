# src/solitary_lifecycle/models.py
"""Pydantic models for solitary-lifecycle."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator

from .types import ContainerState, HealthCheckStrategy


class ContainerConfig(BaseModel):
    """Configuration for container management operations."""
    
    name: str = Field(..., description="Container name or ID")
    compose_file: Path = Field(default=Path("docker-compose.yml"), description="Path to docker-compose file")
    compose_service: str = Field(default="dev", description="Service name in docker-compose")
    working_dir: Path = Field(default=Path("."), description="Working directory for compose operations")
    health_check_timeout: int = Field(default=30, ge=1, le=300, description="Health check timeout in seconds")
    health_check_interval: int = Field(default=2, ge=1, le=10, description="Health check interval in seconds")
    health_check_strategy: HealthCheckStrategy = Field(default="basic", description="Health check strategy")
    docker_socket: str = Field(default="unix://var/run/docker.sock", description="Docker daemon socket")
    
    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Container name cannot be empty")
        return v.strip()
    
    @field_validator("compose_file")
    @classmethod
    def validate_compose_file(cls, v: Path) -> Path:
        if not v.suffix.lower() in {".yml", ".yaml"}:
            raise ValueError("Compose file must have .yml or .yaml extension")
        return v


class ContainerInfo(BaseModel):
    """Information about a Docker container."""
    
    id: str = Field(..., description="Container ID")
    name: str = Field(..., description="Container name") 
    image: str = Field(..., description="Container image")
    state: ContainerState = Field(..., description="Current container state")
    status: str = Field(..., description="Detailed status message")
    created_at: datetime = Field(..., description="Container creation timestamp")
    started_at: datetime | None = Field(default=None, description="Container start timestamp")
    ports: dict[str, Any] = Field(default_factory=dict, description="Port mappings")
    labels: dict[str, str] = Field(default_factory=dict, description="Container labels")
    
    @property
    def is_running(self) -> bool:
        """True if container is in running state."""
        return self.state == ContainerState.RUNNING
    
    @property
    def is_stopped(self) -> bool:
        """True if container is stopped (exited or created)."""
        return self.state in {ContainerState.EXITED, ContainerState.CREATED}
    
    @property
    def needs_restart(self) -> bool:
        """True if container needs to be restarted."""
        return self.state in {ContainerState.EXITED, ContainerState.DEAD, ContainerState.ERROR}


class ContainerStatus(BaseModel):
    """Result of container status check operation."""
    
    container_name: str = Field(..., description="Container name checked")
    state: ContainerState = Field(..., description="Current container state")
    is_healthy: bool = Field(default=False, description="Whether container is healthy and responsive")
    check_duration: float = Field(default=0.0, ge=0, description="Time taken for status check in seconds")
    error_message: str | None = Field(default=None, description="Error message if check failed")
    container_info: ContainerInfo | None = Field(default=None, description="Detailed container information")
    
    @property
    def is_available(self) -> bool:
        """True if container exists and can be accessed."""
        return self.state != ContainerState.MISSING and self.error_message is None
    
    @property
    def is_ready(self) -> bool:
        """True if container is running and healthy."""
        return self.state == ContainerState.RUNNING and self.is_healthy