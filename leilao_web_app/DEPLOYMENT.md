# Guia de Implantação - LeilãoWeb

Este documento fornece instruções detalhadas para implantar o sistema LeilãoWeb em diferentes ambientes de produção.

## 🎯 Opções de Hospedagem

### 1. Opção Gratuita/Econômica (Recomendada)

#### Frontend: Vercel
- **Custo**: Gratuito
- **Vantagens**: Deploy automático, CDN global, SSL gratuito
- **Limitações**: 100GB bandwidth/mês

#### Backend: Railway
- **Custo**: $5/mês (plano básico)
- **Vantagens**: PostgreSQL incluído, deploy automático
- **Limitações**: 500 horas/mês

**Custo Total**: ~$5/mês

### 2. Opção Alternativa

#### Frontend: Netlify
- **Custo**: Gratuito
- **Vantagens**: Similar ao Vercel

#### Backend: Heroku
- **Custo**: $7/mês (Eco Dyno)
- **Vantagens**: Fácil configuração, add-ons disponíveis

**Custo Total**: ~$7/mês

### 3. VPS (Para Maior Controle)

#### DigitalOcean Droplet
- **Custo**: $6/mês (1GB RAM)
- **Vantagens**: Controle total, pode hospedar frontend e backend
- **Desvantagens**: Requer mais configuração

## 🚀 Deploy no Vercel + Railway

### Passo 1: Preparar o Código

#### 1.1 Configurar Variáveis de Ambiente

Crie um arquivo `.env` no backend:
```bash
# backend/.env
DATABASE_URL=postgresql://username:password@host:port/database
SECRET_KEY=sua-chave-secreta-muito-segura
CORS_ORIGINS=https://seu-frontend.vercel.app
```

#### 1.2 Atualizar Configurações do Frontend

No arquivo `src/contexts/AuthContext.jsx`, substitua:
```javascript
// De:
const response = await fetch('http://localhost:8000/login', {

// Para:
const response = await fetch('https://seu-backend.railway.app/login', {
```

### Passo 2: Deploy do Backend (Railway)

#### 2.1 Criar Conta no Railway
1. Acesse [railway.app](https://railway.app)
2. Faça login com GitHub
3. Clique em "New Project"

#### 2.2 Configurar o Projeto
1. Selecione "Deploy from GitHub repo"
2. Conecte seu repositório
3. Selecione a pasta `backend`

#### 2.3 Adicionar PostgreSQL
1. No dashboard do projeto, clique em "New"
2. Selecione "Database" → "PostgreSQL"
3. Railway criará automaticamente a variável `DATABASE_URL`

#### 2.4 Configurar Variáveis de Ambiente
```bash
SECRET_KEY=sua-chave-secreta-muito-segura-aqui
CORS_ORIGINS=https://seu-frontend.vercel.app,http://localhost:5173
```

#### 2.5 Configurar o Arquivo railway.toml
Crie `backend/railway.toml`:
```toml
[build]
builder = "NIXPACKS"

[deploy]
startCommand = "python main.py"
healthcheckPath = "/"
healthcheckTimeout = 100
restartPolicyType = "ON_FAILURE"
restartPolicyMaxRetries = 10
```

### Passo 3: Deploy do Frontend (Vercel)

#### 3.1 Criar Conta no Vercel
1. Acesse [vercel.com](https://vercel.com)
2. Faça login com GitHub
3. Clique em "New Project"

#### 3.2 Configurar o Projeto
1. Selecione seu repositório
2. Configure o Root Directory para `frontend/leilao-frontend`
3. Framework Preset: Vite
4. Build Command: `pnpm run build`
5. Output Directory: `dist`

#### 3.3 Configurar Variáveis de Ambiente
```bash
VITE_API_URL=https://seu-backend.railway.app
```

#### 3.4 Atualizar o Código
Substitua todas as URLs hardcoded por:
```javascript
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

// Uso:
const response = await fetch(`${API_URL}/login`, {
```

## 🔧 Configurações Adicionais

### Configurar CORS no Backend

Atualize `main.py`:
```python
import os
from fastapi.middleware.cors import CORSMiddleware

# Configurar CORS
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### Configurar Banco de Dados para Produção

Atualize `database.py`:
```python
import os
from sqlalchemy import create_engine

# URL do banco de dados
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./leiloes.db")

# Para PostgreSQL no Railway, ajustar a URL se necessário
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(DATABASE_URL)
```

## 🔒 Configurações de Segurança

### 1. Variáveis de Ambiente Seguras

#### Backend (Railway)
```bash
SECRET_KEY=chave-jwt-super-secreta-com-pelo-menos-32-caracteres
DATABASE_URL=postgresql://... # Gerada automaticamente
CORS_ORIGINS=https://seu-dominio.vercel.app
```

#### Frontend (Vercel)
```bash
VITE_API_URL=https://seu-backend.railway.app
```

### 2. HTTPS Obrigatório

Ambas as plataformas fornecem HTTPS automaticamente.

### 3. Configurar Headers de Segurança

Adicione ao `main.py`:
```python
from fastapi.middleware.trustedhost import TrustedHostMiddleware

app.add_middleware(
    TrustedHostMiddleware, 
    allowed_hosts=["seu-backend.railway.app", "localhost"]
)
```

## 📊 Monitoramento

### Railway
- Dashboard nativo com logs e métricas
- Alertas por email
- Integração com ferramentas de monitoramento

### Vercel
- Analytics integrado
- Core Web Vitals
- Logs de deploy e runtime

## 🔄 CI/CD Automático

### Configuração Automática
Ambas as plataformas fazem deploy automático quando você faz push para o repositório:

1. **Push para main** → Deploy automático
2. **Pull Request** → Preview deploy (Vercel)
3. **Rollback** → Um clique para versão anterior

### Configurar Branches
- `main` → Produção
- `develop` → Staging (opcional)

## 💰 Estimativa de Custos

### Cenário Básico (até 10k usuários/mês)
- **Vercel**: Gratuito
- **Railway**: $5/mês
- **Total**: $5/mês

### Cenário Médio (até 100k usuários/mês)
- **Vercel Pro**: $20/mês
- **Railway Pro**: $20/mês
- **Total**: $40/mês

### Cenário Grande (500k+ usuários/mês)
- **Vercel Enterprise**: $150/mês
- **Railway**: $50-100/mês
- **CDN adicional**: $20/mês
- **Total**: $220-270/mês

## 🚨 Troubleshooting

### Problemas Comuns

#### 1. CORS Error
```bash
# Verificar se CORS_ORIGINS está configurado corretamente
# Incluir tanto o domínio de produção quanto localhost para desenvolvimento
```

#### 2. Database Connection Error
```bash
# Verificar se DATABASE_URL está configurada
# Para Railway, usar a URL PostgreSQL fornecida
```

#### 3. Build Failures
```bash
# Frontend: Verificar se todas as dependências estão no package.json
# Backend: Verificar se requirements.txt está atualizado
```

### Logs e Debug

#### Railway
```bash
# Ver logs em tempo real
railway logs

# Conectar ao banco
railway connect postgresql
```

#### Vercel
```bash
# Ver logs de build
vercel logs

# Deploy local para teste
vercel dev
```

## 📈 Otimizações de Performance

### Frontend
1. **Code Splitting**: Implementado automaticamente pelo Vite
2. **Image Optimization**: Usar Vercel Image Optimization
3. **Caching**: Headers automáticos do Vercel

### Backend
1. **Database Indexing**: Adicionar índices nas consultas frequentes
2. **Caching**: Implementar Redis para cache (Railway add-on)
3. **Connection Pooling**: Configurar pool de conexões do banco

## 🔄 Backup e Recuperação

### Banco de Dados
```bash
# Railway PostgreSQL - Backup automático
# Backup manual:
pg_dump $DATABASE_URL > backup.sql

# Restaurar:
psql $DATABASE_URL < backup.sql
```

### Código
- Git como backup principal
- Deploy automático garante sincronização

## 📞 Suporte Pós-Deploy

### Monitoramento Essencial
1. **Uptime**: UptimeRobot (gratuito)
2. **Errors**: Sentry (gratuito até 5k errors/mês)
3. **Analytics**: Google Analytics

### Manutenção Regular
1. **Atualizações de Dependências**: Mensalmente
2. **Backup de Dados**: Semanal
3. **Monitoramento de Performance**: Diário

---

**Sucesso no Deploy!** 🚀

Para dúvidas específicas sobre deploy, consulte a documentação oficial:
- [Vercel Docs](https://vercel.com/docs)
- [Railway Docs](https://docs.railway.app)

