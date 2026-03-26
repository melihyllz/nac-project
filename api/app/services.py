"""
services.py — AAA business logic
  - authenticate_user   : Cleartext-Password check + Redis rate limiting (5 fails → block)
  - authorize_user      : VLAN attribute lookup by group
  - process_accounting  : Start / Interim-Update / Stop session lifecycle
  - get_active_sessions : Redis session list
  - get_all_users       : User list with group/VLAN info
"""
import json
import os
from datetime import datetime, timezone

import redis.asyncio as aioredis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Group, LoginAudit, RadAcct, User, UserGroup
from app.schemas import (
    AccountingRequest,
    AccountingResponse,
    ActiveSession,
    AuthorizeResponse,
    AuthResponse,
    UserOut,
)

# ─── Redis connection ─────────────────────────────────────────────────────────
REDIS_URL = os.getenv("REDIS_URL", "redis://nac_redis:6379/0")

# Module-level pool (created lazily)
_redis_pool: aioredis.Redis | None = None


def get_redis() -> aioredis.Redis:
    global _redis_pool
    if _redis_pool is None:
        _redis_pool = aioredis.from_url(REDIS_URL, decode_responses=True)
    return _redis_pool


# ─── Rate limiting constants ──────────────────────────────────────────────────
MAX_FAILED_ATTEMPTS = 5
BLOCK_SECONDS = 300          # 5 minutes
FAIL_KEY_PREFIX = "fail:"    # fail:<username>
BLOCK_KEY_PREFIX = "block:"  # block:<username>
SESSION_KEY_PREFIX = "sess:" # sess:<session_id>


# ─── Helpers ──────────────────────────────────────────────────────────────────

async def _get_user_with_group(db: AsyncSession, username: str) -> tuple[User | None, Group | None]:
    """Return (User, Group) or (None, None)."""
    result = await db.execute(
        select(User).where(User.username == username, User.is_active == True)
    )
    user: User | None = result.scalars().first()
    if not user:
        return None, None

    # Load group via UserGroup join
    ug_result = await db.execute(
        select(UserGroup).where(UserGroup.user_id == user.id)
    )
    ug: UserGroup | None = ug_result.scalars().first()
    if not ug:
        return user, None

    group_result = await db.execute(
        select(Group).where(Group.id == ug.group_id)
    )
    group: Group | None = group_result.scalars().first()
    return user, group


async def _log_attempt(db: AsyncSession, username: str, success: bool) -> None:
    db.add(LoginAudit(username=username, success=success))
    await db.commit()


# ─── Authentication ───────────────────────────────────────────────────────────

async def authenticate_user(db: AsyncSession, username: str, password: str) -> AuthResponse:
    redis = get_redis()

    # Check block
    block_key = f"{BLOCK_KEY_PREFIX}{username}"
    if await redis.exists(block_key):
        ttl = await redis.ttl(block_key)
        return AuthResponse(
            status="Access-Reject",
            message=f"Too many failed attempts. Try again in {ttl}s.",
        )

    user, group = await _get_user_with_group(db, username)

    # Wrong password or user not found
    if user is None or user.password != password:
        fail_key = f"{FAIL_KEY_PREFIX}{username}"
        fails = await redis.incr(fail_key)
        await redis.expire(fail_key, BLOCK_SECONDS)

        if fails >= MAX_FAILED_ATTEMPTS:
            await redis.setex(block_key, BLOCK_SECONDS, "1")
            await redis.delete(fail_key)
            await _log_attempt(db, username, False)
            return AuthResponse(
                status="Access-Reject",
                message="Too many failed attempts. Try again later.",
            )

        await _log_attempt(db, username, False)
        return AuthResponse(
            status="Access-Reject",
            message=f"Invalid credentials. Failed attempt {fails}/{MAX_FAILED_ATTEMPTS}.",
        )

    # Success — clear fail counter
    await redis.delete(f"{FAIL_KEY_PREFIX}{username}")
    await _log_attempt(db, username, True)

    return AuthResponse(
        status="Access-Accept",
        message="Authentication successful.",
        username=user.username,
        group=group.name if group else None,
        vlan_id=group.vlan_id if group else None,
    )


# ─── Authorization ────────────────────────────────────────────────────────────

async def authorize_user(db: AsyncSession, username: str) -> AuthorizeResponse:
    user, group = await _get_user_with_group(db, username)

    if user is None or group is None:
        raise ValueError(f"User '{username}' not found or has no group.")

    return AuthorizeResponse(
        status="Access-Accept",
        username=user.username,
        group=group.name,
        vlan_id=group.vlan_id,
        tunnel_type="13",
        tunnel_medium_type="6",
        tunnel_private_group_id=str(group.vlan_id),
    )


# ─── Accounting ───────────────────────────────────────────────────────────────

async def process_accounting(db: AsyncSession, req: AccountingRequest) -> AccountingResponse:
    redis = get_redis()
    now = datetime.now(timezone.utc)
    session_key = f"{SESSION_KEY_PREFIX}{req.acctsessionid}"
    status = req.acctstatustype.strip().title().replace("-", "-")  # normalise

    if req.acctstatustype.lower() == "start":
        # Persist to DB
        acct = RadAcct(
            acctsessionid=req.acctsessionid,
            username=req.username,
            nasipaddress=req.nasipaddress,
            callingstationid=req.callingstationid,
            framedipaddress=req.framedipaddress,
            acctstarttime=now,
            acctsessiontime=req.acctsessiontime,
            acctinputoctets=req.acctinputoctets,
            acctoutputoctets=req.acctoutputoctets,
            acctstatustype="Start",
        )
        db.add(acct)
        await db.commit()

        # Store session in Redis
        session_data = {
            "session_id": req.acctsessionid,
            "username": req.username,
            "nasipaddress": req.nasipaddress,
            "framedipaddress": req.framedipaddress or "",
            "started_at": now.isoformat(),
        }
        await redis.setex(session_key, 86400, json.dumps(session_data))  # TTL 24h
        return AccountingResponse(status="ok", message="Accounting Start recorded.")

    elif req.acctstatustype.lower() == "interim-update":
        # Update DB record
        result = await db.execute(
            select(RadAcct)
            .where(RadAcct.acctsessionid == req.acctsessionid)
            .order_by(RadAcct.radacctid.desc())
        )
        acct: RadAcct | None = result.scalars().first()
        if acct:
            acct.acctupdatetime = now
            acct.acctsessiontime = req.acctsessiontime
            acct.acctinputoctets = req.acctinputoctets
            acct.acctoutputoctets = req.acctoutputoctets
            acct.acctstatustype = "Interim-Update"
            await db.commit()
        return AccountingResponse(status="ok", message="Accounting Interim-Update recorded.")

    elif req.acctstatustype.lower() == "stop":
        # Close DB record
        result = await db.execute(
            select(RadAcct)
            .where(RadAcct.acctsessionid == req.acctsessionid)
            .order_by(RadAcct.radacctid.desc())
        )
        acct: RadAcct | None = result.scalars().first()
        if acct:
            acct.acctstoptime = now
            acct.acctsessiontime = req.acctsessiontime
            acct.acctinputoctets = req.acctinputoctets
            acct.acctoutputoctets = req.acctoutputoctets
            acct.acctstatustype = "Stop"
            await db.commit()

        # Remove from Redis
        await redis.delete(session_key)
        return AccountingResponse(status="ok", message="Accounting Stop recorded.")

    return AccountingResponse(status="error", message=f"Unknown Acct-Status-Type: {req.acctstatustype}")


# ─── Active sessions ──────────────────────────────────────────────────────────

async def get_active_sessions() -> list[ActiveSession]:
    redis = get_redis()
    keys = await redis.keys(f"{SESSION_KEY_PREFIX}*")
    sessions: list[ActiveSession] = []
    for key in keys:
        raw = await redis.get(key)
        if raw:
            data = json.loads(raw)
            sessions.append(ActiveSession(**data))
    return sessions


# ─── All users ────────────────────────────────────────────────────────────────

async def get_all_users(db: AsyncSession) -> list[UserOut]:
    result = await db.execute(select(User))
    users = result.scalars().all()
    out: list[UserOut] = []
    for user in users:
        ug_res = await db.execute(
            select(UserGroup).where(UserGroup.user_id == user.id)
        )
        ug: UserGroup | None = ug_res.scalars().first()
        group: Group | None = None
        if ug:
            g_res = await db.execute(select(Group).where(Group.id == ug.group_id))
            group = g_res.scalars().first()

        out.append(UserOut(
            id=user.id,
            username=user.username,
            is_active=user.is_active,
            group=group.name if group else None,
            vlan_id=group.vlan_id if group else None,
        ))
    return out
