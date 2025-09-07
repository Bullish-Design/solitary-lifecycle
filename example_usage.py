# example_usage.py
"""Example usage of solitary-lifecycle library."""
from __future__ import annotations

from pathlib import Path

from solitary_lifecycle import ContainerConfig, ContainerManager, ContainerNotFoundError


def main() -> None:
    """Demonstrate basic container lifecycle operations."""
    
    # Create configuration
    config = ContainerConfig(
        name="my-dev-container",
        compose_file=Path("docker-compose.yml"),
        working_dir=Path("."),
        health_check_timeout=60,
    )
    
    # Use context manager for proper resource handling
    with ContainerManager(config=config) as manager:
        
        # Check current status
        status = manager.get_status()
        print(f"Container status: {status.state}")
        
        try:
            # Ensure container is running (will create if missing)
            final_status = manager.ensure_running()
            print(f"Container is ready: {final_status.is_ready}")
            
            # Container operations
            if final_status.is_ready:
                print("Container is running and healthy!")
                
                # Example: restart container
                # manager.restart()
                
                # Example: stop container when done
                # manager.stop()
                
        except ContainerNotFoundError:
            print("Container not found and no compose file available")
        except Exception as e:
            print(f"Error managing container: {e}")


if __name__ == "__main__":
    main()