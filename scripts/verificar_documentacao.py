"""Exige revisão documentada em PRs com alterações funcionais."""

from __future__ import annotations

import sys

# Publicações diárias são dados, não alterações funcionais do código.
DADOS_PUBLICADOS = {"docs/data.json", "docs/historico.json", "docs/recomendacao.json"}
DOCUMENTOS = {"readme.md", "CHANGELOG.md"}


def faltantes(arquivos: set[str]) -> set[str]:
    """Retorna os documentos ausentes quando há mudanças não documentais."""
    funcionais = {
        nome for nome in arquivos
        if nome not in DADOS_PUBLICADOS and not nome.lower().endswith(".md")
    }
    return DOCUMENTOS - arquivos if funcionais else set()


def main() -> int:
    arquivos = {linha.strip() for linha in sys.stdin if linha.strip()}
    pendentes = faltantes(arquivos)
    if pendentes:
        print("Atualize a documentação para esta mudança: " + ", ".join(sorted(pendentes)))
        return 1
    print("Documentação verificada para os arquivos alterados.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
