from contextlib import asynccontextmanager
from typing import Optional
import os
import secrets
import string

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl
from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime, timezone

DATA_DIR = os.getenv("DATA_DIR", "/app/data")
os.makedirs(DATA_DIR, exist_ok=True)
DATABASE_URL = f"sqlite:///{os.path.join(DATA_DIR, 'shorturl.db')}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

ALPHABET = string.ascii_letters + string.digits


def generate_short_id(length: int = 6) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


class ShortURLModel(Base):
    __tablename__ = "short_urls"
    id = Column(Integer, primary_key=True, index=True)
    short_id = Column(String, unique=True, index=True, nullable=False)
    full_url = Column(String, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class ShortenRequest(BaseModel):
    url: HttpUrl


class ShortenResponse(BaseModel):
    short_id: str
    short_url: str
    full_url: str


class StatsResponse(BaseModel):
    short_id: str
    full_url: str
    created_at: datetime
    clicks: int = 0


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Short URL Service", version="1.0.0", lifespan=lifespan)


@app.post("/shorten", response_model=ShortenResponse, status_code=201)
def shorten(req: ShortenRequest):
    db = SessionLocal()
    try:
        short_id = generate_short_id()
        while db.query(ShortURLModel).filter_by(short_id=short_id).first():
            short_id = generate_short_id()
        obj = ShortURLModel(short_id=short_id, full_url=str(req.url))
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return ShortenResponse(
            short_id=obj.short_id,
            short_url=f"/{obj.short_id}",
            full_url=obj.full_url,
        )
    finally:
        db.close()


@app.get("/stats/{short_id}", response_model=StatsResponse)
def stats(short_id: str):
    db = SessionLocal()
    try:
        obj = db.query(ShortURLModel).filter_by(short_id=short_id).first()
        if not obj:
            raise HTTPException(status_code=404, detail="Short URL not found")
        return StatsResponse(
            short_id=obj.short_id,
            full_url=obj.full_url,
            created_at=obj.created_at,
        )
    finally:
        db.close()


@app.get("/{short_id}")
def redirect(short_id: str):
    db = SessionLocal()
    try:
        obj = db.query(ShortURLModel).filter_by(short_id=short_id).first()
        if not obj:
            raise HTTPException(status_code=404, detail="Short URL not found")
        return RedirectResponse(url=obj.full_url, status_code=307)
    finally:
        db.close()