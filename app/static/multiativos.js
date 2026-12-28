/* Diagnóstico manual: nenhuma carteira é persistida ou enviada por URL. */
(() => {
  const $ = (seletor) => document.querySelector(seletor);
  const lista = $('#posicoes');
  const erro = $('#multiativos-erro');
  const saida = $('#multiativos-resultado');

  function adicionar() {
    if (lista.children.length >= 64) return;
    const fragmento = $('#modelo-posicao').content.cloneNode(true);
    fragmento.querySelector('.remover-posicao').addEventListener('click', (evento) => {
      if (lista.children.length > 1) evento.currentTarget.closest('fieldset').remove();
    });
    lista.appendChild(fragmento);
  }

  function mostrar(dados) {
    saida.replaceChildren();
    const titulo = document.createElement('h2');
    titulo.textContent = dados.total === null ? 'Total indisponível' : `Total informado: ${dados.moeda_base} ${dados.total}`;
    saida.appendChild(titulo);
    const fonte = document.createElement('p');
    fonte.textContent = 'Origem: valores manuais. Percentuais são aproximados; valores não são cotações verificadas.';
    saida.appendChild(fonte);
    const avisos = {
      cambio_ausente: 'Falta câmbio para converter as moedas; informe a taxa e sua data.',
      cambio_desatualizado: 'Câmbio com mais de sete dias em relação à referência; atualize a taxa.',
      valor_desatualizado: 'Há valor com mais de sete dias em relação à referência; atualize os dados.',
    };
    for (const aviso of dados.avisos) {
      const p = document.createElement('p');
      p.textContent = avisos[aviso] || 'Há dados indisponíveis; confira as informações.';
      saida.appendChild(p);
    }
    const envoltorio = document.createElement('div');
    envoltorio.className = 'multi-overflow';
    const tabela = document.createElement('table');
    tabela.className = 'multi-table';
    const cabecalho = document.createElement('tr');
    for (const rotulo of ['Ativo / mercado', 'Valor informado', 'Data', 'Valor convertido', 'Participação']) {
      const th = document.createElement('th'); th.textContent = rotulo; cabecalho.appendChild(th);
    }
    const head = document.createElement('thead'); head.appendChild(cabecalho); tabela.appendChild(head);
    const corpo = document.createElement('tbody');
    for (const pos of dados.posicoes) {
      const tr = document.createElement('tr');
      const valores = [`${pos.ticker} / ${pos.mercado}`, `${pos.moeda} ${pos.valor}`, pos.data,
        pos.valor_base === null ? 'Indisponível' : `${dados.moeda_base} ${pos.valor_base}`,
        pos.participacao_pct === null ? 'Indisponível' : `${pos.participacao_pct}%`];
      for (const valor of valores) { const td = document.createElement('td'); td.textContent = valor; tr.appendChild(td); }
      corpo.appendChild(tr);
    }
    tabela.appendChild(corpo); envoltorio.appendChild(tabela); saida.appendChild(envoltorio);
    saida.hidden = false;
  }

  $('#adicionar-posicao').addEventListener('click', adicionar);
  $('#multiativos-form').addEventListener('submit', async (evento) => {
    evento.preventDefault();
    erro.hidden = true;
    saida.hidden = true;
    const taxa = $('#cambio').value;
    const dataCambio = $('#cambio-data').value;
    if (Boolean(taxa) !== Boolean(dataCambio)) {
      erro.textContent = 'Informe tanto a taxa de câmbio quanto a sua data, ou deixe ambos em branco.';
      erro.hidden = false; return;
    }
    const posicoes = [...lista.children].map((row) => Object.fromEntries(
      ['ticker', 'mercado', 'tipo', 'moeda', 'valor', 'data'].map((nome) => [nome, row.querySelector(`[name="${nome}"]`).value])
    ));
    const pedido = { moeda_base: $('#moeda-base').value, data_referencia: $('#data-referencia').value,
      cambio: taxa ? { usd_brl: taxa, data: dataCambio } : null, posicoes };
    try {
      const resposta = await fetch('/api/multiativos/diagnostico', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(pedido),
      });
      if (!resposta.ok) throw new Error('Confira os valores e as datas: não são aceitas datas posteriores à referência ou valores negativos.');
      mostrar(await resposta.json());
    } catch (excecao) {
      erro.textContent = excecao.message || 'Não foi possível calcular o diagnóstico.';
      erro.hidden = false;
    }
  });
  adicionar();
})();
