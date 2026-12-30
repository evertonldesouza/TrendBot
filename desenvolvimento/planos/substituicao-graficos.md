# Plano: substituir o renderizador de gráficos

> Estado: implementação autorizada. Os gráficos são apresentação dos dados;
> nenhum resultado financeiro ou regra de recomendação é alterado.

## Objetivo

Preservar a geração local de gráficos PNG sem Matplotlib e sua dependência
Pillow afetada pela CVE-2026-137940, mantendo as auditorias bloqueantes em PR.

## Escopo

Adaptar `trendbot/report.py`, testes de gráficos e CLI, dependências e locks,
Dockerfile e documentação. Preservar nomes, formatos, dados e limites dos
quatro gráficos, o payload JSON, o motor diário e ambos os painéis. A aparência
pode mudar. Trocar o renderizador não corrige instalações antigas do projeto.

## Critérios de aceitação

- Alocação, risco, backtest e leque geram PNGs com os dados e avisos existentes;
  caixa permanece separado, escala logarítmica rejeita valor não positivo e
  horizonte ausente não inventa previsão.
- O renderizador usa dados embutidos e não recebe permissão para buscar URLs.
  Gravação concorrente não deve deixar PNG parcial no destino.
- Os locks não incluem Pillow nem Matplotlib; auditorias não são ignoradas.
- Os JSONs reais publicados e as funcionalidades de CLI, API e motor diário são
  preservados; testes usam dados sintéticos e diretórios temporários.

## Tarefas

- [x] Investigar alternativas, dependências e limitações de plataforma.
- [x] Escrever testes de regressão e observar falha anterior à implementação.
- [x] Implementar renderização, revisar visualização e casos de limite.
- [x] Regenerar locks e executar verificações disponíveis localmente.
- [x] Atualizar documentação e revisar o diff sem versionar dados publicados.
- [ ] Verificar execução com Python 3.12 e construir/testar a imagem Docker.

## Verificações

Instalar locks com hashes, executar `pytest tests/ -q` com duas sementes,
`node tests/painel/check.mjs`, verificadores de planos/documentação,
`pip-audit --require-hashes -r requirements-dev.lock` e `npm audit`. Construir
e testar Docker e Python 3.12 quando disponíveis, sem alegar resultado de
ambiente não executado. Exercitar motor diário em diretório temporário com
fonte sintética. Verificar um teste por mutação quando viável.

## Riscos e decisões

`vl-convert-python` contém binários nativos e não possui wheel para todas as
plataformas, como Windows ARM64. Auditoria de pacotes não cobre necessariamente
componentes internos empacotados. O teste verifica dados embutidos e a opção de
restrição de URLs; uma tentativa de teste ativo de rede expirou, portanto não
comprova isoladamente o bloqueio. A troca não assegura equivalência visual
pixel a pixel; datas, faixas e avisos devem ser verificados por testes.
Qualquer erro nos gráficos não pode apagar os dados reais de `docs/`. Em uma
execução local, o teste preexistente `test_diagnostico_nao_usa_cache_compartilhado`
falhou porque o cache continha um relatório; há possível corrida com o
thread de aquecimento iniciado em outro teste. Duas execuções completas
subsequentes passaram. A intermitência requer investigação independente.
