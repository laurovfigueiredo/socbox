#!/bin/bash
# SOCBox Installation Script
# Usage: curl -fsSL https://raw.githubusercontent.com/yourusername/socbox/main/install.sh | sudo bash

set -e

SOCBOX_VERSION="1.0.0"
SOCBOX_REPO="https://github.com/yourusername/socbox"
SOCBOX_USER="socbox"
VENV_DIR="/opt/socbox/venv"
INSTALL_DIR="/usr/lib/socbox"

# Colors
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; BOLD='\033[1m'; NC='\033[0m'

log()  { echo -e "${GREEN}[SOCBox]${NC} $*"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $*"; }
err()  { echo -e "${RED}[ERROR]${NC} $*"; exit 1; }
step() { echo -e "\n${CYAN}${BOLD}━━━ $* ━━━${NC}"; }

# Header
echo -e "${CYAN}${BOLD}"
cat << 'EOF'
  ██████╗  ██████╗  ██████╗██████╗  ██████╗ ██╗  ██╗
 ██╔════╝ ██╔═══██╗██╔════╝██╔══██╗██╔═══██╗╚██╗██╔╝
 ╚█████╗  ██║   ██║██║     ██████╔╝██║   ██║ ╚███╔╝ 
  ╚═══██╗ ██║   ██║██║     ██╔══██╗██║   ██║ ██╔██╗ 
 ██████╔╝ ╚██████╔╝╚██████╗██████╔╝╚██████╔╝██╔╝ ██╗
 ╚═════╝   ╚═════╝  ╚═════╝╚═════╝  ╚═════╝ ╚═╝  ╚═╝
EOF
echo -e "${NC}"
echo -e " ${BOLD}Security Operations Center Platform v${SOCBOX_VERSION}${NC}"
echo ""

# Check root
[ "$(id -u)" -ne 0 ] && err "This script must be run as root (sudo)"

# Check OS
if ! command -v apt-get &>/dev/null; then
  err "This installer requires a Debian/Ubuntu system with apt-get"
fi

step "Checking prerequisites"

# Check Python 3.10+
if ! python3 -c "import sys; exit(0 if sys.version_info >= (3,10) else 1)" 2>/dev/null; then
  log "Installing Python 3.10+..."
  apt-get update -qq && apt-get install -y -qq python3 python3-pip python3-venv
fi

log "Python: $(python3 --version)"

step "Creating system user"
if ! id "$SOCBOX_USER" &>/dev/null; then
  useradd --system --no-create-home --shell /usr/sbin/nologin \
    --home /var/lib/socbox --comment "SOCBox Security Platform" \
    --user-group "$SOCBOX_USER"
  log "User $SOCBOX_USER created"
else
  log "User $SOCBOX_USER already exists"
fi

step "Creating directories"
for dir in /var/lib/socbox /var/log/socbox /etc/socbox/rules /etc/socbox/rules/linux \
           /etc/socbox/rules/network /etc/socbox/rules/web /etc/socbox/rules/windows \
           /usr/share/socbox/web/templates /usr/share/socbox/web/static \
           /usr/share/socbox/dashboards "$INSTALL_DIR" /opt/socbox; do
  mkdir -p "$dir"
done

chown -R $SOCBOX_USER:$SOCBOX_USER /var/lib/socbox /var/log/socbox
chmod 750 /var/lib/socbox /var/log/socbox

step "Installing Python virtual environment"
python3 -m venv "$VENV_DIR"
"$VENV_DIR/bin/pip" install --quiet --upgrade pip wheel

log "Installing Python packages..."
"$VENV_DIR/bin/pip" install --quiet \
  "fastapi>=0.104" \
  "uvicorn[standard]>=0.24" \
  "sqlalchemy>=2.0" \
  "aiosqlite>=0.19" \
  "pydantic-settings>=2.0" \
  "pyyaml>=6.0" \
  "aiofiles>=23.0" \
  "aiohttp>=3.9" \
  "python-multipart>=0.0.6" \
  "jinja2>=3.1"

log "Python packages installed"

step "Installing SOCBox application"
# Clone or copy source
if command -v git &>/dev/null && [ ! -d "$INSTALL_DIR/socbox" ]; then
  git clone --quiet "$SOCBOX_REPO" /tmp/socbox-src 2>/dev/null || true
fi

# If we have source in /tmp/socbox-src, copy it
if [ -d /tmp/socbox-src/src/socbox ]; then
  cp -r /tmp/socbox-src/src/socbox "$INSTALL_DIR/"
  cp -r /tmp/socbox-src/rules/* /etc/socbox/rules/ 2>/dev/null || true
  cp -r /tmp/socbox-src/web/* /usr/share/socbox/web/ 2>/dev/null || true
  cp -r /tmp/socbox-src/dashboards/* /usr/share/socbox/dashboards/ 2>/dev/null || true
fi

step "Creating launcher scripts"

cat > /usr/bin/socbox-server << LAUNCHER
#!/bin/bash
source $VENV_DIR/bin/activate
export PYTHONPATH=$INSTALL_DIR
exec python3 -m socbox.main "\$@"
LAUNCHER
chmod +x /usr/bin/socbox-server

# Install socboxctl
if [ -f /tmp/socbox-src/scripts/socboxctl ]; then
  cp /tmp/socbox-src/scripts/socboxctl /usr/bin/socboxctl
fi
chmod +x /usr/bin/socboxctl 2>/dev/null || true

step "Creating configuration"
if [ ! -f /etc/socbox/socbox.env ]; then
  cat > /etc/socbox/socbox.env << 'CONFIG'
HOST=0.0.0.0
PORT=8765
DEBUG=false
SECRET_KEY=CHANGE_ME_IN_PRODUCTION
DATA_DIR=/var/lib/socbox
LOG_DIR=/var/log/socbox
RULES_DIR=/etc/socbox/rules
WEB_DIR=/usr/share/socbox/web
PYTHONPATH=/usr/lib/socbox
WAZUH_ENABLED=false
ZABBIX_ENABLED=false
CONFIG
  chown root:$SOCBOX_USER /etc/socbox/socbox.env
  chmod 640 /etc/socbox/socbox.env
  warn "Default config created at /etc/socbox/socbox.env - please review it!"
fi

step "Installing systemd service"
if [ -f /tmp/socbox-src/systemd/socbox.service ]; then
  cp /tmp/socbox-src/systemd/socbox.service /etc/systemd/system/
fi
systemctl daemon-reload
systemctl enable socbox.service
systemctl restart socbox.service

sleep 2

step "Installation Complete!"
echo ""
echo -e "  ${GREEN}✅ SOCBox is now running!${NC}"
echo ""
echo -e "  ${BOLD}Web UI:${NC}     http://$(hostname -I | awk '{print $1}'):8765"
echo -e "  ${BOLD}API:${NC}        http://localhost:8765/api/v1"
echo -e "  ${BOLD}Config:${NC}     /etc/socbox/socbox.env"
echo -e "  ${BOLD}Rules:${NC}      /etc/socbox/rules/"
echo -e "  ${BOLD}Logs:${NC}       /var/log/socbox/"
echo ""
echo -e "  ${BOLD}Grafana Integration:${NC}"
echo "  1. grafana-cli plugins install simpod-json-datasource"
echo "  2. Restart Grafana: systemctl restart grafana-server"
echo "  3. Add datasource: http://localhost:8765/grafana (type: SimpleJSON)"
echo "  4. Import: /usr/share/socbox/dashboards/socbox-overview.json"
echo ""
echo -e "  ${BOLD}CLI Tool:${NC}   socboxctl help"
echo ""
echo -e "  ${YELLOW}⚠️  Edit /etc/socbox/socbox.env to configure Wazuh/Zabbix!${NC}"
echo ""

# Check if service is running
if systemctl is-active --quiet socbox; then
  echo -e "  ${GREEN}● SOCBox service: RUNNING${NC}"
else
  echo -e "  ${RED}✗ SOCBox service: NOT RUNNING - check logs:${NC}"
  echo "    journalctl -u socbox -n 20"
fi
