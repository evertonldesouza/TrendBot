"""Verifica a estrutura mínima dos planos; não avalia a qualidade do conteúdo."""

from __future__ import annotations

import argparse
from pathlib import Path
import re

SECOES = (
    "Objetivo", "Escopo", "Critérios de aceitação", "Tarefas",
    "Verificações", "Riscos e decisões",
)


def validar_plano(texto: str) -> list[str]:
    """Lista problemas de seções e tarefas, sem interpretar compromissos."""
    secoes: dict[str, list[str]] = {}
    atual: str | None = None
    erros: list[str] = []
    for linha in texto.splitlines():
        cabecalho = re.fullmatch(r"##\s+(.+?)\s*", linha)
        if cabecalho:
            atual = cabecalho.group(1)
            if atual in secoes:
                erros.append(f"Seção duplicada: {atual}")
            else:
                secoes[atual] = []
        elif atual is not None:
            secoes[atual].append(linha)

    for nome in SECOES:
        if nome not in secoes:
            erros.append(f"Seção ausente: {nome}")
        elif not any(linha.strip() for linha in secoes[nome]):
            erros.append(f"Seção vazia: {nome}")
    tarefas = secoes.get("Tarefas", [])
    if not any(re.fullmatch(r"\s*- \[[ xX]\] \S.*", linha) for linha in tarefas):
        erros.append("Tarefas: inclua ao menos uma caixa com descrição")
    return erros


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arquivos", nargs="+", type=Path, help="Planos Markdown a verificar")
    args = parser.parse_args()
    falhou = False
    for caminho in args.arquivos:
        try:
            erros = validar_plano(caminho.read_text(encoding="utf-8"))
        except (OSError, UnicodeError) as exc:
            erros = [f"Não foi possível ler o plano: {exc}"]
        if erros:
            falhou = True
            for erro in erros:
                print(f"{caminho}: {erro}")
        else:
            print(f"{caminho}: estrutura válida")
    return int(falhou)


if __name__ == "__main__":
    raise SystemExit(main())
