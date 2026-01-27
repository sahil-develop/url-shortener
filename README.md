# URL Shortener API

A fast URL shortener built with FastAPI, SQLAlchemy, and SQLite.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
uvicorn main:app --reload
```

## Swagger UI

Open http://localhost:8000/docs

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | /api/shorten | Create a short URL |
| GET | /{short_code} | Redirect to original URL |
| GET | /api/urls | List all short URLs |
| GET | /api/stats/{short_code} | Get click statistics |
| PATCH | /api/urls/{short_code} | Update URL (active/expiry) |
| DELETE | /api/urls/{short_code} | Delete a short URL |
| GET | /api/health | Health check |
