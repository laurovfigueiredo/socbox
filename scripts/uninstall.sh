#!/bin/bash
# PentestHub - Uninstall Script

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}[!] Execute como root (sudo)${NC}"
    exit 1
fi

echo -e "${RED}[*] Desinstalando PentestHub...${NC}"

# Stop service
systemctl stop pentesthub 2>/dev/null || true
systemctl disable pentesthub 2>/dev/null || true

# Remove files
rm -f /etc/systemd/system/pentesthub.service
rm -f /usr/local/bin/pentesthub
rm -rf /opt/pentesthub

systemctl daemon-reload

echo -e "${GREEN}[*] PentestHub desinstalado com sucesso.${NC}"
