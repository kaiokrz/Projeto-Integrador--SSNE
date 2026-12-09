function getCSRFToken() {
    const cookies = document.cookie.split(";");
    for (let i = 0; i < cookies.length; i++) {
        const cookie = cookies[i].trim();
        if (cookie.startsWith("csrftoken=")) {
            return cookie.substring("csrftoken=".length);
        }
    }
    return "";
}

function mostrarMensagemAjax(texto, tipo = "info") {
    const divMensagens = document.querySelector("#div-mensagens");
    if (!divMensagens) return;

    const classeTipo = (tipo === "error" || tipo === "danger") ? "danger" : "success";
    divMensagens.innerHTML = `<div class="ssne-alert ssne-alert-${classeTipo}"><span>${texto}</span></div>`;
}

function buscarMensagens(urlMensagens) {
    if (!urlMensagens) return;

    fetch(urlMensagens)
        .then(response => response.json())
        .then(data => {
            if (!data.mensagens || !data.mensagens.length) return;
            const ultima = data.mensagens[data.mensagens.length - 1];
            mostrarMensagemAjax(ultima.texto, ultima.tags || "info");
        })
        .catch(erro => console.error("Erro ao buscar mensagens:", erro));
}

function iniciarPaginacaoAvisosAjax(urlBase) {
    const containerAvisos = document.querySelector("#lista-avisos-container");
    if (!containerAvisos) return;

    document.addEventListener("click", function (evento) {
        const link = evento.target.closest(".ajax-page-link");
        if (!link) return;

        evento.preventDefault();
        const pagina = link.dataset.pagina;

        fetch(`${urlBase}?pagina=${pagina}`)
            .then(response => response.text())
            .then(html => {
                const doc = new DOMParser().parseFromString(html, "text/html");
                const novoContainer = doc.querySelector("#lista-avisos-container");
                const novaPagTopo = doc.querySelector("#paginacao-topo");
                const novaPagRodape = doc.querySelector("#paginacao-rodape");

                if (novoContainer) containerAvisos.innerHTML = novoContainer.innerHTML;

                const pagTopoAtual = document.querySelector("#paginacao-topo");
                if (novaPagTopo && pagTopoAtual) pagTopoAtual.innerHTML = novaPagTopo.innerHTML;

                const pagRodapeAtual = document.querySelector("#paginacao-rodape");
                if (novaPagRodape && pagRodapeAtual) pagRodapeAtual.innerHTML = novaPagRodape.innerHTML;
            })
            .catch(erro => console.error("Erro ao paginar:", erro));
    });
}

function configurarFormAjax(form, url, urlMensagens = null, callbackSucesso = null) {
    if (!form) return;

    form.addEventListener("submit", function (evento) {
        evento.preventDefault();

        fetch(url, {
            method: "POST",
            headers: {
                "X-CSRFToken": getCSRFToken()
            },
            body: new FormData(this)
        })
        .then(async response => {
            const dados = await response.json().catch(() => ({}));
            if (!response.ok) {
                throw new Error(dados.mensagem || `Erro HTTP ${response.status}`);
            }
            return dados;
        })
        .then(resposta => {
            this.reset();
            if (urlMensagens) {
                buscarMensagens(urlMensagens);
            } else {
                mostrarMensagemAjax(resposta.mensagem || "Enviado com sucesso!", "success");
            }
            if (callbackSucesso) callbackSucesso(resposta);
        })
        .catch(erro => {
            mostrarMensagemAjax(erro.message || "Erro ao enviar formulário.", "error");
        });
    });
}