import random
import string
from datetime import datetime, timezone

from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

import models
import schemas
from database import Base, engine, get_db

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="URL Shortener API",
    description="""
## URL Shortener Service

A fast and simple URL shortener built with **FastAPI**.

### Features
- Shorten long URLs to compact short codes
- Custom aliases for memorable links
- Click tracking and statistics
- URL expiration support
""",
    version="1.0.0",
    contact={"name": "URL Shortener API", "email": "admin@example.com"},
    license_info={"name": "MIT"},
)

BASE_URL = "http://localhost:8000"


def generate_short_code(length: int = 6) -> str:
    chars = string.ascii_letters + string.digits
    return "".join(random.choices(chars, k=length))


def get_unique_short_code(db: Session) -> str:
    for _ in range(10):
        code = generate_short_code()
        if not db.query(models.URL).filter(models.URL.short_code == code).first():
            return code
    raise HTTPException(status_code=500, detail="Failed to generate unique short code")


def build_url_response(url: models.URL) -> schemas.URLResponse:
    code = url.custom_alias or url.short_code
    return schemas.URLResponse(
        id=url.id,
        original_url=url.original_url,
        short_code=url.short_code,
        short_url=f"{BASE_URL}/{code}",
        custom_alias=url.custom_alias,
        clicks=url.clicks,
        is_active=url.is_active,
        created_at=url.created_at,
        expires_at=url.expires_at,
    )


@app.post(
    "/api/shorten",
    response_model=schemas.URLResponse,
    summary="Create a short URL",
    description="Shorten a long URL. Optionally provide a custom alias and expiration date.",
    status_code=201,
    tags=["URLs"],
)
def create_short_url(payload: schemas.URLCreate, db: Session = Depends(get_db)):
    if payload.custom_alias:
        existing = (
            db.query(models.URL)
            .filter(models.URL.custom_alias == payload.custom_alias)
            .first()
        )
        if existing:
            raise HTTPException(status_code=409, detail="Custom alias already in use")

    short_code = get_unique_short_code(db)

    url = models.URL(
        original_url=payload.original_url,
        short_code=short_code,
        custom_alias=payload.custom_alias,
        expires_at=payload.expires_at,
    )
    db.add(url)
    db.commit()
    db.refresh(url)

    return build_url_response(url)


@app.get(
    "/api/health",
    summary="Health check",
    description="Returns the health status of the API.",
    tags=["Health"],
)
def health_check():
    return {"status": "healthy", "service": "URL Shortener API", "version": "1.0.0"}
