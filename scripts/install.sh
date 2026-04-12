#!/bin/bash
# ══════════════════════════════════════════════════════════
# PentestHub - Installation Script for Kali Linux
# ══════════════════════════════════════════════════════════

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

INSTALL_DIR="/opt/pentesthub"
BIN_LINK="/usr/local/bin/pentesthub"
SERVICE_FILE="/etc/systemd/system/pentesthub.service"
VERSION="1.0.0"

echo -e "${CYAN}"
echo "  ╔══════════════════════════════════════════════════════╗"
echo "  ║           PentestHub v${VERSION} Installer               ║"
echo "  ║   Automated Pentesting Platform for Kali Linux      ║"
echo "  ╚══════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Check root
if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}[!] Este script precisa ser executado como root (sudo)${NC}"
    exit 1
fi

# Check OS
if ! grep -qi "kali\|debian\|ubuntu" /etc/os-release 2>/dev/null; then
    echo -e "${YELLOW}[!] Sistema nao e Kali/Debian/Ubuntu. Continuando mesmo assim...${NC}"
fi

echo -e "${BLUE}[*] Atualizando repositorios...${NC}"
apt-get update -qq

echo -e "${BLUE}[*] Instalando dependencias do sistema...${NC}"
apt-get install -y -qq python3 python3-pip python3-venv git curl wget \
    libffi-dev libcairo2-dev libpango1.0-dev libgdk-pixbuf2.0-dev \
    2>/dev/null || true

echo -e "${BLUE}[*] Criando diretorio de instalacao: ${INSTALL_DIR}${NC}"
mkdir -p "${INSTALL_DIR}"
mkdir -p /tmp/pentesthub-results
mkdir -p /tmp/pentesthub-reports

# Copy files or clone
if [ -d "pentesthub" ]; then
    echo -e "${BLUE}[*] Copiando arquivos do projeto...${NC}"
    cp -r . "${INSTALL_DIR}/"
elif [ -n "$PENTESTHUB_REPO" ]; then
    echo -e "${BLUE}[*] Clonando repositorio...${NC}"
    git clone "$PENTESTHUB_REPO" "${INSTALL_DIR}/"
else
    echo -e "${BLUE}[*] Copiando arquivos locais...${NC}"
    cp -r "$(dirname "$0")/.." "${INSTALL_DIR}/"
fi

echo -e "${BLUE}[*] Criando ambiente virtual Python...${NC}"
cd "${INSTALL_DIR}"
python3 -m venv venv
source venv/bin/activate

echo -e "${BLUE}[*] Instalando dependencias Python...${NC}"
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt 2>/dev/null || pip install --quiet flask flask-socketio gevent gevent-websocket jinja2 markdown python-dotenv

# Try to install weasyprint (optional, may fail on some systems)
pip install --quiet weasyprint 2>/dev/null || echo -e "${YELLOW}[!] weasyprint nao instalado (relatorios PDF indisponiveis, HTML funcionara normalmente)${NC}"

echo -e "${BLUE}[*] Criando link simbolico...${NC}"
cat > "${BIN_LINK}" << 'LAUNCHER'
#!/bin/bash
cd /opt/pentesthub
source venv/bin/activate
export PENTESTHUB_HOST="${PENTESTHUB_HOST:-0.0.0.0}"
export PENTESTHUB_PORT="${PENTESTHUB_PORT:-5000}"
python3 -m pentesthub.app "$@"
LAUNCHER
chmod +x "${BIN_LINK}"

echo -e "${BLUE}[*] Criando servico systemd...${NC}"
cat > "${SERVICE_FILE}" << 'SERVICE'
[Unit]
Description=PentestHub - Automated Pentesting Platform
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/pentesthub
Environment=PENTESTHUB_HOST=0.0.0.0
Environment=PENTESTHUB_PORT=5000
ExecStart=/opt/pentesthub/venv/bin/python3 -m pentesthub.app
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
SERVICE

systemctl daemon-reload
systemctl enable pentesthub

echo -e "${BLUE}[*] Instalando ferramentas de pentest comuns...${NC}"
apt-get install -y -qq \
    nmap nikto sqlmap hydra john hashcat \
    aircrack-ng wireshark-common tshark tcpdump \
    whois dnsutils curl wget httpie sslscan \
    2>/dev/null || echo -e "${YELLOW}[!] Algumas ferramentas podem nao ter sido instaladas${NC}"

# Install Go-based tools if Go is available
if command -v go &>/dev/null; then
    echo -e "${BLUE}[*] Instalando ferramentas Go (subfinder, nuclei, katana, etc.)...${NC}"
    go install -v github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest 2>/dev/null || true
    go install -v github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest 2>/dev/null || true
    go install -v github.com/projectdiscovery/katana/cmd/katana@latest 2>/dev/null || true
    go install -v github.com/tomnomnom/httprobe@latest 2>/dev/null || true
    go install -v github.com/tomnomnom/assetfinder@latest 2>/dev/null || true
    go install -v github.com/lc/gau/v2/cmd/gau@latest 2>/dev/null || true
fi

# Install pip-based tools
echo -e "${BLUE}[*] Instalando ferramentas Python (sslyze, semgrep, etc.)...${NC}"
pip install --quiet sslyze 2>/dev/null || true
pip install --quiet semgrep 2>/dev/null || true
pip install --quiet arjun 2>/dev/null || true
pip install --quiet shodan 2>/dev/null || true

echo ""
echo -e "${GREEN}  ╔══════════════════════════════════════════════════════╗"
echo -e "  ║       PentestHub instalado com sucesso!              ║"
echo -e "  ╠══════════════════════════════════════════════════════╣"
echo -e "  ║                                                      ║"
echo -e "  ║   Iniciar:  sudo pentesthub                          ║"
echo -e "  ║   Servico:  sudo systemctl start pentesthub          ║"
echo -e "  ║   URL:      http://localhost:5000                    ║"
echo -e "  ║                                                      ║"
echo -e "  ║   Ou use:   sudo systemctl start pentesthub          ║"
echo -e "  ║             para iniciar como servico                ║"
echo -e "  ║                                                      ║"
echo -e "  ╚══════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${CYAN}[*] Para iniciar agora: ${GREEN}sudo pentesthub${NC}"
echo -e "${CYAN}[*] Acessar no navegador: ${GREEN}http://localhost:5000${NC}"
echo ""
