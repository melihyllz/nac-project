"""
main.py — FastAPI application entry point
Endpoints:
  GET  /                  → health check
  POST /auth              → Authentication
  POST /authorize         → Authorization (VLAN attributes)
  POST /accounting        → Accounting (Start / Interim-Update / Stop)
  GET  /users             → List all users
  GET  /sessions/active   → Active sessions from Redis
"""
import os
from contextlib import asynccontextmanager

import redis.asyncio as aioredis
from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal, engine
from app.schemas import (
    AccountingRequest,
    AccountingResponse,
    ActiveSession,
    AuthorizeRequest,
    AuthorizeResponse,
    AuthRequest,
    AuthResponse,
    UserOut,
)
from app.services import (
    authenticate_user,
    authorize_user,
    get_active_sessions,
    get_all_users,
    get_redis,
    process_accounting,
)

REDIS_URL = os.getenv("REDIS_URL", "redis://nac_redis:6379/0")


# ─── Lifespan (startup / shutdown) ───────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: verify DB and Redis connectivity
    async with engine.connect():
        pass
    redis = get_redis()
    await redis.ping()
    yield
    # Shutdown
    await redis.aclose()
    await engine.dispose()


# ─── App instance ─────────────────────────────────────────────────────────────
app = FastAPI(
    title="NAC API — AAA Service",
    description="FreeRADIUS + FastAPI + PostgreSQL + Redis",
    version="1.0.0",
    lifespan=lifespan,
)


# ─── DB dependency ────────────────────────────────────────────────────────────
async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.get("/", tags=["Health"])
async def root():
    """Health check — returns service status."""
    redis = get_redis()
    try:
        await redis.ping()
        redis_status = "ok"
    except Exception:
        redis_status = "unreachable"

    return {
        "service": "NAC API",
        "status": "ok",
        "redis": redis_status,
    }


@app.post("/auth", response_model=AuthResponse, tags=["AAA"])
async def auth(req: AuthRequest, db: AsyncSession = Depends(get_db)):
    """
    Authentication endpoint.
    - Verifies Cleartext-Password against PostgreSQL.
    - Tracks failed attempts in Redis.
    - Blocks user for 5 minutes after 5 consecutive failures.
    """
    return await authenticate_user(db, req.username, req.password)


@app.post("/authorize", response_model=AuthorizeResponse, tags=["AAA"])
async def authorize(req: AuthorizeRequest, db: AsyncSession = Depends(get_db)):
    """
    Authorization endpoint.
    - Returns VLAN attributes (Tunnel-Type, Tunnel-Medium-Type, Tunnel-Private-Group-Id)
      based on the user's group membership.
    """
    try:
        return await authorize_user(db, req.username)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/accounting", response_model=AccountingResponse, tags=["AAA"])
async def accounting(req: AccountingRequest, db: AsyncSession = Depends(get_db)):
    """
    Accounting endpoint.
    - Handles Start, Interim-Update, Stop events.
    - Start: writes to PostgreSQL + stores session in Redis.
    - Interim-Update: updates PostgreSQL record.
    - Stop: closes PostgreSQL record + removes session from Redis.
    """
    return await process_accounting(db, req)


@app.get("/users", response_model=list[UserOut], tags=["Management"])
async def users(db: AsyncSession = Depends(get_db)):
    """List all users with their group and VLAN assignment."""
    return await get_all_users(db)


@app.get("/sessions/active", response_model=list[ActiveSession], tags=["Management"])
async def active_sessions():
    """Return all active sessions currently tracked in Redis."""
    return await get_active_sessions()
