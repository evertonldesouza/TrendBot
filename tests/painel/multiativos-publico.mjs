/* Contratos do diagnóstico público; apenas dados fictícios. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { JSDOM } from 'jsdom';

const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const ler = (nome) => fs.readFileSync(path.join(raiz, nome), 'utf8');
const require = createRequire(import.meta.url);
const { diagnosticar } = require('../../docs/multiativos-core.js');

const pos = (ticker, mercado, tipo, moeda, valor, data = '2024-01-08') =>
    ({ticker, mercado, tipo, moeda, valor, data});
const carteira = () => ({moeda_base: 'BRL', data_referencia: '2024-01-08',
    cambio: {usd_brl: '5.00', data: '2024-01-05'},
    posicoes: [pos('PETR4', 'B3', 'acao', 'BRL', '1000'),
        pos('AAPL', 'NASDAQ', 'acao', 'USD', '100'),
        pos('BTC', 'CRIPTO', 'cripto', 'USD', '50')]});
const calcular = (p) => diagnosticar(p, '2024-01-08');

{
    const r = calcular(carteira());
    assert.equal(r.total, '1750.00');
    assert.deepEqual(r.posicoes.map((p) => p.valor_base), ['1000.00', '500.00', '250.00']);
    assert.deepEqual(r.posicoes.map((p) => p.participacao_pct), ['57.14', '28.57', '14.29']);
}
{
    const p = carteira(); p.moeda_base = 'USD';
    assert.equal(calcular(p).total, '350.00');
    p.cambio = null;
    const r = calcular(p);
    assert.equal(r.total, null);
    assert.deepEqual(r.avisos, ['cambio_ausente']);
    assert.equal(r.posicoes[0].valor_base, null);
    assert.ok(r.posicoes.every((v) => v.participacao_pct === null));
}
{
    const p = carteira(); p.cambio.data = '2023-12-31';
    p.posicoes[0].data = '2023-12-31';
    const r = calcular(p);
    assert.equal(r.total, null);
    assert.deepEqual(r.avisos, ['cambio_desatualizado', 'valor_desatualizado']);
}
{
    const p = carteira(); p.cambio = null;
    p.posicoes = [pos('PETR4', 'B3', 'acao', 'BRL', '0.005'), pos('PETR4', 'B3', 'acao', 'BRL', '0.005')];
    const r = calcular(p);
    assert.equal(r.total, '0.01');
    assert.deepEqual(r.posicoes.map((v) => v.valor_base), ['0.01', '0.01']);
    assert.deepEqual(r.posicoes.map((v) => v.participacao_pct), ['50.00', '50.00']);
    p.posicoes[0].valor = '0'; p.posicoes[1].valor = '0';
    assert.equal(calcular(p).posicoes[0].participacao_pct, null);
}
{
    const p = carteira(); p.moeda_base = 'USD'; p.cambio.usd_brl = '0.00000001';
    p.posicoes = Array.from({length: 64}, () => pos('PETR4', 'B3', 'acao', 'BRL', '999999999999.999999'));
    assert.equal(calcular(p).total, '6399999999999999993600.00');
    p.posicoes.push(p.posicoes[0]); assert.throws(() => calcular(p));
}
{
    const p = carteira(); p.cambio.data = '2024-01-01'; p.posicoes[0].data = '2024-01-01';
    assert.equal(calcular(p).status, 'completo'); // sete dias ainda são aceitos
    p.posicoes = [pos('X', 'B3', 'acao', 'BRL', '0.004')];
    assert.equal(calcular(p).total, '0.00');
    assert.equal(calcular(p).posicoes[0].participacao_pct, null);
    p.posicoes[0].valor = '999999999999.999999';
    assert.equal(calcular(p).total, '1000000000000.00');
}
for (const alterar of [
    (p) => { p.posicoes[0].valor = '1000000000000'; },
    (p) => { p.cambio.usd_brl = '9999.00000001'; },
    (p) => { p.cambio.usd_brl = '1.000000001'; },
    (p) => { p.posicoes = []; },
    (p) => { p.posicoes[0].valor = '-1'; },
    (p) => { p.posicoes[0].valor = 'NaN'; },
    (p) => { p.posicoes[0].valor = '1.0000001'; },
    (p) => { p.posicoes[0].ticker = '<img>'; },
    (p) => { p.posicoes[0].data = '2024-01-09'; },
    (p) => { p.data_referencia = '2024-01-09'; },
    (p) => { p.cambio.usd_brl = '0'; },
    (p) => { p.cambio.data = '2024-02-30'; },
]) {
    const p = carteira(); alterar(p); assert.throws(() => calcular(p));
}

// GitHub Pages usa /TrendBot/, não a raiz do domínio.
const portal = new JSDOM(ler('docs/index.html'), {url: 'https://exemplo.test/TrendBot/'});
const link = portal.window.document.querySelector('a[href="multiativos.html"]');
assert.ok(link && !link.closest('[hidden]'), 'link público precisa ser visível sem API');
assert.equal(link.href, 'https://exemplo.test/TrendBot/multiativos.html');
portal.window.close();

const dom = new JSDOM(ler('docs/multiativos.html'), {
    runScripts: 'dangerously', url: 'https://exemplo.test/TrendBot/multiativos.html',
});
const w = dom.window;
const csp = w.document.querySelector('meta[http-equiv="Content-Security-Policy"]').content;
for (const diretiva of ["connect-src 'none'", "form-action 'none'", "object-src 'none'", "base-uri 'none'"]) {
    assert.ok(csp.includes(diretiva), `CSP deve conter ${diretiva}`);
}
let requisicoes = 0;
w.fetch = () => { requisicoes++; throw new Error('Carteira não deve sair do navegador'); };
w.XMLHttpRequest = class { open() { requisicoes++; throw new Error('Rede não permitida'); } };
w.eval(ler('docs/multiativos-core.js'));
w.eval(ler('docs/multiativos.js'));
const doc = w.document;
doc.querySelector('#data-referencia').value = '2024-01-08';
doc.querySelector('[name=ticker]').value = 'PETR4';
doc.querySelector('[name=valor]').value = '1500';
doc.querySelector('[name=data]').value = '2024-01-08';
doc.querySelector('#multiativos-form').dispatchEvent(new w.Event('submit', {bubbles: true, cancelable: true}));
assert.match(doc.querySelector('#multiativos-resultado').textContent, /1500\.00/);
assert.equal(requisicoes, 0);
assert.equal(w.location.search, '');
assert.equal(w.localStorage.length, 0);
assert.equal(w.sessionStorage.length, 0);
w.close();
console.log('Diagnóstico público: cálculo, limites, navegação e privacidade verificados.');
