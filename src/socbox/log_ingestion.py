"""
SOCBox Log Ingestion Engine
Watches log files, receives syslog, and polls Wazuh/Zabbix APIs
"""

import asyncio
import json
import logging
import re
import socket
import struct
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

import aiofiles

from .config import settings
from .database import LogEvent, get_session_factory
from .parsers.syslog import SyslogParser
from .parsers.common import CommonLogParser
from .rule_engine import RuleEngine

logger = logging.getLogger("socbox.ingestion")


class LogIngestionEngine:
    """
    Main ingestion coordinator.
    Manages file watchers, syslog receivers, and external integrations.
    """

    def __init__(self):
        self.running = False
        self.rule_engine = RuleEngine()
        self.syslog_parser = SyslogParser()
        self.common_parser = CommonLogParser()
        self._session_factory = get_session_factory()
        self._file_positions: Dict[str, int] = {}
        self._tasks: List[asyncio.Task] = []

    async def start(self):
        self.running = True

        # Load rules
        await self.rule_engine.load_rules_from_directory(settings.RULES_DIR)
        await self.rule_engine.load_rules_from_db()

        # Start file watchers
        for log_file in settings.WATCHED_LOG_FILES:
            task = asyncio.create_task(self._watch_file(log_file))
            self._tasks.append(task)

        # Start syslog UDP receiver
        task = asyncio.create_task(
            self._syslog_udp_server(settings.SYSLOG_UDP_PORT)
        )
        self._tasks.append(task)

        # Start Wazuh/OpenSearch poller
        if settings.WAZUH_ENABLED:
            task = asyncio.create_task(self._wazuh_poller())
            self._tasks.append(task)

        # Start Zabbix poller
        if settings.ZABBIX_ENABLED:
            task = asyncio.create_task(self._zabbix_poller())
            self._tasks.append(task)

        # Start metric collector
        task = asyncio.create_task(self._metrics_collector())
        self._tasks.append(task)

        logger.info(
            f"Ingestion engine started. Watching {len(settings.WATCHED_LOG_FILES)} files"
        )

        await asyncio.gather(*self._tasks, return_exceptions=True)

    async def stop(self):
        self.running = False
        for task in self._tasks:
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)

    async def _watch_file(self, filepath: str):
        """Tail a log file and ingest new lines."""
        path = Path(filepath)

        while self.running:
            try:
                if not path.exists():
                    await asyncio.sleep(5)
                    continue

                current_size = path.stat().st_size
                last_pos = self._file_positions.get(filepath, current_size)

                # Detect log rotation
                if current_size < last_pos:
                    last_pos = 0
                    logger.info(f"Log rotation detected for {filepath}")

                if current_size > last_pos:
                    async with aiofiles.open(filepath, "r", errors="replace") as f:
                        await f.seek(last_pos)
                        while True:
                            line = await f.readline()
                            if not line:
                                break
                            line = line.rstrip("\n")
                            if line:
                                await self._process_line(line, filepath, "file")

                    self._file_positions[filepath] = path.stat().st_size

            except PermissionError:
                logger.warning(f"Permission denied reading {filepath}")
                await asyncio.sleep(30)
            except Exception as e:
                logger.error(f"Error watching {filepath}: {e}")

            await asyncio.sleep(1)

    async def _syslog_udp_server(self, port: int):
        """Listen for syslog messages over UDP."""
        try:
            loop = asyncio.get_event_loop()

            class SyslogProtocol(asyncio.DatagramProtocol):
                def __init__(self, engine):
                    self.engine = engine

                def datagram_received(self, data: bytes, addr):
                    try:
                        message = data.decode("utf-8", errors="replace").strip()
                        asyncio.create_task(
                            self.engine._process_line(message, f"syslog:{addr[0]}", "syslog")
                        )
                    except Exception as e:
                        logger.debug(f"Syslog parse error: {e}")

            transport, _ = await loop.create_datagram_endpoint(
                lambda: SyslogProtocol(self),
                local_addr=("0.0.0.0", port),
            )
            logger.info(f"Syslog UDP receiver listening on port {port}")

            while self.running:
                await asyncio.sleep(1)

            transport.close()
        except OSError as e:
            logger.warning(f"Could not bind syslog UDP port {port}: {e}")

    async def _wazuh_poller(self):
        """Poll Wazuh/OpenSearch for new alerts."""
        try:
            import aiohttp
            import ssl
        except ImportError:
            logger.warning("aiohttp not installed, Wazuh integration disabled")
            return

        last_timestamp = datetime.utcnow().isoformat()
        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE

        while self.running:
            try:
                query = {
                    "query": {
                        "range": {
                            "@timestamp": {"gt": last_timestamp}
                        }
                    },
                    "sort": [{"@timestamp": {"order": "asc"}}],
                    "size": 500,
                }

                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        f"{settings.WAZUH_OPENSEARCH_URL}/{settings.WAZUH_INDEX_PATTERN}/_search",
                        json=query,
                        auth=aiohttp.BasicAuth(
                            settings.WAZUH_OPENSEARCH_USER,
                            settings.WAZUH_OPENSEARCH_PASSWORD,
                        ),
                        ssl=ssl_ctx,
                        timeout=aiohttp.ClientTimeout(total=30),
                    ) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            hits = data.get("hits", {}).get("hits", [])
                            for hit in hits:
                                src = hit.get("_source", {})
                                await self._ingest_wazuh_event(src)
                                ts = src.get("@timestamp", "")
                                if ts > last_timestamp:
                                    last_timestamp = ts

            except Exception as e:
                logger.debug(f"Wazuh poll error: {e}")

            await asyncio.sleep(10)

    async def _ingest_wazuh_event(self, event: Dict):
        """Process a Wazuh alert event."""
        rule = event.get("rule", {})
        agent = event.get("agent", {})
        message = rule.get("description", event.get("full_log", "Wazuh alert"))

        parsed_event = {
            "timestamp": event.get("@timestamp", datetime.utcnow().isoformat()),
            "source": "wazuh",
            "source_type": "wazuh",
            "hostname": agent.get("name", "unknown"),
            "program": "wazuh",
            "severity": self._wazuh_level_to_severity(rule.get("level", 0)),
            "message": message,
            "raw": json.dumps(event),
            "parsed": event,
            "tags": ["wazuh"],
        }

        await self._save_event(parsed_event)
        await self.rule_engine.evaluate(parsed_event)

    def _wazuh_level_to_severity(self, level: int) -> str:
        if level >= 12:
            return "critical"
        elif level >= 9:
            return "high"
        elif level >= 6:
            return "medium"
        elif level >= 3:
            return "low"
        return "info"

    async def _zabbix_poller(self):
        """Poll Zabbix API for problems/triggers."""
        try:
            import aiohttp
        except ImportError:
            return

        auth_token = None

        while self.running:
            try:
                async with aiohttp.ClientSession() as session:
                    # Login
                    if not auth_token:
                        resp = await session.post(
                            f"{settings.ZABBIX_API_URL}/api_jsonrpc.php",
                            json={
                                "jsonrpc": "2.0",
                                "method": "user.login",
                                "params": {
                                    "user": settings.ZABBIX_API_USER,
                                    "password": settings.ZABBIX_API_PASSWORD,
                                },
                                "id": 1,
                            },
                            timeout=aiohttp.ClientTimeout(total=10),
                        )
                        data = await resp.json()
                        auth_token = data.get("result")

                    if auth_token:
                        # Get active problems
                        resp = await session.post(
                            f"{settings.ZABBIX_API_URL}/api_jsonrpc.php",
                            json={
                                "jsonrpc": "2.0",
                                "method": "problem.get",
                                "params": {
                                    "recent": True,
                                    "severities": [2, 3, 4, 5],  # warning to disaster
                                    "output": "extend",
                                    "limit": 100,
                                },
                                "auth": auth_token,
                                "id": 2,
                            },
                        )
                        data = await resp.json()
                        for problem in data.get("result", []):
                            await self._ingest_zabbix_problem(problem)

            except Exception as e:
                logger.debug(f"Zabbix poll error: {e}")
                auth_token = None

            await asyncio.sleep(30)

    async def _ingest_zabbix_problem(self, problem: Dict):
        parsed_event = {
            "timestamp": datetime.utcfromtimestamp(
                int(problem.get("clock", 0))
            ).isoformat(),
            "source": "zabbix",
            "source_type": "zabbix",
            "hostname": "zabbix",
            "program": "zabbix",
            "severity": self._zabbix_severity_map(problem.get("severity", "0")),
            "message": problem.get("name", "Zabbix Problem"),
            "raw": json.dumps(problem),
            "parsed": problem,
            "tags": ["zabbix"],
        }
        await self._save_event(parsed_event)

    def _zabbix_severity_map(self, sev: str) -> str:
        mapping = {"5": "critical", "4": "high", "3": "medium", "2": "low"}
        return mapping.get(str(sev), "info")

    async def _process_line(self, line: str, source: str, source_type: str):
        """Parse a raw log line and evaluate rules."""
        try:
            if source_type == "syslog" or "auth.log" in source or "syslog" in source:
                parsed = self.syslog_parser.parse(line)
            else:
                parsed = self.common_parser.parse(line)

            event = {
                "timestamp": parsed.get("timestamp", datetime.utcnow().isoformat()),
                "source": source,
                "source_type": source_type,
                "hostname": parsed.get("hostname", socket.gethostname()),
                "program": parsed.get("program", ""),
                "pid": parsed.get("pid"),
                "severity": parsed.get("severity", "info"),
                "message": parsed.get("message", line),
                "raw": line,
                "parsed": parsed,
                "tags": [],
            }

            await self._save_event(event)
            await self.rule_engine.evaluate(event)

        except Exception as e:
            logger.debug(f"Error processing line: {e}")

    async def _save_event(self, event: Dict):
        """Persist event to database."""
        try:
            async with self._session_factory() as session:
                log_event = LogEvent(
                    timestamp=self._parse_ts(event.get("timestamp")),
                    source=event.get("source", "")[:255],
                    source_type=event.get("source_type", "")[:50],
                    hostname=str(event.get("hostname", ""))[:255],
                    program=str(event.get("program", ""))[:255],
                    pid=event.get("pid"),
                    severity=event.get("severity", "info")[:20],
                    message=event.get("message", ""),
                    raw=event.get("raw", ""),
                    parsed=event.get("parsed", {}),
                    tags=event.get("tags", []),
                )
                session.add(log_event)
                await session.commit()
        except Exception as e:
            logger.debug(f"DB save error: {e}")

    def _parse_ts(self, ts) -> datetime:
        if isinstance(ts, datetime):
            return ts
        if isinstance(ts, str):
            try:
                return datetime.fromisoformat(ts.replace("Z", "+00:00"))
            except Exception:
                pass
        return datetime.utcnow()

    async def _metrics_collector(self):
        """Periodically collect system metrics."""
        from .database import Metric
        import os

        while self.running:
            try:
                async with self._session_factory() as session:
                    # Count events in last minute
                    from sqlalchemy import func, select, and_
                    from datetime import timedelta

                    now = datetime.utcnow()
                    one_min_ago = now - timedelta(minutes=1)

                    result = await session.execute(
                        select(func.count(LogEvent.id)).where(
                            LogEvent.ingested_at >= one_min_ago
                        )
                    )
                    eps = result.scalar() or 0

                    session.add(Metric(
                        metric_name="events_per_minute",
                        value=float(eps),
                        labels={"source": "all"},
                    ))
                    await session.commit()

            except Exception as e:
                logger.debug(f"Metrics collection error: {e}")

            await asyncio.sleep(60)

    async def ingest_raw(self, message: str, source: str = "api", source_type: str = "api"):
        """Public method to ingest a raw log line (used by API)."""
        await self._process_line(message, source, source_type)
