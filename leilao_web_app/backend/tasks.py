# backend/tasks.py
import os
import re
import time
import json
import logging
from typing import Dict, List, Optional
from datetime import datetime

import requests
from sqlalchemy.orm import Session

import models
from database import SessionLocal
from scraper import scrape_all_sites, DEFAULT_SITES_CONFIG

logger = logging.getLogger("tasks")
logging.basicConfig(level=logging.INFO)

# ======================================================================
# Helpers de normalização
# ======================================================================

PRICE_RE = re.compile(r"[^\d,\.]")

def to_float_brl(text: Optional[str]) -> Optional[float]:
    """Converte 'R$ 250.000,00' -> 250000.00; retorna None se não der."""
    if not text:
        return None
    t = PRICE_RE.sub("", text)
    if not t:
        return None
    # Heurística BR: vírgula = decimal
    t = t.replace(".", "").replace(",", ".")
    try:
        return float(t)
    except Exception:
        return None

def infer_categoria(titulo: str = "", url: str = "", site_nome: str = "") -> Optional[str]:
    s = f"{titulo} {url} {site_nome}".lower()
    if any(k in s for k in ["imóve", "imovel", "imoveis", "imóveis", "/imove", "apart", "casa", "terreno"]):
        return "imóveis"
    if any(k in s for k in ["veícu", "veicu", "carro", "moto", "caminh", "veiculos", "/veicul"]):
        return "veículos"
    if any(k in s for k in ["máquina", "maquina", "industrial", "equipament", "trator", "linha amarela"]):
        return "máquinas"
    if any(k in s for k in ["eletrôn", "eletron", "informát", "informat"]):
        return "eletrônicos"
    return "diversos"

BANK_DOMAINS = {
    "venda-imoveis.caixa.gov.br",
    "caixa.gov.br",
    "seuimovelbb.com.br",
    "bb.com.br",
    "santanderimoveis.com.br",
}
PUBLIC_DOMAINS = {
    "receita.fazenda.gov.br", "www25.receita.fazenda.gov.br",
    "gov.br",
    "correios.com.br", "www.correios.com.br",
    "detran.sp.gov.br", "www.detran.sp.gov.br",
}

def infer_origem(site_url: str = "", site_nome: str = "", origem_hint: Optional[str] = None) -> Optional[str]:
    if origem_hint:
        return origem_hint
    host = (site_url or "").lower()
    if any(d in host for d in BANK_DOMAINS):
        return "banco"
    if any(d in host for d in PUBLIC_DOMAINS):
        return "publico"
    return "privado"

# ======================================================================
# Geocoding opcional (Nominatim — 1 req/s, User-Agent próprio)
# Ativa apenas se GEO_ENABLE=1 (para evitar bloqueios) — política oficial:
# "No heavy uses (máximo absoluto 1 requisição por segundo)" e UA válido.
# https://operations.osmfoundation.org/policies/nominatim/
# ======================================================================

_last_geocode = 0.0

def geocode_city_state(city: Optional[str], state: Optional[str]) -> Optional[Dict[str, float]]:
    if os.getenv("GEO_ENABLE", "0") != "1":
        return None
    if not city or not state:
        return None
    # respeita 1 req/s
    global _last_geocode
    dt = time.time() - _last_geocode
    if dt < 1.1:
        time.sleep(1.1 - dt)

    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": f"{city}, {state}, Brasil", "format": "json", "limit": 1}
    headers = {"User-Agent": os.getenv("GEO_UA", "LeilaoWeb/1.0 (contato@exemplo.com)")}
    try:
        r = requests.get(url, params=params, headers=headers, timeout=20)
        _last_geocode = time.time()
        r.raise_for_status()
        data = r.json()
        if data:
            lat = float(data[0]["lat"]); lon = float(data[0]["lon"])
            return {"latitude": lat, "longitude": lon}
    except Exception as e:
        logger.warning(f"geocode falhou: {e}")
    return None

# ======================================================================
# Seeds e utilitários
# ======================================================================

def _get_or_create_admin(db: Session) -> models.User:
    user = db.query(models.User).first()
    if user:
        return user
    admin = models.User(
        email="admin@example.com",
        username="admin",
        hashed_password=models.get_password_hash("123456") if hasattr(models, "get_password_hash") else None,  # fallback
        is_admin=True,
    )
    if not admin.hashed_password:
        # se models não expõe get_password_hash, use o auth
        try:
            import auth
            admin.hashed_password = auth.get_password_hash("123456")
        except Exception:
            # último recurso: salva em claro (NÃO recomendado, só para dev)
            admin.hashed_password = "123456"
    db.add(admin)
    db.commit()
    db.refresh(admin)
    logger.info("Usuário admin criado: admin@example.com / 123456")
    return admin

def _seed_sites_if_empty(db: Session):
    count = db.query(models.LeilaoSite).count()
    if count > 0:
        return
    for s in DEFAULT_SITES_CONFIG:
        site = models.LeilaoSite(
            nome=s["nome"],
            url=s["url"],
            descricao=None,
            ativo=s.get("ativo", True),
        )
        # se modelo tiver colunas extras (verificado/domínio)
        if hasattr(models.LeilaoSite, "verificado"):
            host = s["url"].split("/")[2]
            site.verificado = True if (host in BANK_DOMAINS or host in PUBLIC_DOMAINS) else False
        if hasattr(models.LeilaoSite, "dominio_oficial"):
            site.dominio_oficial = s["url"].split("/")[2]
        db.add(site)
    db.commit()
    logger.info(f"Sites seed inseridos: {len(DEFAULT_SITES_CONFIG)}")

def _seed_leiloes_if_empty(db: Session):
    count = db.query(models.Leilao).count()
    if count > 0:
        return
    samples = [
        dict(titulo="Apartamento 2q em Contagem/MG", cidade="Contagem", estado="MG",
             categoria="imóveis", preco_inicial="R$ 180.000,00",
             link_detalhes="https://exemplo.local/imovel1", site_origem="Demo", tipo="judicial"),
        dict(titulo="HB20 1.6 2019 - BH/MG", cidade="Belo Horizonte", estado="MG",
             categoria="veículos", preco_inicial="R$ 28.000,00",
             link_detalhes="https://exemplo.local/veiculo1", site_origem="Demo", tipo="extrajudicial"),
        dict(titulo="Lote de eletrônicos - SP", cidade="São Paulo", estado="SP",
             categoria="eletrônicos", preco_inicial="R$ 5.000,00",
             link_detalhes="https://exemplo.local/eletron1", site_origem="Demo", tipo="administrativo"),
    ]
    for s in samples:
        item = models.Leilao(**s)
        # campos opcionais (se existirem no modelo)
        if hasattr(models.Leilao, "preco_inicial_num"):
            item.preco_inicial_num = to_float_brl(s.get("preco_inicial"))
        if hasattr(models.Leilao, "origem"):
            item.origem = "privado"
        if hasattr(models.Leilao, "created_at"):
            item.created_at = datetime.utcnow()
        db.add(item)
    db.commit()
    logger.info("Leilões de exemplo inseridos.")

# ======================================================================
# Upsert de itens raspados
# ======================================================================

def _find_existing(db: Session, item: Dict) -> Optional[models.Leilao]:
    link = (item.get("link_detalhes") or "").strip()
    if link:
        obj = db.query(models.Leilao).filter(models.Leilao.link_detalhes == link).first()
        if obj:
            return obj
    # fallback por (titulo, cidade, estado)
    ttl = (item.get("titulo") or "").strip()
    cid = (item.get("cidade") or "").strip()
    uf  = (item.get("estado") or "").strip()
    if ttl and uf:
        obj = (db.query(models.Leilao)
                 .filter(models.Leilao.titulo == ttl)
                 .filter(models.Leilao.estado == uf)
                 .filter(models.Leilao.cidade == cid if cid else True)
                 .first())
        return obj
    return None

def _apply_item_to_model(obj: models.Leilao, item: Dict):
    """Copia campos do dict para o modelo, respeitando atributos existentes."""
    mapping = {
        "titulo": "titulo",
        "descricao": "descricao",
        "cidade": "cidade",
        "estado": "estado",
        "tipo": "tipo",
        "categoria": "categoria",
        "preco_inicial": "preco_inicial",
        "site_origem": "site_origem",
        "link_detalhes": "link_detalhes",
    }
    # set básicos
    for k_model, k_src in mapping.items():
        if hasattr(obj, k_model) and (k_src in item) and item[k_src] is not None:
            setattr(obj, k_model, item[k_src])

    # datas
    if hasattr(obj, "data_realizacao") and item.get("data_realizacao"):
        if isinstance(item["data_realizacao"], datetime):
            obj.data_realizacao = item["data_realizacao"]
        else:
            # tenta parsear ISO/pt
            try:
                import dateparser
                obj.data_realizacao = dateparser.parse(str(item["data_realizacao"]))
            except Exception:
                pass
    if hasattr(obj, "data_fim") and item.get("data_fim"):
        val = item["data_fim"]
        if isinstance(val, datetime):
            obj.data_fim = val
        else:
            try:
                import dateparser
                obj.data_fim = dateparser.parse(str(val))
            except Exception:
                pass

    # numéricos normalizados
    if hasattr(obj, "preco_inicial_num"):
        pv = item.get("preco_inicial_num")
        if pv is None:
            pv = to_float_brl(item.get("preco_inicial"))
        if pv is not None:
            obj.preco_inicial_num = pv

    # origem (banco|publico|privado)
    if hasattr(obj, "origem"):
        ori = item.get("origem")
        if not ori:
            ori = infer_origem(item.get("link_detalhes") or "", item.get("site_origem") or "", None)
        obj.origem = ori

    # geocoding opcional
    if hasattr(obj, "latitude") and hasattr(obj, "longitude"):
        if obj.latitude is None or obj.longitude is None:
            geo = geocode_city_state(item.get("cidade"), item.get("estado"))
            if geo:
                obj.latitude = geo["latitude"]
                obj.longitude = geo["longitude"]

    if hasattr(obj, "created_at") and obj.created_at is None:
        obj.created_at = datetime.utcnow()

def upsert_leilao(db: Session, item: Dict) -> models.Leilao:
    """Upsert por link_detalhes (preferência) ou (titulo,cidade,estado)."""
    # garantias mínimas
    if not item.get("titulo"):
        item["titulo"] = "Lote"
    if not item.get("categoria"):
        item["categoria"] = infer_categoria(item.get("titulo", ""), item.get("link_detalhes", ""), item.get("site_origem", ""))

    obj = _find_existing(db, item)
    if obj:
        _apply_item_to_model(obj, item)
        db.add(obj)
        return obj

    # criar novo
    obj = models.Leilao(
        titulo=item.get("titulo"),
        descricao=item.get("descricao"),
        data_realizacao=item.get("data_realizacao") if isinstance(item.get("data_realizacao"), datetime) else None,
        cidade=item.get("cidade"),
        estado=item.get("estado"),
        tipo=item.get("tipo"),
        categoria=item.get("categoria"),
        preco_inicial=item.get("preco_inicial"),
        site_origem=item.get("site_origem"),
        link_detalhes=item.get("link_detalhes"),
    )

    # opcionais
    if hasattr(models.Leilao, "preco_inicial_num"):
        val = item.get("preco_inicial_num")
        if val is None:
            val = to_float_brl(item.get("preco_inicial"))
        obj.preco_inicial_num = val
    if hasattr(models.Leilao, "origem"):
        obj.origem = item.get("origem") or infer_origem(item.get("link_detalhes") or "", item.get("site_origem") or "")
    if hasattr(models.Leilao, "data_fim") and item.get("data_fim"):
        v = item["data_fim"]
        if isinstance(v, datetime):
            obj.data_fim = v
        else:
            try:
                import dateparser
                obj.data_fim = dateparser.parse(str(v))
            except Exception:
                pass
    if hasattr(models.Leilao, "created_at"):
        obj.created_at = datetime.utcnow()

    # geocode opcional
    if hasattr(models.Leilao, "latitude") and hasattr(models.Leilao, "longitude"):
        geo = geocode_city_state(item.get("cidade"), item.get("estado"))
        if geo:
            obj.latitude = geo["latitude"]
            obj.longitude = geo["longitude"]

    db.add(obj)
    return obj

# ======================================================================
# API pública chamada pelo main.py (Admin /admin/sync)
# ======================================================================

def sync_leiloes_from_sites() -> Dict[str, int]:
    """
    1) Lê sites ativos do banco; se não houver, usa DEFAULT_SITES_CONFIG.
    2) Roda scraper em todos.
    3) Faz upsert item a item.
    """
    db = SessionLocal()
    created = 0
    updated = 0
    try:
        # Monta lista de sites ativos
        sites_db = db.query(models.LeilaoSite).filter(models.LeilaoSite.ativo == True).all()
        if not sites_db:
            logger.info("Sem sites no BD; usando DEFAULT_SITES_CONFIG")
            sites_cfg = DEFAULT_SITES_CONFIG
        else:
            sites_cfg = []
            for s in sites_db:
                sites_cfg.append({
                    "id": s.id,
                    "nome": s.nome,
                    "url": s.url,
                    "ativo": s.ativo,
                    "origem": getattr(s, "origem", None) if hasattr(s, "origem") else None,
                })

        # roda raspagem
        items = scrape_all_sites(sites_cfg)
        logger.info(f"Total bruto raspado: {len(items)}")

        # upsert
        for idx, it in enumerate(items, 1):
            obj = _find_existing(db, it)
            if obj:
                _apply_item_to_model(obj, it)
                updated += 1
            else:
                upsert_leilao(db, it)
                created += 1

            # commit em lotes p/ reduzir locks
            if idx % 50 == 0:
                db.commit()
        db.commit()

        logger.info(f"Sync concluída: criados={created}, atualizados={updated}")
        return {"created": created, "updated": updated}

    except Exception as e:
        logger.exception(f"Erro na sincronização: {e}")
        return {"created": created, "updated": updated, "error": str(e)}
    finally:
        db.close()

# ======================================================================
# Seed inicial (chamado no startup do main.py)
# ======================================================================

def populate_sample_data():
    db = SessionLocal()
    try:
        _get_or_create_admin(db)
        _seed_sites_if_empty(db)
        _seed_leiloes_if_empty(db)
    finally:
        db.close()
