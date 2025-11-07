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

.PHONY: run
run:
	@echo "Running app" && \
	docker-compose -p ${USER} up -d backend frontend

.PHONY: stop
stop:
	@echo "Stopping app" && \
	docker-compose -p ${USER} down

.PHONY: all
all: build run

