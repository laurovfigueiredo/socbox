"""
SOCBox Rule Engine
Supports Sigma-compatible YAML detection rules
"""

import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from .database import DetectionRule, Alert, AlertStatus, LogEvent, get_session_factory
from .config import settings

logger = logging.getLogger("socbox.rules")


class RuleCondition:
    """Compiled detection condition."""

    def __init__(self, filters: Dict[str, Any], condition_type: str = "all"):
        self.filters = filters
        self.condition_type = condition_type  # all, any, not

    def matches(self, event: Dict[str, Any]) -> bool:
        results = []
        for field, value in self.filters.items():
            event_value = self._get_field(event, field)
            results.append(self._match_value(event_value, value))

        if self.condition_type == "any":
            return any(results)
        elif self.condition_type == "not":
            return not any(results)
        else:  # all
            return all(results)

    def _get_field(self, event: Dict, field: str) -> Any:
        """Get nested field from event using dot notation."""
        parts = field.split(".")
        val = event
        for p in parts:
            if isinstance(val, dict):
                val = val.get(p)
            else:
                return None
        return val

    def _match_value(self, event_val: Any, rule_val: Any) -> bool:
        if event_val is None:
            return False

        event_str = str(event_val).lower()

        if isinstance(rule_val, list):
            return any(self._match_single(event_str, str(v).lower()) for v in rule_val)
        elif isinstance(rule_val, dict):
            if "contains" in rule_val:
                terms = rule_val["contains"]
                if isinstance(terms, list):
                    return any(t.lower() in event_str for t in terms)
                return str(terms).lower() in event_str
            elif "startswith" in rule_val:
                terms = rule_val["startswith"]
                if isinstance(terms, list):
                    return any(event_str.startswith(t.lower()) for t in terms)
                return event_str.startswith(str(terms).lower())
            elif "endswith" in rule_val:
                terms = rule_val["endswith"]
                if isinstance(terms, list):
                    return any(event_str.endswith(t.lower()) for t in terms)
                return event_str.endswith(str(terms).lower())
            elif "regex" in rule_val:
                try:
                    return bool(re.search(rule_val["regex"], event_str, re.IGNORECASE))
                except re.error:
                    return False
            elif "gt" in rule_val:
                try:
                    return float(event_val) > float(rule_val["gt"])
                except (ValueError, TypeError):
                    return False
            elif "lt" in rule_val:
                try:
                    return float(event_val) < float(rule_val["lt"])
                except (ValueError, TypeError):
                    return False
        else:
            return self._match_single(event_str, str(rule_val).lower())

        return False

    def _match_single(self, event_str: str, pattern: str) -> bool:
        """Match with wildcard support (* and ?)."""
        if "*" in pattern or "?" in pattern:
            regex = re.escape(pattern).replace(r"\*", ".*").replace(r"\?", ".")
            return bool(re.match(f"^{regex}$", event_str, re.IGNORECASE))
        return pattern in event_str


class ParsedRule:
    """A fully parsed and compiled detection rule."""

    def __init__(self, rule_data: Dict[str, Any], source_path: str = ""):
        self.rule_id: str = rule_data.get("id", "")
        self.name: str = rule_data.get("title", "Unnamed Rule")
        self.description: str = rule_data.get("description", "")
        self.author: str = rule_data.get("author", "")
        self.version: str = rule_data.get("version", "1.0")
        self.severity: str = rule_data.get("level", "medium").lower()
        self.category: str = rule_data.get("category", "generic")
        self.tags: List[str] = rule_data.get("tags", [])
        self.mitre_attack: List[str] = []
        self.enabled: bool = rule_data.get("enabled", True)
        self.source_path: str = source_path
        self.raw_yaml: str = yaml.dump(rule_data)

        # Extract MITRE ATT&CK from tags
        for tag in self.tags:
            if tag.startswith("attack."):
                self.mitre_attack.append(tag.replace("attack.", "").upper())

        # Compile detection conditions
        self.conditions: List[RuleCondition] = []
        detection = rule_data.get("detection", {})
        self._compile_detection(detection)

        # Aggregation window for counting events
        self.timeframe: Optional[int] = None  # seconds
        timeframe_str = rule_data.get("timeframe", "")
        if timeframe_str:
            self.timeframe = self._parse_timeframe(timeframe_str)

        self.threshold: int = rule_data.get("threshold", 1)

    def _compile_detection(self, detection: Dict[str, Any]):
        """Compile detection block into conditions."""
        if not detection:
            return

        condition_str = detection.get("condition", "selection")

        for key, val in detection.items():
            if key == "condition":
                continue
            if isinstance(val, dict):
                cond_type = "all"
                if "|" in condition_str:
                    cond_type = "any"
                self.conditions.append(RuleCondition(val, cond_type))

    def _parse_timeframe(self, tf: str) -> int:
        """Parse timeframe string (e.g., '5m', '1h', '30s') to seconds."""
        match = re.match(r"(\d+)([smhd])", tf.lower())
        if not match:
            return 60
        val, unit = int(match.group(1)), match.group(2)
        multipliers = {"s": 1, "m": 60, "h": 3600, "d": 86400}
        return val * multipliers.get(unit, 60)

    def matches(self, event: Dict[str, Any]) -> bool:
        """Check if an event matches this rule."""
        if not self.enabled or not self.conditions:
            return False
        return all(cond.matches(event) for cond in self.conditions)


class RuleEngine:
    """
    SOCBox Rule Engine
    Loads, manages and evaluates detection rules against log events.
    """

    def __init__(self):
        self.rules: Dict[str, ParsedRule] = {}
        self._session_factory = get_session_factory()

    async def load_rules_from_db(self):
        """Load all enabled rules from database."""
        async with self._session_factory() as session:
            result = await session.execute(
                select(DetectionRule).where(DetectionRule.enabled == True)
            )
            db_rules = result.scalars().all()

        loaded = 0
        for db_rule in db_rules:
            try:
                rule_data = yaml.safe_load(db_rule.rule_yaml)
                parsed = ParsedRule(rule_data, db_rule.file_path or "")
                self.rules[parsed.rule_id] = parsed
                loaded += 1
            except Exception as e:
                logger.error(f"Failed to load rule {db_rule.rule_id}: {e}")

        logger.info(f"Loaded {loaded} rules from database")

    async def load_rules_from_directory(self, rules_dir: str):
        """Scan directory for YAML rule files and load them."""
        rules_path = Path(rules_dir)
        if not rules_path.exists():
            logger.warning(f"Rules directory not found: {rules_dir}")
            return

        loaded = 0
        for yaml_file in rules_path.rglob("*.yml"):
            try:
                with open(yaml_file) as f:
                    rule_data = yaml.safe_load(f)

                if not isinstance(rule_data, dict):
                    continue

                parsed = ParsedRule(rule_data, str(yaml_file))
                if not parsed.rule_id:
                    logger.warning(f"Rule without ID in {yaml_file}, skipping")
                    continue

                self.rules[parsed.rule_id] = parsed
                await self._sync_rule_to_db(parsed)
                loaded += 1
            except Exception as e:
                logger.error(f"Error loading rule file {yaml_file}: {e}")

        logger.info(f"Loaded {loaded} rules from {rules_dir}")

    async def _sync_rule_to_db(self, rule: ParsedRule):
        """Upsert rule into database."""
        async with self._session_factory() as session:
            existing = await session.execute(
                select(DetectionRule).where(DetectionRule.rule_id == rule.rule_id)
            )
            db_rule = existing.scalar_one_or_none()

            if db_rule:
                db_rule.name = rule.name
                db_rule.description = rule.description
                db_rule.severity = rule.severity
                db_rule.category = rule.category
                db_rule.tags = rule.tags
                db_rule.mitre_attack = rule.mitre_attack
                db_rule.rule_yaml = rule.raw_yaml
                db_rule.file_path = rule.source_path
                db_rule.updated_at = datetime.utcnow()
            else:
                db_rule = DetectionRule(
                    rule_id=rule.rule_id,
                    name=rule.name,
                    description=rule.description,
                    author=rule.author,
                    version=rule.version,
                    severity=rule.severity,
                    category=rule.category,
                    tags=rule.tags,
                    mitre_attack=rule.mitre_attack,
                    enabled=rule.enabled,
                    rule_yaml=rule.raw_yaml,
                    file_path=rule.source_path,
                )
                session.add(db_rule)

            await session.commit()

    async def evaluate(self, event: Dict[str, Any]) -> List[str]:
        """
        Evaluate an event against all loaded rules.
        Returns list of triggered rule IDs.
        """
        triggered = []
        for rule_id, rule in self.rules.items():
            try:
                if rule.matches(event):
                    triggered.append(rule_id)
                    await self._create_alert(rule, event)
            except Exception as e:
                logger.debug(f"Error evaluating rule {rule_id}: {e}")
        return triggered

    async def _create_alert(self, rule: ParsedRule, event: Dict[str, Any]):
        """Create or update an alert for a matched rule."""
        async with self._session_factory() as session:
            # Check for existing open alert for same rule+host
            hostname = event.get("hostname", "unknown")
            existing = await session.execute(
                select(Alert).where(
                    Alert.rule_id == rule.rule_id,
                    Alert.hostname == hostname,
                    Alert.status.in_([AlertStatus.OPEN, AlertStatus.IN_PROGRESS]),
                ).order_by(Alert.created_at.desc()).limit(1)
            )
            alert = existing.scalar_one_or_none()

            if alert:
                # Update existing alert
                alert.count += 1
                alert.last_seen = datetime.utcnow()
                evidence = alert.evidence or []
                evidence.append({
                    "timestamp": event.get("timestamp", datetime.utcnow().isoformat()),
                    "message": event.get("message", ""),
                    "source": event.get("source", ""),
                })
                alert.evidence = evidence[-50:]  # keep last 50 evidences
            else:
                # Create new alert
                alert = Alert(
                    rule_id=rule.rule_id,
                    rule_name=rule.name,
                    severity=rule.severity,
                    status=AlertStatus.OPEN,
                    title=rule.name,
                    description=rule.description,
                    source=event.get("source", ""),
                    hostname=hostname,
                    mitre_attack=rule.mitre_attack,
                    tags=rule.tags,
                    evidence=[{
                        "timestamp": event.get("timestamp", datetime.utcnow().isoformat()),
                        "message": event.get("message", ""),
                        "source": event.get("source", ""),
                    }],
                    context=event.get("parsed", {}),
                )
                session.add(alert)

                # Update rule hit count
                db_rule = await session.execute(
                    select(DetectionRule).where(DetectionRule.rule_id == rule.rule_id)
                )
                db_rule_obj = db_rule.scalar_one_or_none()
                if db_rule_obj:
                    db_rule_obj.hit_count += 1
                    db_rule_obj.last_hit = datetime.utcnow()

            await session.commit()
            logger.warning(f"🚨 ALERT [{rule.severity.upper()}] {rule.name} on {hostname}")

    async def get_rule(self, rule_id: str) -> Optional[ParsedRule]:
        return self.rules.get(rule_id)

    def get_all_rules(self) -> List[ParsedRule]:
        return list(self.rules.values())

    async def reload(self):
        """Reload all rules."""
        self.rules.clear()
        await self.load_rules_from_directory(settings.RULES_DIR)
        await self.load_rules_from_db()
