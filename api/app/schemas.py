"""
schemas.py — Pydantic request/response schemas
"""
from typing import Optional
from pydantic import BaseModel, Field


# ─── Auth ────────────────────────────────────────────────────────────────────

class AuthRequest(BaseModel):
    username: str
    password: str


class AuthResponse(BaseModel):
    status: str          # "Access-Accept" | "Access-Reject"
    message: str
    username: Optional[str] = None
    group: Optional[str] = None
    vlan_id: Optional[int] = None


# ─── Authorize ───────────────────────────────────────────────────────────────

class AuthorizeRequest(BaseModel):
    username: str


class AuthorizeResponse(BaseModel):
    status: str
    username: str
    group: str
    vlan_id: int
    tunnel_type: str = Field(default="13", alias="Tunnel-Type")
    tunnel_medium_type: str = Field(default="6", alias="Tunnel-Medium-Type")
    tunnel_private_group_id: str = Field(alias="Tunnel-Private-Group-Id")
    
    model_config = {"populate_by_name": True}


# ─── Accounting ──────────────────────────────────────────────────────────────

class AccountingRequest(BaseModel):
    username: str
    nasipaddress: str
    acctstatustype: str          # Start | Interim-Update | Stop
    acctsessionid: str
    acctsessiontime: int = 0
    acctinputoctets: int = 0
    acctoutputoctets: int = 0
    callingstationid: Optional[str] = None
    framedipaddress: Optional[str] = None


class AccountingResponse(BaseModel):
    status: str
    message: str


# ─── Session ─────────────────────────────────────────────────────────────────

class ActiveSession(BaseModel):
    session_id: str
    username: str
    nasipaddress: str
    framedipaddress: Optional[str] = None
    started_at: Optional[str] = None


# ─── User list ───────────────────────────────────────────────────────────────

class UserOut(BaseModel):
    id: int
    username: str
    is_active: bool
    group: Optional[str] = None
    vlan_id: Optional[int] = None

    model_config = {"from_attributes": True}
