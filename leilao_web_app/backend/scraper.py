# backend/scraper.py
import logging
from datetime import datetime
from typing import List, Dict, Callable, Optional
from urllib.parse import urlparse, urljoin
import re

import requests
from bs4 import BeautifulSoup
import dateparser

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("scraper")

DEFAULT_HEADERS = {
    "User-Agent": (
        "LeilaoWebBot/1.0 (+contato@exemplo.com) "
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/127 Safari/537.36"
    )
}

# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------
def parse_date_pt(text: str) -> Optional[datetime]:
    if not text:
        return None
    try:
        return dateparser.parse(text, languages=["pt", "pt-br"])
    except Exception:
        return None

def parse_price_br(text: str) -> Optional[float]:
    """'R$ 250.000,00' -> 250000.00"""
    if not text:
        return None
    t = re.sub(r"[^\d,\.]", "", text)
    if not t:
        return None
    t = t.replace(".", "").replace(",", ".")
    try:
        return float(t)
    except Exception:
        return None

def absolutize(base_url: str, href: str) -> str:
    try:
        return urljoin(base_url, href)
    except Exception:
        return href or base_url

def get_domain(url: str) -> str:
    try:
        return urlparse(url).netloc.lower()
    except Exception:
        return ""

def fetch_html(url: str, timeout: int = 25) -> Optional[BeautifulSoup]:
    try:
        res = requests.get(url, timeout=timeout, headers=DEFAULT_HEADERS)
        res.raise_for_status()
        return BeautifulSoup(res.text, "html.parser")
    except Exception as e:
        logger.warning(f"Falha ao baixar {url}: {e}")
        return None

def build_item(site: Dict, **kwargs) -> Dict:
    """Item padrão para upsert no BD (consumido em tasks.sync)."""
    return {
        "titulo": kwargs.get("titulo"),
        "descricao": kwargs.get("descricao"),
        "data_realizacao": kwargs.get("data_realizacao"),
        "data_fim": kwargs.get("data_fim"),
        "cidade": kwargs.get("cidade"),
        "estado": kwargs.get("estado"),
        "tipo": kwargs.get("tipo"),                # judicial|extrajudicial|...
        "categoria": kwargs.get("categoria"),      # imóveis|veículos|diversos
        "preco_inicial": kwargs.get("preco_inicial"),
        "preco_inicial_num": kwargs.get("preco_inicial_num"),
        "site_origem": site.get("nome"),
        "origem": kwargs.get("origem"),            # banco|publico|privado
        "link_detalhes": kwargs.get("link_detalhes"),
        "site_id": site.get("id"),
    }

def parse_cards_by_selectors(site: Dict, url: str, selectors: List[str],
                             defaults: Dict = None, limit: int = 150) -> List[Dict]:
    """Utilitário para reduzir duplicação nos parsers."""
    defaults = defaults or {}
    soup = fetch_html(url)
    if not soup:
        return []
    items, seen = [], set()
    for sel in selectors:
        for a in soup.select(sel)[:limit]:
            title = (a.get_text() or "").strip()
            href = a.get("href") or ""
            link = absolutize(url, href)
            if not title or link in seen:
                continue
            seen.add(link)
            payload = {
                "titulo": title,
                "link_detalhes": link,
            }
            payload.update(defaults)
            items.append(build_item(site, **payload))
    logger.info(f"[{get_domain(url)}] coletados {len(items)}")
    return items

# ---------------------------------------------------------------------
# Parsers — Portais privados já existentes
# ---------------------------------------------------------------------
def parse_superbid(site: Dict) -> List[Dict]:
    return parse_cards_by_selectors(
        site,
        site["url"],
        ["a[href*='/lotes/']", "a[href*='/leiloes/']", "a[href*='/lote/']"],
        {"origem": "privado"}
    )

def parse_megaleiloes(site: Dict) -> List[Dict]:
    return parse_cards_by_selectors(
        site,
        site["url"],
        ["a[href*='/lotes']", "a[href*='/leilao']", "a[href*='/imoveis']"],
        {"origem": "privado", "tipo": "judicial"}
    )

def parse_sold(site: Dict) -> List[Dict]:
    return parse_cards_by_selectors(
        site,
        site["url"],
        ["a[href*='/lote/']", "a[href*='/leilao/']"],
        {"origem": "privado"}
    )

def parse_zuk(site: Dict) -> List[Dict]:
    return parse_cards_by_selectors(
        site,
        site["url"],
        ["a[href*='/leilao-de-imoveis']", "a[href*='/leilao-judicial']", "a[href*='/imoveis']"],
        {"origem": "privado", "categoria": "imóveis", "tipo": "judicial"}
    )

def parse_sodre(site: Dict) -> List[Dict]:
    return parse_cards_by_selectors(
        site,
        site["url"],
        ["a[href*='/leiloes']", "a[href*='/lote']", "a[href*='/veiculo']", "a[href*='/veiculos']"],
        {"origem": "privado", "categoria": "veículos"}
    )

def parse_vip(site: Dict) -> List[Dict]:
    return parse_cards_by_selectors(
        site,
        site["url"],
        ["a[href*='/lotes']", "a[href*='/leiloes']", "a[href*='/veiculos']"],
        {"origem": "privado", "categoria": "veículos"}
    )

def parse_copart(site: Dict) -> List[Dict]:
    return parse_cards_by_selectors(
        site,
        site["url"],
        ["a[href*='/lotes']", "a[href*='/lot']", "a[href*='/search']"],
        {"origem": "privado", "categoria": "veículos"}
    )

# ---------------------------------------------------------------------
# Parsers — Bancos (imóveis/bens) oficiais
# ---------------------------------------------------------------------
def parse_caixa_imoveis(site: Dict) -> List[Dict]:
    # venda-imoveis.caixa.gov.br e páginas informativas em caixa.gov.br
    return parse_cards_by_selectors(
        site,
        site["url"],
        [
            "a[href*='busca-imovel']", "a[href*='detalhe-imovel']",
            "a[href*='/imoveis-venda/']", "a[href*='/imoveis/']"
        ],
        {"origem": "banco", "categoria": "imóveis"}
    )

def parse_caixa_bens_moveis(site: Dict) -> List[Dict]:
    return parse_cards_by_selectors(
        site,
        site["url"],
        ["a[href*='bens-moveis']", "a[href*='leilao']", "a[href*='licitacao']"],
        {"origem": "banco", "categoria": "diversos"}
    )

def parse_bb_imoveis(site: Dict) -> List[Dict]:
    # Portal oficial: seuimovelbb.com.br e página institucional do bb.com.br
    return parse_cards_by_selectors(
        site,
        site["url"],
        ["a[href*='/catalogo']", "a[href*='/imovel']", "a[href*='/venda-de-imoveis']"],
        {"origem": "banco", "categoria": "imóveis"}
    )

def parse_santander_imoveis(site: Dict) -> List[Dict]:
    return parse_cards_by_selectors(
        site,
        site["url"],
        ["a[href*='/imovel']", "a[href*='/residencial']", "a[href*='/imoveis']"],
        {"origem": "banco", "categoria": "imóveis"}
    )

# ---------------------------------------------------------------------
# Parsers — Órgãos públicos (links oficiais/editais)
# ---------------------------------------------------------------------
def parse_receita_federal(site: Dict) -> List[Dict]:
    # Lista de editais no SLE (algumas páginas são dinâmicas, aqui coletamos os anchors)
    soup = fetch_html(site["url"])
    if not soup:
        return []
    items, seen = [], set()
    for a in soup.select("a[href]"):
        href = a.get("href") or ""
        text = (a.get_text() or "").strip()
        if "/sle-" not in href and "receita" not in href.lower():
            continue
        link = absolutize(site["url"], href)
        if link in seen:
            continue
        seen.add(link)
        items.append(build_item(
            site,
            titulo=text or "Edital/Lista de Lotes",
            categoria="diversos",
            origem="publico",
            tipo="administrativo",
            link_detalhes=link
        ))
    logger.info(f"[receita] coletados {len(items)}")
    return items

def parse_pf(site: Dict) -> List[Dict]:
    # Página oficial da PF que lista editais/leilões (apenas links)
    return parse_cards_by_selectors(
        site,
        site["url"],
        ["a[href*='leil']", "a[href*='edital']", "a[href*='licit']"],
        {"origem": "publico", "categoria": "diversos", "tipo": "administrativo"}
    )

def parse_correios(site: Dict) -> List[Dict]:
    # Correios publicam no portal e, muitas vezes, no Licitações-e (BB)
    return parse_cards_by_selectors(
        site,
        site["url"],
        ["a[href*='licitacoes']", "a[href*='licitacoes-e']", "a[href*='licitacoes/']"],
        {"origem": "publico", "categoria": "diversos", "tipo": "administrativo"}
    )

def parse_detran_sp(site: Dict) -> List[Dict]:
    # Detran-SP divulga links/oficiais e editais; não são lotes individuais
    return parse_cards_by_selectors(
        site,
        site["url"],
        ["a[href*='leil']", "a[href*='edital']"],
        {"origem": "publico", "categoria": "veículos", "tipo": "administrativo"}
    )

# ---------------------------------------------------------------------
# Parsers — Outras casas/portais de leilão
# ---------------------------------------------------------------------
def parse_leiloesjudiciais(site: Dict) -> List[Dict]:
    return parse_cards_by_selectors(
        site, site["url"],
        ["a[href*='/imoveis']", "a[href*='/veiculos']", "a[href*='/diversos']", "a[href*='/lotes']", "a[href*='/busca']"],
        {"origem": "privado"}
    )

def parse_milan(site: Dict) -> List[Dict]:
    return parse_cards_by_selectors(
        site, site["url"],
        ["a[href*='leilao']", "a[href*='lote']", "a[href*='veiculo']", "a[href*='imovel']"],
        {"origem": "privado"}
    )

def parse_fidalgo(site: Dict) -> List[Dict]:
    return parse_cards_by_selectors(
        site, site["url"],
        ["a[href*='leil']", "a[href*='lote']", "a[href*='busca']"],
        {"origem": "privado"}
    )

def parse_casadeleiloes(site: Dict) -> List[Dict]:
    return parse_cards_by_selectors(
        site, site["url"],
        ["a[href*='leil']", "a[href*='lote']", "a[href*='veic']", "a[href*='imov']"],
        {"origem": "privado"}
    )

def parse_vialeiloes(site: Dict) -> List[Dict]:
    return parse_cards_by_selectors(
        site, site["url"],
        ["a[href*='leil']", "a[href*='lote']", "a[href*='veic']", "a[href*='imov']"],
        {"origem": "privado"}
    )

def parse_freitas(site: Dict) -> List[Dict]:
    return parse_cards_by_selectors(
        site, site["url"],
        ["a[href*='leil']", "a[href*='lote']", "a[href*='veic']", "a[href*='imov']"],
        {"origem": "privado"}
    )

def parse_biasi(site: Dict) -> List[Dict]:
    return parse_cards_by_selectors(
        site, site["url"],
        ["a[href*='santander']", "a[href*='imovel']", "a[href*='leil']"],
        {"origem": "privado", "categoria": "imóveis"}
    )

def parse_generic(site: Dict) -> List[Dict]:
    """Fallback: qualquer link com 'leil' no texto/URL."""
    soup = fetch_html(site["url"])
    if not soup:
        return []
    items, seen = [], set()
    for a in soup.select("a[href]")[:200]:
        text = (a.get_text() or "").strip()
        href = a.get("href") or ""
        if "leil" not in text.lower() and "leil" not in href.lower():
            continue
        link = absolutize(site["url"], href)
        if not text or link in seen:
            continue
        seen.add(link)
        items.append(build_item(
            site,
            titulo=text,
            origem=site.get("origem") or None,
            link_detalhes=link
        ))
    logger.info(f"[{get_domain(site['url'])}] fallback coletou {len(items)}")
    return items

# ---------------------------------------------------------------------
# Roteamento por domínio
# ---------------------------------------------------------------------
DOMAIN_PARSERS: Dict[str, Callable[[Dict], List[Dict]]] = {
    # Portais privados (já tínhamos)
    "www.superbid.net": parse_superbid, "superbid.net": parse_superbid,
    "www.megaleiloes.com.br": parse_megaleiloes, "megaleiloes.com.br": parse_megaleiloes,
    "www.sold.com.br": parse_sold, "sold.com.br": parse_sold,
    "www.portalzuk.com.br": parse_zuk, "portalzuk.com.br": parse_zuk,
    "www.sodresantoro.com.br": parse_sodre, "sodresantoro.com.br": parse_sodre,
    "www.vipleiloes.com.br": parse_vip, "vipleiloes.com.br": parse_vip,
    "www.copart.com.br": parse_copart, "copart.com.br": parse_copart,

    # Bancos
    "venda-imoveis.caixa.gov.br": parse_caixa_imoveis,
    "www.caixa.gov.br": parse_caixa_imoveis,   # páginas institucionais/links
    "seuimovelbb.com.br": parse_bb_imoveis, "www.seuimovelbb.com.br": parse_bb_imoveis,
    "www.bb.com.br": parse_bb_imoveis,
    "www.santanderimoveis.com.br": parse_santander_imoveis, "santanderimoveis.com.br": parse_santander_imoveis,

    # Órgãos públicos
    "www25.receita.fazenda.gov.br": parse_receita_federal,
    "www.gov.br": parse_pf,  # PF / PRF páginas institucionais de leilões
    "www.correios.com.br": parse_correios, "correios.com.br": parse_correios,
    "www.detran.sp.gov.br": parse_detran_sp, "detran.sp.gov.br": parse_detran_sp,

    # Outras casas/portais
    "www.leiloesjudiciais.com.br": parse_leiloesjudiciais, "leiloesjudiciais.com.br": parse_leiloesjudiciais,
    "www.milanleiloes.com.br": parse_milan, "milanleiloes.com.br": parse_milan,
    "www.fidalgoleiloes.com.br": parse_fidalgo, "fidalgoleiloes.com.br": parse_fidalgo,
    "www.casadeleiloes.com.br": parse_casadeleiloes, "casadeleiloes.com.br": parse_casadeleiloes,
    "www.vialeiloes.com.br": parse_vialeiloes, "vialeiloes.com.br": parse_vialeiloes,
    "www.freitasleiloeiro.com.br": parse_freitas, "freitasleiloeiro.com.br": parse_freitas,
    "www.biasileiloes.com.br": parse_biasi, "biasileiloes.com.br": parse_biasi,
}

# ---------------------------------------------------------------------
# Execução
# ---------------------------------------------------------------------
def scrape_site(site_config: Dict) -> List[Dict]:
    """Decide parser com base no domínio. Se não tiver parser dedicado, usa fallback."""
    if not site_config.get("ativo", True):
        return []
    domain = get_domain(site_config.get("url", ""))
    parser = DOMAIN_PARSERS.get(domain, parse_generic)
    try:
        items = parser(site_config)
        logger.info(f"{site_config.get('nome')} → {len(items)} itens")
        return items
    except Exception as e:
        logger.error(f"Erro ao raspar {site_config.get('nome')} ({domain}): {e}")
        return []

def scrape_all_sites(sites_config: List[Dict]) -> List[Dict]:
    """Executa raspagem em todos os sites (síncrono)."""
    all_items: List[Dict] = []
    for site in sites_config:
        if not site.get("ativo", True):
            continue
        all_items.extend(scrape_site(site))
    return all_items

# Lista de seeds (você pode editar pelo /admin/sites também)
DEFAULT_SITES_CONFIG: List[Dict] = [
    # Privados
    {"id": 1, "nome": "Superbid",          "url": "https://www.superbid.net/",                "ativo": True, "origem": "privado"},
    {"id": 2, "nome": "Mega Leilões",      "url": "https://www.megaleiloes.com.br/",          "ativo": True, "origem": "privado"},
    {"id": 3, "nome": "SOLD",              "url": "https://www.sold.com.br/",                 "ativo": True, "origem": "privado"},
    {"id": 4, "nome": "Zuk (imóveis)",     "url": "https://www.portalzuk.com.br/",            "ativo": True, "origem": "privado"},
    {"id": 5, "nome": "Sodré Santoro",     "url": "https://www.sodresantoro.com.br/",         "ativo": True, "origem": "privado"},
    {"id": 6, "nome": "VIP Leilões",       "url": "https://www.vipleiloes.com.br/",           "ativo": True, "origem": "privado"},
    {"id": 7, "nome": "Copart Brasil",     "url": "https://www.copart.com.br/",               "ativo": True, "origem": "privado"},
    {"id": 8, "nome": "Leilões Judiciais", "url": "https://www.leiloesjudiciais.com.br/",     "ativo": True, "origem": "privado"},
    {"id": 9, "nome": "Milan Leilões",     "url": "https://www.milanleiloes.com.br/",         "ativo": True, "origem": "privado"},
    {"id":10, "nome": "Fidalgo Leilões",   "url": "https://www.fidalgoleiloes.com.br/",       "ativo": True, "origem": "privado"},
    {"id":11, "nome": "Casa de Leilões",   "url": "https://www.casadeleiloes.com.br/",        "ativo": True, "origem": "privado"},
    {"id":12, "nome": "Via Leilões",       "url": "https://www.vialeiloes.com.br/",           "ativo": True, "origem": "privado"},
    {"id":13, "nome": "Freitas Leiloeiro", "url": "https://www.freitasleiloeiro.com.br/",     "ativo": True, "origem": "privado"},
    {"id":14, "nome": "Biasi Leilões",     "url": "https://www.biasileiloes.com.br/leiloes/santander", "ativo": True, "origem": "privado"},

    # Bancos
    {"id":21, "nome": "CAIXA — Imóveis",       "url": "https://venda-imoveis.caixa.gov.br/sistema/busca-imovel.asp", "ativo": True, "origem": "banco"},
    {"id":22, "nome": "CAIXA — Bens Móveis",   "url": "https://www.caixa.gov.br/leilao-bens-moveis/Paginas/default.aspx", "ativo": True, "origem": "banco"},
    {"id":23, "nome": "Banco do Brasil — Seu Imóvel BB", "url": "https://seuimovelbb.com.br/", "ativo": True, "origem": "banco"},
    {"id":24, "nome": "BB — Venda de Imóveis (portal)",   "url": "https://www.bb.com.br/site/compras-contratacao-e-venda-de-imoveis/venda-de-imoveis/", "ativo": True, "origem": "banco"},
    {"id":25, "nome": "Santander Imóveis",     "url": "https://www.santanderimoveis.com.br/",  "ativo": True, "origem": "banco"},

    # Órgãos públicos (links oficiais)
    {"id":31, "nome": "Receita Federal — SLE (editais)", "url": "https://www25.receita.fazenda.gov.br/sle-sociedade/portal/editais-disponiveis", "ativo": True, "origem": "publico"},
    {"id":32, "nome": "Polícia Federal — Leilões",       "url": "https://www.gov.br/pf/pt-br/assuntos/leiloes", "ativo": True, "origem": "publico"},
    {"id":33, "nome": "Correios — Licitações/Leilões",   "url": "https://www.correios.com.br/acesso-a-informacao/licitacoes-e-contratos/licitacoes", "ativo": True, "origem": "publico"},
    {"id":34, "nome": "Detran-SP — Leilões",             "url": "https://www.detran.sp.gov.br/detransp/pb/servicos/leiloes?id=leiloes", "ativo": True, "origem": "publico"},
]
