"""Contrato HTTP do diagnóstico manual multiativos, sem rede ou dados reais."""

from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def dados():
    """Valores fictícios usados apenas para testar o cálculo."""
    return {
        "moeda_base": "BRL",
        "data_referencia": "2024-01-08",
        "cambio": {"usd_brl": "5.00", "data": "2024-01-05"},
        "posicoes": [
            {"ticker": "PETR4", "mercado": "B3", "tipo": "acao", "moeda": "BRL", "valor": "1000", "data": "2024-01-05"},
            {"ticker": "AAPL", "mercado": "NASDAQ", "tipo": "acao", "moeda": "USD", "valor": "100", "data": "2024-01-05"},
            {"ticker": "BTC", "mercado": "CRIPTO", "tipo": "cripto", "moeda": "USD", "valor": "50", "data": "2024-01-08"},
        ],
    }


def enviar(dados):
    return TestClient(app).post("/api/multiativos/diagnostico", json=dados)


def test_consolida_brl_com_origem_e_participacoes(dados):
    r = enviar(dados)
    assert r.status_code == 200
    assert r.headers["cache-control"] == "no-store"
    d = r.json()
    assert d["status"] == "completo"
    assert d["origem"] == "manual"
    assert d["moeda_base"] == "BRL"
    assert d["total"] == "1750.00"
    assert [p["valor_base"] for p in d["posicoes"]] == ["1000.00", "500.00", "250.00"]
    assert [p["participacao_pct"] for p in d["posicoes"]] == ["57.14", "28.57", "14.29"]
    assert d["posicoes"][1]["data"] == "2024-01-05"
    assert d["cambio"] == {"usd_brl": "5.00", "data": "2024-01-05", "origem": "manual"}


def test_conversao_inversa_usd_e_sem_conversao_mesma_moeda(dados):
    dados["moeda_base"] = "USD"
    d = enviar(dados).json()
    assert d["total"] == "350.00"
    assert [p["valor_base"] for p in d["posicoes"]] == ["200.00", "100.00", "50.00"]


def test_cambio_faltante_nao_soma_moedas(dados):
    dados["cambio"] = None
    r = enviar(dados)
    assert r.status_code == 200
    d = r.json()
    assert d["status"] == "incompleto"
    assert d["total"] is None
    assert [p["valor_base"] for p in d["posicoes"]] == ["1000.00", None, None]
    assert all(p["participacao_pct"] is None for p in d["posicoes"])
    assert "cambio_ausente" in d["avisos"]


def test_cambio_antigo_nao_gera_total(dados):
    dados["cambio"]["data"] = "2023-12-31"
    d = enviar(dados).json()
    assert d["status"] == "incompleto"
    assert d["total"] is None
    assert d["posicoes"][1]["valor_base"] is None
    assert "cambio_desatualizado" in d["avisos"]


def test_valor_antigo_invalida_total_e_participacoes(dados):
    dados["posicoes"][0]["data"] = "2023-12-31"
    d = enviar(dados).json()
    assert d["status"] == "incompleto"
    assert d["total"] is None
    assert all(p["participacao_pct"] is None for p in d["posicoes"])
    assert "valor_desatualizado" in d["avisos"]


def test_carteira_zero_nao_inventa_participacoes(dados):
    for p in dados["posicoes"]:
        p["valor"] = "0"
    d = enviar(dados).json()
    assert d["total"] == "0.00"
    assert all(p["participacao_pct"] is None for p in d["posicoes"])


def test_identidade_preserva_o_mesmo_ticker_em_bolsas_distintas(dados):
    dados["posicoes"][0]["ticker"] = "ABC"
    dados["posicoes"][1]["ticker"] = "ABC"
    d = enviar(dados).json()
    assert [(p["ticker"], p["mercado"]) for p in d["posicoes"][:2]] == [("ABC", "B3"), ("ABC", "NASDAQ")]


@pytest.mark.parametrize("mutacao", [
    lambda d: d["cambio"].update(data="2024-01-09"),
    lambda d: d["posicoes"][0].update(data="2024-01-09"),
    lambda d: d["cambio"].update(usd_brl="0"),
    lambda d: d["cambio"].update(usd_brl="NaN"),
    lambda d: d["posicoes"][0].update(valor="-1"),
    lambda d: d["posicoes"][0].update(valor="Infinity"),
    lambda d: d["posicoes"][0].update(moeda="EUR"),
    lambda d: d["posicoes"][0].update(ticker="<img src=x>"),
    lambda d: d.update(posicoes=[]),
    lambda d: d.update(posicoes=d["posicoes"] * 30),
])
def test_entradas_invalidas_sao_rejeitadas(dados, mutacao):
    entrada = deepcopy(dados)
    mutacao(entrada)
    r = enviar(entrada)
    assert r.status_code == 422
    assert r.json()["detail"] == "Parâmetros inválidos."


def test_rota_e_pagina_publica_da_api_sem_publicar_carteira():
    c = TestClient(app)
    r = c.get("/multiativos")
    assert r.status_code == 200
    assert 'id="multiativos-form"' in r.text
    assert c.get('/static/multiativos.js').status_code == 200
    # O mesmo link público do Pages também deve funcionar servido pela API.
    for arquivo in ('multiativos.html', 'multiativos.css', 'multiativos-core.js', 'multiativos.js'):
        assert c.get('/' + arquivo).status_code == 200


def test_sem_cambio_se_todos_os_valores_sao_na_mesma_moeda(dados):
    dados["posicoes"] = dados["posicoes"][:1]
    dados["cambio"] = None
    d = enviar(dados).json()
    assert d["status"] == "completo"
    assert d["total"] == "1000.00"
    assert d["posicoes"][0]["participacao_pct"] == "100.00"
    assert d["avisos"] == []


def test_limite_de_sete_dias_e_data_explicitamente_preservada(dados):
    dados["cambio"]["data"] = "2024-01-01"
    dados["posicoes"][0]["data"] = "2024-01-01"
    d = enviar(dados).json()
    assert d["status"] == "completo"
    assert d["data_referencia"] == "2024-01-08"
    assert d["cambio"]["data"] == "2024-01-01"


def test_soma_antes_de_arredondar_e_percentuais_independentes(dados):
    dados["posicoes"] = [dict(dados["posicoes"][0], valor="0.005"),
                         dict(dados["posicoes"][0], valor="0.005")]
    dados["cambio"] = None
    d = enviar(dados).json()
    assert d["total"] == "0.01"
    assert [p["valor_base"] for p in d["posicoes"]] == ["0.01", "0.01"]
    assert [p["participacao_pct"] for p in d["posicoes"]] == ["50.00", "50.00"]


def test_futuro_em_data_referencia_e_rejeitado(dados):
    from datetime import date, timedelta
    dados["data_referencia"] = (date.today() + timedelta(days=1)).isoformat()
    assert enviar(dados).status_code == 422


def test_diagnostico_nao_usa_cache_compartilhado(dados, monkeypatch):
    import app.main as api
    cache = {}
    monkeypatch.setattr(api, "_CACHE", cache)
    assert enviar(dados).status_code == 200
    assert cache == {}


def test_caixa_informado_manualmente_e_nao_inferencia_de_stablecoin(dados):
    dados["posicoes"].append({"ticker": "USD", "mercado": "CAIXA", "tipo": "caixa",
                              "moeda": "USD", "valor": "10", "data": "2024-01-08"})
    dados["posicoes"].append({"ticker": "USDT", "mercado": "CRIPTO", "tipo": "cripto",
                              "moeda": "USD", "valor": "20", "data": "2024-01-08"})
    d = enviar(dados).json()
    assert d["total"] == "1900.00"
    assert d["posicoes"][-2]["tipo"] == "caixa"
    assert d["posicoes"][-1]["tipo"] == "cripto"
    assert d["posicoes"][-1]["origem"] == "manual"


def test_limites_superiores_e_cambio_pequeno_nao_provocam_erro(dados):
    pos = dict(dados["posicoes"][0], moeda="BRL", valor="999999999999.999999")
    dados["moeda_base"] = "USD"
    dados["cambio"]["usd_brl"] = "0.00000001"
    dados["posicoes"] = [pos] * 64
    r = enviar(dados)
    assert r.status_code == 200
    assert r.json()["status"] == "completo"
    assert r.json()["total"] == "6399999999999999993600.00"
