# ChefBot Makefile
# =================

.PHONY: help build up down logs restart clean

help:
	@echo "ChefBot Docker Commands:"
	@echo "  make build      - Build Docker images"
	@echo "  make up         - Start all services"
	@echo "  make down       - Stop all services"
	@echo "  make logs       - View logs"
	@echo "  make restart    - Restart all services"
	@echo "  make clean      - Remove containers and images"
	@echo "  make rebuild    - Rebuild and restart"

build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down

logs:
	docker-compose logs -f

restart:
	docker-compose restart

clean:
	docker-compose down -v --rmi all

rebuild: down build up
	@echo "Services rebuilt and restarted"

status:
	docker-compose ps

backend-logs:
	docker-compose logs -f backend

frontend-logs:
	docker-compose logs -f frontend

