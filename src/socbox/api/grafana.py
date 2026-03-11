"""
Grafana SimpleJSON Datasource compatibility layer.
Allows Grafana to query SOCBox data directly as a datasource.
Install plugin: grafana-simple-json-datasource
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Request
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import Alert, AlertStatus, LogEvent, DetectionRule, get_session_factory

router = APIRouter()


class TimeRange(BaseModel):
    from_: str
    to: str

    class Config:
        populate_by_name = True
        fields = {"from_": "from"}


class Target(BaseModel):
    target: str
    refId: Optional[str] = "A"
    type: Optional[str] = "timeseries"


class QueryRequest(BaseModel):
    range: Optional[Dict] = None
    targets: Optional[List[Dict]] = []
    maxDataPoints: Optional[int] = 1000


def parse_grafana_time(ts: str) -> datetime:
    try:
        if ts.endswith("Z"):
            ts = ts[:-1] + "+00:00"
        return datetime.fromisoformat(ts).replace(tzinfo=None)
    except Exception:
        return datetime.utcnow()


@router.get("/")
async def grafana_test():
    """Grafana tests this endpoint to check datasource connectivity."""
    return {"status": "ok", "datasource": "SOCBox"}


@router.post("/search")
async def grafana_search(body: Dict = None):
    """Return available metrics/series for Grafana."""
    return [
        "alerts.total",
        "alerts.open",
        "alerts.critical",
        "alerts.high",
        "alerts.medium",
        "alerts.low",
        "logs.total",
        "logs.eps",
        "logs.by_severity.critical",
        "logs.by_severity.high",
        "logs.by_severity.medium",
        "rules.enabled",
        "rules.total",
    ]


@router.post("/query")
async def grafana_query(request: Request):
    """Main Grafana query endpoint - returns time series or table data."""
    body = await request.json()
    targets = body.get("targets", [])
    time_range = body.get("range", {})

    from_dt = parse_grafana_time(time_range.get("from", ""))
    to_dt = parse_grafana_time(time_range.get("to", ""))

    results = []
    session_factory = get_session_factory()

    async with session_factory() as db:
        for target in targets:
            metric = target.get("target", "")
            target_type = target.get("type", "timeseries")

            if target_type == "table":
                data = await _get_table_data(db, metric, from_dt, to_dt)
                results.append(data)
            else:
                data = await _get_timeseries(db, metric, from_dt, to_dt)
                results.append(data)

    return results


async def _get_timeseries(db, metric: str, from_dt: datetime, to_dt: datetime) -> Dict:
    """Generate time series data for a metric."""
    datapoints = []

    if metric.startswith("alerts."):
        severity = metric.split(".")[-1] if len(metric.split(".")) > 1 else None

        q = (
            select(
                func.strftime("%Y-%m-%dT%H:00:00", Alert.created_at).label("bucket"),
                func.count(Alert.id).label("count"),
            )
            .where(Alert.created_at.between(from_dt, to_dt))
            .group_by("bucket")
            .order_by("bucket")
        )
        if severity in ["critical", "high", "medium", "low"]:
            q = q.where(Alert.severity == severity)

        result = await db.execute(q)
        for row in result.all():
            try:
                ts = datetime.fromisoformat(row[0])
                ms = int(ts.timestamp() * 1000)
                datapoints.append([row[1], ms])
            except Exception:
                pass

    elif metric.startswith("logs."):
        q = (
            select(
                func.strftime("%Y-%m-%dT%H:00:00", LogEvent.timestamp).label("bucket"),
                func.count(LogEvent.id).label("count"),
            )
            .where(LogEvent.timestamp.between(from_dt, to_dt))
            .group_by("bucket")
            .order_by("bucket")
        )

        severity = None
        if "by_severity" in metric:
            parts = metric.split(".")
            severity = parts[-1] if len(parts) > 2 else None

        if severity:
            q = q.where(LogEvent.severity == severity)

        result = await db.execute(q)
        for row in result.all():
            try:
                ts = datetime.fromisoformat(row[0])
                ms = int(ts.timestamp() * 1000)
                datapoints.append([row[1], ms])
            except Exception:
                pass

    return {"target": metric, "datapoints": datapoints}


async def _get_table_data(db, metric: str, from_dt: datetime, to_dt: datetime) -> Dict:
    """Return table-formatted data for Grafana tables."""
    if metric == "alerts.open":
        result = await db.execute(
            select(Alert)
            .where(
                Alert.status == AlertStatus.OPEN,
                Alert.created_at.between(from_dt, to_dt),
            )
            .order_by(Alert.created_at.desc())
            .limit(100)
        )
        alerts = result.scalars().all()

        columns = [
            {"text": "Time", "type": "time"},
            {"text": "Severity", "type": "string"},
            {"text": "Title", "type": "string"},
            {"text": "Host", "type": "string"},
            {"text": "Count", "type": "number"},
        ]
        rows = [
            [
                int(a.created_at.timestamp() * 1000),
                a.severity,
                a.rule_name,
                a.hostname or "",
                a.count,
            ]
            for a in alerts
        ]
        return {"columns": columns, "rows": rows, "type": "table"}

    return {"columns": [], "rows": [], "type": "table"}


@router.post("/annotations")
async def grafana_annotations(request: Request):
    """Grafana annotations endpoint - overlay events on graphs."""
    body = await request.json()
    annotation = body.get("annotation", {})
    time_range = body.get("range", {})

    from_dt = parse_grafana_time(time_range.get("from", ""))
    to_dt = parse_grafana_time(time_range.get("to", ""))

    session_factory = get_session_factory()
    results = []

    async with session_factory() as db:
        result = await db.execute(
            select(Alert)
            .where(
                Alert.severity.in_(["critical", "high"]),
                Alert.created_at.between(from_dt, to_dt),
            )
            .order_by(Alert.created_at.desc())
            .limit(50)
        )
        for alert in result.scalars().all():
            results.append({
                "annotation": annotation,
                "time": int(alert.created_at.timestamp() * 1000),
                "title": f"🚨 {alert.rule_name}",
                "tags": [alert.severity],
                "text": f"Host: {alert.hostname} | Severity: {alert.severity}",
            })

    return results
