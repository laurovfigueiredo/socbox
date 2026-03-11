"""SOCBox Configuration"""

import os
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8765
    DEBUG: bool = False
    SECRET_KEY: str = "socbox-change-in-production"

    # Paths
    DATA_DIR: str = "/var/lib/socbox"
    LOG_DIR: str = "/var/log/socbox"
    RULES_DIR: str = "/etc/socbox/rules"
    CONFIG_DIR: str = "/etc/socbox"
    WEB_DIR: str = "/usr/share/socbox/web"

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///var/lib/socbox/socbox.db"

    # Log Ingestion
    WATCHED_LOG_FILES: List[str] = [
        "/var/log/syslog",
        "/var/log/auth.log",
        "/var/log/kern.log",
        "/var/log/dpkg.log",
        "/var/log/nginx/access.log",
        "/var/log/nginx/error.log",
        "/var/log/apache2/access.log",
        "/var/log/apache2/error.log",
        "/var/log/wazuh/ossec.log",
    ]
    SYSLOG_UDP_PORT: int = 514
    SYSLOG_TCP_PORT: int = 1514

    # Wazuh Integration
    WAZUH_ENABLED: bool = False
    WAZUH_API_URL: str = "https://localhost:55000"
    WAZUH_API_USER: str = "wazuh"
    WAZUH_API_PASSWORD: str = ""
    WAZUH_OPENSEARCH_URL: str = "https://localhost:9200"
    WAZUH_OPENSEARCH_USER: str = "admin"
    WAZUH_OPENSEARCH_PASSWORD: str = ""
    WAZUH_INDEX_PATTERN: str = "wazuh-alerts-4.x-*"

    # Zabbix Integration
    ZABBIX_ENABLED: bool = False
    ZABBIX_API_URL: str = "http://localhost/zabbix"
    ZABBIX_API_USER: str = "Admin"
    ZABBIX_API_PASSWORD: str = ""

    # Grafana Integration
    GRAFANA_URL: str = "http://localhost:3000"
    GRAFANA_API_KEY: str = ""

    # Alert Settings
    ALERT_RETENTION_DAYS: int = 90
    LOG_RETENTION_DAYS: int = 30
    MAX_EVENTS_PER_SECOND: int = 10000

    # Notifications
    SMTP_ENABLED: bool = False
    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = "socbox@localhost"
    NOTIFY_EMAILS: List[str] = []

    WEBHOOK_ENABLED: bool = False
    WEBHOOK_URL: str = ""

    class Config:
        env_file = "/etc/socbox/socbox.env"
        env_file_encoding = "utf-8"
        case_sensitive = True


settings = Settings()


def get_db_url() -> str:
    db_path = Path(settings.DATA_DIR) / "socbox.db"
    return f"sqlite+aiosqlite:///{db_path}"
