# Guia de Desenvolvimento - LeilãoWeb

Este documento fornece informações detalhadas para desenvolvedores que desejam contribuir ou estender o sistema LeilãoWeb.

## 🏗️ Arquitetura do Sistema

### Visão Geral
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │    Backend      │    │   Database      │
│   (React)       │◄──►│   (FastAPI)     │◄──►│   (SQLite)      │
│   Port: 5173    │    │   Port: 8000    │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### Tecnologias e Padrões

#### Backend (FastAPI)
- **Arquitetura**: RESTful API
- **Padrão**: Repository Pattern
- **ORM**: SQLAlchemy
- **Autenticação**: JWT
- **Validação**: Pydantic

#### Frontend (React)
- **Arquitetura**: Component-based
- **Estado**: Context API
- **Roteamento**: React Router
- **Estilização**: Tailwind CSS
- **Componentes**: Shadcn/UI

## 🛠️ Configuração do Ambiente de Desenvolvimento

### Pré-requisitos
```bash
# Verificar versões
python --version  # 3.11+
node --version    # 20.18+
pnpm --version    # 8.0+
```

### Setup Completo
```bash
# 1. Clonar repositório
git clone <repo-url>
cd leilao_web_app

# 2. Backend
cd backend
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate     # Windows
pip install -r requirements.txt

# 3. Frontend
cd ../frontend/leilao-frontend
pnpm install

# 4. Executar em modo desenvolvimento
# Terminal 1 - Backend
cd backend && python main.py

# Terminal 2 - Frontend
cd frontend/leilao-frontend && pnpm run dev
```

## 📁 Estrutura Detalhada do Projeto

```
leilao_web_app/
├── backend/
│   ├── main.py              # Ponto de entrada da API
│   ├── database.py          # Configuração SQLAlchemy
│   ├── models.py            # Modelos de dados
│   ├── schemas.py           # Schemas Pydantic
│   ├── auth.py              # Sistema de autenticação
│   ├── scraper.py           # Módulo de raspagem
│   ├── tasks.py             # Tarefas assíncronas
│   └── requirements.txt     # Dependências Python
├── frontend/leilao-frontend/
│   ├── src/
│   │   ├── components/      # Componentes reutilizáveis
│   │   │   └── ui/          # Componentes base (Shadcn)
│   │   ├── contexts/        # Contextos React
│   │   │   └── AuthContext.jsx
│   │   ├── pages/           # Páginas da aplicação
│   │   │   ├── Home.jsx
│   │   │   ├── Login.jsx
│   │   │   ├── Register.jsx
│   │   │   ├── Dashboard.jsx
│   │   │   ├── Search.jsx
│   │   │   ├── Profile.jsx
│   │   │   └── AdminSites.jsx
│   │   ├── App.jsx          # Componente principal
│   │   └── main.jsx         # Ponto de entrada
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── README.md
├── DEPLOYMENT.md
└── DEVELOPMENT.md
```

## 🔧 Padrões de Código

### Backend (Python)

#### Estrutura de Endpoints
```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from . import models, schemas, database

router = APIRouter(prefix="/api/v1", tags=["exemplo"])

@router.get("/items", response_model=List[schemas.Item])
def get_items(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Buscar itens com paginação."""
    items = db.query(models.Item).offset(skip).limit(limit).all()
    return items
```

#### Modelos SQLAlchemy
```python
from sqlalchemy import Column, Integer, String, DateTime, Boolean
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class BaseModel(Base):
    __abstract__ = True
    
    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```

#### Schemas Pydantic
```python
from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional

class UserBase(BaseModel):
    email: EmailStr
    username: str

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True
```

### Frontend (React)

#### Estrutura de Componentes
```jsx
import { useState, useEffect } from 'react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

const ExampleComponent = ({ title, onAction }) => {
  const [loading, setLoading] = useState(false)
  const [data, setData] = useState(null)

  useEffect(() => {
    // Efeitos colaterais
  }, [])

  const handleAction = async () => {
    setLoading(true)
    try {
      await onAction()
    } catch (error) {
      console.error('Erro:', error)
    } finally {
      setLoading(false)
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent>
        <Button onClick={handleAction} disabled={loading}>
          {loading ? 'Carregando...' : 'Ação'}
        </Button>
      </CardContent>
    </Card>
  )
}

export default ExampleComponent
```

#### Context Pattern
```jsx
import { createContext, useContext, useState } from 'react'

const ExampleContext = createContext()

export const useExample = () => {
  const context = useContext(ExampleContext)
  if (!context) {
    throw new Error('useExample must be used within ExampleProvider')
  }
  return context
}

export const ExampleProvider = ({ children }) => {
  const [state, setState] = useState(null)

  const value = {
    state,
    setState,
    // outras funções
  }

  return (
    <ExampleContext.Provider value={value}>
      {children}
    </ExampleContext.Provider>
  )
}
```

## 🔌 API Design

### Convenções de Endpoints

#### Recursos RESTful
```
GET    /api/v1/leiloes          # Listar leilões
POST   /api/v1/leiloes          # Criar leilão
GET    /api/v1/leiloes/{id}     # Obter leilão específico
PUT    /api/v1/leiloes/{id}     # Atualizar leilão
DELETE /api/v1/leiloes/{id}     # Deletar leilão
```

#### Filtros e Paginação
```
GET /api/v1/leiloes?estado=SP&categoria=imoveis&page=1&limit=20
```

#### Respostas Padronizadas
```json
{
  "data": [...],
  "meta": {
    "total": 150,
    "page": 1,
    "limit": 20,
    "pages": 8
  }
}
```

### Tratamento de Erros
```python
from fastapi import HTTPException

# Erro de validação
raise HTTPException(
    status_code=422,
    detail="Dados inválidos"
)

# Erro de autorização
raise HTTPException(
    status_code=403,
    detail="Acesso negado"
)

# Erro não encontrado
raise HTTPException(
    status_code=404,
    detail="Recurso não encontrado"
)
```

## 🧪 Testes

### Backend - Pytest
```python
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_create_user():
    response = client.post(
        "/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "testpass123"
        }
    )
    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"

def test_login():
    # Primeiro criar usuário
    client.post("/register", json={...})
    
    # Depois fazer login
    response = client.post(
        "/login",
        json={"email": "test@example.com", "password": "testpass123"}
    )
    assert response.status_code == 200
    assert "access_token" in response.json()
```

### Frontend - Vitest
```javascript
import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import Login from '../pages/Login'

describe('Login Component', () => {
  it('renders login form', () => {
    render(<Login />)
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/senha/i)).toBeInTheDocument()
  })

  it('submits form with valid data', async () => {
    render(<Login />)
    
    fireEvent.change(screen.getByLabelText(/email/i), {
      target: { value: 'test@example.com' }
    })
    fireEvent.change(screen.getByLabelText(/senha/i), {
      target: { value: 'password123' }
    })
    
    fireEvent.click(screen.getByRole('button', { name: /entrar/i }))
    
    // Verificar comportamento esperado
  })
})
```

## 🔄 Sistema de Raspagem

### Estrutura Base
```python
import asyncio
import aiohttp
from bs4 import BeautifulSoup
from typing import List, Dict

class BaseScraper:
    def __init__(self, site_config: Dict):
        self.site_config = site_config
        self.session = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.session.close()
    
    async def scrape(self) -> List[Dict]:
        """Implementar lógica específica de cada site."""
        raise NotImplementedError

class SuperbidScraper(BaseScraper):
    async def scrape(self) -> List[Dict]:
        url = self.site_config['url']
        async with self.session.get(url) as response:
            html = await response.text()
            soup = BeautifulSoup(html, 'html.parser')
            
            leiloes = []
            for item in soup.select('.leilao-item'):
                leilao = {
                    'titulo': item.select_one('.titulo').text.strip(),
                    'data': item.select_one('.data').text.strip(),
                    'preco': item.select_one('.preco').text.strip(),
                    'link': item.select_one('a')['href']
                }
                leiloes.append(leilao)
            
            return leiloes
```

### Configuração de Sites
```python
SITES_CONFIG = {
    'superbid': {
        'url': 'https://www.superbid.net/',
        'scraper_class': 'SuperbidScraper',
        'selectors': {
            'container': '.leilao-item',
            'titulo': '.titulo',
            'data': '.data',
            'preco': '.preco'
        }
    },
    'megaleiloes': {
        'url': 'https://www.megaleiloes.com.br/',
        'scraper_class': 'MegaLeiloesScraper',
        'selectors': {...}
    }
}
```

## 🎨 Sistema de Design

### Cores (Tailwind)
```css
/* Tema Claro */
--background: oklch(1 0 0);           /* Branco */
--foreground: oklch(0.145 0 0);       /* Preto */
--primary: oklch(0.205 0 0);          /* Cinza escuro */
--secondary: oklch(0.97 0 0);         /* Cinza claro */

/* Tema Escuro */
--background: oklch(0.145 0 0);       /* Preto */
--foreground: oklch(0.985 0 0);       /* Branco */
--primary: oklch(0.922 0 0);          /* Branco */
--secondary: oklch(0.269 0 0);        /* Cinza escuro */
```

### Componentes Base
```jsx
// Button variants
<Button variant="default">Padrão</Button>
<Button variant="outline">Contorno</Button>
<Button variant="ghost">Fantasma</Button>
<Button variant="destructive">Destrutivo</Button>

// Card structure
<Card>
  <CardHeader>
    <CardTitle>Título</CardTitle>
    <CardDescription>Descrição</CardDescription>
  </CardHeader>
  <CardContent>
    Conteúdo
  </CardContent>
</Card>
```

## 🔐 Segurança

### Autenticação JWT
```python
from jose import JWTError, jwt
from datetime import datetime, timedelta

SECRET_KEY = "sua-chave-secreta"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise JWTError
        return email
    except JWTError:
        return None
```

### Validação de Dados
```python
from pydantic import BaseModel, validator, EmailStr

class UserCreate(BaseModel):
    email: EmailStr
    username: str
    password: str
    
    @validator('username')
    def username_alphanumeric(cls, v):
        assert v.isalnum(), 'Username deve ser alfanumérico'
        return v
    
    @validator('password')
    def password_strength(cls, v):
        if len(v) < 6:
            raise ValueError('Senha deve ter pelo menos 6 caracteres')
        return v
```

## 📊 Performance

### Backend Otimizações
```python
# Database queries otimizadas
from sqlalchemy.orm import joinedload

# Eager loading para evitar N+1
leiloes = db.query(Leilao)\
    .options(joinedload(Leilao.site))\
    .filter(Leilao.ativo == True)\
    .all()

# Paginação eficiente
def paginate(query, page: int, per_page: int):
    total = query.count()
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    return {
        'items': items,
        'total': total,
        'page': page,
        'pages': (total + per_page - 1) // per_page
    }
```

### Frontend Otimizações
```jsx
import { memo, useMemo, useCallback } from 'react'

// Memoização de componentes
const ExpensiveComponent = memo(({ data }) => {
  const processedData = useMemo(() => {
    return data.map(item => ({
      ...item,
      processed: true
    }))
  }, [data])

  const handleClick = useCallback((id) => {
    // Handler otimizado
  }, [])

  return (
    <div>
      {processedData.map(item => (
        <div key={item.id} onClick={() => handleClick(item.id)}>
          {item.name}
        </div>
      ))}
    </div>
  )
})
```

## 🚀 Próximas Funcionalidades

### 1. Sistema de Favoritos
```python
# Backend - Model
class Favorito(Base):
    __tablename__ = "favoritos"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    leilao_id = Column(Integer, ForeignKey("leiloes.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
```

### 2. Notificações
```python
# Sistema de alertas
class Alert(Base):
    __tablename__ = "alerts"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    keywords = Column(String)
    estado = Column(String)
    categoria = Column(String)
    preco_max = Column(Float)
    ativo = Column(Boolean, default=True)
```

### 3. Exportação de Dados
```python
import csv
from io import StringIO

def export_to_csv(leiloes):
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(['Título', 'Data', 'Estado', 'Cidade', 'Preço'])
    
    for leilao in leiloes:
        writer.writerow([
            leilao.titulo,
            leilao.data_realizacao,
            leilao.estado,
            leilao.cidade,
            leilao.preco_inicial
        ])
    
    return output.getvalue()
```

## 🤝 Contribuição

### Fluxo de Desenvolvimento
1. **Fork** do repositório
2. **Branch** para feature: `git checkout -b feature/nova-funcionalidade`
3. **Commit** das mudanças: `git commit -m 'Add: nova funcionalidade'`
4. **Push** para branch: `git push origin feature/nova-funcionalidade`
5. **Pull Request** para review

### Padrões de Commit
```
feat: adiciona nova funcionalidade
fix: corrige bug
docs: atualiza documentação
style: mudanças de formatação
refactor: refatoração de código
test: adiciona ou modifica testes
chore: tarefas de manutenção
```

### Code Review Checklist
- [ ] Código segue padrões estabelecidos
- [ ] Testes passando
- [ ] Documentação atualizada
- [ ] Performance considerada
- [ ] Segurança verificada
- [ ] Acessibilidade mantida

---

**Happy Coding!** 💻✨

