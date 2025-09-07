# src/solitary_lifecycle/manager.py
"""Container lifecycle manager implementation."""

from __future__ import annotations

import subprocess
import time
from contextlib import contextmanager
from datetime import datetime
from typing import Iterator

import docker
from docker.errors import APIError, DockerException, ImageNotFound, NotFound
from rich.console import Console

from .exceptions import (
    ContainerConnectionError,
    ContainerNotFoundError,
    ContainerOperationError,
    TimeoutError,
)
from .models import ContainerConfig, ContainerInfo, ContainerStatus
from .types import ContainerState


class ContainerManager:
    """Manages Docker container lifecycle operations."""

    def __init__(self, config: ContainerConfig) -> None:
        self.config = config
        self._client: docker.DockerClient | None = None
        self._console: Console | None = None

    @property
    def console(self) -> Console:
        """Lazy initialize console to avoid deepcopy issues."""
        if self._console is None:
            self._console = Console()
        return self._console

    def __enter__(self) -> ContainerManager:
        """Context manager entry."""
        self._connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit with cleanup."""
        self.close()

    @contextmanager
    def _docker_client(self) -> Iterator[docker.DockerClient]:
        """Context manager for Docker client connections."""
        client = None
        try:
            client = docker.DockerClient(base_url=self.config.docker_socket)
            yield client
        except DockerException as e:
            raise ContainerConnectionError(f"Failed to connect to Docker daemon: {e}")
        finally:
            if client:
                client.close()

    def _connect(self) -> None:
        """Establish Docker client connection."""
        if self._client is None:
            try:
                self._client = docker.DockerClient(base_url=self.config.docker_socket)
                # Test connection with a simple ping
                self._client.ping()
            except DockerException as e:
                raise ContainerConnectionError(f"Failed to connect to Docker daemon: {e}")

    def close(self) -> None:
        """Close Docker client connection."""
        if self._client:
            self._client.close()
            self._client = None

    def get_status(self) -> ContainerStatus:
        """Get comprehensive container status information."""
        start_time = time.time()

        try:
            with self._docker_client() as client:
                try:
                    container = client.containers.get(self.config.name)
                    container_info = self._build_container_info(container)
                    state = ContainerState(container.status)

                    # Perform health check if container is running
                    is_healthy = False
                    if state == ContainerState.RUNNING:
                        is_healthy = self._check_health(container)

                    return ContainerStatus(
                        container_name=self.config.name,
                        state=state,
                        is_healthy=is_healthy,
                        check_duration=time.time() - start_time,
                        container_info=container_info,
                    )

                except NotFound:
                    return ContainerStatus(
                        container_name=self.config.name,
                        state=ContainerState.MISSING,
                        check_duration=time.time() - start_time,
                    )

        except DockerException as e:
            return ContainerStatus(
                container_name=self.config.name,
                state=ContainerState.ERROR,
                check_duration=time.time() - start_time,
                error_message=str(e),
            )

    def ensure_running(self) -> ContainerStatus:
        """Ensure container is running, starting it if necessary."""
        status = self.get_status()

        if status.is_ready:
            self.console.print(f"Container '{self.config.name}' is already running and healthy")
            return status

        if status.state == ContainerState.MISSING:
            return self._create_and_start()
        elif status.state in {ContainerState.EXITED, ContainerState.CREATED}:
            return self._start_existing()
        elif status.state == ContainerState.RUNNING and not status.is_healthy:
            # Container is running but unhealthy, wait for it to become ready
            return self.wait_for_ready()
        else:
            raise ContainerOperationError(
                "start",
                self.config.name,
                f"Container in unexpected state: {status.state}",
            )

    def start(self) -> ContainerStatus:
        """Start an existing container."""
        status = self.get_status()

        if status.state == ContainerState.MISSING:
            raise ContainerNotFoundError(self.config.name)
        elif status.state == ContainerState.RUNNING:
            return status

        return self._start_existing()

    def stop(self) -> bool:
        """Stop the container."""
        try:
            with self._docker_client() as client:
                try:
                    container = client.containers.get(self.config.name)
                    if container.status == "running":
                        self.console.print(f"Stopping container '{self.config.name}'...")
                        container.stop(timeout=10)
                        self.console.print("Container stopped")
                    return True
                except NotFound:
                    self.console.print(f"Container '{self.config.name}' not found")
                    return True
        except DockerException as e:
            raise ContainerOperationError("stop", self.config.name, str(e))

    def remove(self, force: bool = True) -> bool:
        """Remove the container."""
        try:
            with self._docker_client() as client:
                try:
                    container = client.containers.get(self.config.name)
                    self.console.print(f"Removing container '{self.config.name}'...")
                    container.remove(force=force)
                    self.console.print("Container removed")
                    return True
                except NotFound:
                    self.console.print(f"Container '{self.config.name}' not found")
                    return True
        except DockerException as e:
            raise ContainerOperationError("remove", self.config.name, str(e))

    def restart(self) -> ContainerStatus:
        """Restart the container."""
        try:
            with self._docker_client() as client:
                try:
                    container = client.containers.get(self.config.name)
                    self.console.print(f"Restarting container '{self.config.name}'...")
                    container.restart(timeout=10)
                    return self.wait_for_ready()
                except NotFound:
                    raise ContainerNotFoundError(self.config.name)
        except DockerException as e:
            raise ContainerOperationError("restart", self.config.name, str(e))

    def wait_for_ready(self) -> ContainerStatus:
        """Wait for container to become ready and healthy."""
        self.console.print(
            f"Waiting for container '{self.config.name}' to become ready "
            f"(timeout: {self.config.health_check_timeout}s)..."
        )

        start_time = time.time()
        timeout = self.config.health_check_timeout
        interval = self.config.health_check_interval

        while time.time() - start_time < timeout:
            status = self.get_status()

            if status.is_ready:
                self.console.print("Container is ready")
                return status
            elif status.state == ContainerState.ERROR:
                raise ContainerOperationError(
                    "wait_for_ready",
                    self.config.name,
                    f"Container in error state: {status.error_message}",
                )

            time.sleep(interval)

        # Final status check to return current state
        final_status = self.get_status()
        raise TimeoutError("wait_for_ready", timeout, self.config.name)

    def _start_existing(self) -> ContainerStatus:
        """Start an existing container."""
        try:
            with self._docker_client() as client:
                container = client.containers.get(self.config.name)
                self.console.print(f"Starting container '{self.config.name}'...")
                container.start()
                return self.wait_for_ready()
        except NotFound:
            raise ContainerNotFoundError(self.config.name)
        except DockerException as e:
            raise ContainerOperationError("start", self.config.name, str(e))

    def _create_and_start(self) -> ContainerStatus:
        """Create and start container using docker-compose."""
        compose_file = self.config.working_dir / self.config.compose_file

        if not compose_file.exists():
            raise ContainerOperationError(
                "create",
                self.config.name,
                f"Docker compose file not found: {compose_file}",
            )

        self.console.print("Creating and starting container with docker-compose...")

        try:
            # Use docker-compose to build and start
            result = subprocess.run(
                ["docker-compose", "-f", str(compose_file), "up", "-d", "--build"],
                cwd=self.config.working_dir,
                capture_output=True,
                text=True,
                check=True,
            )

            self.console.print("Container created and started")
            return self.wait_for_ready()

        except subprocess.CalledProcessError as e:
            raise ContainerOperationError(
                "create",
                self.config.name,
                f"docker-compose failed: {e.stderr}",
            )
        except FileNotFoundError:
            raise ContainerOperationError(
                "create",
                self.config.name,
                "docker-compose command not found",
            )

    def _check_health(self, container) -> bool:
        """Check if container is healthy using basic strategy."""
        try:
            # Try to execute a simple command to test responsiveness
            result = container.exec_run(
                ["python3", "-c", "print('health_check')"],
                stdout=True,
                stderr=False,
            )
            return result.exit_code == 0 and b"health_check" in result.output
        except Exception:
            return False

    def _build_container_info(self, container) -> ContainerInfo:
        """Build ContainerInfo from Docker container object."""
        attrs = container.attrs
        config = attrs.get("Config", {})
        state = attrs.get("State", {})

        created_at = datetime.fromisoformat(attrs["Created"].replace("Z", "+00:00"))
        started_at = None
        if state.get("StartedAt") and state["StartedAt"] != "0001-01-01T00:00:00Z":
            started_at = datetime.fromisoformat(state["StartedAt"].replace("Z", "+00:00"))

        return ContainerInfo(
            id=container.id,
            name=attrs["Name"].lstrip("/"),
            image=config.get("Image", ""),
            state=ContainerState(container.status),
            status=state.get("Status", ""),
            created_at=created_at,
            started_at=started_at,
            ports=attrs.get("NetworkSettings", {}).get("Ports", {}),
            labels=config.get("Labels", {}) or {},
        )
