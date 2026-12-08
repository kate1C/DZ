# DZ
Два микросервиса на FastAPI: ToDo и Short URL.

## Структура

- `todo_app/` — CRUD для задач (SQLite).
- `shorturl_app/` — сокращение URL (SQLite).

Оба сервиса хранят БД в `/app/data`, который монтируется как Docker-том.

## Локальный запуск

```bash
cd todo_app
pip install -r requirements.txt
mkdir -p data
DATA_DIR=./data uvicorn main:app --reload --port 8000
```

```bash
cd shorturl_app
pip install -r requirements.txt
mkdir -p data
DATA_DIR=./data uvicorn main:app --reload --port 8001
```

Документация: http://localhost:8000/docs и http://localhost:8001/docs

## Запуск в Docker

```bash
docker volume create todo_data
docker volume create shorturl_data

docker build -t <hub_login>/todo-service:latest todo_app/
docker build -t <hub_login>/shorturl-service:latest shorturl_app/

docker run -d -p 8000:80 -v todo_data:/app/data <hub_login>/todo-service:latest
docker run -d -p 8001:80 -v shorturl_data:/app/data <hub_login>/shorturl-service:latest
```

## Проверка

ToDo:
```bash
curl -X POST http://localhost:8000/items -H "Content-Type: application/json" \
     -d '{"title":"Test","description":"desc"}'
curl http://localhost:8000/items
```

Short URL:
```bash
curl -X POST http://localhost:8001/shorten -H "Content-Type: application/json" \
     -d '{"url":"https://example.com"}'
curl -i http://localhost:8001/<short_id>
curl http://localhost:8001/stats/<short_id>
```

Перезапуск контейнера не удаляет данные — они в томе.