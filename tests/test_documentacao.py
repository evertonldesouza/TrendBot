"""Contratos da verificação de documentação em pull requests."""

from scripts.verificar_documentacao import faltantes


def test_mudanca_funcional_exige_readme_e_historico():
    assert faltantes({"app/main.py"}) == {"readme.md", "CHANGELOG.md"}
    assert faltantes({"app/main.py", "readme.md"}) == {"CHANGELOG.md"}
    assert faltantes({"app/main.py", "readme.md", "CHANGELOG.md"}) == set()


def test_alteracoes_apenas_documentais_ou_dados_nao_bloqueiam():
    assert faltantes({"SECURITY.md", "readme.md"}) == set()
    assert faltantes({"docs/data.json", "docs/historico.json"}) == set()
    assert faltantes({"docs/data.json", "docs/script.js"}) == {"readme.md", "CHANGELOG.md"}
