#!/usr/bin/env bash
# setup_test.sh
set -e

echo ""
echo "Setting up solitary-lifecycle test environment..."
echo ""

# Install dependencies with uv
echo ""
echo "Installing dependencies with uv..."
uv sync

# Install library in development mode  
echo ""
echo "Installing library..."
uv pip install -e .

# Verify Docker is running
echo ""
echo "Checking Docker..."
if ! docker info >/dev/null 2>&1; then
    echo "Error: Docker is not running"
    exit 1
fi

# Clean up any existing container
echo ""
echo "Cleaning up existing containers..."
docker-compose down >/dev/null 2>&1 || true
docker rm -f my-dev-container >/dev/null 2>&1 || true
echo ""
echo "Setup complete! Run 'uv run python test_lifecycle.py' to test."
