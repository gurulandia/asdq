# backend/models.py
from datetime import datetime, date
from typing import Optional, List

from sqlalchemy import (
    Column, Integer, String, Boolean, Date, DateTime, Float, Text,
    ForeignKey, UniqueConstraint, Index
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

# =========================================================
# User
# =========================================================
class User(Base):
    __tablename__ = "user"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(120), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    favorites = relationship("Favorite", back_populates="user", cascade="all, delete-orphan")
    saved_searches = relationship("SavedSearch", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r} admin={self.is_admin}>"

# =========================================================
# LeilaoSite (fonte) — com selo de verificação
# =========================================================
class LeilaoSite(Base):
    __tablename__ = "leilao_site"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(200), nullable=False)
    url = Column(String(500), nullable=False, index=True)
    descricao = Column(Text, nullable=True)
    ativo = Column(Boolean, default=True, nullable=False)

    # Selo/fonte verificada
    verificado = Column(Boolean, default=False)            # exibir ✅ no frontend
    dominio_oficial = Column(String(255), nullable=True)   # ex.: portalzuk.com.br

    created_at = Column(DateTime, default=datetime.utcnow)

    leiloes = relationship("Leilao", back_populates="site", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<LeilaoSite id={self.id} nome={self.nome!r} ativo={self.ativo}>"

# =========================================================
# Leilao (item)
# =========================================================
class Leilao(Base):
    __tablename__ = "leilao"

    id = Column(Integer, primary_key=True, index=True)

    # Informações principais
    titulo = Column(String(500), nullable=False, index=True)
    descricao = Column(Text, nullable=True)

    # Datas
    data_realizacao = Column(Date, nullable=True)   # usado nos filtros/ordenacao
    data_fim = Column(DateTime, nullable=True)      # se existir no edital

    # Localização
    cidade = Column(String(120), nullable=True, index=True)
    estado = Column(String(2), nullable=True, index=True)

    # Classificação
    tipo = Column(String(30), nullable=True)        # judicial|extrajudicial|venda_direta|administrativo
    categoria = Column(String(40), nullable=True)   # imóveis|veículos|máquinas|eletrônicos|diversos

    # Preços (texto e número)
    preco_inicial = Column(String(60), nullable=True)   # ex.: "R$ 250.000,00"
    preco_inicial_num = Column(Float, nullable=True)    # ex.: 250000.0
    lance_atual_num = Column(Float, nullable=True)

    # Origem e referência do site
    site_origem = Column(String(200), nullable=True)    # nome amigável do site
    origem = Column(String(20), nullable=True)          # banco|publico|privado

    # Link
    link_detalhes = Column(String(1000), nullable=True, index=True)

    # Geodados (para mapa)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relacionamento com LeilaoSite (opcional)
    site_id = Column(Integer, ForeignKey("leilao_site.id"), nullable=True, index=True)
    site = relationship("LeilaoSite", back_populates="leiloes")

    # Índices compostos úteis
    __table_args__ = (
        Index("ix_leilao_estado_categoria", "estado", "categoria"),
        Index("ix_leilao_data", "data_realizacao", "data_fim"),
    )

    def __repr__(self) -> str:
        return f"<Leilao id={self.id} titulo={self.titulo!r} uf={self.estado} cat={self.categoria}>"

# =========================================================
# Favorite (user guarda leilões favoritos)
# =========================================================
class Favorite(Base):
    __tablename__ = "favorite"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("user.id"), nullable=False, index=True)
    leilao_id = Column(Integer, ForeignKey("leilao.id"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="favorites")
    leilao = relationship("Leilao")

    __table_args__ = (
        UniqueConstraint("user_id", "leilao_id", name="uq_favorite_user_leilao"),
    )

    def __repr__(self) -> str:
        return f"<Favorite user={self.user_id} leilao={self.leilao_id}>"

# =========================================================
# SavedSearch (alertas por e-mail)
# =========================================================
class SavedSearch(Base):
    __tablename__ = "saved_search"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("user.id"), nullable=False, index=True)

    nome = Column(String(120), nullable=False)
    filtros_json = Column(Text, nullable=False)       # JSON string dos filtros
    frequencia = Column(String(20), default="daily")  # daily|weekly
    email = Column(String(255), nullable=True)        # se vazio, usar e-mail do usuário
    ativo = Column(Boolean, default=True)

    last_run = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="saved_searches")

    def __repr__(self) -> str:
        return f"<SavedSearch id={self.id} user={self.user_id} nome={self.nome!r} ativo={self.ativo}>"
