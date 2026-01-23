import random
import string
from datetime import datetime, timezone
from typing import List

from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import RedirectResponse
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
- Enable/disable short links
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


# ── Redirect ──────────────────────────────────────────────────────────────────

@app.get(
    "/{short_code}",
    summary="Redirect to original URL",
    description="Redirects to the original URL associated with the given short code or custom alias.",
    response_description="Redirects (HTTP 307) to the original URL",
    tags=["Redirect"],
    status_code=307,
)
def redirect_to_url(short_code: str, db: Session = Depends(get_db)):
    url = (
        db.query(models.URL)
        .filter(
            (models.URL.short_code == short_code) | (models.URL.custom_alias == short_code)
        )
        .first()
    )

    if not url:
        raise HTTPException(status_code=404, detail="Short URL not found")

    if not url.is_active:
        raise HTTPException(status_code=410, detail="This short URL has been disabled")

    if url.expires_at and url.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=410, detail="This short URL has expired")

    url.clicks += 1
    db.commit()

    return RedirectResponse(url=url.original_url, status_code=307)


# ── URL Management ────────────────────────────────────────────────────────────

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
    "/api/urls",
    response_model=List[schemas.URLResponse],
    summary="List all short URLs",
    description="Retrieve a paginated list of all shortened URLs.",
    tags=["URLs"],
)
def list_urls(
    skip: int = 0,
    limit: int = 20,
    active_only: bool = False,
    db: Session = Depends(get_db),
):
    query = db.query(models.URL)
    if active_only:
        query = query.filter(models.URL.is_active == True)
    urls = query.order_by(models.URL.created_at.desc()).offset(skip).limit(limit).all()
    return [build_url_response(u) for u in urls]


@app.get(
    "/api/stats/{short_code}",
    response_model=schemas.URLStats,
    summary="Get URL statistics",
    description="Retrieve click statistics and metadata for a specific short URL.",
    tags=["URLs"],
)
def get_url_stats(short_code: str, db: Session = Depends(get_db)):
    url = (
        db.query(models.URL)
        .filter(
            (models.URL.short_code == short_code) | (models.URL.custom_alias == short_code)
        )
        .first()
    )
    if not url:
        raise HTTPException(status_code=404, detail="Short URL not found")

    code = url.custom_alias or url.short_code
    return schemas.URLStats(
        short_code=url.short_code,
        original_url=url.original_url,
        short_url=f"{BASE_URL}/{code}",
        clicks=url.clicks,
        is_active=url.is_active,
        created_at=url.created_at,
        expires_at=url.expires_at,
    )


@app.patch(
    "/api/urls/{short_code}",
    response_model=schemas.URLResponse,
    summary="Update a short URL",
    description="Update the active status or expiration date of an existing short URL.",
    tags=["URLs"],
)
def update_url(short_code: str, payload: schemas.URLUpdate, db: Session = Depends(get_db)):
    url = db.query(models.URL).filter(models.URL.short_code == short_code).first()
    if not url:
        raise HTTPException(status_code=404, detail="Short URL not found")

    if payload.is_active is not None:
        url.is_active = payload.is_active
    if payload.expires_at is not None:
        url.expires_at = payload.expires_at

    db.commit()
    db.refresh(url)
    return build_url_response(url)


@app.delete(
    "/api/urls/{short_code}",
    response_model=schemas.MessageResponse,
    summary="Delete a short URL",
    description="Permanently delete a short URL and all its associated data.",
    tags=["URLs"],
)
def delete_url(short_code: str, db: Session = Depends(get_db)):
    url = db.query(models.URL).filter(models.URL.short_code == short_code).first()
    if not url:
        raise HTTPException(status_code=404, detail="Short URL not found")

    db.delete(url)
    db.commit()
    return {"message": f"Short URL '{short_code}' deleted successfully"}


# ── Health ────────────────────────────────────────────────────────────────────

@app.get(
    "/api/health",
    summary="Health check",
    description="Returns the health status of the API.",
    tags=["Health"],
)
def health_check():
    return {"status": "healthy", "service": "URL Shortener API", "version": "1.0.0"}
