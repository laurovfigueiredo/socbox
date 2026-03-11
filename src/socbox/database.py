"""SOCBox Database Models - SQLAlchemy async"""

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import (
    Column, String, Integer, Float, Text, DateTime,
    Boolean, JSON, Index, ForeignKey, func
)
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import DeclarativeBase, relationship
from sqlalchemy.ext.asyncio import async_sessionmaker

from .config import get_db_url


class Base(DeclarativeBase):
    pass


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class AlertStatus(str, Enum):
    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"


class LogEvent(Base):
    __tablename__ = "log_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True, nullable=False)
    source = Column(String(255), index=True)           # file path or source name
    source_type = Column(String(50), index=True)       # syslog, file, wazuh, zabbix
    hostname = Column(String(255), index=True)
    program = Column(String(255), index=True)
    pid = Column(Integer, nullable=True)
    severity = Column(String(20), index=True, default="info")
    message = Column(Text, nullable=False)
    raw = Column(Text)
    parsed = Column(JSON, default=dict)
    tags = Column(JSON, default=list)
    ingested_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_log_events_timestamp_source", "timestamp", "source"),
        Index("ix_log_events_hostname_program", "hostname", "program"),
    )


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    rule_id = Column(String(255), index=True, nullable=False)
    rule_name = Column(String(500), nullable=False)
    severity = Column(String(20), index=True, default=Severity.MEDIUM)
    status = Column(String(30), index=True, default=AlertStatus.OPEN)
    title = Column(String(500), nullable=False)
    description = Column(Text)
    source = Column(String(255))
    hostname = Column(String(255), index=True)
    mitre_attack = Column(JSON, default=list)       # MITRE ATT&CK tags
    tags = Column(JSON, default=list)
    evidence = Column(JSON, default=list)           # matching log events
    context = Column(JSON, default=dict)            # extra context data
    count = Column(Integer, default=1)              # aggregated events count
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow)
    assigned_to = Column(String(255), nullable=True)
    notes = Column(Text, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    false_positive_reason = Column(Text, nullable=True)

    __table_args__ = (
        Index("ix_alerts_severity_status", "severity", "status"),
        Index("ix_alerts_rule_hostname", "rule_id", "hostname"),
    )


class DetectionRule(Base):
    __tablename__ = "detection_rules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    rule_id = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(500), nullable=False)
    description = Column(Text)
    author = Column(String(255))
    version = Column(String(50), default="1.0")
    severity = Column(String(20), default=Severity.MEDIUM)
    category = Column(String(100), index=True)        # linux, network, web, windows
    tags = Column(JSON, default=list)
    mitre_attack = Column(JSON, default=list)
    enabled = Column(Boolean, default=True, index=True)
    rule_yaml = Column(Text, nullable=False)           # full YAML source
    condition = Column(Text)                           # compiled condition
    filters = Column(JSON, default=dict)               # field filters
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    hit_count = Column(Integer, default=0)
    last_hit = Column(DateTime, nullable=True)
    file_path = Column(String(500), nullable=True)     # if loaded from file


class AuditLog(Base):
    __tablename__ = "audit_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    action = Column(String(100), nullable=False)
    user = Column(String(255), default="system")
    resource = Column(String(255))
    resource_id = Column(String(255))
    details = Column(JSON, default=dict)
    ip_address = Column(String(50))


class Metric(Base):
    __tablename__ = "metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    metric_name = Column(String(255), index=True)
    value = Column(Float, nullable=False)
    labels = Column(JSON, default=dict)


# Database engine and session
_engine = None
_session_factory = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = create_async_engine(
            get_db_url(),
            echo=False,
            pool_pre_ping=True,
        )
    return _engine


def get_session_factory():
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            get_engine(), expire_on_commit=False
        )
    return _session_factory


async def get_db() -> AsyncSession:
    async with get_session_factory()() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db():
    """Initialize the database, creating tables if they don't exist."""
    import os
    from pathlib import Path
    from .config import settings

    db_dir = Path(settings.DATA_DIR)
    db_dir.mkdir(parents=True, exist_ok=True)

    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
