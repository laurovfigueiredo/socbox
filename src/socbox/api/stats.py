"""Stats and Health API endpoints"""

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import Alert, AlertStatus, LogEvent, DetectionRule, get_db

router = APIRouter()


@router.get("/stats/overview")
async def overview(db: AsyncSession = Depends(get_db)):
    now = datetime.utcnow()
    last_24h = now - timedelta(hours=24)
    last_1h = now - timedelta(hours=1)

    # Alerts
    open_alerts = (await db.execute(
        select(func.count(Alert.id)).where(Alert.status == AlertStatus.OPEN)
    )).scalar() or 0

    critical_alerts = (await db.execute(
        select(func.count(Alert.id)).where(
            Alert.status == AlertStatus.OPEN,
            Alert.severity == "critical",
        )
    )).scalar() or 0

    alerts_24h = (await db.execute(
        select(func.count(Alert.id)).where(Alert.created_at >= last_24h)
    )).scalar() or 0

    # Logs
    logs_24h = (await db.execute(
        select(func.count(LogEvent.id)).where(LogEvent.timestamp >= last_24h)
    )).scalar() or 0

    logs_1h = (await db.execute(
        select(func.count(LogEvent.id)).where(LogEvent.timestamp >= last_1h)
    )).scalar() or 0

    # Rules
    total_rules = (await db.execute(
        select(func.count(DetectionRule.id))
    )).scalar() or 0

    enabled_rules = (await db.execute(
        select(func.count(DetectionRule.id)).where(DetectionRule.enabled == True)
    )).scalar() or 0

    # Severity breakdown
    sev_result = await db.execute(
        select(Alert.severity, func.count(Alert.id))
        .where(Alert.status == AlertStatus.OPEN)
        .group_by(Alert.severity)
    )
    by_severity = {r[0]: r[1] for r in sev_result.all()}

    # Top sources
    top_sources = await db.execute(
        select(LogEvent.source, func.count(LogEvent.id))
        .where(LogEvent.timestamp >= last_24h)
        .group_by(LogEvent.source)
        .order_by(func.count(LogEvent.id).desc())
        .limit(5)
    )

    # Top alerted hosts
    top_hosts = await db.execute(
        select(Alert.hostname, func.count(Alert.id))
        .where(Alert.created_at >= last_24h)
        .group_by(Alert.hostname)
        .order_by(func.count(Alert.id).desc())
        .limit(5)
    )

    # Recent alerts
    recent = await db.execute(
        select(Alert).where(Alert.status == AlertStatus.OPEN)
        .order_by(Alert.created_at.desc()).limit(5)
    )
    recent_alerts = recent.scalars().all()

    return {
        "timestamp": now.isoformat(),
        "alerts": {
            "open": open_alerts,
            "critical": critical_alerts,
            "last_24h": alerts_24h,
            "by_severity": by_severity,
        },
        "logs": {
            "last_24h": logs_24h,
            "last_1h": logs_1h,
            "eps": round(logs_1h / 3600, 2),
        },
        "rules": {
            "total": total_rules,
            "enabled": enabled_rules,
        },
        "top_sources": [{"source": r[0], "count": r[1]} for r in top_sources.all()],
        "top_hosts": [{"hostname": r[0], "count": r[1]} for r in top_hosts.all()],
        "recent_alerts": [
            {
                "id": a.id,
                "title": a.rule_name,
                "severity": a.severity,
                "hostname": a.hostname,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in recent_alerts
        ],
    }


@router.get("/stats/timeline")
async def timeline(
    hours: int = 24,
    interval: str = "1h",
    db: AsyncSession = Depends(get_db),
):
    """Get alert/log timeline for charts."""
    from sqlalchemy import text

    since = datetime.utcnow() - timedelta(hours=hours)

    # Simple hourly bucketing using SQLite strftime
    result = await db.execute(
        select(
            func.strftime("%Y-%m-%dT%H:00:00", Alert.created_at).label("bucket"),
            Alert.severity,
            func.count(Alert.id).label("count"),
        )
        .where(Alert.created_at >= since)
        .group_by("bucket", Alert.severity)
        .order_by("bucket")
    )

    timeline_data = {}
    for row in result.all():
        bucket = row[0]
        if bucket not in timeline_data:
            timeline_data[bucket] = {"timestamp": bucket, "critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
        timeline_data[bucket][row[1]] = row[2]

    return list(timeline_data.values())
