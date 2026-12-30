# Contribuindo com o TrendBot

Diretrizes técnicas e invariantes de engenharia para evolução do **TrendBot** (orientador quantitativo de risco em criptoativos).

## Stack e Comandos de Verificação

- **Python 3.12:** `numpy`, `pandas`, `requests`, `python-dotenv`, `vl-convert-python`, `fastapi`, `uvicorn`, `pydantic`.
- **Painéis Web:** HTML/CSS/JS puro com gráficos SVG sem CDN externa (`app/static/` e `docs/`).

```bash
pip install --require-hashes -r requirements-dev.lock
pytest tests/ -v
PYTHONHASHSEED=1 pytest tests/ -q
npm ci
node tests/painel/check.mjs
```

## Invariantes do Núcleo Quantitativo

1. **Zero informação do futuro (no look-ahead):** features, médias móveis e padronizações só podem usar dados até o instante `t` (`test_features_sem_informacao_do_futuro`).
2. **Competência fora da amostra explícita:** habilidade negativa zera o peso preditivo; nunca mascare perda em backtest.
3. **Colchão de caixa preservado:** nunca renormalize o caixa fora do cálculo de volatilidade da carteira.
4. **Dados simulados sempre rotulados** e zero binários diários regenerados no Git (gráficos dinâmicos são renderizados em SVG no cliente).
5. **Documentação sincronizada:** atualize `readme.md` e `CHANGELOG.md` em toda mudança funcional.

## Governança de Engenharia, Branch Única e Autoria

1. **Política de Branch Única:** mantenha apenas `main` e no máximo 1 branch ativa de trabalho por vez, sempre partindo de `origin/main` atualizada (`git fetch origin --prune`). Remova branches imediatamente após o merge.
2. **Diagnóstico e Funções Puras:** leia o fluxo real ponta a ponta antes de alterar código; isole regras determinísticas (cálculos, validações, formatação e parsing) em funções puras desacopladas de I/O, banco ou interface.
3. **TDD Real (`RED -> GREEN -> REFACTOR`):** escreva primeiro o teste cobrindo o requisito ou reproduzindo o bug (incluindo casos de borda, autorização e concorrência/idempotência), confirme a falha pelo motivo esperado e só então implemente o código mínimo e refatore.
4. **Verificação Obrigatória:** execute linter, checagem de tipos, suíte completa de testes e build de produção com `0 erros` antes de concluir qualquer entrega.
5. **Autoria 100% Humana:** commits, tags e PRs devem refletir exclusivamente autores humanos reais, seguindo Conventional Commits, sem identidades `[bot]` nem trailers automatizados (`Co-authored-by` de ferramentas, `Generated with/by`, `Assisted by`). Ao fazer squash-merge via GitHub CLI, utilize corpo limpo e remova a branch absorvida.
