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