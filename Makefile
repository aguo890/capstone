.PHONY: build
build:
	@echo "Building app" && \
	docker-compose -p ${USER} build --no-cache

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

