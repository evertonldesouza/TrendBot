"""Relatórios: gráficos (PNG) e payload JSON para o painel web.

Os gráficos seguem a identidade visual escura do projeto e são pensados para
serem lidos por quem não é quant: cada figura responde uma pergunta.
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
from dataclasses import asdict
from datetime import datetime, timezone
from typing import Any

import numpy as np
import pandas as pd

from .assets import CASH
from .config import RiskProfile, Settings
from .data import MarketData
from .forecast import AssetForecast, ModelCard

logger = logging.getLogger(__name__)

BG = "#0b0e14"
SURFACE = "#151a23"
BORDER = "#2a313c"
TEXT = "#e6edf3"
MUTED = "#8b949e"
FAINT = "#4d5563"
BLUE = "#58a6ff"
GREEN = "#3fb950"
RED = "#f85149"
AMBER = "#e3b341"
PURPLE = "#a78bfa"
TEAL = "#2dd4bf"
PALETTE = [BLUE, PURPLE, TEAL, AMBER, GREEN, "#f778ba", "#79c0ff", "#d29922", RED, "#7ee787"]


def _base_grafico(datasets: dict, titulo: str, subtitulo: str | list[str] = "") -> dict:
    """Configuração comum; dados sempre embutidos, sem URLs externas."""
    return {
        "background": BG,
        "title": {"text": titulo, "subtitle": subtitulo, "anchor": "start", "color": TEXT,
                  "subtitleColor": MUTED, "fontSize": 16, "subtitleFontSize": 10},
        "datasets": datasets,
        "config": {
            "view": {"stroke": None, "fill": SURFACE},
            "axis": {"labelColor": MUTED, "titleColor": MUTED, "gridColor": BORDER,
                     "domainColor": BORDER, "tickColor": BORDER},
            "legend": {"labelColor": TEXT, "titleColor": TEXT},
            "title": {"color": TEXT, "subtitleColor": MUTED},
        },
    }


def _salvar_grafico(spec: dict, output: str) -> str:
    """Renderiza PNG local e configura restrição de endereços externos."""
    import vl_convert as vlc

    imagem = vlc.vegalite_to_png(spec, scale=1.3, allowed_base_urls=[],
                                 format_locale="pt-BR", time_format_locale="pt-BR")
    pasta = os.path.dirname(output) or "."
    os.makedirs(pasta, exist_ok=True)
    descritor, temporario = tempfile.mkstemp(prefix=".grafico-", suffix=".tmp", dir=pasta)
    try:
        with os.fdopen(descritor, "wb") as arquivo:
            arquivo.write(imagem)
        os.replace(temporario, output)
    finally:
        if os.path.exists(temporario):
            os.unlink(temporario)
    return output


def _eixo_data() -> dict:
    return {"field": "data", "type": "temporal", "title": None,
            "axis": {"format": "%d/%m/%Y", "tickCount": 6}}


def _numero_finito(valor: Any, campo: str) -> float:
    """Rejeita números inválidos antes de renderizar valores financeiros."""
    try:
        numero = float(valor)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"Valor inválido em {campo}.") from exc
    if not np.isfinite(numero):
        raise ValueError(f"Valor não finito em {campo}.")
    return numero


def _spec_leque(prices: pd.Series, forecast: AssetForecast, horizon: int,
                gerado_em: datetime | None = None) -> dict:
    series = prices.dropna().tail(365)
    if series.empty:
        raise ValueError("Histórico de preços vazio para o gráfico.")
    if horizon < 1:
        raise ValueError("O horizonte do gráfico deve ser positivo.")
    if not np.isfinite(series.to_numpy(dtype=float)).all() or (series <= 0).any():
        raise ValueError("Histórico de preços contém valor inválido.")

    mm50 = series.rolling(50, min_periods=1).mean()
    mm200 = series.rolling(200, min_periods=1).mean()
    queda = (series / series.cummax() - 1) * 100
    historico = [{"data": data.isoformat(), "preco": float(valor), "mm50": float(mm50.iloc[i]),
                  "mm200": float(mm200.iloc[i]), "queda": float(queda.iloc[i])}
                 for i, (data, valor) in enumerate(series.items())]
    projecao = []
    previsao = forecast.horizons.get(horizon)
    if previsao is not None:
        ultimo = float(series.iloc[-1])
        intervalos = previsao.intervals
        retornos = {f"p{q}": _numero_finito(intervalos.get(f"p{q}", previsao.lower if q < 50 else previsao.upper),
                                               "previsão") for q in (5, 10, 25, 75, 90, 95)}
        retornos["mediana"] = _numero_finito(previsao.median_return, "previsão")
        for i, data in enumerate(pd.date_range(series.index[-1], periods=horizon + 1, freq="D")):
            registro = {"data": data.isoformat()}
            registro.update({chave: float(ultimo * (1 + retorno * i / horizon))
                             for chave, retorno in retornos.items()})
            projecao.append(registro)

    legenda = "Preço: azul · MM50/MM200: amarelo · Mediana e faixas: roxo."
    subtitulo = [legenda, "Faixas 5–95%; interpolação visual; não é recomendação de investimento."]
    if gerado_em is not None:
        subtitulo.append(f"Gerado em {gerado_em:%d/%m/%Y %H:%M} (horário local).")
    titulo = (f"{forecast.symbol} — histórico e projeção de {horizon} dias" if previsao is not None
              else f"{forecast.symbol} — histórico (sem previsão para {horizon} dias)")
    spec = _base_grafico({"historico": historico, "projecao": projecao}, titulo, subtitulo)
    x = _eixo_data()
    camadas = []
    for lo, hi, opacidade in (("p5", "p95", 0.10), ("p10", "p90", 0.14), ("p25", "p75", 0.18)):
        camadas.append({"data": {"name": "projecao"}, "mark": {"type": "area", "color": PURPLE, "opacity": opacidade},
                        "encoding": {"x": x, "y": {"field": lo, "type": "quantitative", "title": "Preço (USD)", "scale": {"zero": False}},
                                     "y2": {"field": hi}}})
    for campo, cor, traco in (("preco", BLUE, []), ("mm50", AMBER, [5, 4]), ("mm200", AMBER, [2, 4])):
        camadas.append({"data": {"name": "historico"}, "mark": {"type": "line", "color": cor, "strokeDash": traco},
                        "encoding": {"x": x, "y": {"field": campo, "type": "quantitative", "title": "Preço (USD)", "scale": {"zero": False}}}})
    camadas.append({"data": {"name": "projecao"}, "mark": {"type": "line", "color": PURPLE, "strokeDash": [5, 4]},
                    "encoding": {"x": x, "y": {"field": "mediana", "type": "quantitative", "title": "Preço (USD)", "scale": {"zero": False}}}})
    if projecao:
        ultimo_ponto = {**projecao[-1], "rotulo": f"${projecao[-1]['mediana']:,.2f} ({previsao.median_return:+.1%})"}
        camadas.append({"data": {"values": [ultimo_ponto]},
                        "mark": {"type": "text", "color": PURPLE, "align": "right", "dy": -8},
                        "encoding": {"x": x, "y": {"field": "mediana", "type": "quantitative", "scale": {"zero": False}},
                                     "text": {"field": "rotulo"}}})
    spec["vconcat"] = [
        {"width": 900, "height": 350, "layer": camadas},
        {"width": 900, "height": 120, "data": {"name": "historico"}, "mark": {"type": "area", "color": RED, "opacity": 0.5},
         "encoding": {"x": x, "y": {"field": "queda", "type": "quantitative", "title": "Queda (%)"}}},
    ]
    spec["resolve"] = {"scale": {"x": "shared"}}
    return spec


def _dados_alocacao(pesos: dict[str, float]) -> list[dict]:
    validados = [(k, _numero_finito(v, "peso")) for k, v in pesos.items()]
    if any(v < 0 for _, v in validados):
        raise ValueError("Peso de alocação não pode ser negativo.")
    itens = [(k, v) for k, v in validados if v > 0.001] or [(CASH, 1.0)]
    return [{"ativo": k, "peso": float(v), "cor": FAINT if k == CASH else PALETTE[i % len(PALETTE)],
             "rotulo": f"{k}  {v:.1%}"} for i, (k, v) in enumerate(itens)]


def _spec_alocacao(target: dict[str, float], current: dict[str, float], title: str) -> dict:
    atual, alvo = _dados_alocacao(current), _dados_alocacao(target)
    spec = _base_grafico({"atual": atual, "alvo": alvo}, title,
                         "Caixa/USD aparece em cinza: é o colchão de risco, não uma posição.")
    graficos = []
    for nome, dados, titulo in (("atual", atual, "Carteira atual"), ("alvo", alvo, "Recomendação TrendBot")):
        graficos.append({"width": 320, "height": 280, "title": titulo, "layer": [
            {"data": {"name": nome}, "mark": {"type": "arc", "innerRadius": 65, "stroke": BG, "strokeWidth": 2},
             "encoding": {"theta": {"field": "peso", "type": "quantitative", "stack": True},
                          "color": {"field": "rotulo", "type": "nominal", "title": None,
                                    "scale": {"domain": [x["rotulo"] for x in dados], "range": [x["cor"] for x in dados]}}}},
            {"data": {"values": [{"total": f"{sum(x['peso'] for x in dados):.0%}"}]},
             "mark": {"type": "text", "fontSize": 20, "fontWeight": "bold", "color": TEXT},
             "encoding": {"text": {"field": "total"}}},
        ]})
    spec["hconcat"] = graficos
    spec["resolve"] = {"scale": {"color": "independent"}}
    return spec


def _spec_risco(risk: dict) -> dict:
    contrib = risk.get("risk_contributions", {})
    if not contrib:
        raise ValueError("Sem contribuições de risco para plotar.")
    contribuicoes = [(k, _numero_finito(v, "risco")) for k, v in contrib.items()]
    valores = [{"ativo": k, "valor": float(v * 100), "cor": RED if v * 100 > 40 else AMBER if v * 100 > 25 else BLUE,
                "rotulo": f"{v * 100:.1f}%"} for k, v in sorted(contribuicoes, key=lambda kv: kv[1])]
    resumo = (f"Volatilidade anualizada {risk.get('volatility', 0) * 100:.0f}%  ·  "
              f"VaR 95% (1 dia) {risk.get('var95', 0) * 100:.1f}%  ·  "
              f"pior queda {abs(risk.get('max_drawdown', 0)) * 100:.0f}%  ·  "
              f"Sharpe {risk.get('sharpe', 0):.2f}")
    spec = _base_grafico({"risco": valores}, "Quem carrega o risco da carteira", resumo)
    spec.update({"width": 800, "height": max(150, 32 * len(valores)), "data": {"name": "risco"},
                 "encoding": {"x": {"field": "valor", "type": "quantitative", "title": "Contribuição para a volatilidade da carteira (%)",
                                      "scale": {"domain": [min([x['valor'] for x in valores] + [0]) * 1.15,
                                                           max([x['valor'] for x in valores] + [10]) * 1.15]}},
                              "y": {"field": "ativo", "type": "nominal", "sort": {"field": "valor"}, "title": None}},
                 "layer": [
                     {"mark": "bar", "encoding": {"color": {"field": "cor", "type": "nominal", "scale": None, "legend": None}}},
                     {"mark": {"type": "text", "align": "left", "dx": 5, "color": MUTED}, "encoding": {"text": {"field": "rotulo"}}},
                 ]})
    return spec


def _spec_backtest(backtest: dict) -> dict:
    estrategias = backtest["estrategias"]
    curvas = []
    queda = []
    nomes = []
    for i, estrategia in enumerate(estrategias):
        nome = estrategia["name"]
        nomes.append(nome)
        for ponto in estrategia.get("equity_curve") or []:
            valor = float(ponto["value"])
            if not np.isfinite(valor) or valor <= 0:
                raise ValueError("A escala logarítmica exige patrimônio positivo e finito.")
            curvas.append({"data": pd.Timestamp(ponto["date"]).isoformat(), "valor": valor,
                           "estrategia": nome, "principal": i == 0})
        if i == 0 and estrategia.get("equity_curve"):
            pontos = estrategia["equity_curve"]
            serie = pd.Series([float(c["value"]) for c in pontos])
            quedas = (serie / serie.cummax() - 1) * 100
            queda = [{"data": pd.Timestamp(c["date"]).isoformat(), "valor": float(quedas.iloc[j])}
                     for j, c in enumerate(pontos)]
    spec = _base_grafico({"curvas": curvas, "queda": queda},
                         "Backtest: patrimônio comparado (escala logarítmica)",
                         backtest["resumo"].get("veredito", "")[:180])
    spec["vconcat"] = [
        {"width": 900, "height": 350, "data": {"name": "curvas"}, "mark": {"type": "line"},
         "encoding": {"x": _eixo_data(), "y": {"field": "valor", "type": "quantitative", "title": "Patrimônio (USD)", "scale": {"type": "log"}},
                      "color": {"field": "estrategia", "type": "nominal", "title": "Estratégia",
                                "scale": {"domain": nomes, "range": [PALETTE[i % len(PALETTE)] for i in range(len(nomes))]}},
                      "size": {"field": "principal", "type": "nominal", "scale": {"domain": [True, False], "range": [3, 1.5]}, "legend": None}}},
        {"width": 900, "height": 120, "data": {"name": "queda"}, "mark": {"type": "area", "color": RED, "opacity": 0.5},
         "encoding": {"x": _eixo_data(), "y": {"field": "valor", "type": "quantitative", "title": "Queda da carteira (%)"}}},
    ]
    spec["resolve"] = {"scale": {"x": "shared"}}
    return spec


def plot_forecast_fan(prices: pd.Series, forecast: AssetForecast,
                      horizon: int = 30, output: str = "forecast.png") -> str:
    """Preço histórico, médias, queda e leque de projeção de um ativo."""
    return _salvar_grafico(_spec_leque(prices, forecast, horizon, datetime.now()), output)


def plot_allocation(target: dict[str, float], current: dict[str, float],
                    output: str = "alocacao.png", title: str = "Alocação recomendada") -> str:
    """Dois anéis: carteira atual e carteira recomendada."""
    return _salvar_grafico(_spec_alocacao(target, current, title), output)


def plot_risk_contributions(risk: dict, output: str = "risco.png") -> str:
    """Barras horizontais de contribuição para o risco."""
    return _salvar_grafico(_spec_risco(risk), output)


def plot_backtest(backtest: dict, output: str = "backtest.png") -> str:
    """Curvas de patrimônio e queda comparando estratégias."""
    return _salvar_grafico(_spec_backtest(backtest), output)



# ---------------------------------------------------------------------------
# Payload para o painel / API
# ---------------------------------------------------------------------------

def build_payload(md: MarketData, forecasts: dict[str, AssetForecast],
                  model: ModelCard, advice, backtest: dict | None,
                  settings: Settings, profile: RiskProfile) -> dict:
    """Monta o JSON único consumido pela API e pelo painel web."""
    prices = md.close
    series = []
    for sym in prices.columns:
        tail = prices[sym].dropna().tail(365)
        series.append({
            "symbol": sym,
            "dates": [d.strftime("%Y-%m-%d") for d in tail.index],
            "prices": [round(float(v), 6) for v in tail.to_numpy()],
        })

    correlation = []
    if len(prices.columns) > 1:
        corr = prices.pct_change().dropna(how="any").tail(365).corr()
        correlation = [{"a": a, "b": b, "value": round(float(corr.loc[a, b]), 3)}
                       for a in corr.columns for b in corr.columns]

    return {
        "meta": {
            "versao": "2.0",
            "gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "fonte_dados": md.source,
            "ultimo_preco": md.last_date.strftime("%Y-%m-%d"),
            "dias_historico": int(len(prices)),
            "avisos": md.warnings,
            "universo": list(prices.columns),
            "benchmark": settings.benchmark,
            "perfil": {"chave": profile.key, "rotulo": profile.label,
                       "descricao": profile.description,
                       "vol_alvo": profile.target_vol, "vol_maxima": profile.max_vol,
                       "queda_maxima": profile.max_drawdown},
        },
        "modelo": model.as_dict(),
        "precos": series,
        "correlacao": correlation,
        "previsoes": {s: f.as_dict() for s, f in forecasts.items()},
        "recomendacao": advice.as_dict() if advice else None,
        "backtest": backtest,
    }


def write_json(payload: dict, path: str) -> str:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2, default=str)
    logger.info("Payload gravado em %s", path)
    return path
