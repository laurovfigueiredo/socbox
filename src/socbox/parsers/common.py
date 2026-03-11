"""Common log format parsers for nginx, apache, auth.log, etc."""

import re
import socket
from datetime import datetime
from typing import Any, Dict, Optional


NGINX_RE = re.compile(
    r'(?P<ip>\S+)\s+-\s+(?P<user>\S+)\s+\[(?P<time>[^\]]+)\]\s+'
    r'"(?P<method>\S+)\s+(?P<path>\S+)\s+(?P<proto>[^"]+)"\s+'
    r'(?P<status>\d+)\s+(?P<bytes>\d+)\s+"(?P<referer>[^"]*)"\s+"(?P<ua>[^"]*)"'
)

APACHE_RE = NGINX_RE  # Same Combined Log Format

AUTH_RE = re.compile(
    r"(?P<month>\w+)\s+(?P<day>\d+)\s+(?P<time>\d{2}:\d{2}:\d{2})\s+"
    r"(?P<host>\S+)\s+(?P<program>\S+?)(?:\[(?P<pid>\d+)\])?:\s+(?P<message>.+)"
)

YEAR = datetime.utcnow().year


class CommonLogParser:

    def parse(self, line: str) -> Dict[str, Any]:
        result = self._try_nginx(line)
        if result:
            return result
        result = self._try_auth(line)
        if result:
            return result
        return {
            "message": line,
            "severity": "info",
            "hostname": socket.gethostname(),
            "program": "",
            "timestamp": datetime.utcnow().isoformat(),
        }

    def _try_nginx(self, line: str) -> Optional[Dict]:
        m = NGINX_RE.match(line)
        if not m:
            return None
        status = int(m.group("status"))
        if status >= 500:
            severity = "high"
        elif status >= 400:
            severity = "medium"
        else:
            severity = "info"

        return {
            "timestamp": self._parse_nginx_ts(m.group("time")),
            "hostname": socket.gethostname(),
            "program": "nginx",
            "severity": severity,
            "message": line,
            "client_ip": m.group("ip"),
            "http_method": m.group("method"),
            "http_path": m.group("path"),
            "http_status": status,
            "user_agent": m.group("ua"),
        }

    def _try_auth(self, line: str) -> Optional[Dict]:
        m = AUTH_RE.match(line)
        if not m:
            return None
        try:
            ts = datetime.strptime(
                f"{YEAR} {m.group('month')} {m.group('day')} {m.group('time')}",
                "%Y %b %d %H:%M:%S"
            )
        except Exception:
            ts = datetime.utcnow()

        msg = m.group("message")
        severity = "info"
        if any(kw in msg.lower() for kw in ["fail", "invalid", "error", "denied"]):
            severity = "medium"
        if any(kw in msg.lower() for kw in ["attack", "intrusion", "exploit"]):
            severity = "high"

        return {
            "timestamp": ts.isoformat(),
            "hostname": m.group("host"),
            "program": m.group("program"),
            "pid": int(m.group("pid")) if m.group("pid") else None,
            "severity": severity,
            "message": msg,
        }

    def _parse_nginx_ts(self, ts_str: str) -> str:
        try:
            ts = datetime.strptime(ts_str, "%d/%b/%Y:%H:%M:%S %z")
            return ts.isoformat()
        except Exception:
            return datetime.utcnow().isoformat()
