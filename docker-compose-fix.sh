#!/bin/bash

# Fix for docker-compose connection issues
# ========================================

set -e

echo "Fixing Docker Compose connection..."

# Unset any problematic DOCKER_HOST that might cause issues
unset DOCKER_HOST

# Use default Docker socket
export DOCKER_HOST=unix:///var/run/docker.sock

# Check if Docker is running
if ! docker ps > /dev/null 2>&1; then
    echo "❌ Error: Docker daemon is not running"
    echo "   Please start Docker: sudo systemctl start docker"
    exit 1
fi

# Check if user has permission to access Docker socket
if [ ! -w /var/run/docker.sock ]; then
    echo "⚠️  Warning: You may need sudo to access Docker socket"
    echo "   Trying with current user permissions..."
fi

# Validate docker-compose.yml
echo "Validating docker-compose.yml..."
docker-compose config > /dev/null 2>&1 || {
    echo "❌ Error: docker-compose.yml is invalid"
    docker-compose config
    exit 1
}

echo "✅ docker-compose.yml is valid"

# Build and start
echo ""
echo "Building images..."
docker-compose build

echo ""
echo "Starting services..."
docker-compose up -d

echo ""
echo "✅ Services started!"
echo ""
echo "View logs: docker-compose logs -f"
echo "Check status: docker-compose ps"

