COMPOSE=docker compose

build:
	$(COMPOSE) build

up:
	$(COMPOSE) up -d

down:
	$(COMPOSE) down

migrate:
	$(COMPOSE) run --rm app flask db upgrade

seed:
	$(COMPOSE) run --rm app flask seed-cash-desks

create-admin:
	$(COMPOSE) run --rm app flask create-admin $(USER) $(PASS)

test:
	$(COMPOSE) run --rm app pytest -q
