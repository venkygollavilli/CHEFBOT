# ChefBot Docker Setup Guide

This guide explains how to run ChefBot using Docker and Docker Compose.

## Prerequisites

- Docker Engine 20.10+
- Docker Compose 2.0+
- Groq API Key

## Quick Start

### 1. Set Up Environment Variables

Create a `.env` file in the project root (if not already created):

```bash
GROQ_API_KEY=your_groq_api_key_here
```

### 2. Build and Run with Docker Compose

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### 3. Access the Application

- **Frontend**: http://localhost:8501
- **Backend API**: http://localhost:8001
- **API Documentation**: http://localhost:8001/docs

## Docker Services

### Backend Service
- **Port**: 8001
- **Health Check**: http://localhost:8001/health
- **Container**: `chefbot-backend`

### Frontend Service
- **Port**: 8501
- **Health Check**: http://localhost:8501/_stcore/health
- **Container**: `chefbot-frontend`
- **Depends on**: Backend service

## Docker Commands

### Build Images

```bash
# Build all services
docker-compose build

# Build specific service
docker-compose build backend
docker-compose build frontend
```

### Run Services

```bash
# Start in detached mode
docker-compose up -d

# Start with logs
docker-compose up

# Start specific service
docker-compose up backend
```

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f frontend
```

### Stop Services

```bash
# Stop services
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

### Restart Services

```bash
# Restart all
docker-compose restart

# Restart specific service
docker-compose restart backend
```

## Data Persistence

The `data_processing` directory is mounted as a volume to persist:
- Milvus database (`milvus_recipes.db`)
- Recipe chunks (`recipe_chunks.json`)
- Embeddings (`chunk_embeddings.json`)

This ensures data persists across container restarts.

## Environment Variables

### Backend Environment Variables

Set in `.env` file or docker-compose.yml:

- `GROQ_API_KEY` (required): Your Groq API key
- `API_HOST`: Backend host (default: 0.0.0.0)
- `API_PORT`: Backend port (default: 8001)

### Frontend Environment Variables

- `BACKEND_URL`: Backend API URL (default: http://backend:8001)

## Troubleshooting

### Backend Not Starting

1. Check logs:
   ```bash
   docker-compose logs backend
   ```

2. Verify `.env` file has `GROQ_API_KEY`:
   ```bash
   cat .env
   ```

3. Check if data files exist:
   ```bash
   ls -la data_processing/
   ```

### Frontend Not Connecting to Backend

1. Verify backend is healthy:
   ```bash
   curl http://localhost:8001/health
   ```

2. Check frontend logs:
   ```bash
   docker-compose logs frontend
   ```

3. Verify network connectivity:
   ```bash
   docker-compose exec frontend ping backend
   ```

### Port Already in Use

If ports 8001 or 8501 are already in use, modify `docker-compose.yml`:

```yaml
ports:
  - "8002:8001"  # Change host port
```

## Development Mode

For development with hot reload:

```bash
# Override command for backend (if needed)
docker-compose run --rm backend python backend_langchain/api.py --reload
```

## Production Deployment

For production:

1. Use specific image tags instead of `latest`
2. Set up proper secrets management
3. Use reverse proxy (nginx/traefik)
4. Enable HTTPS
5. Set resource limits in docker-compose.yml

Example production docker-compose.yml additions:

```yaml
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 4G
        reservations:
          cpus: '1'
          memory: 2G
```

## Building Individual Images

### Backend Only

```bash
docker build -f Dockerfile.backend -t chefbot-backend:latest .
docker run -p 8001:8001 --env-file .env chefbot-backend:latest
```

### Frontend Only

```bash
docker build -f Dockerfile.frontend -t chefbot-frontend:latest .
docker run -p 8501:8501 -e BACKEND_URL=http://localhost:8001 chefbot-frontend:latest
```

## Clean Up

```bash
# Remove containers and networks
docker-compose down

# Remove containers, networks, and volumes
docker-compose down -v

# Remove images
docker-compose down --rmi all
```

## Health Checks

Both services include health checks:

- **Backend**: Checks `/health` endpoint
- **Frontend**: Checks Streamlit health endpoint

View health status:

```bash
docker-compose ps
```

## Notes

- First startup may take longer due to model downloads
- Ensure `data_processing` directory has required files before starting
- Backend must be healthy before frontend starts (configured in depends_on)

