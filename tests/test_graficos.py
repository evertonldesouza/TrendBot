"""Contratos dos gráficos PNG, com dados inteiramente sintéticos."""

from types import SimpleNamespace

import pandas as pd
import pytest

from trendbot import report


@pytest.fixture
def precos():
    return pd.Series([100.0, 120.0, 90.0], index=pd.date_range("2025-01-01", periods=3))


@pytest.fixture
def previsao():
    horizonte = SimpleNamespace(intervals={"p5": -0.2, "p25": -0.1, "p75": 0.15, "p95": 0.3},
                                lower=-0.2, upper=0.3, median_return=0.1)
    return SimpleNamespace(symbol="BTC", horizons={2: horizonte})


def test_leque_preserva_dados_medias_queda_e_intervalos(precos, previsao):
    spec = report._spec_leque(precos, previsao, 2)
    historico = spec["datasets"]["historico"]
    futuro = spec["datasets"]["projecao"]
    assert [x["preco"] for x in historico] == [100, 120, 90]
    assert historico[-1]["mm50"] == pytest.approx(103.3333333)
    assert historico[-1]["queda"] == pytest.approx(-25)
    assert futuro[0]["data"].startswith("2025-01-03")
    assert futuro[-1]["data"].startswith("2025-01-05")
    assert futuro[-1]["p5"] == pytest.approx(72)
    assert futuro[-1]["p95"] == pytest.approx(117)
    assert futuro[-1]["mediana"] == pytest.approx(99)


def test_leque_sem_horizonte_nao_inventa_previsao(precos, previsao):
    assert report._spec_leque(precos, previsao, 7)["datasets"]["projecao"] == []


def test_leque_rejeita_historico_vazio(previsao):
    with pytest.raises(ValueError, match="(?i)histórico"):
        report._spec_leque(pd.Series(dtype=float), previsao, 2)


def test_alocacao_mantem_caixa_separado_e_carteira_vazia():
    spec = report._spec_alocacao({"BTC": 0.4, "USD": 0.6}, {}, "Alocação")
    assert spec["datasets"]["atual"] == [{"ativo": "USD", "peso": 1.0, "cor": report.FAINT, "rotulo": "USD  100.0%"}]
    alvo = spec["datasets"]["alvo"]
    assert [(x["ativo"], x["peso"]) for x in alvo] == [("BTC", 0.4), ("USD", 0.6)]
    assert alvo[-1]["cor"] == report.FAINT


def test_risco_ordena_multiplica_por_100_e_rejeita_entrada_vazia():
    spec = report._spec_risco({"risk_contributions": {"BTC": 0.42, "ETH": 0.2}})
    assert [(x["ativo"], x["valor"]) for x in spec["datasets"]["risco"]] == [("ETH", 20), ("BTC", 42)]
    with pytest.raises(ValueError, match="(?i)contribuições"):
        report._spec_risco({})


def test_backtest_preserva_series_e_queda():
    dados = {"estrategias": [{"name": "TrendBot", "equity_curve": [
        {"date": "2025-01-01", "value": 100}, {"date": "2025-01-02", "value": 80}]},
        {"name": "Referência", "equity_curve": [{"date": "2025-01-01", "value": 100}]}],
        "resumo": {"veredito": "Dados simulados"}}
    spec = report._spec_backtest(dados)
    assert [x["valor"] for x in spec["datasets"]["curvas"]] == [100, 80, 100]
    assert spec["datasets"]["queda"][-1]["valor"] == pytest.approx(-20)
    assert "Dados simulados" in str(spec)


def test_as_quatro_funcoes_gravam_png_real(precos, previsao, tmp_path):
    backtest = {"estrategias": [{"name": "TrendBot", "equity_curve": [
        {"date": "2025-01-01", "value": 100}, {"date": "2025-01-02", "value": 80}]}],
        "resumo": {"veredito": "Dados simulados"}}
    chamadas = [
        (report.plot_forecast_fan, (precos, previsao), {"horizon": 2}),
        (report.plot_allocation, ({"BTC": 0.4, "USD": 0.6}, {}), {}),
        (report.plot_risk_contributions, ({"risk_contributions": {"BTC": 0.42}},), {}),
        (report.plot_backtest, (backtest,), {}),
    ]
    for indice, (funcao, args, kwargs) in enumerate(chamadas):
        destino = tmp_path / "subdiretorio" / f"{indice}.png"
        assert funcao(*args, output=str(destino), **kwargs) == str(destino)
        dados = destino.read_bytes()
        assert dados.startswith(b"\x89PNG\r\n\x1a\n")
        assert len(dados) > 1000


def test_leque_identifica_series_e_mediana_sem_garantir_previsao(precos, previsao):
    spec = report._spec_leque(precos, previsao, 2)
    texto = str(spec)
    for trecho in ("MM50", "MM200", "Mediana", "99.00", "+10.0%", "não é recomendação"):
        assert trecho in texto


def test_previsao_ausente_nao_e_anunciada_como_existente(precos, previsao):
    spec = report._spec_leque(precos, previsao, 7)
    assert "sem previsão" in str(spec["title"]).lower()


def test_textos_do_leque_sao_renderizados_com_os_valores(precos, previsao):
    import vl_convert

    svg = vl_convert.vegalite_to_svg(report._spec_leque(precos, previsao, 2), allowed_base_urls=[])
    for trecho in ("MM50", "MM200", "+10.0%", "99.00", "não é recomendação"):
        assert trecho in svg


def test_backtest_rejeita_valores_nao_positivos_para_escala_log():
    dados = {"estrategias": [{"name": "TrendBot", "equity_curve": [
        {"date": "2025-01-01", "value": 0}]}], "resumo": {}}
    with pytest.raises(ValueError, match="(?i)positivo"):
        report._spec_backtest(dados)


def test_renderizacoes_concorrentes_no_mesmo_destino_nao_corrompem_png(tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    destino = tmp_path / "concorrente.png"
    carteiras = [{"BTC": 0.4, "USD": 0.6}, {"ETH": 0.8, "USD": 0.2}]
    with ThreadPoolExecutor(max_workers=2) as executor:
        resultados = list(executor.map(
            lambda carteira: report.plot_allocation(carteira, {}, str(destino)), carteiras))
    assert resultados == [str(destino), str(destino)]
    assert destino.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert len(destino.read_bytes()) > 1000
    assert list(tmp_path.iterdir()) == [destino]


def test_falha_na_publicacao_preserva_png_anterior_e_remove_temporario(tmp_path, monkeypatch):
    destino = tmp_path / "grafico.png"
    destino.write_bytes(b"conteudo anterior")

    def falhar(*_args):
        raise OSError("falha simulada ao substituir")

    monkeypatch.setattr(report.os, "replace", falhar)
    with pytest.raises(OSError, match="falha simulada"):
        report.plot_allocation({"BTC": 1.0}, {}, str(destino))
    assert destino.read_bytes() == b"conteudo anterior"
    assert list(tmp_path.iterdir()) == [destino]


def test_eixo_temporal_exibe_datas_em_portugues():
    eixo = report._eixo_data()
    assert eixo["axis"]["format"] == "%d/%m/%Y"
    assert eixo["axis"]["tickCount"] <= 8


def test_grafico_usa_dados_embutidos_e_restringe_enderecos(precos, previsao, tmp_path, monkeypatch):
    import vl_convert

    spec = report._spec_leque(precos, previsao, 2)

    def sem_url(obj):
        if isinstance(obj, dict):
            assert "url" not in obj and "href" not in obj
            for valor in obj.values():
                sem_url(valor)
        elif isinstance(obj, list):
            for valor in obj:
                sem_url(valor)

    sem_url(spec)
    original = vl_convert.vegalite_to_png
    chamadas = []

    def observar(*args, **kwargs):
        chamadas.append(kwargs)
        return original(*args, **kwargs)

    monkeypatch.setattr(vl_convert, "vegalite_to_png", observar)
    report.plot_forecast_fan(precos, previsao, 2, str(tmp_path / "grafico.png"))
    assert chamadas[0]["allowed_base_urls"] == []


def test_contribuicoes_negativas_nao_sao_ocultadas_no_eixo():
    spec = report._spec_risco({"risk_contributions": {"BTC": 0.5, "ETH": -0.1}})
    assert spec["encoding"]["x"]["scale"]["domain"][0] <= -10
    assert spec["datasets"]["risco"][0]["valor"] == -10


def test_titulo_backtest_nao_inventa_capital_inicial():
    dados = {"estrategias": [{"name": "Simulado", "equity_curve": [
        {"date": "2025-01-01", "value": 500}]}], "resumo": {}}
    assert "10.000" not in str(report._spec_backtest(dados)["title"])


def test_alocacao_rejeita_pesos_invalidos_em_vez_de_inventar_caixa():
    for peso in (float("nan"), float("inf"), -0.1):
        with pytest.raises(ValueError, match="(?i)peso"):
            report._spec_alocacao({"BTC": peso}, {}, "Alocação")


def test_risco_rejeita_valores_nao_finitos():
    with pytest.raises(ValueError, match="(?i)risco"):
        report._spec_risco({"risk_contributions": {"BTC": float("nan")}})


def test_leque_rejeita_intervalo_nao_finito(precos, previsao):
    previsao.horizons[2].intervals["p5"] = float("nan")
    with pytest.raises(ValueError, match="(?i)previsão"):
        report._spec_leque(precos, previsao, 2)


def test_leque_registra_horario_informado_sem_depender_do_relogio(precos, previsao):
    from datetime import datetime

    spec = report._spec_leque(precos, previsao, 2, gerado_em=datetime(2025, 1, 3, 14, 30))
    assert "03/01/2025 14:30" in str(spec["title"])
