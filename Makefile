.PHONY: build
build:
	@echo "Building app" && \
	docker-compose -p ${USER} build

.PHONY: build-backend
build-backend:
	@echo "Building backend" && \
	docker-compose -p ${USER} build backend --progress plain

.PHONY: build-frontend
build-frontend:
	@echo "Building frontend" && \
	docker-compose -p ${USER} build frontend --progress plain

.PHONY: run-frontend
run-frontend:
	@echo "Running frontend" && \
	docker-compose -p ${USER} up frontend

.PHONY: run-backend
run-backend:
	@echo "Running backend" && \
	docker-compose -p ${USER} up backend

.PHONY: run-redis
run-redis:
	@echo "Running redis" && \
	docker-compose -p ${USER} up redis

.PHONY: run
run:
	@echo "Verifying Configuration File..." && \
	sh scripts/app_setup.sh

	@echo "Running app" && \
	docker-compose -p ${USER} up backend frontend redis

.PHONY: stop
stop:
	@echo "Stopping app" && \
	docker-compose -p ${USER} down

.PHONY: all
all: build run


.PHONY: clean
clean:
	@echo "WARNING: This will delete all uploads and student submissions."
	@echo "Running purge script..."
	env/bin/python scripts/purge_data.py

.PHONY: push
push:
	@echo "Running smart AI 2026 push..."
	env/bin/python scripts/smart_push.py
