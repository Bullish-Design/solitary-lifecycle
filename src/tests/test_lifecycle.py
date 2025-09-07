#!/usr/bin/env uv run
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "docker>=7.0.0",
#     "pydantic>=2.0.0",
#     "rich>=13.0.0",
# ]
# ///
# test_lifecycle.py
"""Test script for solitary-lifecycle library functionality."""

from __future__ import annotations

import time
from pathlib import Path

from rich.console import Console
from rich.table import Table

from solitary_lifecycle import (
    ContainerConfig,
    ContainerManager,
    ContainerNotFoundError,
    ContainerOperationError,
    ContainerState,
    TimeoutError,
)

console = Console()


def test_container_lifecycle() -> None:
    """Test complete container lifecycle operations."""

    config = ContainerConfig(
        name="my-dev-container",
        compose_file=Path("docker-compose.yml"),
        working_dir=Path("."),
        health_check_timeout=60,
        health_check_interval=2,
    )

    console.print("[bold blue]Testing solitary-lifecycle library[/]")
    console.print(f"Container: {config.name}")
    console.print()

    with ContainerManager(config=config) as manager:
        # Test 1: Initial status check
        console.print("[bold]Test 1: Initial status check[/]")
        status = manager.get_status()
        console.print(f"State: {status.state}")
        console.print(f"Healthy: {status.is_healthy}")
        console.print(f"Check duration: {status.check_duration:.2f}s")
        console.print()

        # Test 2: Ensure running (will create if missing)
        console.print("[bold]Test 2: Ensure container running[/]")
        try:
            final_status = manager.ensure_running()
            console.print(f"✅ Container ready: {final_status.is_ready}")

            if final_status.container_info:
                info = final_status.container_info
                table = Table(title="Container Information")
                table.add_column("Property", style="cyan")
                table.add_column("Value")
                table.add_row("Name", info.name)
                table.add_row("Image", info.image)
                table.add_row("State", str(info.state))
                table.add_row("Created", info.created_at.strftime("%Y-%m-%d %H:%M:%S"))
                if info.started_at:
                    table.add_row("Started", info.started_at.strftime("%Y-%m-%d %H:%M:%S"))
                console.print(table)

        except (ContainerNotFoundError, ContainerOperationError, TimeoutError) as e:
            console.print(f"❌ Error: {e}")
            return
        console.print()

        # Test 3: Status check on running container
        console.print("[bold]Test 3: Status check (running)[/]")
        status = manager.get_status()
        console.print(f"State: {status.state}")
        console.print(f"Healthy: {status.is_healthy}")
        console.print(f"Ready: {status.is_ready}")
        console.print()

        # Test 4: Restart container
        console.print("[bold]Test 4: Restart container[/]")
        try:
            restart_status = manager.restart()
            console.print(f"✅ Restart successful: {restart_status.is_ready}")
        except (ContainerOperationError, TimeoutError) as e:
            console.print(f"❌ Restart failed: {e}")
        console.print()

        # Test 5: Stop container
        console.print("[bold]Test 5: Stop container[/]")
        try:
            stopped = manager.stop()
            console.print(f"✅ Stop successful: {stopped}")

            # Check status after stop
            status = manager.get_status()
            console.print(f"State after stop: {status.state}")
        except ContainerOperationError as e:
            console.print(f"❌ Stop failed: {e}")
        console.print()

        # Test 6: Start existing container
        console.print("[bold]Test 6: Start existing container[/]")
        try:
            start_status = manager.start()
            console.print(f"✅ Start successful: {start_status.is_ready}")
        except (ContainerNotFoundError, ContainerOperationError, TimeoutError) as e:
            console.print(f"❌ Start failed: {e}")
        console.print()

        # Test 7: Clean removal
        console.print("[bold]Test 7: Remove container[/]")
        try:
            removed = manager.remove()
            console.print(f"✅ Remove successful: {removed}")

            # Final status check
            status = manager.get_status()
            console.print(f"Final state: {status.state}")
        except ContainerOperationError as e:
            console.print(f"❌ Remove failed: {e}")

    console.print("[bold green]All tests completed![/]")


def test_error_handling() -> None:
    """Test error handling with invalid configuration."""

    console.print("[bold blue]Testing error handling[/]")

    # Test with non-existent container
    config = ContainerConfig(
        name="non-existent-container",
        health_check_timeout=5,
    )

    with ContainerManager(config=config) as manager:
        # Test starting non-existent container without compose file
        try:
            manager.start()
            console.print("❌ Expected ContainerNotFoundError")
        except ContainerNotFoundError:
            console.print("✅ Correctly caught ContainerNotFoundError")
        except Exception as e:
            console.print(f"❌ Unexpected error: {e}")

    console.print()


if __name__ == "__main__":
    try:
        test_container_lifecycle()
        test_error_handling()
    except KeyboardInterrupt:
        console.print("\n[yellow]Tests interrupted by user[/]")
    except Exception as e:
        console.print(f"\n[red]Unexpected error: {e}[/]")

