# PentestHub

**Plataforma Web Automatizada de Pentest para Kali Linux**

PentestHub e uma ferramenta web que integra mais de 60 ferramentas de seguranca em uma interface unica, intuitiva e automatizada, acessivel pelo navegador. Ideal para pentest web externo/interno, pentest de servidores e redes, wireless, e muito mais.

---

## Funcionalidades

| Recurso | Descricao |
|---------|-----------|
| **Workflows Guiados** | Pentest passo a passo com botoes "Proximo Passo" |
| **60+ Ferramentas** | Nuclei, Nmap, SQLMap, Hydra, Metasploit, Aircrack-ng, etc. |
| **12 Categorias** | Recon, Web, Server, Wireless, Passwords, Post-Exploit, etc. |
| **Execucao em Tempo Real** | Saida streaming via WebSocket |
| **Relatorios Automaticos** | HTML/PDF com enumeracao de vulnerabilidades |
| **Sem Autenticacao** | Acesso direto via localhost |
| **Dark Theme** | Interface moderna com Bootstrap 5 |
| **Instalacao Simples** | Um unico comando para instalar |

---

## Instalacao no Kali Linux

### Via Script (Recomendado)

```bash
git clone https://github.com/laurovfigueiredo/socbox.git
cd socbox
sudo bash scripts/install.sh
```

### Manual

```bash
git clone https://github.com/laurovfigueiredo/socbox.git
cd socbox
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 -m pentesthub.app
```

---

## Uso

### Iniciar o PentestHub

```bash
# Via comando direto
sudo pentesthub

# Via systemd
sudo systemctl start pentesthub

# Acessar no navegador
xdg-open http://localhost:5000
```

### Workflows Guiados

1. Acesse http://localhost:5000
2. Escolha um workflow guiado:
   - **Pentest Web Externo** - Recon, scan, exploit, report
   - **Pentest Web Interno** - Descoberta de rede, scan, CMS
   - **Pentest Servidor Externo** - OSINT, portas, vulnerabilidades
   - **Pentest Servidor Interno** - Rede, AD, movimentacao lateral
   - **Pentest Wireless** - Monitor, scan, handshake, crack
3. Insira o alvo e clique "Iniciar Pentest"
4. Siga os passos com botoes "Proximo Passo"
5. Gere o relatorio no final

### Ferramentas Individuais

1. Navegue pelas categorias no menu lateral
2. Selecione uma ferramenta
3. Configure os parametros
4. Clique "Executar"
5. Acompanhe a saida em tempo real
6. Gere relatorio com os resultados

---

## Ferramentas Integradas

### Reconnaissance & OSINT
Subfinder, AssetFinder, Httprobe, Shodan, EyeWitness, DNSdumpster, WHOIS, theHarvester

### Web Application Pentest
Nuclei, Nikto, SQLMap, XSStrike, WPScan, Joomscan, Droopescan, Commix, Dalfox

### Server & Network Pentest
Nmap, OpenVAS/GVM, Metasploit, Lynis, RouterSploit, Suricata, Zeek

### Wireless Pentest
Aircrack-ng Suite, WiFiphisher

### Password Attacks
Hydra, John the Ripper, Hashcat

### Post-Exploitation
Impacket, Evil-WinRM, BloodHound, Responder, LaZagne

### Social Engineering
SET, GoPhish, King Phisher, Evilginx2

### Code & Binary Analysis
Semgrep, TruffleHog, OWASP Dependency-Check, Ghidra, Radare2, Frida

### WAF & Firewall Testing
WAFW00F, WAF Bypass Tester, Fail2Ban

### Network Analysis
TShark, tcpdump, HTTPie

### SSL/TLS Testing
SSLyze, testssl.sh, sslscan

### Web Crawling & Discovery
Katana, GAU, ParamSpider, Arjun, LinkFinder

---

## Estrutura do Projeto

```
pentesthub/
├── pentesthub/           # Codigo principal
│   ├── app.py            # Flask application
│   ├── tools/
│   │   ├── definitions.py  # Definicoes de todas as ferramentas
│   │   ├── runner.py       # Engine de execucao
│   │   └── reporter.py     # Gerador de relatorios
│   ├── templates/        # Templates HTML (Jinja2)
│   └── static/           # CSS, JavaScript
├── scripts/
│   ├── install.sh        # Script de instalacao
│   └── uninstall.sh      # Script de desinstalacao
├── systemd/              # Servico systemd
├── requirements.txt      # Dependencias Python
└── setup.py              # Setup do pacote
```

---

## Configuracao

Variaveis de ambiente:

```bash
PENTESTHUB_HOST=0.0.0.0    # Host (padrao: 0.0.0.0)
PENTESTHUB_PORT=5000        # Porta (padrao: 5000)
PENTESTHUB_DEBUG=false      # Debug mode
```

---

## Aviso Legal

Esta ferramenta e destinada exclusivamente para uso em pentests autorizados e ambientes de teste. O uso nao autorizado contra sistemas de terceiros e ilegal. Sempre obtenha autorizacao por escrito antes de realizar testes de penetracao.

---

## Licenca

MIT License - veja [LICENSE](LICENSE)
