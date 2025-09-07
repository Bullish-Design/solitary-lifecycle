# src/solitary_lifecycle/types.py
"""Type definitions for solitary-lifecycle."""
from __future__ import annotations

from enum import Enum
from typing import Literal


class ContainerState(str, Enum):
    """Container state enumeration."""
    
    RUNNING = "running"
    EXITED = "exited"
    CREATED = "created"
    RESTARTING = "restarting"
    PAUSED = "paused"
    DEAD = "dead"
    MISSING = "missing"
    ERROR = "error"


# Type aliases
ComposeAction = Literal["up", "down", "build", "stop", "restart"]
HealthCheckStrategy = Literal["basic", "advanced", "custom"]