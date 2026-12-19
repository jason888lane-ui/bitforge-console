import hmac
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import DateTime, Integer, String, create_engine, select, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]
API_TOKEN = os.environ.get("NORTHHASH_API_TOKEN", "")
if len(API_TOKEN) < 32:
    raise RuntimeError("NORTHHASH_API_TOKEN must contain at least 32 characters")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Worker(Base):
    __tablename__ = "workers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    worker_name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    model: Mapped[str] = mapped_column(String(120), default="unknown")
    firmware: Mapped[str] = mapped_column(String(120), default="unknown")
    enrollment_source: Mapped[str] = mapped_column(String(40), default="operator-enrolled")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    yield
    engine.dispose()


app = FastAPI(
    title="NORTHHASH Control Plane",
    version="0.1.0",
    description="Pre-release mining operations API. No production Stratum or payouts are enabled.",
    lifespan=lifespan,
)


def require_token(authorization: Annotated[str | None, Header()] = None):
    expected = f"Bearer {API_TOKEN}"
    if authorization is None or not hmac.compare_digest(authorization, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid bearer token is required",
            headers={"WWW-Authenticate": "Bearer"},
        )


class WorkerCreate(BaseModel):
    worker_name: str = Field(min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9._:-]+$")
    model: str = Field(default="unknown", max_length=120)
    firmware: str = Field(default="unknown", max_length=120)
    source: str = Field(default="operator-enrolled", max_length=40)


class WorkerView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    worker_name: str
    model: str
    firmware: str
    enrollment_source: str
    created_at: datetime
    last_seen_at: datetime


@app.get("/")
def root():
    return {
        "service": "NORTHHASH",
        "version": app.version,
        "stage": "foundation",
        "production_mining": False,
    }


@app.get("/health")
def health():
    with SessionLocal() as db:
        db.execute(select(1))
    return {"status": "ok", "database": "connected"}


@app.get("/api/workers", response_model=list[WorkerView], dependencies=[Depends(require_token)])
def list_workers():
    with SessionLocal() as db:
        return list(db.scalars(select(Worker).order_by(Worker.id.desc())).all())


@app.post("/api/workers", response_model=WorkerView, status_code=201, dependencies=[Depends(require_token)])
def enroll_worker(payload: WorkerCreate):
    with SessionLocal() as db:
        existing = db.scalar(select(Worker).where(Worker.worker_name == payload.worker_name))
        if existing:
            raise HTTPException(status_code=409, detail="Worker name is already enrolled")
        now = datetime.now(timezone.utc)
        worker = Worker(
            worker_name=payload.worker_name,
            model=payload.model,
            firmware=payload.firmware,
            enrollment_source=payload.source,
            created_at=now,
            last_seen_at=now,
        )
        db.add(worker)
        db.commit()
        db.refresh(worker)
        return worker


@app.get("/api/stats", dependencies=[Depends(require_token)])
def stats():
    with SessionLocal() as db:
        count = db.scalar(select(func.count()).select_from(Worker)) or 0
    return {
        "enrolled_workers": count,
        "accepted_shares": None,
        "rejected_shares": None,
        "pool_hashrate": None,
        "note": "Share accounting and hashrate metrics are not implemented in this foundation release.",
    }
