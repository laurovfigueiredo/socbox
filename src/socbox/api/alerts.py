"""Alerts API endpoints"""

from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import Alert, AlertStatus, get_db

router = APIRouter()


class AlertUpdate(BaseModel):
    status: Optional[str] = None
    assigned_to: Optional[str] = None
    notes: Optional[str] = None
    false_positive_reason: Optional[str] = None


class AlertResponse(BaseModel):
    id: int
    rule_id: str
    rule_name: str
    severity: str
    status: str
    title: str
    description: Optional[str]
    hostname: Optional[str]
    source: Optional[str]
    mitre_attack: list
    tags: list
    count: int
    first_seen: datetime
    last_seen: datetime
    assigned_to: Optional[str]
    notes: Optional[str]
    evidence: list
    created_at: datetime

    class Config:
        from_attributes = True


@router.get("/alerts", response_model=dict)
async def list_alerts(
    status: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    hostname: Optional[str] = Query(None),
    rule_id: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(50, le=500),
    offset: int = Query(0),
    hours: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    q = select(Alert).order_by(Alert.created_at.desc())

    if status:
        q = q.where(Alert.status == status)
    if severity:
        q = q.where(Alert.severity == severity)
    if hostname:
        q = q.where(Alert.hostname.ilike(f"%{hostname}%"))
    if rule_id:
        q = q.where(Alert.rule_id == rule_id)
    if search:
        q = q.where(Alert.title.ilike(f"%{search}%"))
    if hours:
        since = datetime.utcnow() - timedelta(hours=hours)
        q = q.where(Alert.created_at >= since)

    total_q = select(func.count()).select_from(q.subquery())
    total = (await db.execute(total_q)).scalar() or 0

    result = await db.execute(q.offset(offset).limit(limit))
    alerts = result.scalars().all()

    return {
        "total": total,
        "offset": offset,
        "limit": limit,
        "alerts": [
            {
                "id": a.id,
                "rule_id": a.rule_id,
                "rule_name": a.rule_name,
                "severity": a.severity,
                "status": a.status,
                "title": a.title,
                "description": a.description,
                "hostname": a.hostname,
                "source": a.source,
                "mitre_attack": a.mitre_attack or [],
                "tags": a.tags or [],
                "count": a.count,
                "first_seen": a.first_seen.isoformat() if a.first_seen else None,
                "last_seen": a.last_seen.isoformat() if a.last_seen else None,
                "assigned_to": a.assigned_to,
                "notes": a.notes,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in alerts
        ],
    }


@router.get("/alerts/{alert_id}")
async def get_alert(alert_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


@router.patch("/alerts/{alert_id}")
async def update_alert(
    alert_id: int,
    data: AlertUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    if data.status:
        valid_statuses = [s.value for s in AlertStatus]
        if data.status not in valid_statuses:
            raise HTTPException(status_code=400, detail=f"Invalid status. Valid: {valid_statuses}")
        alert.status = data.status
        if data.status == AlertStatus.RESOLVED:
            alert.resolved_at = datetime.utcnow()

    if data.assigned_to is not None:
        alert.assigned_to = data.assigned_to
    if data.notes is not None:
        alert.notes = data.notes
    if data.false_positive_reason is not None:
        alert.false_positive_reason = data.false_positive_reason

    alert.updated_at = datetime.utcnow()
    await db.commit()
    return {"message": "Alert updated", "id": alert_id}


@router.delete("/alerts/{alert_id}")
async def delete_alert(alert_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    await db.delete(alert)
    await db.commit()
    return {"message": "Alert deleted"}


@router.post("/alerts/bulk-action")
async def bulk_action(
    action: str,
    alert_ids: List[int],
    notes: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    valid_actions = ["acknowledge", "resolve", "false_positive", "delete"]
    if action not in valid_actions:
        raise HTTPException(status_code=400, detail=f"Invalid action. Valid: {valid_actions}")

    updated = 0
    for aid in alert_ids:
        result = await db.execute(select(Alert).where(Alert.id == aid))
        alert = result.scalar_one_or_none()
        if alert:
            if action == "acknowledge":
                alert.status = AlertStatus.ACKNOWLEDGED
            elif action == "resolve":
                alert.status = AlertStatus.RESOLVED
                alert.resolved_at = datetime.utcnow()
            elif action == "false_positive":
                alert.status = AlertStatus.FALSE_POSITIVE
                if notes:
                    alert.false_positive_reason = notes
            elif action == "delete":
                await db.delete(alert)
            if notes and action != "false_positive":
                alert.notes = notes
            updated += 1

    await db.commit()
    return {"message": f"{action} applied to {updated} alerts"}
