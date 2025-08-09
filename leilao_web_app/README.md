# LeilãoWeb - Sistema de Raspagem de Leilões

Sistema web completo para descobrir, monitorar e participar de leilões judiciais, empresariais e online em todo o território nacional.

## 🚀 Funcionalidades

### Para Usuários
- **Busca Avançada**: Encontre leilões por localização, categoria, preço e muito mais
- **Dashboard Personalizado**: Visualize estatísticas e tendências do mercado
- **Perfil de Usuário**: Gerencie suas informações e preferências
- **Interface Moderna**: Design responsivo e intuitivo

### Para Administradores
- **Gestão de Sites**: Adicione, edite e remova sites de leilão
- **Sincronização Manual**: Execute coletas de dados sob demanda
- **Estatísticas Avançadas**: Monitore o desempenho do sistema

## 🛠️ Tecnologias Utilizadas

### Backend
- **FastAPI**: Framework web moderno e rápido
- **SQLAlchemy**: ORM para banco de dados
- **SQLite**: Banco de dados leve e eficiente
- **JWT**: Autenticação segura
- **Pydantic**: Validação de dados
- **CORS**: Suporte para requisições cross-origin

### Frontend
- **React**: Biblioteca para interfaces de usuário
- **Vite**: Build tool rápido e moderno
- **Tailwind CSS**: Framework CSS utilitário
- **Shadcn/UI**: Componentes de interface elegantes
- **Lucide Icons**: Ícones modernos e consistentes
- **Recharts**: Gráficos e visualizações

## 📋 Pré-requisitos

- Python 3.11 ou superior
- Node.js 20.18.0 ou superior
- pnpm (gerenciador de pacotes)

## 🔧 Instalação e Configuração

### 1. Clone o Repositório
```bash
git clone <url-do-repositorio>
cd leilao_web_app
```

### 2. Configuração do Backend

#### Instalar Dependências
```bash
cd backend
pip install -r requirements.txt
```

#### Inicializar o Banco de Dados
O banco de dados SQLite será criado automaticamente na primeira execução.

#### Executar o Backend
```bash
python main.py
```

O backend estará disponível em: `http://localhost:8000`

### 3. Configuração do Frontend

#### Instalar Dependências
```bash
cd frontend/leilao-frontend
pnpm install
```

#### Executar o Frontend
```bash
pnpm run dev --host
```

O frontend estará disponível em: `http://localhost:5173`

## 🎯 Como Usar

### Primeiro Acesso

1. **Acesse o sistema**: Abra `http://localhost:5173` no seu navegador
2. **Crie uma conta**: Clique em "Cadastrar" e preencha seus dados
3. **Faça login**: Use suas credenciais para acessar o sistema

### Funcionalidades Principais

#### Para Usuários Comuns
- **Dashboard**: Visualize estatísticas gerais do sistema
- **Buscar Leilões**: Use filtros para encontrar leilões específicos
- **Perfil**: Gerencie suas informações pessoais

#### Para Administradores
- **Administração de Sites**: Gerencie os sites de leilão integrados
- **Sincronização**: Execute coletas manuais de dados
- **Estatísticas**: Monitore o desempenho do sistema

### Criando um Usuário Administrador

Por padrão, o primeiro usuário criado no sistema recebe privilégios de administrador. Para criar usuários administradores adicionais, você pode:

1. Acessar o banco de dados diretamente
2. Modificar o campo `is_admin` para `True` no registro do usuário

## 📁 Estrutura do Projeto

```
leilao_web_app/
├── backend/                 # Código do backend (FastAPI)
│   ├── main.py             # Arquivo principal da API
│   ├── database.py         # Configuração do banco de dados
│   ├── models.py           # Modelos SQLAlchemy
│   ├── schemas.py          # Schemas Pydantic
│   ├── auth.py             # Autenticação JWT
│   ├── scraper.py          # Módulo de raspagem
│   ├── tasks.py            # Tarefas de sincronização
│   └── requirements.txt    # Dependências Python
├── frontend/               # Código do frontend (React)
│   └── leilao-frontend/    # Aplicação React
│       ├── src/
│       │   ├── components/ # Componentes reutilizáveis
│       │   ├── contexts/   # Contextos React
│       │   ├── pages/      # Páginas da aplicação
│       │   └── main.jsx    # Ponto de entrada
│       ├── index.html      # Template HTML
│       └── package.json    # Dependências Node.js
└── README.md              # Este arquivo
```

## 🔌 API Endpoints

### Autenticação
- `POST /register` - Registrar novo usuário
- `POST /login` - Fazer login
- `GET /me` - Obter dados do usuário atual

### Leilões
- `GET /leiloes` - Buscar leilões (com filtros)
- `GET /stats` - Obter estatísticas do sistema

### Administração (apenas admins)
- `GET /admin/sites` - Listar sites cadastrados
- `POST /admin/sites` - Adicionar novo site
- `PUT /admin/sites/{id}` - Atualizar site
- `DELETE /admin/sites/{id}` - Remover site
- `POST /admin/sync` - Executar sincronização manual

## 🔒 Segurança

- **Autenticação JWT**: Tokens seguros para autenticação
- **Validação de Dados**: Pydantic para validação rigorosa
- **CORS Configurado**: Apenas origens autorizadas
- **Senhas Hasheadas**: Bcrypt para proteção de senhas

## 🚀 Próximos Passos

### Funcionalidades Planejadas
- Sistema de favoritos para leilões
- Alertas personalizados por email/SMS
- Exportação de dados (CSV, ICS)
- Integração com Google Maps
- Sistema de notificações em tempo real
- API para desenvolvedores terceiros

### Melhorias Técnicas
- Implementação completa do sistema de raspagem
- Cache Redis para melhor performance
- Testes automatizados
- CI/CD pipeline
- Monitoramento e logs estruturados

## 🌐 Opções de Hospedagem

### Hospedagem Gratuita/Barata
1. **Vercel** (Frontend) + **Railway** (Backend)
2. **Netlify** (Frontend) + **Heroku** (Backend)
3. **GitHub Pages** (Frontend) + **PythonAnywhere** (Backend)
4. **VPS Barata**: DigitalOcean, Vultr, Linode

### Recomendação para Produção
- **Frontend**: Vercel ou Netlify (gratuito)
- **Backend**: Railway ou Heroku (planos básicos)
- **Banco de Dados**: PostgreSQL (Railway/Heroku)
- **Custo estimado**: $5-15/mês

## 🤝 Contribuição

1. Fork o projeto
2. Crie uma branch para sua feature (`git checkout -b feature/AmazingFeature`)
3. Commit suas mudanças (`git commit -m 'Add some AmazingFeature'`)
4. Push para a branch (`git push origin feature/AmazingFeature`)
5. Abra um Pull Request

## 📝 Licença

Este projeto está sob a licença MIT. Veja o arquivo `LICENSE` para mais detalhes.

## 📞 Suporte

Para dúvidas ou suporte, entre em contato através de:
- Email: suporte@leilaoweb.com
- GitHub Issues: [Criar Issue](https://github.com/seu-usuario/leilao-web/issues)

---

**LeilãoWeb** - Encontre os melhores leilões do Brasil! 🏆

