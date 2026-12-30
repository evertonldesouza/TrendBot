/* Cálculo local: valores inteiros, sem rede e sem persistência. */
(function (raiz) {
  'use strict';
  const MOEDAS = ['BRL', 'USD'];
  const MERCADOS = ['B3', 'NYSE', 'NASDAQ', 'CRIPTO', 'CAIXA', 'OUTRO'];
  const TIPOS = ['acao', 'etf', 'cripto', 'caixa', 'outro'];
  const ESCALA_VALOR = 1000000n;
  const ESCALA_CAMBIO = 100000000n;
  const DIA_MS = 86400000;

  function falhar(mensagem) { throw new Error(mensagem); }

  function dataEmDias(texto) {
    if (typeof texto !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(texto)) falhar('Informe uma data válida.');
    const data = new Date(`${texto}T00:00:00Z`);
    if (!Number.isFinite(data.getTime()) || data.toISOString().slice(0, 10) !== texto || texto.startsWith('0000-')) {
      falhar('Informe uma data válida.');
    }
    return data.getTime() / DIA_MS;
  }

  function hojeLocal() {
    const hoje = new Date();
    return `${hoje.getFullYear()}-${String(hoje.getMonth() + 1).padStart(2, '0')}-${String(hoje.getDate()).padStart(2, '0')}`;
  }

  function decimal(texto, casas, inteiros, nome) {
    const original = String(texto);
    if (!/^\d+(?:\.\d+)?$/.test(original)) falhar(`${nome}: informe um número não negativo.`);
    let [parteInteira, fracao = ''] = original.split('.');
    parteInteira = parteInteira.replace(/^0+/, '') || '0';
    fracao = fracao.replace(/0+$/, '');
    if (parteInteira.length > inteiros || fracao.length > casas || original.length > 80) {
      falhar(`${nome}: número ou precisão acima do limite.`);
    }
    return BigInt(parteInteira) * (10n ** BigInt(casas)) + BigInt(fracao.padEnd(casas, '0') || '0');
  }

  function arredondar(numerador, denominador) {
    const escalado = numerador * 100n;
    const centavos = escalado / denominador + ((escalado % denominador) * 2n >= denominador ? 1n : 0n);
    return `${centavos / 100n}.${String(centavos % 100n).padStart(2, '0')}`;
  }

  function diagnosticar(pedido, hoje = hojeLocal()) {
    if (!pedido || !MOEDAS.includes(pedido.moeda_base) || !Array.isArray(pedido.posicoes) ||
        pedido.posicoes.length < 1 || pedido.posicoes.length > 64) falhar('Informe de uma a 64 posições válidas.');
    const referencia = dataEmDias(pedido.data_referencia);
    if (referencia > dataEmDias(hoje)) falhar('A data de referência não pode ser futura.');

    let taxa = null;
    let cambioValido = false;
    if (pedido.cambio !== null && pedido.cambio !== undefined) {
      taxa = decimal(pedido.cambio.usd_brl, 8, 4, 'Câmbio');
      if (taxa <= 0n || taxa > 9999n * ESCALA_CAMBIO) falhar('Câmbio deve ser maior que zero e até 9999.');
      const dataCambio = dataEmDias(pedido.cambio.data);
      if (dataCambio > referencia) falhar('A data do câmbio não pode ser posterior à referência.');
      cambioValido = referencia - dataCambio <= 7;
    }

    const posicoes = pedido.posicoes.map((p) => {
      if (!p || typeof p.ticker !== 'string' || p.ticker.length > 24 ||
          !/^[A-Za-z0-9][A-Za-z0-9._-]*$/.test(p.ticker) || !MERCADOS.includes(p.mercado) ||
          !TIPOS.includes(p.tipo) || !MOEDAS.includes(p.moeda)) falhar('Confira o ticker, mercado, tipo e moeda de cada posição.');
      const data = dataEmDias(p.data);
      if (data > referencia) falhar('A data do valor não pode ser posterior à referência.');
      return { entrada: p, valor: decimal(p.valor, 6, 12, 'Valor'), antigo: referencia - data > 7 };
    });

    const precisaCambio = posicoes.some((p) => p.entrada.moeda !== pedido.moeda_base);
    const avisos = [];
    if (precisaCambio && taxa === null) avisos.push('cambio_ausente');
    else if (precisaCambio && !cambioValido) avisos.push('cambio_desatualizado');
    if (posicoes.some((p) => p.antigo)) avisos.push('valor_desatualizado');

    // Um denominador comum permite somar sem arredondar cada linha.
    const fator = pedido.moeda_base === 'BRL' ? ESCALA_CAMBIO : (taxa || 1n);
    const denominador = ESCALA_VALOR * fator;
    const valores = posicoes.map((p) => {
      if (p.entrada.moeda === pedido.moeda_base) return p.valor * fator;
      if (!cambioValido) return null;
      return pedido.moeda_base === 'BRL' ? p.valor * taxa : p.valor * ESCALA_CAMBIO;
    });
    const completo = avisos.length === 0;
    const soma = completo ? valores.reduce((total, atual) => total + atual, 0n) : null;
    const total = soma === null ? null : arredondar(soma, denominador);
    const resultado = posicoes.map((p, i) => ({
      ...p.entrada, origem: 'manual',
      valor_base: valores[i] === null ? null : arredondar(valores[i], denominador),
      participacao_pct: soma !== null && soma > 0n && total !== '0.00'
        ? arredondar(valores[i] * 100n, soma) : null,
    }));
    return {status: completo ? 'completo' : 'incompleto', origem: 'manual',
      data_referencia: pedido.data_referencia, moeda_base: pedido.moeda_base,
      cambio: pedido.cambio ? {...pedido.cambio, origem: 'manual'} : null,
      posicoes: resultado, total, avisos};
  }

  const api = { diagnosticar };
  if (typeof module === 'object' && module.exports) module.exports = api;
  else raiz.TrendBotMultiativos = api;
})(globalThis);
