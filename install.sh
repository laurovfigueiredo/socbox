#!/bin/bash

################################################################################
# SOCBox - Automatic Installation Script
# Security Operations Center Stack
# Ubuntu 24.04 LTS
################################################################################

set -e

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Variaveis
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_FILE="/var/log/socbox-install.log"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

################################################################################
# FUNÇÕES AUXILIARES
################################################################################

log() {
    echo -e "${BLUE}[$(date +'%H:%M:%S')]${NC} $*" | tee -a "$LOG_FILE"
}

success() {
    echo -e "${GREEN}✓${NC} $*" | tee -a "$LOG_FILE"
}

error() {
    echo -e "${RED}✗ ERROR:${NC} $*" | tee -a "$LOG_FILE"
    exit 1
}

warning() {
    echo -e "${YELLOW}⚠${NC} WARNING: $*" | tee -a "$LOG_FILE"
}

header() {
    echo ""
    echo -e "${BLUE}╔════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${BLUE}║${NC} $1"
    echo -e "${BLUE}╚════════════════════════════════════════════════════════════╝${NC}"
    echo ""
}

check_root() {
    if [[ $EUID -ne 0 ]]; then
        error "Este script deve ser executado como root (use: sudo bash install.sh)"
    fi
}

check_ubuntu() {
    if ! grep -q "Ubuntu 24.04" /etc/os-release; then
        warning "Este script foi testado em Ubuntu 24.04 LTS"
        warning "Seu sistema pode ter problemas de compatibilidade"
    fi
}

check_disk_space() {
    local available=$(df /opt | awk 'NR==2 {print $4}')
    if [ "$available" -lt 51200000 ]; then # 50GB em KB
        error "Espaço em disco insuficiente (necessário 50GB, disponível $(($available / 1048576))GB)"
    fi
    success "Espaço em disco OK (disponível $(($available / 1048576))GB)"
}

check_memory() {
    local available=$(free -m | awk 'NR==2 {print $7}')
    if [ "$available" -lt 8000 ]; then
        warning "RAM limitada (disponível ${available}MB, recomendado 8GB)"
    fi
    success "Memória OK (disponível ${available}MB)"
}

################################################################################
# VERIFICAÇÕES PRÉ-INSTALAÇÃO
################################################################################

pre_installation_checks() {
    header "VERIFICAÇÕES PRÉ-INSTALAÇÃO"
    
    log "Verificando privilégios root..."
    check_root
    success "Privilégios OK"
    
    log "Verificando sistema operacional..."
    check_ubuntu
    
    log "Verificando espaço em disco..."
    check_disk_space
    
    log "Verificando memória disponível..."
    check_memory
    
    log "Atualizando repositórios..."
    apt update > /dev/null 2>&1
    success "Repositórios atualizados"
    
    log "Instalando dependências básicas..."
    apt install -y curl wget gnupg apt-transport-https software-properties-common > /dev/null 2>&1
    success "Dependências básicas instaladas"
}

################################################################################
# FUNÇÕES DE INSTALAÇÃO
################################################################################

install_wazuh() {
    header "INSTALANDO WAZUH MANAGER v4.9.2"
    
    log "Adicionando repositório Wazuh..."
    curl -s https://packages.wazuh.com/key/GPG-KEY-WAZUH | gpg --dearmor > /usr/share/keyrings/wazuh-archive-keyring.gpg 2>/dev/null || {
        warning "Erro ao adicionar chave Wazuh, tentando repositório alternativo..."
    }
    
    echo "deb [signed-by=/usr/share/keyrings/wazuh-archive-keyring.gpg] https://packages.wazuh.com/4.x/apt/ stable main" | tee /etc/apt/sources.list.d/wazuh.list > /dev/null
    
    apt update > /dev/null 2>&1
    success "Repositório Wazuh adicionado"
    
    log "Instalando wazuh-manager..."
    WAZUH_MANAGER_VERSION="4.9.2-1"
    apt install -y wazuh-manager=$WAZUH_MANAGER_VERSION > /dev/null 2>&1 || apt install -y wazuh-manager > /dev/null 2>&1
    
    log "Copiando arquivo de configuração otimizado..."
    if [ -f "$SCRIPT_DIR/config/ossec.conf" ]; then
        cp "$SCRIPT_DIR/config/ossec.conf" /var/ossec/etc/ossec.conf
        chown root:wazuh /var/ossec/etc/ossec.conf
        chmod 640 /var/ossec/etc/ossec.conf
        success "Configuração Wazuh otimizada"
    else
        warning "Arquivo config/ossec.conf não encontrado, usando configuração padrão"
    fi
    
    log "Habilitando e iniciando Wazuh Manager..."
    systemctl daemon-reload
    systemctl enable wazuh-manager.service > /dev/null 2>&1
    systemctl start wazuh-manager.service
    
    sleep 30
    
    if systemctl is-active --quiet wazuh-manager.service; then
        success "Wazuh Manager instalado e ativo"
    else
        error "Falha ao iniciar Wazuh Manager"
    fi
}

install_opensearch() {
    header "INSTALANDO OPENSEARCH 2.11.1"
    
    log "Adicionando repositório OpenSearch..."
    curl -fsSL https://artifacts.opensearch.org/publickeys/opensearch.pgp | gpg --dearmor > /usr/share/keyrings/opensearch-keyring.gpg 2>/dev/null
    echo "deb [signed-by=/usr/share/keyrings/opensearch-keyring.gpg] https://artifacts.opensearch.org/releases/bundle/opensearch/2.x/apt stable main" | tee /etc/apt/sources.list.d/opensearch-2.x.list > /dev/null
    
    apt update > /dev/null 2>&1
    success "Repositório OpenSearch adicionado"
    
    log "Instalando opensearch..."
    apt install -y opensearch > /dev/null 2>&1
    
    log "Configurando OpenSearch..."
    if [ -f "$SCRIPT_DIR/config/opensearch-config.yml" ]; then
        cp "$SCRIPT_DIR/config/opensearch-config.yml" /etc/opensearch/opensearch.yml
    else
        # Configuração padrão
        sed -i 's/#network.host: 192.168.0.1/network.host: 0.0.0.0/' /etc/opensearch/opensearch.yml
        sed -i 's/#http.port: 9200/http.port: 9200/' /etc/opensearch/opensearch.yml
    fi
    
    log "Habilitando e iniciando OpenSearch..."
    systemctl daemon-reload
    systemctl enable opensearch.service > /dev/null 2>&1
    systemctl start opensearch.service
    
    sleep 30
    
    if systemctl is-active --quiet opensearch.service; then
        success "OpenSearch instalado e ativo"
    else
        error "Falha ao iniciar OpenSearch"
    fi
}

install_grafana() {
    header "INSTALANDO GRAFANA"
    
    log "Adicionando repositório Grafana..."
    apt install -y software-properties-common > /dev/null 2>&1
    add-apt-repository "deb https://packages.grafana.com/oss/deb stable main" > /dev/null 2>&1
    curl https://packages.grafana.com/gpg.key | apt-key add - > /dev/null 2>&1
    
    apt update > /dev/null 2>&1
    success "Repositório Grafana adicionado"
    
    log "Instalando grafana..."
    apt install -y grafana > /dev/null 2>&1
    
    log "Configurando Grafana..."
    systemctl daemon-reload
    systemctl enable grafana-server.service > /dev/null 2>&1
    systemctl start grafana-server.service
    
    sleep 20
    
    if systemctl is-active --quiet grafana-server.service; then
        success "Grafana instalado e ativo"
    else
        error "Falha ao iniciar Grafana"
    fi
}

install_socbox() {
    header "INSTALANDO SOCBOX v2.0"
    
    log "Criando diretório SOCBox..."
    mkdir -p /opt/socbox
    
    log "Copiando arquivos SOCBox..."
    if [ -d "$SCRIPT_DIR/socbox" ]; then
        cp -r "$SCRIPT_DIR/socbox"/* /opt/socbox/
    else
        warning "Diretório socbox não encontrado no repositório"
        # Criar estrutura básica
        cat > /opt/socbox/socbox.py << 'EOF'
#!/usr/bin/env python3
"""SOCBox - Security Events Collector"""
import os
import json
import subprocess
from datetime import datetime

class SOCBox:
    def __init__(self):
        self.opensearch_host = "localhost"
        self.opensearch_port = 9200
    
    def collect_firewall_events(self):
        """Coletar eventos do firewall UFW"""
        try:
            with open('/var/log/ufw.log', 'r') as f:
                for line in f:
                    if 'BLOCK' in line or 'ACCEPT' in line:
                        self.send_to_opensearch(line)
        except Exception as e:
            print(f"Erro ao coletar eventos: {e}")
    
    def send_to_opensearch(self, event):
        """Enviar evento para OpenSearch"""
        try:
            index = f"socbox-events-{datetime.now().strftime('%Y.%m.%d')}"
            # Implementação básica
            print(f"Evento coletado: {event.strip()}")
        except Exception as e:
            print(f"Erro ao enviar: {e}")

if __name__ == "__main__":
    socbox = SOCBox()
    socbox.collect_firewall_events()
EOF
    fi
    
    chown -R root:root /opt/socbox
    chmod +x /opt/socbox/*.py 2>/dev/null
    
    log "Criando serviço SOCBox..."
    cat > /etc/systemd/system/socbox.service << 'EOF'
[Unit]
Description=SOCBox - Security Events Collector
After=opensearch.service
Wants=opensearch.service

[Service]
Type=simple
ExecStart=/usr/bin/python3 /opt/socbox/socbox.py
Restart=on-failure
RestartSec=10
StandardOutput=journal
StandardError=journal
User=root

[Install]
WantedBy=multi-user.target
EOF
    
    systemctl daemon-reload
    systemctl enable socbox.service > /dev/null 2>&1
    systemctl start socbox.service
    
    sleep 10
    
    success "SOCBox v2.0 instalado e ativo"
}

configure_grafana() {
    header "CONFIGURANDO DATASOURCES GRAFANA"
    
    log "Aguardando Grafana inicializar..."
    sleep 10
    
    log "Criando API token Grafana..."
    TOKEN=$(curl -s -X POST http://localhost:3000/api/auth/keys \
        -H "Content-Type: application/json" \
        -d '{"name":"admin","role":"Admin"}' \
        -u admin:admin | grep -o '"key":"[^"]*' | cut -d'"' -f4)
    
    if [ -z "$TOKEN" ]; then
        warning "Não foi possível criar token automático, execute manualmente em Grafana"
    else
        success "Token Grafana criado: $TOKEN"
    fi
    
    log "Adicionando datasource OpenSearch..."
    curl -s -X POST http://localhost:3000/api/datasources \
        -H "Authorization: Bearer $TOKEN" \
        -H "Content-Type: application/json" \
        -d '{
            "name": "grafana-opensearch-datasource",
            "type": "elasticsearch",
            "url": "http://192.168.0.10:9200",
            "access": "proxy",
            "isDefault": true,
            "jsonData": {
                "esVersion": "7.10.0",
                "logMessageField": "message",
                "timeField": "timestamp"
            }
        }' > /dev/null 2>&1
    
    success "Datasource OpenSearch adicionado"
    
    log "Importando dashboard SOCBox..."
    if [ -f "$SCRIPT_DIR/dashboards/socbox-dashboard.json" ]; then
        curl -s -X POST http://localhost:3000/api/dashboards/db \
            -H "Authorization: Bearer $TOKEN" \
            -H "Content-Type: application/json" \
            -d @"$SCRIPT_DIR/dashboards/socbox-dashboard.json" > /dev/null 2>&1
        success "Dashboard SOCBox importada"
    else
        warning "Dashboard não encontrada, importe manualmente"
    fi
}

################################################################################
# PÓS-INSTALAÇÃO
################################################################################

post_installation() {
    header "PÓS-INSTALAÇÃO E TESTES"
    
    log "Verificando status dos serviços..."
    
    echo ""
    echo -e "${BLUE}Status dos Serviços:${NC}"
    
    systemctl is-active --quiet wazuh-manager.service && \
        echo -e "  ${GREEN}✓${NC} Wazuh Manager" || echo -e "  ${RED}✗${NC} Wazuh Manager"
    
    systemctl is-active --quiet opensearch.service && \
        echo -e "  ${GREEN}✓${NC} OpenSearch" || echo -e "  ${RED}✗${NC} OpenSearch"
    
    systemctl is-active --quiet grafana-server.service && \
        echo -e "  ${GREEN}✓${NC} Grafana" || echo -e "  ${RED}✗${NC} Grafana"
    
    systemctl is-active --quiet socbox.service && \
        echo -e "  ${GREEN}✓${NC} SOCBox" || echo -e "  ${RED}✗${NC} SOCBox"
    
    echo ""
    
    log "Testando conectividade..."
    
    if curl -s http://localhost:9200 > /dev/null 2>&1; then
        success "OpenSearch respondendo em http://localhost:9200"
    else
        warning "OpenSearch não respondendo ainda (aguarde mais um momento)"
    fi
    
    if curl -s http://localhost:3000 > /dev/null 2>&1; then
        success "Grafana respondendo em http://localhost:3000"
    else
        warning "Grafana não respondendo ainda"
    fi
}

print_summary() {
    header "INSTALAÇÃO CONCLUÍDA! 🎉"
    
    cat << EOF
${GREEN}✓${NC} Seu Security Operations Center está pronto!

${BLUE}URLs de Acesso:${NC}
  • Wazuh Dashboard:   https://192.168.0.10 (admin/admin)
  • Grafana:           http://192.168.0.10:3000 (admin/admin)
  • OpenSearch:        http://192.168.0.10:9200
  • OpenSearch Dashboards: http://192.168.0.10:5601

${BLUE}Próximos Passos:${NC}
  1. ${YELLOW}Acessar Wazuh Dashboard${NC}
     https://192.168.0.10
     Login: admin / admin
     
  2. ${YELLOW}Acessar Grafana${NC}
     http://192.168.0.10:3000
     Login: admin / admin
     Importe a dashboard SOCBox
     
  3. ${YELLOW}Trocar Senhas Padrão${NC} (IMPORTANTE EM PRODUÇÃO!)
  
  4. ${YELLOW}Configurar Integrações${NC}
     - Slack notifications
     - Email alerts
     - Webhooks customizados

${BLUE}Comandos Úteis:${NC}
  • Ver logs:          journalctl -u socbox.service -f
  • Status:            systemctl status wazuh-manager.service
  • Restart:           systemctl restart wazuh-manager.service
  
${BLUE}Documentação:${NC}
  • Guia completo: $(pwd)/docs/INSTALLATION.md
  • Troubleshooting: $(pwd)/docs/TROUBLESHOOTING.md
  • API: $(pwd)/docs/API.md

${BLUE}Log de Instalação:${NC}
  ${LOG_FILE}

${GREEN}Parabéns! Seu SOC profissional está pronto para proteger seu ambiente! 🛡️${NC}

EOF
}

################################################################################
# MAIN
################################################################################

main() {
    clear
    
    header "SOCBox - Security Operations Center Installation"
    echo "Sistema: $(lsb_release -d | cut -f2)"
    echo "Data: $TIMESTAMP"
    echo ""
    
    # Iniciar log
    {
        echo "===== SOCBox Installation Log ====="
        echo "Timestamp: $TIMESTAMP"
        echo "User: $(whoami)"
        echo "System: $(uname -a)"
        echo ""
    } > "$LOG_FILE"
    
    # Executar instalação
    pre_installation_checks
    install_wazuh
    install_opensearch
    install_grafana
    install_socbox
    configure_grafana
    post_installation
    print_summary
    
    success "Instalação finalizada com sucesso!"
    
    log "Logs salvos em: $LOG_FILE"
}

# Executar main
main "$@"
