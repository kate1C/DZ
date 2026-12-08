from contextlib import asynccontextmanager
from typing import Optional
import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Boolean
from sqlalchemy.orm import declarative_base, sessionmaker

DATA_DIR = os.getenv("DATA_DIR", "/app/data")
os.makedirs(DATA_DIR, exist_ok=True)
DATABASE_URL = f"sqlite:///{os.path.join(DATA_DIR, 'todo.db')}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class ItemModel(Base):
    __tablename__ = "items"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    completed = Column(Boolean, default=False, nullable=False)


class ItemCreate(BaseModel):
    title: str
    description: Optional[str] = None
    completed: bool = False


class ItemUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    completed: Optional[bool] = None


class ItemOut(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    completed: bool

    class Config:
        from_attributes = True


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="ToDo Service", version="1.0.0", lifespan=lifespan)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.post("/items", response_model=ItemOut, status_code=201)
def create_item(item: ItemCreate):
    db = SessionLocal()
    try:
        obj = ItemModel(**item.model_dump())
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj
    finally:
        db.close()


@app.get("/items", response_model=list[ItemOut])
def list_items():
    db = SessionLocal()
    try:
        return db.query(ItemModel).all()
    finally:
        db.close()


@app.get("/items/{item_id}", response_model=ItemOut)
def get_item(item_id: int):
    db = SessionLocal()
    try:
        obj = db.get(ItemModel, item_id)
        if not obj:
            raise HTTPException(status_code=404, detail="Item not found")
        return obj
    finally:
        db.close()


@app.put("/items/{item_id}", response_model=ItemOut)
def update_item(item_id: int, item: ItemUpdate):
    db = SessionLocal()
    try:
        obj = db.get(ItemModel, item_id)
        if not obj:
            raise HTTPException(status_code=404, detail="Item not found")
        data = item.model_dump(exclude_unset=True)
        for k, v in data.items():
            setattr(obj, k, v)
        db.commit()
        db.refresh(obj)
        return obj
    finally:
        db.close()


@app.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int):
    db = SessionLocal()
    try:
        obj = db.get(ItemModel, item_id)
        if not obj:
            raise HTTPException(status_code=404, detail="Item not found")
        db.delete(obj)
        db.commit()
        return None
    finally:
        db.close()