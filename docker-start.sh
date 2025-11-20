#!/bin/bash

# ChefBot Docker Startup Script
# ==============================

set -e

echo "=========================================="
echo "🚀 Starting ChefBot with Docker"
echo "=========================================="

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚠️  Warning: .env file not found!"
    echo "   Creating .env file from template..."
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo "   Please edit .env and add your GROQ_API_KEY"
        exit 1
    else
        echo "   Please create .env file with:"
        echo "   GROQ_API_KEY=your_api_key_here"
        exit 1
    fi
fi

# Check if GROQ_API_KEY is set
if ! grep -q "GROQ_API_KEY=" .env || grep -q "GROQ_API_KEY=$" .env || grep -q "GROQ_API_KEY=your" .env; then
    echo "⚠️  Warning: GROQ_API_KEY not set in .env file!"
    echo "   Please edit .env and add your GROQ_API_KEY"
    exit 1
fi

# Check if data files exist
if [ ! -f "data_processing/milvus_recipes.db" ]; then
    echo "⚠️  Warning: Milvus database not found!"
    echo "   Expected: data_processing/milvus_recipes.db"
    echo "   Please run the data processing pipeline first"
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Build and start services
echo ""
echo "Building Docker images..."
docker-compose build

echo ""
echo "Starting services..."
docker-compose up -d

echo ""
echo "Waiting for services to be healthy..."
sleep 5

# Check service status
echo ""
echo "Service Status:"
docker-compose ps

echo ""
echo "=========================================="
echo "✅ ChefBot is starting!"
echo "=========================================="
echo ""
echo "📱 Frontend: http://localhost:8501"
echo "🔧 Backend API: http://localhost:8001"
echo "📖 API Docs: http://localhost:8001/docs"
echo ""
echo "View logs: docker-compose logs -f"
echo "Stop services: docker-compose down"
echo ""

