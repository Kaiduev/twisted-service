# Сервис (Twisted + Postgres)

## Инструкция по запуску

```bash
# 1) Старт
docker compose up --build

# 2) Запросы
curl -X POST http://localhost:8080/config/my_service      -H 'Content-Type: text/plain'      --data-binary @- <<'YAML'
version: 1
database:
  host: db.local
  port: 5432
features:
  enable_auth: true
  enable_cache: false
YAML

curl 'http://localhost:8080/config/my_service?version=2'

curl -X POST 'http://localhost:8080/config/my_service' \
  -H 'Content-Type: text/plain' \
  --data-binary @- <<'YAML'
database:
  host: db.local
  port: 5432
features:
  enable_auth: true
  enable_cache: false
welcome_message: "Hello {{ user }}!"
YAML

curl -X GET 'http://localhost:8080/config/my_service?template=1' \
  -H 'Content-Type: application/json' \
  --data '{"user":"Alice"}'

curl 'http://localhost:8080/config/my_service/history'
```

## Запуск тестов

```bash
docker compose up -d db
docker compose run --rm app pytest -q
```