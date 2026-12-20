/* No Pages não há API: o relatório publicado continua funcionando sozinho. */
(async () => {
    const secao = document.getElementById('portal-interativo');
    const botao = document.getElementById('portal-abrir');
    const quadro = document.getElementById('portal-frame');
    try {
        const resposta = await fetch('/api/opcoes', { credentials: 'same-origin' });
        if (!resposta.ok) return;
        const opcoes = await resposta.json();
        if (!Array.isArray(opcoes.ativos) || !Array.isArray(opcoes.perfis)) return;
        secao.hidden = false;
        botao.addEventListener('click', () => {
            const abrir = quadro.hidden;
            if (abrir && !quadro.hasAttribute('src')) quadro.src = '/interativo';
            quadro.hidden = !abrir;
            botao.setAttribute('aria-expanded', String(abrir));
            botao.textContent = abrir ? 'Fechar painel interativo' : 'Abrir painel interativo';
        });
    } catch (_) {
        // API ausente ou inacessível: manter apenas o painel público.
    }
})();
