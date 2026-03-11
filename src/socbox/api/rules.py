"""Rules API endpoints"""

from datetime import datetime
from typing import Optional

import yaml
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import DetectionRule, get_db

router = APIRouter()


class RuleCreate(BaseModel):
    rule_yaml: str


class RuleUpdate(BaseModel):
    enabled: Optional[bool] = None
    rule_yaml: Optional[str] = None


@router.get("/rules")
async def list_rules(
    category: Optional[str] = Query(None),
    enabled: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(100, le=500),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db),
):
    q = select(DetectionRule).order_by(DetectionRule.category, DetectionRule.name)

    if category:
        q = q.where(DetectionRule.category == category)
    if enabled is not None:
        q = q.where(DetectionRule.enabled == enabled)
    if search:
        q = q.where(
            DetectionRule.name.ilike(f"%{search}%") |
            DetectionRule.description.ilike(f"%{search}%")
        )

    total_q = select(func.count()).select_from(q.subquery())
    total = (await db.execute(total_q)).scalar() or 0

    result = await db.execute(q.offset(offset).limit(limit))
    rules = result.scalars().all()

    return {
        "total": total,
        "rules": [
            {
                "id": r.id,
                "rule_id": r.rule_id,
                "name": r.name,
                "description": r.description,
                "author": r.author,
                "severity": r.severity,
                "category": r.category,
                "tags": r.tags or [],
                "mitre_attack": r.mitre_attack or [],
                "enabled": r.enabled,
                "hit_count": r.hit_count,
                "last_hit": r.last_hit.isoformat() if r.last_hit else None,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rules
        ],
    }


@router.get("/rules/{rule_id}")
async def get_rule(rule_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(DetectionRule).where(DetectionRule.rule_id == rule_id)
    )
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    return {
        "id": rule.id,
        "rule_id": rule.rule_id,
        "name": rule.name,
        "description": rule.description,
        "author": rule.author,
        "version": rule.version,
        "severity": rule.severity,
        "category": rule.category,
        "tags": rule.tags,
        "mitre_attack": rule.mitre_attack,
        "enabled": rule.enabled,
        "rule_yaml": rule.rule_yaml,
        "hit_count": rule.hit_count,
        "last_hit": rule.last_hit.isoformat() if rule.last_hit else None,
        "created_at": rule.created_at.isoformat() if rule.created_at else None,
    }


@router.post("/rules")
async def create_rule(data: RuleCreate, db: AsyncSession = Depends(get_db)):
    try:
        rule_data = yaml.safe_load(data.rule_yaml)
    except yaml.YAMLError as e:
        raise HTTPException(status_code=400, detail=f"Invalid YAML: {e}")

    rule_id = rule_data.get("id")
    if not rule_id:
        raise HTTPException(status_code=400, detail="Rule must have an 'id' field")

    existing = await db.execute(
        select(DetectionRule).where(DetectionRule.rule_id == rule_id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Rule ID already exists")

    rule = DetectionRule(
        rule_id=rule_id,
        name=rule_data.get("title", rule_id),
        description=rule_data.get("description", ""),
        author=rule_data.get("author", ""),
        version=rule_data.get("version", "1.0"),
        severity=rule_data.get("level", "medium"),
        category=rule_data.get("category", "custom"),
        tags=rule_data.get("tags", []),
        mitre_attack=[t.replace("attack.", "").upper() for t in rule_data.get("tags", []) if t.startswith("attack.")],
        enabled=True,
        rule_yaml=data.rule_yaml,
    )
    db.add(rule)
    await db.commit()
    return {"message": "Rule created", "rule_id": rule_id}


@router.patch("/rules/{rule_id}")
async def update_rule(
    rule_id: str,
    data: RuleUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(DetectionRule).where(DetectionRule.rule_id == rule_id)
    )
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")

    if data.enabled is not None:
        rule.enabled = data.enabled

    if data.rule_yaml:
        try:
            rule_data = yaml.safe_load(data.rule_yaml)
        except yaml.YAMLError as e:
            raise HTTPException(status_code=400, detail=f"Invalid YAML: {e}")
        rule.rule_yaml = data.rule_yaml
        rule.name = rule_data.get("title", rule.name)
        rule.description = rule_data.get("description", rule.description)
        rule.severity = rule_data.get("level", rule.severity)

    rule.updated_at = datetime.utcnow()
    await db.commit()
    return {"message": "Rule updated"}


@router.delete("/rules/{rule_id}")
async def delete_rule(rule_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(DetectionRule).where(DetectionRule.rule_id == rule_id)
    )
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    await db.delete(rule)
    await db.commit()
    return {"message": "Rule deleted"}


@router.post("/rules/reload")
async def reload_rules():
    """Trigger reload of rules from disk."""
    # This would signal the running engine - for now returns success
    return {"message": "Rules reload triggered"}


@router.get("/rules/stats/summary")
async def rules_summary(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(DetectionRule.category, func.count(DetectionRule.id))
        .group_by(DetectionRule.category)
    )
    by_category = {r[0]: r[1] for r in result.all()}

    result2 = await db.execute(
        select(DetectionRule.severity, func.count(DetectionRule.id))
        .group_by(DetectionRule.severity)
    )
    by_severity = {r[0]: r[1] for r in result2.all()}

    total = await db.execute(select(func.count(DetectionRule.id)))
    enabled = await db.execute(
        select(func.count(DetectionRule.id)).where(DetectionRule.enabled == True)
    )

    return {
        "total": total.scalar(),
        "enabled": enabled.scalar(),
        "by_category": by_category,
        "by_severity": by_severity,
    }
