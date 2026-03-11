"""Syslog RFC 3164 / RFC 5424 parser"""

import re
import socket
from datetime import datetime
from typing import Any, Dict, Optional


SYSLOG_SEVERITY = {
    0: "critical", 1: "critical", 2: "critical",
    3: "high", 4: "medium", 5: "medium",
    6: "info", 7: "info",
}

RFC3164_RE = re.compile(
    r"^(?:<(\d{1,3})>)?"                              # priority
    r"(\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+"     # timestamp
    r"(\S+)\s+"                                        # hostname
    r"(?:(\w[\w\-\.\/]*)(?:\[(\d+)\])?):\s*"          # program[pid]:
    r"(.*)$",                                          # message
    re.DOTALL,
)

RFC5424_RE = re.compile(
    r"^<(\d{1,3})>(\d)\s+"                            # priority, version
    r"(\S+)\s+"                                        # timestamp
    r"(\S+)\s+"                                        # hostname
    r"(\S+)\s+"                                        # appname
    r"(\S+)\s+"                                        # procid
    r"(\S+)\s+"                                        # msgid
    r"(?:\[.*?\]|-)\s*"                                # structured data
    r"(.*)$",                                          # message
    re.DOTALL,
)

CURRENT_YEAR = datetime.utcnow().year


class SyslogParser:

    def parse(self, line: str) -> Dict[str, Any]:
        result = self._try_rfc5424(line)
        if result:
            return result
        result = self._try_rfc3164(line)
        if result:
            return result
        return {
            "message": line,
            "severity": "info",
            "hostname": socket.gethostname(),
            "program": "",
            "timestamp": datetime.utcnow().isoformat(),
        }

    def _try_rfc3164(self, line: str) -> Optional[Dict]:
        m = RFC3164_RE.match(line)
        if not m:
            return None

        priority = int(m.group(1)) if m.group(1) else 13
        severity_code = priority & 0x07
        severity = SYSLOG_SEVERITY.get(severity_code, "info")

        try:
            ts = datetime.strptime(
                f"{CURRENT_YEAR} {m.group(2)}", "%Y %b %d %H:%M:%S"
            )
            timestamp = ts.isoformat()
        except ValueError:
            timestamp = datetime.utcnow().isoformat()

        return {
            "priority": priority,
            "timestamp": timestamp,
            "hostname": m.group(3),
            "program": m.group(4) or "",
            "pid": int(m.group(5)) if m.group(5) else None,
            "message": m.group(6).strip(),
            "severity": severity,
            "facility": priority >> 3,
        }

    def _try_rfc5424(self, line: str) -> Optional[Dict]:
        m = RFC5424_RE.match(line)
        if not m:
            return None

        priority = int(m.group(1))
        severity_code = priority & 0x07
        severity = SYSLOG_SEVERITY.get(severity_code, "info")

        ts_raw = m.group(3)
        try:
            ts = datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))
            timestamp = ts.isoformat()
        except Exception:
            timestamp = datetime.utcnow().isoformat()

        pid = m.group(6)
        return {
            "priority": priority,
            "timestamp": timestamp,
            "hostname": m.group(4),
            "program": m.group(5),
            "pid": int(pid) if pid and pid != "-" else None,
            "message": m.group(8).strip(),
            "severity": severity,
            "facility": priority >> 3,
        }
