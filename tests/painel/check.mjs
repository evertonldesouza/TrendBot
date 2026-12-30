/**
 * Validação do painel (docs/index.html + docs/script.js).
 *
 * Roda com `node tests/painel/check.mjs`, depois de `npm install`.
 *
 * Três checagens, em ordem de custo:
 *
 *   1. sintaxe — pega o arquivo que nem chega a ser executado;
 *   2. função definida e nunca chamada — já aconteceu duas vezes: a função
 *      existia, passava por revisão e não era ligada a lugar nenhum. No
 *      navegador isso não dá erro nenhum, simplesmente não roda;
 *   3. renderização de verdade — sobe o DOM com os dados publicados e confere
 *      que o painel desenhou. É o que pega o botão que aponta para um arquivo
 *      que não existe mais e o gráfico que sai vazio.
 */

import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';
import { JSDOM } from 'jsdom';

const RAIZ = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const ler = (p) => fs.readFileSync(path.join(RAIZ, p), 'utf8');

let falhas = 0;
const falhar = (msg) => { console.error('  FALHA  ' + msg); falhas++; };
const ok = (msg) => console.log('  ok     ' + msg);

/* -- 1. sintaxe ---------------------------------------------------------- */
console.log('sintaxe');
const js = ler('docs/script.js');
try {
    new vm.Script(js, { filename: 'docs/script.js' });
    ok('docs/script.js compila');
} catch (e) {
    falhar(`docs/script.js não compila: ${e.message}`);
    process.exit(1);
}

/* -- 2. função definida e nunca chamada ---------------------------------- */
console.log('\nfunções órfãs');
const html = ler('docs/index.html');
const corpoBusca = `${js}\n${html}`;
const escapa = (s) => s.replace(/\$/g, '\\$');
// token inteiro: evita que `renderCards` conte como uso de `render`
const contar = (nome) =>
    (corpoBusca.match(new RegExp(`(^|[^\\w$])${escapa(nome)}(?![\\w$])`, 'g')) || []).length;

const definidas = [...js.matchAll(/^function\s+([A-Za-z_$][\w$]*)\s*\(/gm)].map((m) => m[1]);
const orfas = definidas.filter((nome) => contar(nome) < 2);
if (orfas.length) {
    orfas.forEach((n) => falhar(`function ${n}() está definida e nunca é chamada`));
} else {
    ok(`${definidas.length} funções, todas chamadas`);
}

/* -- 3. renderização ----------------------------------------------------- */
console.log('\nrenderização');
const data = JSON.parse(ler('docs/data.json'));
const historico = JSON.parse(ler('docs/historico.json'));
let recomendacao = null;
try {
    recomendacao = JSON.parse(ler('docs/recomendacao.json'));
} catch {
    // ausente até a primeira execução publicar; o painel tem de aguentar
}

// O data.json publicado pode ser anterior ao campo `graficos`, que só aparece
// na próxima execução do motor. Aí o painel degrada sem quebrar (e é assim que
// tem de ser), mas este check perderia justamente o caminho do gráfico. Usa uma
// série sintética para exercitar o desenho: o que se quer checar aqui é o
// painel, não o dado.
const serieReal = Boolean(data.graficos);
if (!serieReal) {
    const n = 120;
    const fechamento = Array.from({ length: n }, (_, i) =>
        Number((100 * (1 + 0.15 * Math.sin(i / 9) + i * 0.001)).toFixed(2)));
    const datas = Array.from({ length: n }, (_, i) => {
        const d = new Date(Date.UTC(2026, 0, 1) + i * 86400000);
        return d.toISOString().slice(0, 10);
    });
    data.graficos = Object.fromEntries(data.ativos.map((a) => [a.moeda, {
        datas,
        fechamento,
        projecao: {
            horizonte: 30,
            mediana: 0.02,
            quantis: { p5: -0.12, p10: -0.08, p25: -0.03, p75: 0.05, p90: 0.09, p95: 0.15 },
        },
    }]));
}

const dom = new JSDOM(html, { runScripts: 'dangerously', url: 'https://trendbot.test/' });
const { window } = dom;
const chamadas = [];
window.fetch = (url) => {
    const nome = String(url).replace(/^\.\//, '');
    chamadas.push(nome);
    const mapa = { 'data.json': data, 'historico.json': historico };
    if (nome === 'recomendacao.json') {
        return recomendacao
            ? Promise.resolve({ ok: true, json: () => Promise.resolve(recomendacao) })
            : Promise.resolve({ ok: false, status: 404, json: () => Promise.reject(new Error('404')) });
    }
    if (nome in mapa) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(mapa[nome]) });
    }
    return Promise.resolve({ ok: false, status: 404, json: () => Promise.reject(new Error('404')) });
};

const erroConsole = [];
window.addEventListener('error', (e) => erroConsole.push(e.message));

// comum.js primeiro: script.js depende de TB. O check carrega os dois na
// mesma ordem do index.html — se a ordem do HTML quebrar, isto aqui pega.
const nucleo = window.document.createElement('script');
nucleo.textContent = ler('docs/comum.js');
window.document.body.appendChild(nucleo);

const tag = window.document.createElement('script');
tag.textContent = js;
window.document.body.appendChild(tag);

// DOMContentLoaded já passou quando o script é injetado, então init() é
// chamado à mão. Como é async, o await aqui espera o painel terminar.
await window.eval('init()');

const doc = window.document;
const grid = doc.getElementById('dashboard-grid');
if (!grid) falhar('não existe #dashboard-grid');

const erroVisivel = grid && grid.querySelector('[role="alert"]');
if (erroVisivel) falhar(`o painel mostrou estado de erro: ${erroVisivel.textContent.trim()}`);

// cards: um por ativo publicado
const cards = doc.querySelectorAll('#dashboard-grid .card');
const esperados = data.ativos.length;
if (cards.length !== esperados) {
    falhar(`renderizou ${cards.length} cards, esperado ${esperados}`);
} else {
    ok(`${cards.length} cards renderizados`);
}

// gráfico em cada card
const svgs = doc.querySelectorAll('#dashboard-grid .card .leque');
if (svgs.length !== esperados) {
    falhar(`${svgs.length} gráficos de ${esperados} cards`);
} else {
    const vazios = [...svgs].filter((s) => !s.querySelector('.leque-preco')).length;
    if (vazios) falhar(`${vazios} gráfico(s) sem a linha de preço`);
    else ok(serieReal
        ? `${svgs.length} gráficos com a série publicada`
        : `${svgs.length} gráficos com série sintética (data.json antigo)`);
}

// nenhum link quebrado para arquivo que não é publicado
const quebrados = [...doc.querySelectorAll('[href]')]
    .map((a) => a.getAttribute('href'))
    .filter((h) => /\.(png|jpe?g)$/i.test(h));
if (quebrados.length) falhar(`o painel aponta para imagem não publicada: ${quebrados.join(', ')}`);
else ok('nenhum link para imagem não publicada');

// cartão do modelo: o projeto se propõe a mostrar as próprias limitações
const veredito = doc.getElementById('mc-verdict');
if (!veredito || !veredito.textContent.trim()) {
    falhar('o veredito do modelo não foi preenchido');
} else {
    ok(`veredito do modelo: "${veredito.textContent.trim().slice(0, 60)}"`);
}

if (erroConsole.length) falhar(`erro de JS em runtime: ${erroConsole.join('; ')}`);

/* -- 4. painel interativo (app/static) ----------------------------------- */
/* O mesmo núcleo, outra página. Ficou de fora da checagem por muito tempo e
   foi assim que os dois divergiram: consertar num não chegava no outro. */
console.log('\npainel interativo (app/static)');

const jsApi = ler('app/static/app.js');
try {
    new vm.Script(jsApi, { filename: 'app/static/app.js' });
    ok('app/static/app.js compila');
} catch (e) {
    falhar(`app/static/app.js não compila: ${e.message}`);
    process.exit(1);
}

const orfasApi = [...jsApi.matchAll(/^function\s+([A-Za-z_$][\w$]*)\s*\(/gm)]
    .map((m) => m[1])
    .filter((nome) => {
        const corpo = `${jsApi}\n${ler('app/static/index.html')}`;
        const usos = (corpo.match(new RegExp(`(^|[^\\w$])${escapa(nome)}(?![\\w$])`, 'g')) || []).length;
        return usos < 2;
    });
if (orfasApi.length) {
    orfasApi.forEach((n) => falhar(`function ${n}() (painel interativo) nunca é chamada`));
} else {
    ok('nenhuma função órfã');
}

const opcoes = JSON.parse(ler('tests/painel/opcoes.fixture.json'));
const relatorio = JSON.parse(ler('tests/painel/relatorio.fixture.json'));

const dom2 = new JSDOM(ler('app/static/index.html'), {
    runScripts: 'dangerously', url: 'https://trendbot.test/',
});
const w2 = dom2.window;
const requisicoesApi = [];
w2.fetch = (url, options) => {
    requisicoesApi.push({ url: String(url), options });
    const u = String(url);
    if (u.startsWith('/api/opcoes')) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(opcoes) });
    }
    if (u.startsWith('/api/relatorio')) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(relatorio) });
    }
    return Promise.resolve({ ok: false, status: 404, json: () => Promise.reject(new Error('404')) });
};
const erros2 = [];
w2.addEventListener('error', (e) => erros2.push(e.message));

function injeta2(codigo) {
    const t = w2.document.createElement('script');
    t.textContent = codigo;
    w2.document.body.appendChild(t);
}

// mesma ordem do index.html: núcleo antes de app.js
injeta2(ler('docs/comum.js'));
injeta2(jsApi);
await w2.eval('init()');

const relatorioReq = requisicoesApi.find((r) => r.url.startsWith('/api/relatorio'));
if (!relatorioReq || relatorioReq.url !== '/api/relatorio' || relatorioReq.options?.method !== 'POST') {
    falhar('dados de carteira não foram enviados por POST sem query string');
} else {
    const pedido = JSON.parse(relatorioReq.options.body);
    if (pedido.carteira?.posicoes?.BTC !== 12000 || pedido.carteira?.caixa !== 5000) falhar('carteira não chegou ao corpo do POST');
    else ok('carteira enviada no corpo do POST, não na URL');
}

const doc2 = w2.document;
const erro2 = doc2.getElementById('error');
if (erro2 && !erro2.hidden) falhar(`painel interativo mostrou erro: ${erro2.textContent.trim()}`);

const cardsApi = doc2.querySelectorAll('.asset-card');
if (!cardsApi.length) {
    falhar('painel interativo não renderizou nenhum card de ativo');
} else {
    ok(`${cardsApi.length} cards de ativo renderizados`);
}

const lequesApi = doc2.querySelectorAll('.asset-card svg.leque polyline.leque-preco');
if (lequesApi.length !== cardsApi.length) {
    falhar(`${lequesApi.length} leques de ${cardsApi.length} cards (núcleo compartilhado)`);
} else {
    ok(`${lequesApi.length} leques desenhados pelo núcleo compartilhado`);
}

if (erros2.length) falhar(`erro de JS no painel interativo: ${erros2.join('; ')}`);

console.log('\nportal unificado');
async function testarPortal(comApi) {
    const portal = new JSDOM(html, { runScripts: 'dangerously', url: 'https://trendbot.test/' });
    portal.window.fetch = async () => comApi
        ? { ok: true, json: async () => opcoes }
        : { ok: false, status: 404 };
    const script = portal.window.document.createElement('script');
    script.textContent = ler('docs/portal.js');
    portal.window.document.body.appendChild(script);
    await new Promise((resolve) => setTimeout(resolve, 10));
    const secao = portal.window.document.getElementById('portal-interativo');
    const botao = portal.window.document.getElementById('portal-abrir');
    const quadro = portal.window.document.getElementById('portal-frame');
    if (!comApi) {
        if (!secao.hidden || quadro.hasAttribute('src')) falhar('portal não degradou sem API');
        else ok('sem API mantém somente o relatório publicado');
    } else {
        if (secao.hidden || quadro.hasAttribute('src')) falhar('portal disponível ou carregamento antecipado incorretos');
        botao.click();
        if (quadro.hidden || quadro.getAttribute('src') !== '/interativo' || botao.getAttribute('aria-expanded') !== 'true') {
            falhar('botão não abriu a simulação interativa');
        } else ok('com API abre o painel interativo sob demanda');
        botao.click();
        if (!quadro.hidden || botao.getAttribute('aria-expanded') !== 'false') falhar('botão não fechou o painel');
    }
    portal.window.close();
}
await testarPortal(false);
await testarPortal(true);

console.log('\ndiagnóstico multiativos');
const dom3 = new JSDOM(ler('app/static/multiativos.html'), {
    runScripts: 'dangerously', url: 'https://trendbot.test/multiativos',
});
const w3 = dom3.window;
let pedidoMulti;
w3.fetch = async (url, options) => {
    pedidoMulti = { url: String(url), ...options };
    return { ok: true, json: async () => ({
        status: 'completo', moeda_base: 'BRL', total: '1500.00', avisos: [],
        posicoes: [{ticker: 'PETR4', mercado: 'B3', moeda: 'BRL', valor: '1500',
                    data: '2024-01-08', valor_base: '1500.00', participacao_pct: '100.00'}],
    }) };
};
const tagMulti = w3.document.createElement('script');
tagMulti.textContent = ler('app/static/multiativos.js');
w3.document.body.appendChild(tagMulti);
w3.document.querySelector('#data-referencia').value = '2024-01-08';
w3.document.querySelector('[name=ticker]').value = 'PETR4';
w3.document.querySelector('[name=valor]').value = '1500';
w3.document.querySelector('[name=data]').value = '2024-01-08';
w3.document.querySelector('#multiativos-form').dispatchEvent(new w3.Event('submit', {bubbles: true, cancelable: true}));
await new Promise((resolve) => setTimeout(resolve, 10));
const saidaMulti = w3.document.querySelector('#multiativos-resultado').textContent;
if (!pedidoMulti || pedidoMulti.url !== '/api/multiativos/diagnostico' || pedidoMulti.method !== 'POST' ||
    JSON.parse(pedidoMulti.body).posicoes[0].ticker !== 'PETR4' || !saidaMulti.includes('1500.00')) {
    falhar('diagnóstico multiativos não enviou POST manual ou não exibiu total');
 } else ok('carteira manual enviada por POST e diagnóstico exibido');
w3.fetch = async () => ({ok: true, json: async () => ({
    status: 'incompleto', moeda_base: 'BRL', total: null, avisos: ['cambio_ausente'],
    posicoes: [{ticker: '<img src=x>', mercado: 'B3', moeda: 'USD', valor: '10',
                data: '2024-01-08', valor_base: null, participacao_pct: null}],
})});
w3.document.querySelector('#multiativos-form').dispatchEvent(new w3.Event('submit', {bubbles: true, cancelable: true}));
await new Promise((resolve) => setTimeout(resolve, 10));
const resultadoIncompleto = w3.document.querySelector('#multiativos-resultado');
if (!resultadoIncompleto.textContent.includes('Total indisponível') ||
    !resultadoIncompleto.textContent.includes('Falta câmbio') || resultadoIncompleto.querySelector('img')) {
    falhar('diagnóstico incompleto não avisou falta de câmbio ou interpretou HTML');
} else ok('falta de câmbio é exibida sem interpretar HTML');
w3.close();

console.log(falhas === 0 ? '\nOK: os dois painéis íntegros' : `\n${falhas} falha(s)`);
process.exit(falhas === 0 ? 0 : 1);
