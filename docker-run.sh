#!/bin/bash

# Alternative Docker run script (bypasses docker-compose issues)
# ==============================================================

set -e

echo "=========================================="
echo "🚀 Starting ChefBot with Docker (Direct)"
echo "=========================================="

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "❌ Error: .env file not found"
    exit 1
fi

# Load environment variables
source .env

# Check if images exist, build if not
if ! docker images | grep -q "chefbot-backend"; then
    echo "Building backend image..."
    docker build -f Dockerfile.backend -t chefbot-backend .
fi

if ! docker images | grep -q "chefbot-frontend"; then
    echo "Building frontend image..."
    docker build -f Dockerfile.frontend -t chefbot-frontend .
fi

# Stop existing containers if running
docker stop chefbot-backend chefbot-frontend 2>/dev/null || true
docker rm chefbot-backend chefbot-frontend 2>/dev/null || true

# Create network if it doesn't exist
docker network create chefbot-network 2>/dev/null || true

# Start backend
echo "Starting backend..."
docker run -d \
  --name chefbot-backend \
  --network chefbot-network \
  -p 8001:8001 \
  --env-file .env \
  -e API_HOST=0.0.0.0 \
  -e API_PORT=8001 \
  -v "$(pwd)/data_processing:/app/data_processing" \
  --restart unless-stopped \
  chefbot-backend

# Wait for backend to be ready
echo "Waiting for backend to start..."
sleep 10

# Check backend health
for i in {1..30}; do
    if docker exec chefbot-backend python -c "import requests; requests.get('http://localhost:8001/health')" 2>/dev/null; then
        echo "✅ Backend is healthy"
        break
    fi
    echo "Waiting for backend... ($i/30)"
    sleep 2
done

# Start frontend
echo "Starting frontend..."
docker run -d \
  --name chefbot-frontend \
  --network chefbot-network \
  -p 8501:8501 \
  -e BACKEND_URL=http://chefbot-backend:8001 \
  --restart unless-stopped \
  chefbot-frontend

echo ""
echo "=========================================="
echo "✅ ChefBot is running!"
echo "=========================================="
echo ""
echo "📱 Frontend: http://localhost:8501"
echo "🔧 Backend API: http://localhost:8001"
echo "📖 API Docs: http://localhost:8001/docs"
echo ""
echo "View logs:"
echo "  Backend:  docker logs -f chefbot-backend"
echo "  Frontend: docker logs -f chefbot-frontend"
echo ""
echo "Stop services:"
echo "  docker stop chefbot-backend chefbot-frontend"
echo ""

