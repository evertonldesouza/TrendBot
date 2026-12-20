# Fluxo de desenvolvimento do TrendBot

Este fluxo adapta ideias públicas do [Superpowers](https://github.com/obra/superpowers):
entendimento antes de implementar, planejamento em tarefas pequenas, testes,
revisão e verificação. É uma implementação própria, em português, sem instalar
o plugin ou suas dependências. Não garante que ferramentas ou agentes leiam
estas orientações automaticamente; o CI valida apenas partes explícitas.

## 1. Entender e dimensionar

- Leia o código e os contratos afetados antes de propor a solução. Identifique
  objetivo, comportamento atual, critérios de aceitação, riscos, dependências
  e impacto na API, nos painéis e na publicação diária.
- Pergunte quando uma ambiguidade impedir uma decisão segura ou envolver
  produto, privacidade, custos, reescrita de histórico ou mudança incompatível.
  Não peça aprovação para cada detalhe trivial. Para decisões de investimento,
  diferencie hipótese, dado observado e limite do modelo.
- Mudanças pequenas e inequívocas podem registrar entendimento e verificações
  diretamente no PR. Funcionalidades, mudanças de arquitetura, segurança ou
  comportamento financeiro exigem proposta e plano antes da implementação.

## 2. Planejar

Use [o modelo de plano](modelos/plano.md) para registrar objetivo, escopo,
critérios de aceitação verificáveis, tarefas pequenas, verificações e riscos.
Cada tarefa deve apontar arquivos prováveis, teste ou evidência e dependências.
Registre decisões abertas e obtenha a concordância necessária para mudanças
relevantes antes de implementá-las. A autorização para planejar não implica
aprovação da implementação. Planos aceitos ficam em `desenvolvimento/planos/`;
propostas não aprovadas precisam estar identificadas como tal.

```bash
python scripts/verificar_plano.py desenvolvimento/planos/*.md
```

O validador exige seções e ao menos uma tarefa com caixa de seleção. Não julga
se o plano é correto, aprovado, completo ou seguro. O CI executa essa checagem
em PRs; revisão humana continua necessária.

## 3. Implementar com evidência

1. Registre o estado inicial e, quando possível, execute testes relevantes.
2. Para comportamento novo ou correção, escreva um teste que expresse o
   resultado esperado e observe sua falha pelo motivo esperado **antes** de
   alterar a implementação. Faça a menor alteração necessária, execute o teste
   e refatore mantendo-o verde. Acrescente casos de limite e erros.
3. Quando teste antecipado não for viável, explique o motivo no PR e crie
   verificações proporcionais. Quando possível, introduza uma mutação e prove
   que os testes a detectam; restaure o código antes de continuar.
4. Execute as verificações do plano e os testes afetados; nunca registre uma
   verificação não executada como aprovada. Dados de teste devem ser simulados
   ou públicos, sem carteiras reais nem segredos.
5. Trabalhe na branch designada pela plataforma; não crie, renomeie ou troque
   de branch automaticamente. Se houver ferramentas de delegação disponíveis e
   autorizadas, divida apenas tarefas independentes e revise seus resultados.
   Sem elas, execute sequencialmente e não alegue revisão independente.

## 4. Revisar e entregar

Confira o diff completo contra os critérios, teste falhas e compatibilidade,
revise entradas, vazamento de dados, permissões, custo e dependências. Preserve
`docs/data.json`, `docs/historico.json` e o workflow diário. Verifique se os
resultados financeiros e a interface identificam fontes simuladas, limitações
e ausência de vantagem fora da amostra; a ferramenta aconselha, nunca executa.

Atualize README e CHANGELOG quando aplicável; no PR inclua o plano ou uma
justificativa para não haver plano, comandos executados, resultados, riscos,
revisões, decisões pendentes e verificações não realizadas. Checks verdes não
são revisão de projeto nem configuração automática de proteção de branch.
