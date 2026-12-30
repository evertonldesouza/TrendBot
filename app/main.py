"""Servidor web do TrendBot (FastAPI).

Expõe a API de orientação e serve o painel. Toda a inteligência mora no
pacote ``trendbot`` — este arquivo só cuida de HTTP, cache e formatação.

Endpoints:
    GET  /                  -> painel (SPA)
    GET  /api/health        -> status da fonte de dados
    GET  /api/opcoes        -> ativos e perfis disponíveis
    GET  /api/relatorio     -> payload completo (com cache por parâmetros)
    POST /api/multiativos/diagnostico -> consolidação de valores manuais
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import threading
import time
from contextlib import asynccontextmanager
from typing import Annotated, Any

import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError

from trendbot import backtest as bt
from trendbot import report
from trendbot.advisor import build_advice
from trendbot.assets import CASH, known_assets, resolve_assets
from trendbot.config import (PROFILES, PortfolioState, Settings, get_profile,
                            parse_carteira)
from trendbot.data import build_market_data, describe_source
from trendbot.forecast import forecast_universe, HORIZONS
from trendbot.multiativos import PedidoDiagnostico, diagnosticar

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("trendbot.web")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

# O núcleo compartilhado do painel (docs/comum.js) mora em docs/ porque o
# GitHub Pages serve o branch sem build: para ser público, o arquivo tem de
# estar fisicamente lá. A API serve esse MESMO arquivo, em vez de manter uma
# cópia em app/static/. Foi exatamente aí que os dois painéis divergiram: duas
# cópias do leque e da formatação, sem nada que as mantivesse iguais.
DOCS_DIR = os.path.normpath(os.path.join(BASE_DIR, "..", "docs"))

# cache simples em memória: o custo pesado é a simulação/previsão, não o HTTP
_CACHE: dict[str, tuple[float, dict]] = {}
CACHE_TTL = int(os.getenv("CACHE_TTL", "600"))

# estado do aquecimento: o startup faz o trabalho caro (sondar rede, prever,
# rodar backtest) para que o primeiro clique do usuário já venha do cache.
_WARMUP: dict[str, Any] = {"status": "pendente", "erro": None, "duracao_s": None}


@asynccontextmanager
async def lifespan(_: FastAPI):
    def aquecer() -> None:
        inicio = time.time()
        try:
            req = RelatorioRequest()
            payload = _montar_relatorio(req)
            # guarda sob a MESMA chave que o painel vai pedir, senão o
            # aquecimento só serviria para sondar a rede
            _CACHE[_chave_cache(req)] = (time.time(), payload)
            _WARMUP.update(status="pronto", erro=None,
                           duracao_s=round(time.time() - inicio, 2))
            logger.info("Aquecimento concluído em %.2fs", time.time() - inicio)
        except Exception as exc:  # noqa: BLE001 - aquecimento nunca derruba a API
            _WARMUP.update(status="erro", erro="Falha no aquecimento.",
                           duracao_s=round(time.time() - inicio, 2))
            logger.warning("Aquecimento falhou: %s", exc)

    threading.Thread(target=aquecer, daemon=True, name="trendbot-warmup").start()
    yield


app = FastAPI(title="TrendBot", version="2.0.0",
              description="Orientador quantitativo de investimentos em cripto.",
              lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def erro_validacao(_: Request, exc: RequestValidationError) -> JSONResponse:
    # Não refletir entradas arbitrárias nem números não finitos na resposta.
    return JSONResponse(status_code=422, content={"detail": "Parâmetros inválidos."})


# ---------------------------------------------------------------------------
# Modelos de entrada
# ---------------------------------------------------------------------------

ValorFinanceiro = Annotated[float, Field(ge=0, allow_inf_nan=False)]
NomeAtivo = Annotated[str, Field(min_length=1, max_length=64)]


class CarteiraInput(BaseModel):
    capital: ValorFinanceiro = 25_000.0
    aporte_mensal: ValorFinanceiro = 1_000.0
    posicoes: dict[NomeAtivo, ValorFinanceiro] = Field(default_factory=dict, max_length=32)
    caixa: ValorFinanceiro = 0.0


# Espelha exatamente os defaults do painel (app/static/app.js). Manter os dois
# em sincronia faz o aquecimento do startup cair no mesmo hash de cache que a
# primeira tela do usuário pede — sem isso, o primeiro clique pagaria o custo
# inteiro (sondagem de rede + previsões + backtest).
PADRAO_POSICOES = {"BTC": 12_000.0, "ETH": 5_000.0, "SOL": 3_000.0}
PADRAO_CAIXA = 5_000.0
PADRAO_ATIVOS = ["bitcoin", "ethereum", "solana", "cardano"]


class RelatorioRequest(BaseModel):
    perfil: str = Field(default="moderado", min_length=1, max_length=64)
    ativos: list[NomeAtivo] | None = Field(default_factory=lambda: list(PADRAO_ATIVOS), max_length=32)
    dias: int = Field(default=1095, ge=200, le=3000)
    fonte: str = Field(default="auto", min_length=1, max_length=64)
    horizonte: int = Field(default=30, ge=1, le=365)
    carteira: CarteiraInput = Field(
        default_factory=lambda: CarteiraInput(posicoes=dict(PADRAO_POSICOES),
                                              caixa=PADRAO_CAIXA))
    backtest: bool = True


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------

def _montar_relatorio(req: RelatorioRequest) -> dict:
    settings = Settings.from_env(days=req.dias, source=req.fonte)
    if req.ativos:
        settings.assets = resolve_assets(req.ativos)

    profile = get_profile(req.perfil)
    posicoes = {k.upper(): float(v) for k, v in (req.carteira.posicoes or {}).items() if v}
    caixa = float(req.carteira.caixa or 0.0)
    if not posicoes and caixa <= 0:
        caixa = float(req.carteira.capital or 10_000.0)

    portfolio = PortfolioState(
        capital=max(float(req.carteira.capital), sum(posicoes.values()) + caixa),
        monthly_contribution=float(req.carteira.aporte_mensal),
        holdings=posicoes,
        cash=caixa,
    )

    md = build_market_data(
        settings.assets, days=settings.days, source=settings.source,
        cache_dir=settings.cache_dir, data_dir=settings.data_dir,
        seed=settings.seed, allow_stale=settings.allow_stale_cache,
    )
    forecasts, model = forecast_universe(md, horizons=HORIZONS)
    advice = build_advice(md, forecasts, model, profile, portfolio, settings)

    backtest_payload = None
    if req.backtest and len(md.close) >= 420:
        try:
            backtest_payload = bt.run_backtest(
                md.close, profile, initial=10_000.0, rebalance_freq=30,
                benchmark=settings.benchmark,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Backtest não executado: %s", exc)

    payload = report.build_payload(md, forecasts, model, advice, backtest_payload,
                                   settings, profile)
    payload["meta"]["fonte_legivel"] = describe_source(md)
    return payload


# ---------------------------------------------------------------------------
# Rotas
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "versao": app.version, "cache_itens": len(_CACHE),
            "aquecimento": dict(_WARMUP)}


@app.get("/api/opcoes")
def opcoes() -> dict:
    return {
        "ativos": [{"key": a.key, "symbol": a.symbol, "nome": a.name,
                    "categoria": a.category} for a in known_assets()],
        "perfis": [{"chave": p.key, "rotulo": p.label, "descricao": p.description,
                    "vol_alvo": p.target_vol, "vol_maxima": p.max_vol,
                    "queda_maxima": p.max_drawdown,
                    "faixa_exposicao": list(p.equity_band)}
                   for p in PROFILES.values()],
        "fontes": ["auto", "coingecko", "binance", "synthetic", "csv"],
        "caixa": CASH,
    }


def _chave_cache(req: "RelatorioRequest") -> str:
    """Hash estável dos parâmetros — mesma chave para warm-up e requisições."""
    return hashlib.md5(json.dumps(req.model_dump(), sort_keys=True, default=str)
                       .encode()).hexdigest()


@app.get("/api/relatorio")
def relatorio_get(
    perfil: str = Query("moderado", min_length=1, max_length=64),
    ativos: str = Query("", max_length=2048),
    dias: int = Query(1095, ge=200, le=3000),
    fonte: str = Query("auto", min_length=1, max_length=64),
    capital: float = Query(10_000.0, ge=0, allow_inf_nan=False),
    aporte: float = Query(0.0, ge=0, allow_inf_nan=False),
    carteira: str = Query("", max_length=2048),
    backtest: bool = Query(True),
) -> JSONResponse:
    posicoes, caixa = parse_carteira(carteira)
    try:
        req = RelatorioRequest(
            perfil=perfil,
            ativos=[a for a in ativos.split(",") if a.strip()] or None,
            dias=dias, fonte=fonte, backtest=backtest,
            carteira=CarteiraInput(capital=capital, aporte_mensal=aporte,
                                   posicoes=posicoes, caixa=caixa),
        )
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail="Parâmetros inválidos.") from exc
    return relatorio_post(req)


@app.post("/api/relatorio")
def relatorio_post(req: RelatorioRequest) -> JSONResponse:
    started = time.time()
    chave = _chave_cache(req)
    agora = time.time()
    if chave in _CACHE and agora - _CACHE[chave][0] < CACHE_TTL:
        payload = _CACHE[chave][1]
        payload = dict(payload)
        payload["cache"] = {"hit": True, "idade_s": round(agora - _CACHE[chave][0], 1)}
        return JSONResponse(payload)

    try:
        payload = _montar_relatorio(req)
    except ValueError as exc:
        logger.warning("Parâmetros ou dados inválidos: %s", exc)
        raise HTTPException(status_code=400, detail="Não foi possível processar os parâmetros ou dados informados.") from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception("Falha ao gerar relatório")
        raise HTTPException(status_code=500, detail="Falha interna ao gerar relatório.") from exc

    payload["cache"] = {"hit": False, "idade_s": 0.0}
    payload["meta"]["tempo_processamento_s"] = round(time.time() - started, 2)
    _CACHE[chave] = (agora, payload)
    if len(_CACHE) > 24:
        for k in sorted(_CACHE, key=lambda k: _CACHE[k][0])[: len(_CACHE) - 24]:
            _CACHE.pop(k, None)
    return JSONResponse(payload)


@app.post("/api/multiativos/diagnostico")
def diagnostico_multiativos(req: PedidoDiagnostico) -> JSONResponse:
    # Sem armazenamento nem cache de carteiras; o proxy também deve ser configurado.
    return JSONResponse(diagnosticar(req), headers={"Cache-Control": "no-store"})


@app.get("/multiativos", include_in_schema=False)
def painel_multiativos() -> FileResponse:
    return FileResponse(os.path.join(STATIC_DIR, "multiativos.html"))


@app.get("/")
def index() -> FileResponse:
    return FileResponse(os.path.join(DOCS_DIR, "index.html"))


@app.get("/interativo", include_in_schema=False)
def interativo() -> FileResponse:
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


# Somente os recursos públicos necessários ao portal, sem expor docs/ inteiro.
_RECURSOS_PUBLICOS = {"script.js", "style.css", "comum.js", "portal.js",
                      "multiativos.html", "multiativos.css", "multiativos-core.js", "multiativos.js",
                      "data.json", "historico.json", "recomendacao.json"}


@app.get("/{arquivo}", include_in_schema=False)
def recurso_publico(arquivo: str) -> FileResponse:
    caminho = os.path.join(DOCS_DIR, arquivo)
    if arquivo not in _RECURSOS_PUBLICOS or not os.path.isfile(caminho):
        raise HTTPException(status_code=404, detail="Arquivo não encontrado.")
    return FileResponse(caminho)


# estáticos em /static (o painel referencia /static/app.js e /static/styles.css)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# A API expõe somente o núcleo necessário ao painel. Se o arquivo não existir,
# o painel interativo quebra, por isso o aviso é erro e não warning.
if os.path.isfile(os.path.join(DOCS_DIR, "comum.js")):
    @app.get("/comum/comum.js", include_in_schema=False)
    def nucleo_painel() -> FileResponse:
        return FileResponse(os.path.join(DOCS_DIR, "comum.js"), media_type="application/javascript")
else:
    logger.error("comum.js não encontrado em %s: o painel não terá núcleo compartilhado", DOCS_DIR)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
