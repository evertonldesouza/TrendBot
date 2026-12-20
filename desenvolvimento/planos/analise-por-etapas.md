# Proposta: análise de investimentos por etapas especializadas

> **Estado: proposta não aprovada para implementação.** Este documento organiza
> alternativas e perguntas; não cria agentes, não contrata serviços externos e
> não altera recomendações. A implementação depende de definição e aprovação
> do escopo, das fontes, de privacidade e dos critérios abaixo.

## Objetivo

Avaliar uma análise de investimentos mais explicável usando etapas especializadas
para qualidade dos dados, risco, evidência do modelo e apresentação, aproveitando
os módulos existentes em `trendbot/`. A inspiração é a decomposição de tarefas
em responsabilidades claras, não a instalação de um agente de programação.

## Escopo

Proposta inicial: um orquestrador determinístico executaria etapas Python locais,
sem LLM, sem rede adicional, sem credenciais novas e sem acesso a corretoras.
Cada etapa produziria dados estruturados, fontes, limitações e estado de sucesso,
insuficiência ou erro. O motor atual continuaria responsável pelos cálculos.
Eventual uso de LLM para explicação seria uma decisão separada: requer avaliar
provedor, custo, envio de dados pessoais, consentimento e risco de alucinação.

Fora do escopo: execução de ordens, promessa de retorno, autopromoção a
consultoria individual, credenciais de corretora, alteração automática de
carteira ou recomendação baseada exclusivamente em texto gerado.

## Critérios de aceitação

- O resultado deve identificar fonte e data; dados simulados e desatualizados
  devem ser identificados, com degradação explícita se faltarem dados.
- A etapa de evidência deve preservar a avaliação fora da amostra existente e
  não tratar cobertura de intervalo como prova de habilidade direcional.
- O relatório deve distinguir fato calculado de texto explicativo, alertar
  sobre incertezas e manter a recomendação quantitativa sem inventar valores.
- Erros de uma etapa não podem produzir sucesso fictício nem atualizar
  `historico.json` com dados simulados; a política de falha deverá ser definida.
- Testes offline devem cobrir dados reais anonimizados ou sintéticos rotulados,
  falha de fonte, erro de etapa, ausência de vantagem e contratos legados.
- O pipeline diário, a API e ambos os modos de painel não devem mudar de
  contrato sem um plano de migração e aprovação explícita.

## Tarefas

- [ ] Decidir com o responsável quais usuários, saídas e riscos justificam as etapas.
- [ ] Mapear contratos de `trendbot/data.py`, `forecast.py`, `risk.py`,
      `advisor.py`, `report.py` e `trendbot_engine.py`; identificar duplicação.
- [ ] Especificar estados e schema versionado, incluindo fonte, erro e
      insuficiência; escolher se a execução será sequencial e em que casos falha.
- [ ] Definir critérios de privacidade, desempenho e observabilidade; manter
      dados de carteira fora de logs e serviços externos sem consentimento.
- [ ] Após aprovação, criar testes de contrato e regressão antes da implementação.
- [ ] Implementar a menor integração aprovada e testar a preservação do
      pipeline legado, do modo simulado e dos dois painéis.
- [ ] Atualizar README, histórico, documentação da API e plano de migração;
      revisar resultados e abrir PR com evidências e limites.

## Verificações

Antes de qualquer implementação, validar a proposta e resolver as decisões em
aberto. Depois da aprovação, executar `pytest tests/ -q`, `npm ci` e
`node tests/painel/check.mjs`; acrescentar testes das etapas e fazer verificação
por mutação quando possível. Testes e resultados da implementação futura ainda
não existem; nenhum resultado desta proposta deve ser interpretado como obtido.

## Riscos e decisões

Decidir: quais etapas agregam valor mensurável sobre os módulos existentes;
quem será o usuário; se a execução será exclusivamente local; que dados podem
ser enviados para fora; como medir custo e latência; e qual política adotar
quando uma etapa falhar. Agentes podem aparentar consenso sem independência real,
introduzir vieses, atrasos e recomendações infundadas. Não usar votos de agentes
como validação estatística nem apresentar explicações como garantias. Segurança,
autenticação, TLS e rate limiting continuam dependentes do ambiente de execução.
