"""
models.py — SQLAlchemy ORM models (mirrors 01-schema.sql)
"""
from datetime import datetime
from sqlalchemy import (
    BigInteger, Boolean, Column, DateTime, ForeignKey,
    Integer, String, Text, UniqueConstraint, func
)
from sqlalchemy.orm import relationship
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id         = Column(Integer, primary_key=True, index=True)
    username   = Column(String(64), unique=True, nullable=False, index=True)
    password   = Column(String(255), nullable=False)   # Cleartext-Password
    is_active  = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    groups = relationship("UserGroup", back_populates="user", lazy="selectin")


class Group(Base):
    __tablename__ = "groups"

    id      = Column(Integer, primary_key=True, index=True)
    name    = Column(String(64), unique=True, nullable=False)
    vlan_id = Column(Integer, nullable=False)


class UserGroup(Base):
    __tablename__ = "user_groups"
    __table_args__ = (UniqueConstraint("user_id", "group_id"),)

    id       = Column(Integer, primary_key=True, index=True)
    user_id  = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    group_id = Column(Integer, ForeignKey("groups.id", ondelete="CASCADE"), nullable=False)

    user  = relationship("User", back_populates="groups")
    group = relationship("Group", lazy="selectin")


class RadAcct(Base):
    __tablename__ = "radacct"

    radacctid          = Column(BigInteger, primary_key=True)
    acctsessionid      = Column(String(64), nullable=False, index=True)
    acctuniqueid       = Column(String(32), nullable=False, default="")
    username           = Column(String(64), nullable=False, index=True)
    nasipaddress       = Column(String(15), nullable=False)
    nasportid          = Column(String(15))
    nasporttype        = Column(String(32))
    acctstarttime      = Column(DateTime(timezone=True))
    acctupdatetime     = Column(DateTime(timezone=True))
    acctstoptime       = Column(DateTime(timezone=True))
    acctinterval       = Column(Integer)
    acctsessiontime    = Column(Integer, nullable=False, default=0)
    acctinputoctets    = Column(BigInteger, nullable=False, default=0)
    acctoutputoctets   = Column(BigInteger, nullable=False, default=0)
    calledstationid    = Column(String(50))
    callingstationid   = Column(String(50))
    acctterminatecause = Column(String(32))
    framedipaddress    = Column(String(15))
    acctstatustype     = Column(String(32))


class LoginAudit(Base):
    __tablename__ = "login_audit"

    id           = Column(BigInteger, primary_key=True)
    username     = Column(String(64), nullable=False, index=True)
    success      = Column(Boolean, nullable=False)
    ip_address   = Column(String(45))
    attempted_at = Column(DateTime(timezone=True), server_default=func.now())
