.PHONY: build
build:
	@echo "Building app" && \
	docker-compose build --no-cache 

.PHONY: run
run:
	@echo "Running app" && \
	docker-compose up -d

.PHONY: stop
stop:
	@echo "Stopping app" && \
	docker-compose down


.PHONY: all
all:
	$(MAKE) build
	$(MAKE) run