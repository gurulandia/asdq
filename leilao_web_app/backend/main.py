import os
import json
import logging
from datetime import datetime, date
from typing import Optional, List

from fastapi import FastAPI, Depends, HTTPException, status, Body, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import or_, text

import models
import auth
import database
from database import get_db, engine
from tasks import sync_leiloes_from_sites, populate_sample_data

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("leilaoweb")

# -----------------------------------------------------------------------------
# App & Middlewares
# -----------------------------------------------------------------------------
app = FastAPI(title="Leilão Web App API", version="1.0.0")

# CORS via env: CORS_ORIGINS="http://localhost:5173,http://127.0.0.1:5173"
_cors = os.getenv("CORS_ORIGINS", "")
allowed = [o.strip() for o in _cors.split(",") if o.strip()] or [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# TRUSTED_HOSTS="example.com,localhost"
_trusted_hosts = os.getenv("TRUSTED_HOSTS", "")
_hosts = [h.strip() for h in _trusted_hosts.split(",") if h.strip()]
if _hosts:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=_hosts)

# -----------------------------------------------------------------------------
# E-mail simples (SMTP) — opcional
# -----------------------------------------------------------------------------
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
FROM_EMAIL = os.getenv("FROM_EMAIL", SMTP_USER or "no-reply@leilaoweb.local")

def send_email(to_email: str, subject: str, body: str) -> bool:
    """Envia e-mail via SMTP; retorna False se não configurado."""
    if not (SMTP_HOST and SMTP_USER and SMTP_PASS and to_email):
        return False
    try:
        import smtplib
        from email.mime.text import MIMEText
        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"] = FROM_EMAIL
        msg["To"] = to_email
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as s:
            s.starttls()
            s.login(SMTP_USER, SMTP_PASS)
            s.sendmail(FROM_EMAIL, [to_email], msg.as_string())
        return True
    except Exception as e:
        logger.warning(f"Falha ao enviar e-mail: {e}")
        return False

# -----------------------------------------------------------------------------
# DB bootstrap & migrações leves (SQLite)
# -----------------------------------------------------------------------------
def ensure_tables():
    # Cria tabelas definidas em models.py (se não existirem)
    models.Base.metadata.create_all(bind=engine)

def ensure_columns():
    """Pequena 'migração' aditiva em SQLite para colunas usadas nos filtros/recursos."""
    with engine.connect() as conn:
        # Tabela leilao
        rows = conn.execute(text("PRAGMA table_info(leilao)")).fetchall()
        cols = {r[1] for r in rows}
        def add_leilao(col, ddl):
            if col not in cols:
                conn.execute(text(f"ALTER TABLE leilao ADD COLUMN {ddl}"))

        add_leilao("preco_inicial_num", "REAL")
        add_leilao("lance_atual_num", "REAL")
        add_leilao("origem", "VARCHAR(20)")
        add_leilao("data_fim", "DATETIME")
        add_leilao("latitude", "REAL")
        add_leilao("longitude", "REAL")
        add_leilao("created_at", "DATETIME")

        # Tabela leilao_site (selo verificado)
        rows2 = conn.execute(text("PRAGMA table_info(leilao_site)")).fetchall()
        cols2 = {r[1] for r in rows2}
        def add_site(col, ddl):
            if col not in cols2:
                conn.execute(text(f"ALTER TABLE leilao_site ADD COLUMN {ddl}"))
        add_site("verificado", "BOOLEAN")
        add_site("dominio_oficial", "VARCHAR(255)")

@app.on_event("startup")
def on_startup():
    ensure_tables()
    ensure_columns()
    populate_sample_data()
    # só liga o agendador se quiser usar alertas
    if os.getenv("ALERTS_ENABLE", "0") == "1":
        start_scheduler()


    ensure_tables()
    ensure_columns()
    populate_sample_data()  # cria admin + sites seed + leilões demo (se vazio)
    start_scheduler()

# -----------------------------------------------------------------------------
# Schemas (mínimos) para requests
# -----------------------------------------------------------------------------
class RegisterRequest(BaseModel):
    email: str
    username: str
    password: str

class LoginRequest(BaseModel):
    email: str
    password: str

class SiteRequest(BaseModel):
    nome: str
    url: str
    descricao: Optional[str] = None
    ativo: bool = True
    origem: Optional[str] = None  # banco|publico|privado (opcional)

class SavedSearchIn(BaseModel):
    nome: str
    filtros: dict
    frequencia: str = "daily"   # daily|weekly
    email: Optional[str] = None
    ativo: bool = True

# -----------------------------------------------------------------------------
# Helpers de serialização
# -----------------------------------------------------------------------------
def site_to_dict(s: models.LeilaoSite) -> dict:
    return {
        "id": s.id,
        "nome": s.nome,
        "url": s.url,
        "descricao": s.descricao,
        "ativo": s.ativo,
        "verificado": getattr(s, "verificado", False),
        "dominio_oficial": getattr(s, "dominio_oficial", None),
        "created_at": getattr(s, "created_at", None),
    }

def leilao_to_dict(l: models.Leilao) -> dict:
    return {
        "id": l.id,
        "titulo": l.titulo,
        "descricao": l.descricao,
        "data_realizacao": l.data_realizacao,
        "data_fim": getattr(l, "data_fim", None),
        "cidade": l.cidade,
        "estado": l.estado,
        "tipo": l.tipo,              # judicial|extrajudicial|venda_direta (se existir)
        "categoria": l.categoria,    # imóveis|veículos|...
        "preco_inicial": l.preco_inicial,  # string
        "preco_inicial_num": getattr(l, "preco_inicial_num", None),
        "lance_atual_num": getattr(l, "lance_atual_num", None),
        "site_origem": l.site_origem,
        "origem": getattr(l, "origem", None),  # banco|publico|privado
        "link_detalhes": l.link_detalhes,
        "latitude": getattr(l, "latitude", None),
        "longitude": getattr(l, "longitude", None),
    }

def user_to_dict(u: models.User) -> dict:
    return {
        "id": u.id,
        "email": u.email,
        "username": u.username,
        "is_admin": u.is_admin,
        "created_at": getattr(u, "created_at", None),
    }

# -----------------------------------------------------------------------------
# Rotas públicas
# -----------------------------------------------------------------------------
@app.get("/")
def root():
    return {"message": "Leilão Web App API", "version": "1.0.0"}

@app.post("/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    # primeiro usuário vira admin
    count_users = db.query(models.User).count()
    if db.query(models.User).filter(models.User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email já cadastrado")

    hashed = auth.get_password_hash(payload.password)
    user = models.User(
        email=payload.email,
        username=payload.username,
        hashed_password=hashed,
        is_admin=(count_users == 0),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"ok": True, "user": user_to_dict(user)}

@app.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = auth.authenticate_user(db, payload.email, payload.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciais inválidas")
    access_token = auth.create_access_token({"sub": str(user.id)})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/me")
def me(current_user: models.User = Depends(auth.get_current_user)):
    return user_to_dict(current_user)

# -----------------------------------------------------------------------------
# Busca de leilões + filtros + batch
# -----------------------------------------------------------------------------
@app.get("/leiloes")
def list_leiloes(
    estado: Optional[str] = Query(None, description="UF, ex.: SP"),
    cidade: Optional[str] = Query(None, description="Cidade contém"),
    categoria: Optional[str] = Query(None, description="imóveis, veículos, etc."),
    tipo: Optional[str] = Query(None, description="judicial|extrajudicial|venda_direta"),
    origem: Optional[str] = Query(None, description="banco|publico|privado"),
    q: Optional[str] = Query(None, description="Busca em título/descrição"),
    preco_min: Optional[float] = Query(None, ge=0),
    preco_max: Optional[float] = Query(None, ge=0),
    data_de: Optional[str] = Query(None, description="YYYY-MM-DD"),
    data_ate: Optional[str] = Query(None, description="YYYY-MM-DD"),
    ordenar: Optional[str] = Query("recentes", description="recentes|preco_asc|preco_desc|data_asc|data_desc"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    qset = db.query(models.Leilao)

    if estado:
        qset = qset.filter(models.Leilao.estado == estado.upper())
    if cidade:
        qset = qset.filter(models.Leilao.cidade.ilike(f"%{cidade}%"))
    if categoria:
        qset = qset.filter(models.Leilao.categoria.ilike(f"%{categoria}%"))
    if tipo:
        qset = qset.filter(models.Leilao.tipo == tipo)
    if origem:
        qset = qset.filter(models.Leilao.origem == origem)
    if q:
        like = f"%{q}%"
        qset = qset.filter(
            or_(
                models.Leilao.titulo.ilike(like),
                models.Leilao.descricao.ilike(like),
            )
        )

    if preco_min is not None:
        qset = qset.filter(models.Leilao.preco_inicial_num >= preco_min)
    if preco_max is not None:
        qset = qset.filter(models.Leilao.preco_inicial_num <= preco_max)

    if data_de:
        try:
            de = datetime.fromisoformat(data_de).date()
            qset = qset.filter(models.Leilao.data_realizacao >= de)
        except Exception:
            pass
    if data_ate:
        try:
            ate = datetime.fromisoformat(data_ate).date()
            qset = qset.filter(models.Leilao.data_realizacao <= ate)
        except Exception:
            pass

    if ordenar == "preco_asc":
        qset = qset.order_by(models.Leilao.preco_inicial_num.asc().nullslast())
    elif ordenar == "preco_desc":
        qset = qset.order_by(models.Leilao.preco_inicial_num.desc().nullslast())
    elif ordenar == "data_asc":
        qset = qset.order_by(models.Leilao.data_realizacao.asc().nullslast(), models.Leilao.id.desc())
    elif ordenar == "data_desc":
        qset = qset.order_by(models.Leilao.data_realizacao.desc().nullslast(), models.Leilao.id.desc())
    else:
        qset = qset.order_by(models.Leilao.id.desc())

    itens = qset.offset(offset).limit(limit).all()
    return [leilao_to_dict(l) for l in itens]

@app.get("/leiloes/batch")
def leiloes_batch(
    ids: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    try:
        id_list = [int(x) for x in ids.split(",") if x.strip().isdigit()]
    except Exception:
        raise HTTPException(status_code=400, detail="ids inválidos")
    itens = db.query(models.Leilao).filter(models.Leilao.id.in_(id_list)).all()
    return [leilao_to_dict(l) for l in itens]

@app.get("/estados")
def list_estados(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    rows = (
        db.query(models.Leilao.estado)
        .filter(models.Leilao.estado.isnot(None))
        .distinct()
        .all()
    )
    ufs = sorted([r[0] for r in rows if r[0]])
    return ufs

# -----------------------------------------------------------------------------
# Estatísticas para o Dashboard
# -----------------------------------------------------------------------------
@app.get("/stats")
def stats(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    total_leiloes = db.query(models.Leilao).count()
    total_sites = db.query(models.LeilaoSite).count()

    rows_estado = db.query(models.Leilao.estado, text("COUNT(*)")).group_by(models.Leilao.estado).all()
    por_estado = [{"estado": r[0] or "ND", "count": r[1]} for r in rows_estado if r[0]]

    rows_cat = db.query(models.Leilao.categoria, text("COUNT(*)")).group_by(models.Leilao.categoria).all()
    por_categoria = [{"categoria": r[0] or "ND", "count": r[1]} for r in rows_cat if r[0]]

    return {
        "total_leiloes": total_leiloes,
        "total_sites": total_sites,
        "por_estado": por_estado,
        "por_categoria": por_categoria,
    }

# -----------------------------------------------------------------------------
# Favoritos
# -----------------------------------------------------------------------------
@app.get("/favorites")
def list_favorites(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    favs = db.query(models.Favorite).filter(models.Favorite.user_id == current_user.id).all()
    ids = [f.leilao_id for f in favs]
    if not ids:
        return []
    itens = db.query(models.Leilao).filter(models.Leilao.id.in_(ids)).all()
    return [leilao_to_dict(l) for l in itens]

@app.post("/favorites/{leilao_id}")
def add_favorite(
    leilao_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    exists = db.query(models.Favorite).filter_by(user_id=current_user.id, leilao_id=leilao_id).first()
    if exists:
        return {"ok": True}
    fav = models.Favorite(user_id=current_user.id, leilao_id=leilao_id)
    db.add(fav)
    db.commit()
    return {"ok": True}

@app.delete("/favorites/{leilao_id}")
def remove_favorite(
    leilao_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    fav = db.query(models.Favorite).filter_by(user_id=current_user.id, leilao_id=leilao_id).first()
    if fav:
        db.delete(fav)
        db.commit()
    return {"ok": True}

# -----------------------------------------------------------------------------
# Alertas (buscas salvas + e-mail)
# -----------------------------------------------------------------------------
@app.get("/alerts")
def alerts_list(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    rows = (
        db.query(models.SavedSearch)
        .filter_by(user_id=current_user.id)
        .order_by(models.SavedSearch.id.desc())
        .all()
    )
    return [{
        "id": r.id,
        "nome": r.nome,
        "filtros": json.loads(r.filtros_json),
        "frequencia": r.frequencia,
        "email": r.email,
        "ativo": r.ativo,
        "last_run": r.last_run
    } for r in rows]

@app.post("/alerts")
def alerts_create(
    payload: SavedSearchIn,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    row = models.SavedSearch(
        user_id=current_user.id,
        nome=payload.nome,
        filtros_json=json.dumps(payload.filtros),
        frequencia=payload.frequencia,
        email=payload.email,
        ativo=payload.ativo
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    # exemplo: confirmação assíncrona (não bloqueia a resposta)
    if payload.email:
        background.add_task(send_email, payload.email, "[LeilãoWeb] Alerta criado", f"Sua busca '{payload.nome}' foi salva.")
    return {"ok": True, "id": row.id}

@app.put("/alerts/{alert_id}")
def alerts_update(
    alert_id: int,
    payload: SavedSearchIn,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    row = db.query(models.SavedSearch).filter_by(id=alert_id, user_id=current_user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Alerta não encontrado")
    row.nome = payload.nome
    row.filtros_json = json.dumps(payload.filtros)
    row.frequencia = payload.frequencia
    row.email = payload.email
    row.ativo = payload.ativo
    db.commit()
    return {"ok": True}

@app.delete("/alerts/{alert_id}")
def alerts_delete(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    row = db.query(models.SavedSearch).filter_by(id=alert_id, user_id=current_user.id).first()
    if row:
        db.delete(row)
        db.commit()
    return {"ok": True}

# -----------------------------------------------------------------------------
# Admin endpoints (requer is_admin)
# -----------------------------------------------------------------------------
def require_admin(user: models.User):
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Acesso negado (somente admin)")

@app.get("/admin/sites")
def admin_list_sites(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    require_admin(current_user)
    sites = db.query(models.LeilaoSite).order_by(models.LeilaoSite.id.desc()).all()
    return [site_to_dict(s) for s in sites]

@app.post("/admin/sites")
def admin_create_site(
    payload: SiteRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    require_admin(current_user)
    if db.query(models.LeilaoSite).filter(models.LeilaoSite.url == payload.url).first():
        raise HTTPException(status_code=400, detail="URL já cadastrada")
    site = models.LeilaoSite(
        nome=payload.nome,
        url=payload.url,
        descricao=payload.descricao,
        ativo=payload.ativo,
    )
    # se quiser: site.verificado / dominio_oficial aqui
    db.add(site)
    db.commit()
    db.refresh(site)
    return site_to_dict(site)

@app.put("/admin/sites/{site_id}")
def admin_update_site(
    site_id: int,
    payload: SiteRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    require_admin(current_user)
    site = db.query(models.LeilaoSite).get(site_id)
    if not site:
        raise HTTPException(status_code=404, detail="Site não encontrado")
    site.nome = payload.nome
    site.url = payload.url
    site.descricao = payload.descricao
    site.ativo = payload.ativo
    db.commit()
    db.refresh(site)
    return site_to_dict(site)

@app.delete("/admin/sites/{site_id}")
def admin_delete_site(
    site_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    require_admin(current_user)
    site = db.query(models.LeilaoSite).get(site_id)
    if not site:
        raise HTTPException(status_code=404, detail="Site não encontrado")
    db.delete(site)
    db.commit()
    return {"ok": True}

@app.post("/admin/sync")
def admin_sync(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    require_admin(current_user)
    sync_leiloes_from_sites()
    return {"ok": True, "message": "Sincronização iniciada/concluída"}

# -----------------------------------------------------------------------------
# Agendador de alertas (APScheduler)
# -----------------------------------------------------------------------------
from apscheduler.schedulers.background import BackgroundScheduler

scheduler: Optional[BackgroundScheduler] = None

def run_saved_searches():
    """Executa buscas salvas e envia e-mails com novos itens desde o last_run."""
    db = database.SessionLocal()
    try:
        ativos = db.query(models.SavedSearch).filter(models.SavedSearch.ativo == True).all()
        for ss in ativos:
            filtros = json.loads(ss.filtros_json)
            qset = db.query(models.Leilao)
            if filtros.get("estado"):   qset = qset.filter(models.Leilao.estado == filtros["estado"])
            if filtros.get("cidade"):   qset = qset.filter(models.Leilao.cidade.ilike(f"%{filtros['cidade']}%"))
            if filtros.get("categoria"):qset = qset.filter(models.Leilao.categoria.ilike(f"%{filtros['categoria']}%"))
            if filtros.get("tipo"):     qset = qset.filter(models.Leilao.tipo == filtros["tipo"])
            if filtros.get("origem"):   qset = qset.filter(models.Leilao.origem == filtros["origem"])
            if ss.last_run:
                qset = qset.filter(models.Leilao.created_at > ss.last_run)
            novos = qset.order_by(models.Leilao.id.desc()).limit(20).all()
            if novos:
                user = db.query(models.User).get(ss.user_id)
                to = ss.email or (user.email if user else None)
                if to:
                    linhas = [f"- {l.titulo} ({l.cidade}/{l.estado}) {l.link_detalhes or ''}" for l in novos]
                    body = f"Novos leilões para '{ss.nome}':\n\n" + "\n".join(linhas)
                    send_email(to, f"[LeilãoWeb] Novos itens em '{ss.nome}'", body)
            ss.last_run = datetime.utcnow()
        db.commit()
    except Exception as e:
        logger.warning(f"run_saved_searches erro: {e}")
    finally:
        db.close()

def start_scheduler():
    global scheduler
    if scheduler:
        return
    scheduler = BackgroundScheduler(timezone="America/Sao_Paulo")
    # a cada 30 minutos; ajuste conforme necessidade (CronTrigger, etc.)
    scheduler.add_job(run_saved_searches, "interval", minutes=30, id="alerts")
    scheduler.start()
    logger.info("Scheduler iniciado (alerts cada 30 min).")

@app.on_event("shutdown")
def on_shutdown():
    global scheduler
    if scheduler:
        scheduler.shutdown(wait=False)

# -----------------------------------------------------------------------------
# Uvicorn dev
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("main:app", host=host, port=port, reload=True)
