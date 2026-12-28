# Plano: TrendBot multiativos — Brasil e Estados Unidos

> **Estado: primeira etapa manual implementada.** A direção aprovada é incluir
> ações e ETFs do Brasil e dos Estados Unidos, além de cripto, usando fontes
> gratuitas. O diagnóstico consolida valores e câmbio fornecidos pelo usuário;
> provedores, dados reais automáticos, risco e previsões ainda não foram implementados.

## Objetivo

Evoluir o TrendBot para analisar uma carteira com ações e ETFs brasileiros e
americanos e criptoativos, com valores, moedas, datas e riscos identificados,
sem executar ordens nem apresentar análises como garantia de resultado.

## Escopo

Primeira entrega proposta: diagnóstico de carteira mista, com registro manual
ou importação explícita de posições, identificação inequívoca do ativo e da
bolsa, moeda e quantidade ou valor informado. Exibir preço disponível, data,
fonte, moeda original, valor convertido e participação na moeda-base escolhida.
A análise não deve exigir que o usuário informe credenciais de corretora.

Moedas-base propostas: BRL e USD, com padrão BRL para a nova experiência e
seleção explícita; interfaces existentes que assumem USD mantêm seu contrato.
A conversão histórica usa somente cotação disponível até a data da avaliação,
com fonte e horário, sem usar dados futuros. Taxa de referência não equivale
necessariamente à taxa de câmbio executável, com spread ou impostos.

As fontes gratuitas são candidatas, não compromissos de serviço: avaliar
cobertura real, disponibilidade, cadastro, limites, histórico, atraso e termos
de uso/redistribuição antes de integrar. A API pública PTAX do Banco Central é
candidata para câmbio de referência; a Alpha Vantage é uma candidata para
ativos americanos; a brapi é uma candidata para a B3. O acesso gratuito e a
profundidade histórica podem variar por instrumento e plano. Cache, limites e
falhas explícitas são obrigatórios; não prometer cotações em tempo real.

A proposta não inclui LLM, execução automática, recomendação personalizada por
conversa, derivativos, renda fixa, impostos detalhados, credenciais de corretora
ou suporte geral a todas as bolsas. O assistente de IA é uma etapa posterior,
condicionada a dados confiáveis, privacidade, custo e aprovação própria.

## Critérios de aceitação

- Diferenciar identificadores por mercado e classe, inclusive tickers iguais em
  bolsas distintas; preservar os identificadores e o fluxo cripto existentes.
- Distinguir moeda de negociação e moeda-base, com conversão e data rastreáveis.
  Nunca somar BRL e USD sem câmbio. Sem câmbio válido, não exibir total
  consolidado como confiável; indicar explicitamente a indisponibilidade.
- Distinguir preço observado, informado manualmente, atrasado e simulado, com
  data e fonte por ativo. Não substituir automaticamente ação/ETF ausente por
  uma simulação sem aviso; não usar dados simulados no histórico de acertos.
- Manter posições e valores privados fora de arquivos públicos, URLs, fixtures e
  logs. Não publicar automaticamente a carteira no GitHub Pages.
- Distinguir negociação contínua de pregões e feriados. A aplicação não deve
  tratar fim de semana de mercado fechado como falha nem preencher lacunas
  prolongadas como se fossem preços novos. Definir a regra de alinhamento e
  anualização da carteira mista antes de divulgar risco ou backtest multiativos.
- Não avaliar retorno total com séries sem tratar e informar eventos corporativos
  e dividendos. Sem histórico ajustado ou amostra suficiente, sinalizar a
  limitação e desabilitar a métrica que não possa ser calculada com segurança.
- Preservar `.github/workflows/daily_report.yml`, `docs/data.json`,
  `docs/historico.json` e os contratos atuais de API e painel cripto; qualquer
  migração incompatível exige proposta e aprovação específicas.
- Sem acesso a uma fonte, permitir degradação explícita ou entrada manual com
  procedência, sem apresentar resultado fictício como cotação real.

## Tarefas

- [ ] Confirmar moeda-base padrão, formato de entrada da carteira e fontes
      antes de alterar contratos públicos; revisar termos e limites de uso.
- [ ] Inventariar as premissas de USD, 365 dias e ativos cripto em
      `trendbot/assets.py`, `data.py`, `risk.py`, `backtest.py`, `advisor.py`,
      `report.py`, `app/main.py` e nos painéis.
- [ ] Definir schema versionado para instrumentos, posições, preços, câmbio e
      qualidade por fonte; escolher identificadores inequívocos e versionar API.
- [x] Criar testes offline da consolidação manual: conversão, moeda ausente,
      datas, conflito de ticker e falhas; validar o fluxo cripto existente.
- [x] Implementar núcleo mínimo de consolidação com valores fornecidos pelo
      usuário ou dados fictícios nos testes, sem previsão multiativos.
- [ ] Criar testes de calendários e feriados com dados de provedores reais
      depois de definir regras específicas para cada mercado.
- [ ] Testar e integrar provedores gratuitos candidatos, com cache e controle
      de limites; registrar quais consultas foram realmente verificadas ao vivo.
- [ ] Definir e testar calendário, retornos, ações corporativas, risco e
      benchmarks antes de habilitar comparação ou recomendações multiativos.
- [ ] Integrar uma interface de diagnóstico com procedência por posição e
      atualizar README, changelog, API, segurança e o plano em cada entrega.
- [ ] Revisar o diff e registrar testes, fontes, limitações e pendências no PR.

## Verificações

Começar por testes unitários offline e reproduzíveis, com casos de câmbio
conhecidos, dias sem pregão, fonte ausente e ausência de histórico ajustado;
verificar por mutação quando possível. Executar `pytest tests/ -q` e
`node tests/painel/check.mjs`, além dos testes específicos das alterações.
Para cada provedor, distinguir teste com resposta simulada de teste de rede real,
registrar data e resultado e não afirmar que um provedor foi validado se o
ambiente não permitir acessá-lo. Verificar que os dados e o workflow legados
continuam funcionando; a publicação diária não pode expor carteiras privadas.

## Riscos e decisões

- Os atuais cálculos usam premissas de cripto, valores em USD e anualização de
  365 dias. Não é seguro apenas adicionar tickers da B3 ou trocar por 252 dias
  em uma carteira mista. Especificar convenção e testar cenários de fronteira.
- Fontes gratuitas podem restringir histórico, símbolos, uso comercial ou
  redistribuição. O plano gratuito da Alpha Vantage limita as consultas e pode
  diferenciar dados históricos e intradiários. Os termos e capacidades exatas
  devem ser confirmados antes de usar ou publicar dados.
- Acesso à rede de provedores de mercado não está garantido neste ambiente;
  mocks não demonstram que cotação real, licença ou disponibilidade funcionam.
- Dados de referência: [PTAX do Banco Central](https://dadosabertos.bcb.gov.br/dataset/dolar-americano-usd-todos-os-boletins-diarios),
  [documentação Alpha Vantage](https://www.alphavantage.co/documentation/) e
  [informações da brapi](https://brapi.dev/faq/api-e-gratis-mesmo).
- Investimento envolve perda; backtest, IA, concordância entre etapas e
  intervalos históricos não garantem desempenho futuro.
