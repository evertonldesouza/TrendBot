# Histórico de mudanças

Mudanças relevantes são registradas aqui. “Não lançado” reúne o trabalho ainda
não associado a uma versão; exemplos com dados sintéticos não representam o
mercado real.

## Não lançado

### Governança e engenharia

- Consolidação das diretrizes técnicas em `CONTRIBUTING.md`, guarda de identidade no CI e padronização de autoria humana.

### Dependências e segurança

- Atualizado o lockfile JavaScript para `parse5` 8.1.1, corrigindo o alerta
  `GHSA-wp8c-jm64-5g84`; o painel continua com testes automatizados.
- Substituídos Matplotlib e Pillow por `vl-convert-python` nos locks, preservando
  gráficos PNG locais. Pillow 13.0.0 usado em versões anteriores foi afetado
  por `CVE-2026-137940`; instalações e imagens antigas precisam ser atualizadas.
  A auditoria continua bloqueante em PR, sem exceção para a vulnerabilidade.

### Diagnóstico manual multiativos

- Link visível no portal público para diagnóstico manual calculado no navegador,
  sem envio ou persistência pela aplicação. Não adiciona cotações automáticas ou
  ativos ao relatório diário. A API e a imagem também servem a página local.
- Nova tela `/multiativos` e API `POST /api/multiativos/diagnostico` para
  consolidar valores de posições informados manualmente em BRL e USD. Conversão
  usa taxa e data manuais; cotação ausente, antiga ou valores antigos impedem
  o total e os percentuais. Não há coleta de dados nem recomendação multiativos.
- Valores financeiros usam aritmética decimal e são arredondados na exibição;
  respostas não usam cache de aplicação e incluem `Cache-Control: no-store`.
- Registrado plano de evolução para ações e ETFs do Brasil e dos EUA com
  fontes gratuitas, ainda sem provedores validados ou risco multiativos.

### Fluxo de desenvolvimento e proposta de análise

- Fluxo proporcional ao risco para entendimento, planejamento, testes,
  revisão e documentação, inspirado em ideias públicas do Superpowers, sem
  instalar plugins nem depender de subagentes.
- Modelo de plano e validador de estrutura executado em PRs; o check não
  substitui aprovação, revisão ou testes do conteúdo.
- Proposta de análise financeira por etapas especializadas, ainda não aprovada
  nem implementada, preservando limites do modelo e do pipeline diário.

### Portal, privacidade e dependências

- Página inicial compartilhada entre Pages e API, com botão para abrir o painel
  interativo em iframe quando a API está acessível. HTML/CSS/JS da simulação
  continuam separados; o snapshot na imagem é o do momento do build.
- O painel interativo envia a carteira por POST, evitando dados na URL. HTTPS,
  autenticação e limitação de requisições continuam dependendo de infraestrutura
  externa antes de exposição pública.
- Locks Python de produção e desenvolvimento com hashes; CI e imagem instalam
  as versões fixadas. O CI verifica alterações no README e no histórico em PRs
  funcionais, sem substituir revisão humana.


### Segurança e API

- Limites de 200 a 3000 dias, 32 ativos/posições e tamanhos de entrada para o
  relatório; valores financeiros devem ser finitos e não negativos. GET e POST
  rejeitam entradas inválidas com 422 antes do cálculo.
- Erros internos deixam de ser expostos na resposta HTTP e no estado de
  aquecimento público. Logs ainda podem conter detalhes e exigem proteção.
- Apenas o núcleo JavaScript é servido em `/comum/comum.js`; outros arquivos
  de `docs/` não são expostos pela API nesse caminho.
- Dependências de testes foram movidas para `requirements-dev.txt`; pytest foi
  atualizado para a faixa 9.0.3 ou superior, fora da faixa identificada pela
  auditoria. A imagem instala apenas `requirements.txt`.

### Testes e automação

- Testes HTTP cobrem limites, erros internos e acesso ao núcleo compartilhado.
- O Dockerfile copia `docs/comum.js`; o CI verifica seu acesso na imagem e a
  ausência do pytest, além do healthcheck.
- Auditorias Python e JavaScript falham o check em PR, mas não bloqueiam a
  publicação diária. O job de publicação é o único com permissão de escrita.

### Documentação

- README revisado para instalação, dois painéis, segurança, testes e CI/CD;
  adicionadas política de segurança e lista de revisão de PR. A API ainda não
  fornece autenticação, limitação de taxa ou TLS e requer proteção externa.
