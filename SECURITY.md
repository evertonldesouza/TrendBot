# Segurança

## Comunicação de vulnerabilidades

Evite publicar detalhes exploráveis, segredos ou dados de carteira em issues
públicas. Envie um relato privado para **evertonldesouza@proton.me**, com
versão/commit afetado, impacto, passos mínimos de reprodução e, se possível,
uma correção sugerida. Não inclua credenciais nem dados reais desnecessários.
Não há prazo garantido de resposta ou política formal de recompensa.

## Escopo e operação

O TrendBot apenas gera análises e sugestões: não executa ordens e não precisa
de credenciais de corretora. A API não implementa autenticação, autorização,
controle de taxa ou TLS. Execute localmente em `127.0.0.1` por padrão e não a
exponha à internet sem proteção externa e limitação de recursos. Informações de carteira no GET podem ficar em URLs e
logs; prefira POST sobre HTTPS e evite registrar corpos de requisição. A
recomendação publicada no GitHub Pages é pública.

As validações e a resposta genérica a erros reduzem a superfície de ataque,
mas não garantem disponibilidade nem confidencialidade. Restrinja o acesso a
logs, backups, variáveis de ambiente e dados locais; roteadores e proxies podem
registrar dados independentemente da aplicação. Proteja a branch principal
com revisão humana e checks obrigatórios nas configurações do repositório.

## Dependências e CI

O CI verifica dependências Python de produção e desenvolvimento com
`pip-audit`, e o lockfile de desenvolvimento JavaScript com `npm audit`. Em PR,
a auditoria falha o check se encontrar vulnerabilidades ou não puder concluir;
em execuções agendadas ou outros eventos, registra o problema sem bloquear a
publicação diária. A suíte Python continua sendo pré-requisito da publicação.

As versões Python são fixadas em `requirements.lock` e `requirements-dev.lock`,
com hashes verificados na instalação. A auditoria verifica o lock de
desenvolvimento, que inclui produção; imagens anteriores devem ser reconstruídas
após atualizações. Uma auditoria sem
achados não é garantia de segurança. Ao corrigir uma dependência, execute os
testes, documente impactos e reconstrua a imagem; investigações ou exceções
precisam registrar justificativa e prazo de revisão.

## Antes de publicar a API

1. Escolha um provedor e domínio e restrinja acesso à porta da aplicação;
   autentique e autorize no proxy ou plataforma para todas as rotas, inclusive
   arquivos e `/interativo`. O Pages público continua separado da API privada.
2. Ative HTTPS com certificados válidos, limites de requisição e de corpo,
   concorrência, timeout e monitoramento no proxy ou plataforma. Não confie em
   cabeçalhos de origem fornecidos diretamente por clientes.
3. Desabilite logs de corpos e parâmetros de carteira no proxy; faça testes de
   acesso sem credenciais, abuso e indisponibilidade antes de divulgar o URL.
4. A API e o Uvicorn não implementam essas proteções por conta própria; um
   comando de exemplo local não configura produção.

## Diagnóstico manual multiativos

`POST /api/multiativos/diagnostico` recebe valores manuais de carteira e câmbio.
A aplicação não grava nem inclui o diagnóstico no cache e retorna
`Cache-Control: no-store`. Servidores, proxies e ferramentas externas podem
registrar o corpo: desative essa coleta. Sem autenticação, TLS e controle de
requisições externos, não exponha a API nem use dados privados pela internet.

## Pillow e renderização de gráficos

A auditoria identificou `CVE-2026-137940` (`GHSA-rr9w-vmjp-9cg9`) em
Pillow 13.0.0, dependência transitiva do Matplotlib usado anteriormente. O
advisory consultado abrangia versões até 13.0.0, sem versão corrigida informada.
O gatilho envolve operações `ImageMath` em imagens específicas; não encontramos
uso direto no projeto, o que não prova ausência de risco em dependências.

Nesta versão, os locks substituem Matplotlib e Pillow por `vl-convert-python`
para renderizar gráficos localmente, com dados embutidos e configuração que
restringe URLs externas. Isso não corrige o Pillow nem atualiza instalações e imagens antigas:
é preciso instalar a nova versão e reconstruir a imagem. Até a implantação,
ambientes que usam os locks anteriores continuam sujeitos ao alerta.

O novo pacote contém binários nativos; auditorias de pacotes Python podem não
cobrir todos os componentes incorporados. A disponibilidade de wheels varia por
plataforma. O check de auditoria em PR permanece bloqueante e nenhuma exceção
foi configurada; mantenha dependências e componentes acompanhados.
