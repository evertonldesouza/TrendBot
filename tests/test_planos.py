"""Testes da verificação estrutural de planos de desenvolvimento."""

from scripts.verificar_plano import validar_plano

PLANO_VALIDO = """# Melhorar relatório

## Objetivo
Explicar os dados.

## Escopo
Alterar o relatório, sem executar ordens.

## Critérios de aceitação
A fonte deve estar identificada.

## Tarefas
- [ ] Criar teste de fonte.
- [x] Revisar o contrato.

## Verificações
pytest tests/ -q

## Riscos e decisões
Fonte simulada deve ser identificada.
"""


def test_plano_com_secoes_e_tarefas_e_valido():
    assert validar_plano(PLANO_VALIDO) == []


def test_secao_obrigatoria_ausente_e_reportada():
    erros = validar_plano(PLANO_VALIDO.replace("## Objetivo", "## Outra coisa"))
    assert any("Objetivo" in erro for erro in erros)


def test_secao_vazia_e_reportada():
    texto = PLANO_VALIDO.replace("Explicar os dados.\n", "")
    assert any("Objetivo" in erro for erro in validar_plano(texto))


def test_tarefas_exigem_checkbox_com_descricao():
    texto = PLANO_VALIDO.replace("- [ ] Criar teste de fonte.\n- [x] Revisar o contrato.", "- [ ]")
    assert any("Tarefas" in erro for erro in validar_plano(texto))


def test_titulos_duplicados_nao_mascaram_secao_vazia():
    texto = PLANO_VALIDO.replace("## Objetivo\nExplicar os dados.",
                                 "## Objetivo\n\n## Objetivo\nTexto")
    assert any("Objetivo" in erro for erro in validar_plano(texto))


def test_cli_valida_arquivos_e_falha_quando_ausente(tmp_path):
    import subprocess
    import sys

    plano = tmp_path / "plano.md"
    plano.write_text(PLANO_VALIDO, encoding="utf-8")
    resultado = subprocess.run([sys.executable, "scripts/verificar_plano.py", str(plano)],
                               capture_output=True, text=True, check=False)
    assert resultado.returncode == 0
    assert "estrutura válida" in resultado.stdout
    inexistente = tmp_path / "ausente.md"
    resultado = subprocess.run([sys.executable, "scripts/verificar_plano.py", str(inexistente)],
                               capture_output=True, text=True, check=False)
    assert resultado.returncode != 0
    assert "Não foi possível ler" in resultado.stdout
