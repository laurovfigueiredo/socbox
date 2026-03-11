"""Logs API endpoints"""

from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query, Body
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import LogEvent, get_db

router = APIRouter()


@router.get("/logs")
async def list_logs(
    source: Optional[str] = Query(None),
    hostname: Optional[str] = Query(None),
    program: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    hours: int = Query(1, ge=1, le=720),
    limit: int = Query(100, le=1000),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db),
):
    since = datetime.utcnow() - timedelta(hours=hours)
    q = select(LogEvent).where(LogEvent.timestamp >= since).order_by(
        LogEvent.timestamp.desc()
    )

    if source:
        q = q.where(LogEvent.source.ilike(f"%{source}%"))
    if hostname:
        q = q.where(LogEvent.hostname.ilike(f"%{hostname}%"))
    if program:
        q = q.where(LogEvent.program.ilike(f"%{program}%"))
    if severity:
        q = q.where(LogEvent.severity == severity)
    if search:
        q = q.where(LogEvent.message.ilike(f"%{search}%"))

    total_q = select(func.count()).select_from(q.subquery())
    total = (await db.execute(total_q)).scalar() or 0

    result = await db.execute(q.offset(offset).limit(limit))
    logs = result.scalars().all()

    return {
        "total": total,
        "offset": offset,
        "limit": limit,
        "logs": [
            {
                "id": l.id,
                "timestamp": l.timestamp.isoformat() if l.timestamp else None,
                "source": l.source,
                "source_type": l.source_type,
                "hostname": l.hostname,
                "program": l.program,
                "pid": l.pid,
                "severity": l.severity,
                "message": l.message,
                "tags": l.tags or [],
            }
            for l in logs
        ],
    }


@router.get("/logs/{log_id}")
async def get_log(log_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(LogEvent).where(LogEvent.id == log_id))
    log = result.scalar_one_or_none()
    if not log:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Log not found")
    return {
        "id": log.id,
        "timestamp": log.timestamp.isoformat() if log.timestamp else None,
        "source": log.source,
        "hostname": log.hostname,
        "program": log.program,
        "severity": log.severity,
        "message": log.message,
        "raw": log.raw,
        "parsed": log.parsed,
        "tags": log.tags,
    }


@router.post("/logs/ingest")
async def ingest_log(
    message: str = Body(..., embed=True),
    source: str = Body("api", embed=True),
    db: AsyncSession = Depends(get_db),
):
    """Manually ingest a log message via API."""
    from ..log_ingestion import LogIngestionEngine
    # Quick direct save
    log_event = LogEvent(
        source=source[:255],
        source_type="api",
        hostname="api",
        severity="info",
        message=message,
        raw=message,
    )
    db.add(log_event)
    await db.commit()
    return {"message": "Log ingested", "id": log_event.id}


@router.get("/logs/stats/by-source")
async def logs_by_source(
    hours: int = Query(24),
    db: AsyncSession = Depends(get_db),
):
    since = datetime.utcnow() - timedelta(hours=hours)
    result = await db.execute(
        select(LogEvent.source, func.count(LogEvent.id))
        .where(LogEvent.timestamp >= since)
        .group_by(LogEvent.source)
        .order_by(func.count(LogEvent.id).desc())
        .limit(20)
    )
    return [{"source": r[0], "count": r[1]} for r in result.all()]


@router.get("/logs/stats/by-severity")
async def logs_by_severity(
    hours: int = Query(24),
    db: AsyncSession = Depends(get_db),
):
    since = datetime.utcnow() - timedelta(hours=hours)
    result = await db.execute(
        select(LogEvent.severity, func.count(LogEvent.id))
        .where(LogEvent.timestamp >= since)
        .group_by(LogEvent.severity)
        .order_by(func.count(LogEvent.id).desc())
    )
    return [{"severity": r[0], "count": r[1]} for r in result.all()]
