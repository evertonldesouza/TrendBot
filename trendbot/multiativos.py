"""Diagnóstico manual multiativos: sem cotações, rede, persistência ou ordens."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Moeda = Literal["BRL", "USD"]
Valor = Annotated[Decimal, Field(ge=0, allow_inf_nan=False, max_digits=18, decimal_places=6)]
Taxa = Annotated[Decimal, Field(gt=0, le=9999, allow_inf_nan=False, max_digits=12, decimal_places=8)]
MAX_IDADE_DIAS = 7  # regra conservadora em dias corridos, não um calendário de pregão
CENTAVO = Decimal("0.01")


class PosicaoManual(BaseModel):
    """Valor total já calculado e informado pelo usuário, não cotação por unidade."""

    model_config = ConfigDict(extra="forbid")
    ticker: str = Field(min_length=1, max_length=24, pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
    mercado: Literal["B3", "NYSE", "NASDAQ", "CRIPTO", "CAIXA", "OUTRO"]
    tipo: Literal["acao", "etf", "cripto", "caixa", "outro"]
    moeda: Moeda
    valor: Valor
    data: date


class CambioManual(BaseModel):
    """Reais por um dólar; dado manual, não validado por provedor."""

    model_config = ConfigDict(extra="forbid")
    usd_brl: Taxa
    data: date


class PedidoDiagnostico(BaseModel):
    model_config = ConfigDict(extra="forbid")
    moeda_base: Moeda = "BRL"
    data_referencia: date
    cambio: CambioManual | None = None
    posicoes: list[PosicaoManual] = Field(min_length=1, max_length=64)

    @model_validator(mode="after")
    def validar_datas(self) -> "PedidoDiagnostico":
        if self.data_referencia > date.today():
            raise ValueError("Data de referência futura.")
        if self.cambio and self.cambio.data > self.data_referencia:
            raise ValueError("Câmbio posterior à data de referência.")
        if any(pos.data > self.data_referencia for pos in self.posicoes):
            raise ValueError("Valor posterior à data de referência.")
        return self


def _moeda(valor: Decimal) -> str:
    return str(valor.quantize(CENTAVO, rounding=ROUND_HALF_UP))


def diagnosticar(pedido: PedidoDiagnostico) -> dict:
    """Consolida valores manuais; não infere nem consulta preços ou câmbio."""
    precisa_cambio = any(p.moeda != pedido.moeda_base for p in pedido.posicoes)
    cambio_ok = (pedido.cambio is not None and
                 (pedido.data_referencia - pedido.cambio.data).days <= MAX_IDADE_DIAS)
    avisos: list[str] = []
    if precisa_cambio and pedido.cambio is None:
        avisos.append("cambio_ausente")
    elif precisa_cambio and not cambio_ok:
        avisos.append("cambio_desatualizado")
    if any((pedido.data_referencia - p.data).days > MAX_IDADE_DIAS for p in pedido.posicoes):
        avisos.append("valor_desatualizado")

    totais: list[Decimal | None] = []
    for pos in pedido.posicoes:
        if pos.moeda == pedido.moeda_base:
            totais.append(pos.valor)
        elif not cambio_ok:
            totais.append(None)
        elif pedido.moeda_base == "BRL":
            totais.append(pos.valor * pedido.cambio.usd_brl)
        else:
            totais.append(pos.valor / pedido.cambio.usd_brl)

    completo = not avisos
    total = sum((v for v in totais if v is not None), Decimal(0)) if completo else None
    posicoes = []
    for pos, convertido in zip(pedido.posicoes, totais):
        percentual = (convertido * 100 / total
                      if total is not None and total > 0 and _moeda(total) != "0.00"
                      and convertido is not None else None)
        posicoes.append({
            "ticker": pos.ticker, "mercado": pos.mercado, "tipo": pos.tipo,
            "moeda": pos.moeda, "valor": str(pos.valor), "data": pos.data.isoformat(),
            "origem": "manual", "valor_base": _moeda(convertido) if convertido is not None else None,
            "participacao_pct": _moeda(percentual) if percentual is not None else None,
        })
    cambio = ({"usd_brl": str(pedido.cambio.usd_brl), "data": pedido.cambio.data.isoformat(),
               "origem": "manual"} if pedido.cambio else None)
    return {"status": "completo" if completo else "incompleto", "origem": "manual",
            "data_referencia": pedido.data_referencia.isoformat(), "moeda_base": pedido.moeda_base,
            "cambio": cambio, "posicoes": posicoes, "total": _moeda(total) if total is not None else None,
            "avisos": avisos}
