#!/bin/bash
# PentestOs - Uninstall Script

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}[!] Execute como root (sudo)${NC}"
    exit 1
fi

echo -e "${RED}[*] Desinstalando PentestOs...${NC}"

# Stop service
systemctl stop pentestos 2>/dev/null || true
systemctl disable pentestos 2>/dev/null || true

# Remove files
rm -f /etc/systemd/system/pentestos.service
rm -f /usr/local/bin/pentestos
rm -rf /opt/pentestos

systemctl daemon-reload

echo -e "${GREEN}[*] PentestOs desinstalado com sucesso.${NC}"
