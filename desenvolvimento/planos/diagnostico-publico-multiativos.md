# Plano: diagnóstico manual no portal público

> Estado: implementação autorizada para disponibilizar o diagnóstico no site público.

## Objetivo

Tornar o diagnóstico manual de carteira mista acessível no GitHub Pages sem exigir a API nem publicar informações da carteira.

## Escopo

Link no portal e página estática com cálculos locais em `docs/`; disponibilização equivalente na API e na imagem. Preservar o relatório cripto diário. Fora do escopo: cotações automáticas, previsões, risco, recomendações multiativos e execução de ordens.

## Critérios de aceitação

- Link visível sem API e caminhos relativos válidos no Pages e na raiz da API.
- Posições e câmbio manuais BRL/USD; sem dados necessários ou com mais de sete dias, total e percentuais indisponíveis. Datas inválidas ou futuras são rejeitadas.
- A aplicação não envia nem armazena a carteira; informar limites de privacidade do dispositivo. Identificar origem manual e ausência de cotações verificadas.
- Manter API existente, dados publicados e pipeline diário; testes do painel não alteram dados de produção.

## Tarefas

- [x] Criar testes do núcleo e página em `tests/painel/multiativos-publico.mjs`, observando falha inicial.
- [x] Implementar cálculo decimal local e interface em `docs/multiativos*` e link em `docs/index.html`.
- [x] Cobrir recursos da API em `tests/test_multiativos.py` e adicioná-los ao allowlist e Docker.
- [x] Atualizar CI, README e changelog; preservar a publicação diária e auditorias híbridas.
- [x] Revisar diff, executar testes disponíveis e registrar evidências e limitações na entrega.

## Verificações

Executar os dois testes Node, testes Python em cópia isolada, validação de plano e documentação, auditorias disponíveis e smoke Docker quando houver Docker. Comparar resultados locais com o núcleo Python em dados fictícios e verificar detecção de mutações. O CI deve confirmar Python 3.12 e imagem Docker.

## Riscos e decisões

A implementação local e a API possuem núcleos separados: mudanças futuras exigem testes de conformidade em ambos. Valores e câmbio não são verificados por fonte externa; a regra de sete dias não equivale a calendário de mercado. A proteção não impede vazamento por extensões ou dispositivo comprometido. Não armazenar carteiras em arquivos, URLs ou logs. Não atualizar os JSONs legados nesta mudança.
