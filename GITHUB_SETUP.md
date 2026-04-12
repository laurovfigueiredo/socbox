# 🚀 Como Subir SOCBox no GitHub

Este guia explica como configurar o repositório GitHub e como outras pessoas podem clonar e instalar.

---

## 📋 Pré-requisitos

- Conta GitHub (grátis em github.com)
- Git instalado localmente
- Terminal/Command line access

---

## 🎯 Passo 1: Criar Repositório no GitHub

### 1. Acesse GitHub.com
- Faça login ou crie conta
- Clique em "New repository" ou "+"

### 2. Configure o Repositório
- **Repository name:** `socbox` (ou seu nome preferido)
- **Description:** "Security Operations Center Stack - Wazuh + OpenSearch + Grafana"
- **Visibility:** Public (para pessoas baixarem)
- **Initialize with:** ❌ NÃO marque nada (vamos fazer manual)
- Clique em **Create repository**

### 3. Copie a URL
Você verá algo como:
```
https://github.com/seu-usuario/socbox.git
```

---

## 📦 Passo 2: Preparar Arquivo Local

### 1. Criar estrutura local

```bash
# Criar diretório
mkdir socbox
cd socbox

# Copiar arquivos para esta pasta:
# - README.md (já temos)
# - install.sh (já temos)
# - .gitignore (já temos)
# - LICENSE (já temos)
# - ossec.conf (já temos)

# Estrutura esperada:
socbox/
├── README.md
├── LICENSE
├── .gitignore
├── install.sh
├── config/
│   ├── ossec.conf
│   ├── opensearch-config.yml
│   └── grafana-datasources.json
├── dashboards/
│   └── socbox-dashboard.json
├── docs/
│   ├── INSTALLATION.md
│   ├── USAGE.md
│   ├── TROUBLESHOOTING.md
│   └── API.md
└── setup/
    ├── install-wazuh.sh
    ├── install-opensearch.sh
    ├── install-grafana.sh
    ├── install-socbox.sh
    └── verify-installation.sh
```

---

## 🔗 Passo 3: Subir no GitHub

### 1. Inicializar Git local

```bash
cd socbox
git init
git config user.name "Seu Nome"
git config user.email "seu-email@example.com"
```

### 2. Adicionar arquivos

```bash
git add .
```

### 3. Fazer commit

```bash
git commit -m "Initial commit - SOCBox v1.0.0"
```

### 4. Adicionar remote e push

```bash
# Substitua pela URL do seu repositório
git remote add origin https://github.com/seu-usuario/socbox.git

# Fazer push (branch main)
git branch -M main
git push -u origin main
```

---

## ✅ Verificar no GitHub

1. Acesse https://github.com/seu-usuario/socbox
2. Você deve ver:
   - ✅ Todos os arquivos listados
   - ✅ README.md exibido como homepage
   - ✅ Badges (se adicionar)

---

## 📥 Como Outros Usam (Clonar e Instalar)

Qualquer pessoa pode agora fazer:

```bash
# 1. Clonar
git clone https://github.com/seu-usuario/socbox.git
cd socbox

# 2. Dar permissão de execução
chmod +x install.sh

# 3. Instalar (como root)
sudo bash install.sh

# 4. Pronto! SOCBox instalado em 15 minutos
```

---

## 🎁 Opcionais: Melhorar o Repositório

### Adicionar Badges ao README.md

Coloque no início do README.md:

```markdown
# 🛡️ SOCBox - Security Operations Center Stack

[![GitHub license](https://img.shields.io/github/license/seu-usuario/socbox)](https://github.com/seu-usuario/socbox/blob/main/LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/seu-usuario/socbox)](https://github.com/seu-usuario/socbox)
[![GitHub issues](https://img.shields.io/github/issues/seu-usuario/socbox)](https://github.com/seu-usuario/socbox/issues)
[![Ubuntu 24.04](https://img.shields.io/badge/Ubuntu-24.04-orange)](https://ubuntu.com/)
[![Wazuh 4.9.2](https://img.shields.io/badge/Wazuh-4.9.2-blue)](https://www.wazuh.com/)
[![OpenSearch 2.11.1](https://img.shields.io/badge/OpenSearch-2.11.1-green)](https://opensearch.org/)
```

### Criar CONTRIBUTING.md

```markdown
# Contribuindo para SOCBox

1. Fork o projeto
2. Crie uma branch (`git checkout -b feature/AmazingFeature`)
3. Commit suas mudanças (`git commit -m 'Add AmazingFeature'`)
4. Push (`git push origin feature/AmazingFeature`)
5. Abra um Pull Request

Por favor, siga o estilo de código existente.
```

### Criar SECURITY.md

```markdown
# Segurança

Se encontrou uma vulnerabilidade, por favor:

1. **NÃO** abra issue pública
2. Envie email para: seu-email@example.com
3. Descreva a vulnerabilidade
4. Aguarde resposta antes de publicar

Agradecemos pela responsabilidade!
```

---

## 🔄 Atualizar Repositório

Depois de subir no GitHub, se fizer alterações locais:

```bash
# Fazer alteração em um arquivo

# Adicionar mudanças
git add .

# Commit com mensagem descritiva
git commit -m "Fix: corrigi erro no install.sh"

# Push para GitHub
git push origin main
```

---

## 🐛 Adicionar Issues & Discussions

No GitHub, habilite:

1. **Discussions:** Para perguntas gerais
2. **Issues:** Para bugs e features

Vá em:
- Settings > Features
- Marque ✓ Issues
- Marque ✓ Discussions

---

## 📊 Estatísticas

Seu repositório terá:

```
🌟 Stars: Número de pessoas que marcaram como favorito
🍴 Forks: Número de cópias criadas
👁️ Watches: Pessoas acompanhando atualizações
📊 Insights: Gráficos de atividade
```

---

## 🎯 Tornar Fácil de Encontrar

### SEO no GitHub

Adicione ao README.md:

```markdown
**Keywords:** SOC, Security, Wazuh, OpenSearch, Grafana, SIEM, Threat Detection, Ubuntu, Linux
```

### Tags (Topics)

No repositório:
1. Clique em ⚙️ Settings
2. Procure "Topics"
3. Adicione: `soc` `security` `wazuh` `opensearch` `grafana` `siem`

---

## 🚀 Próximas Versões

Após publicar v1.0.0:

```bash
# Criar tag para versão
git tag -a v1.0.0 -m "Version 1.0.0"
git push origin v1.0.0

# GitHub reconhecerá automaticamente como Release
```

---

## 💡 Tips Importantes

✅ **FAÇA:**
- Mantenha README.md atualizado
- Responda issues rapidamente
- Use commits descritivos
- Documente mudanças

❌ **NÃO FAÇA:**
- Commitar arquivos `.log` ou credenciais
- Push de dados sensíveis
- Commit sem mensagem descritiva
- Ignorar feedback/issues

---

## 📞 Suporte no GitHub

Seu repositório deve ter:

```
📖 README.md (documentação geral)
📋 INSTALLATION.md (como instalar)
🔧 CONTRIBUTING.md (como contribuir)
🆘 TROUBLESHOOTING.md (solução de problemas)
🔒 SECURITY.md (reportar vulnerabilidades)
```

---

## 🎊 Pronto!

Seu repositório GitHub está pronto para:
- ✅ Ser clonado
- ✅ Ser instalado via script
- ✅ Ser contrubuído por outros
- ✅ Ser compartilhado

**Parabéns! Seu SOC profissional agora é open-source! 🎉**

---

## 📝 Exemplo de Comando Final

Para alguém qualquer instalar agora:

```bash
git clone https://github.com/seu-usuario/socbox.git
cd socbox
sudo bash install.sh
```

**E em 15 minutos, terá um SOC profissional rodando! 🚀**
