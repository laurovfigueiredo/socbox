# SOCBox 🛡️

**Plataforma Unificada de Security Operations Center (SOC)**

SOCBox é uma ferramenta de código aberto que unifica análise de logs, gerenciamento de alertas, engine de regras de detecção e integração com Grafana numa única plataforma instalável via `apt install`.

---

## ✨ Funcionalidades

| Recurso | Descrição |
|---------|-----------|
| 📋 **Ingestão de Logs** | Leitura de arquivos, syslog UDP, Wazuh/OpenSearch, Zabbix |
| 🔍 **Engine de Regras** | Regras YAML compatíveis com Sigma com wildcards, regex, contadores |
| 🚨 **Gestão de Alertas** | Triagem completa com MITRE ATT&CK, status, assignamento |
| 📊 **Grafana Integration** | Datasource SimpleJSON nativo, dashboards prontos |
| 🖥️ **Web UI** | Interface dark mode para logs, alertas e regras |
| 🔗 **REST API** | API completa para automação e integrações |
| 🛠️ **CLI** | `socboxctl` para gerenciamento via terminal |

---

## 🚀 Instalação

### Via APT (recomendado)

```bash
# Adicionar o repositório SOCBox
curl -fsSL https://yourusername.github.io/socbox/gpg.key | sudo gpg --dearmor -o /etc/apt/trusted.gpg.d/socbox.gpg
echo "deb https://yourusername.github.io/socbox stable main" | sudo tee /etc/apt/sources.list.d/socbox.list

# Instalar
sudo apt update && sudo apt install socbox
```

### Via script de instalação

```bash
curl -fsSL https://raw.githubusercontent.com/yourusername/socbox/main/scripts/install.sh | sudo bash
```

### Via .deb manual

```bash
# Baixar o .deb da página de releases
wget https://github.com/yourusername/socbox/releases/latest/download/socbox_1.0.0_all.deb
sudo dpkg -i socbox_1.0.0_all.deb
sudo apt-get install -f  # instala dependências se necessário
```

---

## ⚡ Início Rápido

Após a instalação:

```bash
# Verificar status
socboxctl status

# Acessar Web UI
xdg-open http://localhost:8765

# Ver alertas abertos
socboxctl alerts

# Ver estatísticas
socboxctl stats

# Tail de logs
socboxctl logs
```

---

## ⚙️ Configuração

O arquivo de configuração está em `/etc/socbox/socbox.env`:

```bash
sudo nano /etc/socbox/socbox.env
```

### Integração com Wazuh + OpenSearch

```env
WAZUH_ENABLED=true
WAZUH_OPENSEARCH_URL=https://localhost:9200
WAZUH_OPENSEARCH_USER=admin
WAZUH_OPENSEARCH_PASSWORD=sua_senha
WAZUH_INDEX_PATTERN=wazuh-alerts-4.x-*
```

### Integração com Zabbix

```env
ZABBIX_ENABLED=true
ZABBIX_API_URL=http://localhost/zabbix
ZABBIX_API_USER=Admin
ZABBIX_API_PASSWORD=sua_senha
```

Após alterar a configuração:

```bash
sudo systemctl restart socbox
```

---

## 📊 Integração com Grafana

1. **Instalar o plugin SimpleJSON:**
   ```bash
   grafana-cli plugins install simpod-json-datasource
   sudo systemctl restart grafana-server
   ```

2. **Adicionar datasource no Grafana:**
   - Tipo: `SimpleJSON`
   - URL: `http://localhost:8765/grafana`

3. **Importar o dashboard:**
   - `Dashboards → Import → Upload JSON file`
   - Arquivo: `/usr/share/socbox/dashboards/socbox-overview.json`

Ou use o assistente:
```bash
socboxctl grafana-setup
```

---

## 🛡️ Regras de Detecção

As regras ficam em `/etc/socbox/rules/` e seguem o formato **Sigma-compatible**:

```yaml
id: ssh-brute-force-custom
title: SSH Brute Force Personalizado
description: Detecta ataques de força bruta SSH
author: Seu Nome
version: "1.0"
level: high          # info, low, medium, high, critical
category: linux      # linux, network, web, windows, custom
tags:
  - attack.credential_access
  - attack.t1110
detection:
  selection:
    program:
      - sshd
    message:
      contains:
        - "Failed password"
        - "Invalid user"
  condition: selection
```

### Gerenciar regras

```bash
# Listar regras
socboxctl rules

# Recarregar do disco
socboxctl rules reload

# Ativar/desativar
socboxctl rules enable  linux-ssh-brute-force
socboxctl rules disable linux-ssh-brute-force

# Testar YAML de uma regra
socboxctl rules test /etc/socbox/rules/linux/minha_regra.yml
```

---

## 📡 Receber Syslog

Configure seus dispositivos para enviar syslog UDP para a porta **514**:

```bash
# /etc/rsyslog.conf - enviar para SOCBox
*.* @localhost:514

# Para hosts remotos (ex: firewall, switches)
# Nos dispositivos: syslog server = IP_do_servidor:514
```

---

## 🔌 API REST

```bash
# Health check
curl http://localhost:8765/api/v1/health

# Listar alertas abertos
curl http://localhost:8765/api/v1/alerts?status=open

# Atualizar status de alerta
curl -X PATCH http://localhost:8765/api/v1/alerts/42 \
  -H "Content-Type: application/json" \
  -d '{"status": "acknowledged"}'

# Criar nova regra
curl -X POST http://localhost:8765/api/v1/rules \
  -H "Content-Type: application/json" \
  -d '{"rule_yaml": "id: test\ntitle: Test Rule\n..."}'

# Ingerir log manualmente
curl -X POST http://localhost:8765/api/v1/logs/ingest \
  -H "Content-Type: application/json" \
  -d '{"message": "Failed password for root from 1.2.3.4", "source": "manual"}'
```

---

## 📂 Estrutura de Diretórios

```
/etc/socbox/
├── socbox.env          # Configuração principal
└── rules/              # Regras de detecção
    ├── linux/
    ├── network/
    ├── web/
    └── windows/

/var/lib/socbox/
└── socbox.db           # Banco de dados SQLite

/var/log/socbox/
├── socbox.log          # Log principal
└── socbox-error.log    # Log de erros

/usr/share/socbox/
├── web/                # Web UI
│   └── templates/
└── dashboards/         # Dashboards Grafana

/usr/lib/socbox/        # Código Python
```

---

## 🛠️ Comandos CLI (`socboxctl`)

```
socboxctl start                    # Iniciar serviço
socboxctl stop                     # Parar serviço
socboxctl restart                  # Reiniciar
socboxctl status                   # Status do serviço + API

socboxctl alerts                   # Listar alertas abertos
socboxctl alerts critical          # Apenas alertas críticos
socboxctl alert ack <id>           # Reconhecer alerta
socboxctl alert resolve <id>       # Resolver alerta
socboxctl alert fp <id>            # Marcar como falso positivo

socboxctl rules                    # Listar regras
socboxctl rules reload             # Recarregar do disco
socboxctl rules enable <rule_id>   # Ativar regra
socboxctl rules disable <rule_id>  # Desativar regra

socboxctl stats                    # Estatísticas gerais
socboxctl logs                     # Tail dos logs
socboxctl livelog                  # Stream de eventos em tempo real
socboxctl ingest "mensagem"        # Ingerir log manualmente

socboxctl grafana-setup            # Configurar integração Grafana
```

---

## 🔧 Desenvolvimento Local

```bash
git clone https://github.com/yourusername/socbox
cd socbox

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Criar diretórios de desenvolvimento
mkdir -p /tmp/socbox-dev/{data,logs,rules}

# Configurar variáveis
export DATA_DIR=/tmp/socbox-dev/data
export LOG_DIR=/tmp/socbox-dev/logs
export RULES_DIR=$(pwd)/rules
export WEB_DIR=$(pwd)/web

# Iniciar em modo de desenvolvimento
cd src
python3 -m socbox.main
```

---

## 🏗️ Build do Pacote .deb

```bash
# Requer: dpkg-dev, fakeroot
chmod +x scripts/build-deb.sh
./scripts/build-deb.sh 1.0.0

# O .deb estará em dist/
ls -la dist/socbox_1.0.0_all.deb
```

---

## 🤝 Contribuindo

1. Fork o repositório
2. Crie uma branch: `git checkout -b feature/nova-funcionalidade`
3. Commit suas alterações
4. Push: `git push origin feature/nova-funcionalidade`
5. Abra um Pull Request

### Contribuindo com Regras

Regras de detecção ficam em `rules/`. Siga o formato Sigma e inclua:
- `id` único (use kebab-case)
- `title` descritivo
- `description` clara
- `level` apropriado
- Tags MITRE ATT&CK quando aplicável
- Seção `falsepositives`

---

## 📄 Licença

MIT License - veja [LICENSE](LICENSE)

---

## 🙏 Agradecimentos

- [Sigma Project](https://github.com/SigmaHQ/sigma) - formato de regras
- [FastAPI](https://fastapi.tiangolo.com/) - framework web
- [Grafana](https://grafana.com/) - dashboards
- [Wazuh](https://wazuh.com/) - inspiração em detecção

---

<p align="center">
  Feito com ❤️ pela comunidade de segurança brasileira
</p>
