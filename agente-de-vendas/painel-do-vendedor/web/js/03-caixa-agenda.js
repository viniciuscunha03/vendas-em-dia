/* ===================================================================== CAIXA DE ENTRADA */
var CX = { grupo: "precisa" };
/* tarefa 14: linha com cara de e-mail. Quem escreveu, a loja, a prévia em uma linha e a hora.
   A marca "espera resposta" é bolinha + nome em negrito + texto para leitor de tela (nunca só cor). */
function linhaConversa(c, ativa) {
  var espera = c.estado === "precisa";
  var pessoa = c.cliente && c.cliente.pessoa && c.cliente.pessoa !== c.de ? c.cliente.pessoa : null;
  return el("li", null, el("a", { "class": "lin conv" + (ativa ? " ativa" : "") + (espera ? " espera" : ""), href: "#/caixa/" + c.id, "aria-current": ativa ? "true" : null, k: "conv:" + c.id }, [
    el("span", { "class": "marca-conv", "aria-hidden": "true" }),
    el("div", { "class": "tx" }, [
      el("div", { "class": "t1" }, [espera ? el("span", { "class": "so-leitor", text: "Espera resposta: " }) : null,
        /* com o selo "Espera há ...", a hora ao lado repetiria a mesma informação: fica só o selo */
        el("span", { "class": "nome", text: pessoa || c.de }), c.espera_real ? null : el("span", { "class": "q", text: c.quando_rotulo })]),
      el("div", { "class": "loja" }, [pessoa ? el("span", { "class": "lj", text: c.de }) : null, el("span", { "class": "as", text: c.assunto })]),
      el("div", { "class": "b", text: c.trecho }),
      chipsConversa(c)
    ])]));
}
/* no "Responder", há quanto tempo o cliente espera (tempo de relógio, tarefa 14) e quantas mensagens mandou seguidas, escrito.
   Quem não espera resposta não mostra tempo. */
function chipsConversa(c) {
  /* tarefa 10, etapas 6 e 8: com o horário confirmado, o tempo no horário dela vem junto, e quem passou do limite é urgente */
  var esp = c.espera_real ? c.espera_real.rotulo + (c.espera_horario ? ", " + c.espera_horario : "") : null;
  var seg = c.seguidas >= 2 ? c.seguidas + " mensagens seguidas" : null;
  var itens = [c.atrasada ? selo("urgente", "Urgente") : null, esp ? selo("neutro espera", esp) : null, seg ? selo("neutro", seg) : null,
    c.rascunho ? selo("sim", "Rascunho") : null, !c.cliente ? selo("neutro", "Sem cliente") : null].filter(Boolean);
  return itens.length ? el("div", { "class": "chips" }, itens) : null;
}
function listaCaixa(r, ativa) {
  var g = r.grupos.filter(function (x) { return x.chave === CX.grupo; })[0] || r.grupos[0];
  return el("div", { "class": "sec" }, [
    el("div", { "class": "segs", role: "group", "aria-label": "Separar conversas" }, r.grupos.map(function (x) {
      return el("button", { type: "button", "class": "seg", "aria-pressed": x.chave === g.chave ? "true" : "false", k: "grupo-" + x.chave, "aria-label": x.titulo + ", " + x.conversas.length,
        on: { click: function () { CX.grupo = x.chave; if (ESTADO.rota !== "caixa") location.hash = "#/caixa"; else pintar(); } } }, [{ precisa: "Responder", aguardando: "Aguardando", outros: "Outros" }[x.chave] || x.titulo, el("span", { "class": "n", text: x.conversas.length })]);
    })),
    g.conversas.length ? el("ul", { "class": "lista", "aria-label": g.titulo }, g.conversas.map(function (c) { return linhaConversa(c, c.id === ativa); }))
      : el("div", { "class": "papel vazio", role: "status" }, [el("b", { text: g.chave === "precisa" ? "Nada esperando resposta" : "Nenhuma conversa aqui" }),
        g.chave === "precisa" ? "As conversas respondidas estão em Aguardando cliente." : ""])
  ]);
}
/* depois do Enviar: no lugar da resposta, o que saiu e o caminho para a próxima (abrir não envia nada) */
function conversaEnviada(c, proxima, celular) {
  var nomeProx = proxima ? ((proxima.cliente && proxima.cliente.pessoa) || proxima.de) : null;
  var prox = proxima ? link(["Abrir a próxima: " + nomeProx, icone("seta", 18)], "#/caixa/" + proxima.id, { "class": "bt quieto", k: "conv-proxima" })
    : el("p", { "class": "nota", text: "Nada mais esperando resposta." });
  /* usuária de teste (15/12): no celular o aviso preto tapava o Abrir a próxima por 7 segundos; aqui ele entra na tela, por
     último, para o texto dele ficar onde estava o Enviar (o segundo de dois toques seguidos não abre nem manda nada).
     Usuária de teste (idade 3, 27/12): no computador o aviso flutuante cobria o Abrir a próxima e a pergunta do passo em
     telas de 600 a 800 px de altura; vale o mesmo aviso na tela em toda largura */
  var aviso = avisoNoFluxo(": " + CX.enviada.nome, "conv-aviso", true);
  /* usuária de teste (17/12): respondeu a Loja Ninho e no dia seguinte foi cobrada do retorno que era aquele e-mail */
  var env = CX.enviada, pergunta = env.passo ? el("div", { "class": "cumprir-junto", k: "conv-passo", role: "group", "aria-label": "O próximo passo está feito?" }, [
    el("p", null, ["Esta resposta cumpre o próximo passo? ", el("b", { text: env.passo })]),
    el("div", { "class": "cumprir-bts" }, [botao([icone("check", 18), "Passo feito"], { "class": "bt contorno pequeno", k: "conv-passo-sim", "aria-label": "Passo feito: " + env.passo }, function () {
      var de = env.passo; env.passo = "";
      agir("POST", "/api/clientes/" + c.cliente.id + "/proximo", { feito: true, de: de }).then(focarEnviada, function () { atualizar().then(focarEnviada); });
    }), botao("Ainda não", { "class": "bt quieto pequeno", k: "conv-passo-nao" }, function () { env.passo = ""; atualizar().then(focarEnviada); })])]) : null;
  /* no computador de tela baixa o Abrir a próxima ficava abaixo da dobra depois do Enviar: a página sobe o que falta */
  if (!celular) requestAnimationFrame(function () {
    var b = document.querySelector("[data-k=conv-enviada]");
    var falta = b ? b.getBoundingClientRect().bottom - window.innerHeight + 16 : 0;
    if (falta > 0) window.scrollBy(0, falta);
  });
  return el("div", { "class": "compor enviada" + (celular ? " compor-preso" : ""), k: "conv-enviada", tabindex: "-1",
    role: "group", "aria-label": "Resposta enviada para " + CX.enviada.nome }, aviso ? [pergunta, prox, aviso] : [
    el("p", { "class": "enviada-tx", role: "status" }, [icone("check", 18), el("span", { text: "Resposta enviada para " + CX.enviada.nome + "." })]), pergunta, prox]);
}
/* revisor (27/12): o Enviar (e a pergunta do passo) sai da tela e o foco caía no começo da página. Ele vai para o bloco da
   conversa enviada: o leitor de tela lê o aviso, e o próximo Tab chega à pergunta ou ao Abrir a próxima (focar não abre nada) */
function focarEnviada() {
  var b = document.querySelector("[data-k=conv-enviada]");
  if (b) b.focus({ preventScroll: true });
}
/* o segundo de dois toques seguidos no Enviar caía no que subia para o lugar dele (atalho do cliente ou Abrir a próxima), e a
   vendedora perdia o aviso com Desfazer de vista: por menos de 1 segundo a tela não aceita toque (revisor, 16/12) */
function descansarToque() {
  document.body.classList.add("sem-toque");
  setTimeout(function () { document.body.classList.remove("sem-toque"); }, 800);
}
/* usuária de teste (17/12): no dia seguinte o rascunho da reunião ainda dizia "conversa de hoje" e fotos "até amanhã" */
function diasNoTexto(t, certo) {
  return ["ontem", "hoje", "amanhã"].filter(function (d) { return d !== certo; }).filter(function (d) { return new RegExp("(^|[^a-zà-ú])" + d + "(?![a-zà-ú])", "i").test(t || ""); })
    .map(function (d) { return "\u201c" + d + "\u201d"; }).join(" e ");
}
function telaConversa(c, proxima) {
  /* sobra de 17/12: o aviso diz quando foi a reunião ("ontem, 17/12"); reunião de hoje não pede acerto */
  var quando = c.rascunho_reuniao || "";
  function avisoDoDia(txt) {
    /* usuária de teste (18/12): trocou "hoje" por "ontem" e o aviso pediu para acertar "ontem"; com a reunião de ontem, ontem está certo */
    var dias = c.sugestao || quando === "hoje" ? "" : diasNoTexto(txt, /^ontem/.test(quando) ? "ontem" : "");
    return !dias ? "" : quando ? " A reunião foi " + quando + ": acerte no texto " + dias + "." : " Se a reunião não foi hoje, acerte no texto: " + dias + ".";
  }
  var avisoDias = avisoDoDia(c.rascunho_texto);
  /* tarefa 14: no celular, a resposta (sugestão e Enviar) aparece sem rolar: só a última mensagem aberta
     (as anteriores num toque) e a caixa de texto um pouco menor */
  var celular = !window.matchMedia("(min-width:900px)").matches;
  /* desde 09/12 19h30 (revisor) vale em toda largura: o Enviar à vista sem rolar em todas as conversas */
  var ocultas = CX.todas !== c.id ? c.mensagens.length - 1 : 0;
  var texto = el("textarea", { id: "resposta", k: "resposta", rows: celular ? "5" : "8", value: c.rascunho_texto || (c.sugestao ? c.sugestao.conteudo.corpo : "") });
  /* usuária de teste (23/12): em tela baixa a caixa fica menor e a sugestão aparecia cortada. Quando não cabe, a linha da origem
     oferece ler o texto inteiro numa folha, sem mexer no tamanho da caixa (o Enviar segue à vista) */
  var verInteiro = botao("Ver inteiro", { "class": "ver-inteiro", k: "conv-ver-inteiro", hidden: true }, function () {
    abrirFolha("Texto da resposta", [el("p", { "class": "pt-texto", k: "conv-texto-inteiro", text: texto.value }),
      el("p", { "class": "nota", text: "Para mudar, feche e escreva na caixa da resposta." })]);
  });
  var cortado = function () { verInteiro.hidden = texto.scrollHeight <= texto.clientHeight + 2; };
  texto.addEventListener("input", function () { requestAnimationFrame(cortado); });
  /* usuária de teste (18/12): acertou as palavras de data e o aviso continuava; ele acompanha o texto */
  if (avisoDias) texto.addEventListener("input", function () {
    var a = avisoDoDia(texto.value), pd = document.querySelector("[data-k=conv-dia]"), pf = document.querySelector("[data-k=conv-falou]");
    if (pd) { pd.textContent = a.trim(); pd.hidden = !a; }
    if (pf && !/^reunião/.test(c.falou_hoje)) pf.textContent = "Você já fez contato hoje (" + c.falou_hoje + "). Confira se o texto ainda vale." + a;
  });
  /* no computador a caixa cresce com o texto: a sugestão aparece inteira, sem rolar dentro dela */
  if (!celular) {
    /* cresce até o limite em que o Enviar ainda cabe na tela; texto maior rola dentro da caixa */
    var crescer = function () {
      /* usuária de teste (27/12): com "auto" a caixa nunca ficava menor que as 8 linhas do rows, e a sugestão curta deixava
         linhas vazias embaixo; medida a partir de zero, ela fica da altura do texto (o mínimo vem do estilo) */
      texto.style.height = "0px";
      var teto = Math.max(72, window.innerHeight - texto.getBoundingClientRect().top - 96);
      texto.style.height = Math.min(texto.scrollHeight + 2, teto) + "px";
      cortado();
    };
    texto.addEventListener("input", crescer);
    requestAnimationFrame(function () {
      crescer();
      if (CX.rolada === c.id) return;
      CX.rolada = c.id;
      /* usuária de teste (24/12): no computador com tela baixa (600 px), o Enviar ficava abaixo da dobra ao abrir a conversa.
         A página sobe o que falta para o Enviar aparecer, sem esconder o começo da última mensagem da cliente */
      var env = document.querySelector("[data-k=enviar]"), ms = document.querySelectorAll(".leitor-conv .msg:not(.minha)"), m = ms[ms.length - 1];
      if (!env) return;
      /* revisor (25/12): a folga conta do fim do topo fixo, como no celular; senão o começo da mensagem some embaixo dele */
      var topo = document.querySelector(".topo"), acima = topo ? Math.max(topo.getBoundingClientRect().bottom, 0) : 0;
      var falta = env.getBoundingClientRect().bottom - window.innerHeight + 16;
      var folga = m ? m.getBoundingClientRect().top - acima - 16 : falta;
      /* usuária de teste (25/12): pelo Abrir a próxima, a página vinha descida da conversa anterior e a mensagem nova ficava
         escondida; aí a página volta até o começo dela */
      var passo = folga < 0 ? folga : Math.min(Math.max(falta, 0), folga);
      if (passo) { window.scrollBy(0, passo); crescer(); }
    });
  } else {
    /* usuária de teste (15/12): a última linha à vista vinha cortada. A caixa mostra o texto inteiro ou, se não couber em 30%
       da tela, só linhas inteiras; o resto rola dentro dela */
    var linhasInteiras = function () {
      texto.style.height = "auto";
      var e = getComputedStyle(texto), linha = parseFloat(e.lineHeight), borda = texto.offsetHeight - texto.clientHeight, alto = parseFloat(e.paddingTop);
      /* revisor (23/12): em tela baixa (abaixo de 720 px) a caixa fica menor, para o pedido da cliente caber acima dela */
      var teto = window.innerHeight * (window.innerHeight < 720 ? .18 : .3), inteiro = texto.scrollHeight + borda;
      /* usuária de teste (24/12): em tela baixa a sugestão mostrava 4 linhas, e a saudação e a linha em branco tomavam duas.
         Pelo menos 5 linhas inteiras, até a borda de baixo (sem meia linha no espaço de baixo: revisor, 26/12); o pedido
         da cliente segue inteiro acima da caixa em 390x667 */
      var linhas = Math.max(5, Math.floor((teto - borda - alto) / linha));
      texto.style.height = (inteiro <= borda + alto + linhas * linha + 1 ? inteiro : borda + alto + linhas * linha) + "px";
      cortado();
    };
    texto.addEventListener("input", linhasInteiras);
    /* revisor e usuária de teste (23/12): em tela baixa, a caixa presa cobria o aviso do painel e o pedido da cliente. Ao abrir
       a conversa, a última mensagem dela sobe até o topo, uma vez por conversa, para ser lida inteira antes de responder */
    requestAnimationFrame(function () {
      linhasInteiras();
      if (CX.rolada === c.id) return;
      CX.rolada = c.id;
      var ms = document.querySelectorAll(".leitor-conv .msg:not(.minha)"), m = ms[ms.length - 1], caixa = texto.closest(".compor-preso");
      var topo = document.querySelector(".topo");
      if (!m || !caixa) return;
      /* usuária de teste (23/12): rola só o que falta para o fim aparecer acima da caixa, sem nunca esconder o começo embaixo
         do topo fixo; se outra rolagem já escondeu o começo, volta até ele.
         Sobra do revisor (25/12): o topo fixo só chega ao alto da tela depois que a página rola; mede de novo e completa a subida uma vez */
      for (var vez = 0; vez < 2; vez++) {
        var acima = topo ? topo.getBoundingClientRect().bottom : 0;
        var r = m.getBoundingClientRect(), falta = r.bottom - caixa.getBoundingClientRect().top + 8, folga = r.top - acima - 8;
        var passo = Math.min(Math.max(falta, 0), folga);
        if (Math.abs(passo) < 1) break;
        window.scrollBy(0, passo);
      }
    });
  }
  var erro = erroCampo();
  /* sobra de 18/12: o texto da proposta mudado à mão fica guardado ao sair da caixa de texto, e ao levar a proposta de novo */
  var guardarTexto = function () {
    var v = texto.value.trim();
    if (c.rascunho_origem !== "proposta" || !v || v === c.rascunho_texto) return Promise.resolve();
    return api("POST", "/api/caixa/" + c.id + "/rascunho", { corpo: v }).then(function () { c.rascunho_texto = v; erro.textContent = ""; },
      function (e) { erro.textContent = e.message; throw e; });
  };
  if (c.rascunho_origem === "proposta") texto.addEventListener("change", function () { guardarTexto().catch(function () {}); });
  var enviar = botao("Enviar", { "class": "bt cheio", k: "enviar" }, function () {
    enviar.disabled = true; erro.textContent = "";
    api("POST", "/api/caixa/" + c.id + "/enviar", { corpo: texto.value }).then(function (r) {
      var nome = (c.cliente && c.cliente.pessoa) || c.de;
      /* o aviso com Desfazer diz de quem é, porque fica na tela quando ela já abriu a próxima conversa (usuária de teste) */
      /* usuária de teste (22/12): o nome no fim, depois do aviso da parte pessoal, parecia ser o que saiu; vai logo depois do Enviado */
      var corte = r.mensagem.indexOf(". ");
      avisar(corte < 0 ? r.mensagem + ": " + nome : r.mensagem.slice(0, corte) + ": " + nome + r.mensagem.slice(corte), true); CX.grupo = "precisa";
      /* 14/12 (usuária de teste, risco): a próxima conversa abria com a resposta pronta e o Enviar no mesmo lugar, e dois
         toques mandavam o e-mail errado. Agora fica a conversa enviada, com o aviso e o botão da próxima, que só abre. */
      CX.enviada = { id: c.id, nome: nome, passo: r.cumprir && c.cliente ? r.cumprir.texto : "" };
      descansarToque();
      if (ESTADO.rota !== "caixa/" + c.id) { location.hash = "#/caixa/" + c.id; return; }
      return atualizar().then(focarEnviada);
    }, function (e) { enviar.disabled = false; erro.textContent = e.message; });
  });
  var cliente = c.cliente
    ? link([icone("clientes", 18), c.cliente.nome], "#/clientes/" + c.cliente.id, { "class": "bt quieto pequeno", k: "conv-ficha" })
    : botao("Ligar ao cliente", { "class": "bt quieto pequeno", k: "ligar-cliente" }, function () { folhaLigarCliente(c); });
  var simul = DEMO || (ESTADO.inicio && ESTADO.inicio.simulado);
  var enviada = CX.enviada && CX.enviada.id === c.id && c.estado !== "precisa";
  var quietos = el("div", { "class": "quietos" }, [
    botao("Criar tarefa", { "class": "bt quieto pequeno", k: "conv-tarefa" }, function () { folhaTarefa("/api/caixa/" + c.id + "/tarefa", c.assunto); }), cliente]);
  var nota = el("p", { "class": "nota sim", text: simul ? "Simulação: o e-mail não sai do computador. Fica gravado na conversa e na ficha." : "Só envia quando você toca em Enviar." });
  return el("section", { "class": "sec leitor-conv", "aria-label": "Conversa" }, [
    el("div", { "class": "conv-cab" }, [el("h2", { "class": "conv-assunto", text: c.assunto }),
      el("div", { "class": "conv-de" }, [el("span", { "class": "conv-email", text: c.para }), chipsConversa(c)])]),
    ocultas > 0 ? botao(ocultas === 1 ? "Ver a mensagem anterior" : "Ver as " + ocultas + " mensagens anteriores", { "class": "bt quieto pequeno", k: "conv-anteriores" }, function () { CX.todas = c.id; pintar(); }) : null,
    el("div", { "class": "msgs" }, c.mensagens.slice(ocultas).map(function (m) {
      return el("article", { "class": "msg" + (m.minha ? " minha" : "") }, [el("div", { "class": "quem" }, [el("span", { "class": "av", "aria-hidden": "true", text: iniciaisConv(m.nome) }), el("b", { text: m.nome }), el("span", { text: m.quando_rotulo })]),
        /* tarefa 19 (revisor, 22/12): a parte pessoal do cliente não fica no painel; ela sabe onde ler tudo. Usuária de teste (23/12):
           as mesmas palavras da marca, em letra de texto, separada do que a cliente escreveu e antes do texto, onde a caixa da
           resposta do celular não cobre */
        m.parte_pessoal ? el("p", { "class": "nota msg-pessoal", k: "msg-pessoal", text: "Aviso do painel: o trecho pessoal descartado não aparece aqui. O e-mail inteiro está no seu Gmail." }) : null,
        el("div", { "class": "corpo", text: m.corpo })]);
    })),
    c.nao_chamar && !enviada ? el("p", { "class": "nota", k: "conv-sem-resposta", text: "Pediu para não ser chamado: sem resposta por aqui." })
      : enviada ? conversaEnviada(c, proxima, celular) : el("div", { "class": "compor" + (celular ? " compor-preso" : "") }, [
      el("h2", { "class": celular ? "so-leitor" : null }, el("label", { "for": "resposta", text: "Resposta" })),
      /* a origem da sugestão sem cortar: no computador, com a base em seguida (quebra a linha se precisar);
         no celular, só a origem e a hora, e a base vai para baixo, junto do aviso, para a resposta e o Enviar seguirem à vista */
      c.sugestao ? el("p", { "class": "origem" + (celular ? "" : " com-fontes") }, [icone("sugestao", 16), el("span", null, ["Sugestão do ", el("b", { text: c.sugestao.origem }), ", às " + c.sugestao.hora + (celular ? "." : ", com base em: " + semQuebra(c.sugestao.fontes.join(", ")) + ".")]), verInteiro])
        : (c.rascunho_texto ? el("p", { "class": "origem quebra" /* sobra de 19/12: em 320 px a frase cortava com reticências */ }, [icone("sugestao", 16), el("span", { k: "conv-rascunho", text: c.rascunho_origem === "proposta" ? (c.rascunho_mao ? "Rascunho da proposta. Sua frase ficou de fora: ponha de volta se quiser." : "Rascunho da proposta. Confira e toque em Enviar.") : "Rascunho do pós-reunião." }), verInteiro]) : null),
      c.falou_hoje && (c.sugestao || c.rascunho_texto) ? el("p", { "class": "falou-hoje", k: "conv-falou", text: "Você já fez contato hoje (" + c.falou_hoje + "). Confira se o texto ainda vale." + (/^reunião/.test(c.falou_hoje) ? "" : avisoDias) })
        : avisoDias ? el("p", { "class": "falou-hoje", k: "conv-dia", text: avisoDias.trim() }) : null,
      /* revisor (19/12): o Enviar mandaria o texto antigo calado */
      c.proposta_mudou ? el("p", { "class": "falou-hoje", k: "conv-prop-mudou", role: "status" }, ["A proposta mudou depois de vir para cá. ",
        link("Leve de novo", "#/proposta/" + c.cliente.id, { k: "conv-prop-levar", on: { click: function (ev) {
          ev.preventDefault(); guardarTexto().then(function () { location.hash = "#/proposta/" + c.cliente.id; }, function () {});
        } } }), " para trocar este texto."]) : null,
      /* usuária de teste (19/12): ela caçava a frase dela no e-mail antigo; volta só o que ela escreveu, num toque */
      c.rascunho_mao ? el("div", { "class": "conv-mao", k: "conv-mao", role: "status" }, [
        el("p", { "class": "falou-hoje", text: "A proposta nova trocou o texto. Você tinha escrito:" }),
        el("p", { "class": "pt-texto", k: "conv-mao-texto", text: c.rascunho_mao }),
        botao("Pôr de volta no texto", { "class": "bt contorno pequeno", k: "conv-mao-por" }, function () {
          var v = texto.value, i = v.indexOf("\n");  /* logo depois do "Oi", como parágrafo próprio */
          texto.value = i < 0 ? v + "\n\n" + c.rascunho_mao : v.slice(0, i) + "\n\n" + c.rascunho_mao + v.slice(i);
          guardarTexto().then(atualizar, function () {});
        })]) : null,
      c.rascunho_anterior ? el("details", { "class": "dobra conv-anterior", k: "conv-anterior" }, [
        el("summary", { text: c.rascunho_mao ? "Ver o texto antigo inteiro" : "Ver o texto que você tinha mudado" }),
        c.rascunho_mao ? null : el("p", { "class": "nota", text: "A proposta nova trocou o texto. O seu ficou aqui para copiar o que quiser." }),
        el("p", { "class": "pt-texto", k: "conv-anterior-texto", text: c.rascunho_anterior })]) : null,
      texto, erro,
      el("div", { "class": "compor-acoes" + (c.pede_orcamento ? " com-proposta" : "") }, [enviar, montarProposta(c), celular ? null : quietos]),
      celular ? null : nota
    ]),
    /* no celular, a resposta fica presa acima da barra de abas (sempre à vista, em qualquer altura de tela);
       Criar tarefa, a ficha e o aviso de simulação vêm logo abaixo, no fim da conversa */
    enviada || c.nao_chamar ? (celular ? el("div", { "class": "compor-depois" }, [quietos]) : el("div", { "class": "compor-acoes" }, [quietos]))
      : celular ? el("div", { "class": "compor-depois" }, [quietos, c.sugestao ? fontesSugestao(c) : null, nota]) : null
  ]);
}
/* decisão do Vini (18/12, 14h29): o cliente pediu orçamento, a proposta começa daqui. Sem cliente ligado, primeiro liga */
function montarProposta(c) {
  if (!c.pede_orcamento) return null;
  return c.cliente ? link([icone("nota", 18), "Montar proposta"], "#/proposta/" + c.cliente.id, { "class": "bt contorno", k: "conv-proposta" })
    : botao([icone("nota", 18), "Montar proposta"], { "class": "bt contorno", k: "conv-proposta" }, function () {
      folhaLigarCliente(c, "Montar proposta: de qual cliente?", function (x) { location.hash = "#/proposta/" + x.id; });
    });
}
function fontesSugestao(c) {
  return el("p", { "class": "nota fontes-sug", text: "A sugestão teve como base: " + semQuebra(c.sugestao.fontes.join(", ")) + "." });
}
/* "e-mail" não quebra no hífen (troca pelo hífen que não quebra linha) */
function semQuebra(t) { return String(t).replace(/-/g, "\u2011"); }
function iniciaisConv(nome) {
  var p = String(nome || "?").replace(/[^A-Za-zÀ-ÿ ]/g, " ").trim().split(/\s+/);
  return ((p[0] || "?").charAt(0) + (p.length > 1 ? p[p.length - 1].charAt(0) : "")).toUpperCase();
}
function folhaLigarCliente(c, titulo, depois) {
  var q = el("input", { type: "search", id: "ligar-q", placeholder: "Nome ou loja", autocomplete: "off" });
  var res = el("ul", { "class": "lista" });
  function buscar() {
    api("GET", "/api/clientes" + qs({ q: q.value })).then(function (r) {
      limpar(res);
      /* usuária de teste (19/12): a busca vazia não dizia nada */
      if (!r.clientes.length) res.appendChild(el("li", { "class": "nota", k: "ligar-vazio", text: "Nenhum cliente com esse nome." + (depois ? " Quem ainda não é cliente entra pelo Bling; até lá, responda por aqui." : "") }));
      r.clientes.slice(0, 8).forEach(function (x) {
        res.appendChild(el("li", null, el("button", { type: "button", "class": "lin", on: { click: function () {
          fecharFolha(); agir("POST", "/api/caixa/" + c.id + "/ligar", { contato_id: x.id }, depois ? function () { depois(x); } : null);
        } } }, [el("div", { "class": "tx" }, [el("div", { "class": "nome", text: x.nome }), el("div", { "class": "b", text: x.pessoa })])])));
      });
    });
  }
  q.addEventListener("input", buscar);
  abrirFolha(titulo || "Ligar ao cliente", [el("p", { "class": "nota", text: "De: " + (c.para || c.de) }), campo("Buscar cliente", q, "ligar-q"), res]);
  buscar();
}
function folhaTarefa(caminho, sugestao, aviso) {
  var titulo = el("input", { type: "text", id: "tarefa-t", maxlength: "140", value: sugestao ? "Responder: " + sugestao : "", k: "tarefa-t" });
  var vence = el("input", { type: "date", id: "tarefa-d", value: dataMais(ESTADO.inicio.data, 1), k: "tarefa-d" });
  var erro = erroCampo();
  var salvar = botao("Salvar tarefa", { "class": "bt cheio", k: "tarefa-salvar" }, function () { enviarFolha(salvar, erro, "POST", caminho, { titulo: titulo.value, vence: vence.value }); });
  abrirFolha("Criar tarefa", [aviso ? el("p", { "class": "nota", k: "tarefa-aviso", text: aviso }) : null, campo("O que fazer", titulo), campo("Para quando", vence), erro, salvar]);
}
TELAS.caixa = function (args) {
  var id = args[0] ? parseInt(args[0], 10) : null;
  var largo = window.matchMedia("(min-width:900px)").matches;
  if (CX.enviada && CX.enviada.id !== id) CX.enviada = null;
  return api("GET", "/api/caixa").then(function (lista) {
    /* no computador, sem conversa escolhida, a primeira do grupo já vem aberta com a resposta pronta */
    if (!id && largo) {
      var g = lista.grupos.filter(function (x) { return x.chave === CX.grupo; })[0] || lista.grupos[0];
      if (g.conversas.length) id = g.conversas[0].id;
    }
    return Promise.all([lista, id ? api("GET", "/api/caixa/" + id) : null]);
  }).then(function (r) {
    /* o passo pode ter mudado na ficha depois da resposta: só pergunta do que ainda vale (revisor, 17/12) */
    var cv = r[1], env = CX.enviada;
    if (!(cv && cv.cliente && env && env.passo)) return r;
    return api("GET", "/api/clientes/" + cv.cliente.id).then(function (f) { if (f.proximo_passo !== env.passo) env.passo = ""; return r; });
  }).then(function (r) {
    var lista = r[0], conv = r[1];
    var enviada = conv && CX.enviada && CX.enviada.id === conv.id;
    if (conv && largo && !enviada) CX.grupo = conv.estado || CX.grupo;
    var n = lista.grupos[0].conversas.length;
    var proxima = conv ? lista.grupos[0].conversas.filter(function (x) { return x.id !== conv.id; })[0] || null : null;
    if (conv && !largo) {
      /* usuária de teste (idade 3, e de novo em 28/12): no celular, ao abrir a conversa a página sobe até a mensagem e o assunto
         sumia atrás do topo. O assunto mora no topo fixo, sempre à vista; o título da conversa fica para o leitor de tela */
      /* revisor (28/12): o "Espera há..." também sumia atrás do topo; os selos da conversa vão junto do assunto */
      return [topo(conv.de, el("div", { "class": "conv-topo" }, [
          el("p", { "class": "sub-topo conv-assunto-topo", k: "conv-assunto-topo", "aria-hidden": "true", text: conv.assunto }), chipsConversa(conv)]),
        { href: "#/caixa", rot: "Caixa" }), el("main", null, telaConversa(conv, proxima))];
    }
    /* o número já está na aba Responder e no menu: o topo diz o que a aba não diz, há quanto tempo espera a mais antiga */
    var antiga = lista.grupos[0].conversas.reduce(function (m, x) { return x.espera_real && (!m || x.espera_real.minutos > m.minutos) ? x.espera_real : m; }, null);
    var cab = topo("Caixa de entrada", el("p", { "class": "sub-topo", text: !n ? "Nada esperando resposta" : antiga ? "A mais antiga " + antiga.rotulo.charAt(0).toLowerCase() + antiga.rotulo.slice(1) : "Responda pela ordem da lista" }));
    if (!largo) return [cab, el("main", null, listaCaixa(lista, null))];
    return [cab, el("main", null, el("div", { "class": "dois-paineis caixa-email" }, [
      el("div", { "class": "lado-lista" }, listaCaixa(lista, conv ? conv.id : null)),
      conv ? telaConversa(conv, proxima) : el("div", { "class": "papel vazio", role: "status" }, [el("b", { text: "Nenhuma conversa aqui" }), "Escolha outro grupo à esquerda."])
    ]))];
  });
};

/* ===================================================================== AGENDA */
var AG = { modo: "dia", inicio: null, agora: null };
/* "Acabou há 55 min, com Marta Lins": só para hoje, a partir da hora da tela */
function acabouHa(e) {
  if (!AG.agora || !e.hoje) return null;
  var m = min(AG.agora) - min(e.fim);
  if (m < 0) return null;
  var t = m < 60 ? m + " min" : Math.floor(m / 60) + " h" + (m % 60 ? " " + (m % 60) + " min" : "");
  return "Acabou há " + t + (e.cliente ? ", com " + e.cliente.pessoa : "");
}
function semanaDe(d) { var x = new Date(d + "T12:00:00"); var dow = (x.getDay() + 6) % 7; return dataMais(d, -dow); }
function linhaEvento(e) {
  var bloco = e.tipo === "bloco";
  /* 09/12 16h (revisor): cada compromisso aparece uma vez só na tela; o selo vai na linha do título */
  var marca = e.registrar ? selo("aviso", "Sem registro") : e.agora ? selo("neutro", "Agora") : (e.prox ? selo("neutro", "Próximo") : null);
  var meta = (e.registrar && acabouHa(e)) || (bloco ? "Tempo reservado" + (e.cliente ? ", " + e.cliente.nome : "") : ([e.cliente ? e.cliente.pessoa : null, e.local].filter(Boolean).join(", ") || "Sem local"));
  var abre = el("button", { type: "button", "class": "abre-ev", k: "ev:" + e.id, on: { click: function () { folhaEvento(e); } } }, [
    el("span", { "class": "tx" }, [el("span", { "class": "t" }, [bloco ? el("span", { "class": "ic-fixo" }, icone("tarefa", 16)) : null, marca, e.titulo]),
      el("span", { "class": "m", text: meta })]), icone("seta", 18)]);
  return el("li", { "class": "ev" + (e.cliente ? " cliente" : "") + (bloco ? " bloco" : "") + (e.passado ? " passado" : "") + (e.registrar ? " falta-reg" : "") + (e.prox ? " prox" : ""), k: "li-ev:" + e.id }, [
    el("div", { "class": "h" }, [e.inicio, el("small", { text: e.fim })]),
    el("div", { "class": "cx" }, el("div", { "class": "corpo-ev" }, [abre,
      e.registrar ? link("Registrar reunião", "#/reunioes/" + e.id, { "class": "bt cheio pequeno reg", k: "registrar:" + e.id }) : null,
      e.registrado ? selo("ok", "Reunião registrada") : null,
      e.convite === "rascunho" ? selo("sim", "Convite não enviado") : null,
      e.prox && e.cliente && !bloco && !e.registrar ? link("Preparar a reunião", "#/reunioes/" + e.id, { "class": "bt quieto pequeno reg", k: "ag-prox-preparar" }) : null]))
  ]);
}
function folhaEvento(e) {
  var data = el("input", { type: "date", id: "ev-data", value: e.data, k: "ev-data" });
  var ini = el("input", { type: "time", id: "ev-ini", value: e.inicio, step: "300", k: "ev-ini" });
  var fim = el("input", { type: "time", id: "ev-fim", value: e.fim, step: "300", k: "ev-fim" });
  var erro = erroCampo();
  var seletores = seletoresCliente(e.cliente ? e.cliente.id : "", e.negocio ? e.negocio.id : "");
  var salvar = botao("Salvar", { "class": "bt cheio", k: "ev-salvar" }, function () {
    enviarFolha(salvar, erro, "POST", "/api/agenda/" + e.id, { data: data.value, inicio: ini.value, fim: fim.value, contato_id: seletores.cliente.value || null, negocio_id: seletores.negocio.value || null });
  });
  abrirFolha(e.titulo, [
    e.passado ? el("p", { "class": "nota", text: "Já passou." }) : null,
    e.registrar ? link("Registrar reunião", "#/reunioes/" + e.id, { "class": "bt cheio", on: { click: fecharFolha } }) : null,
    e.cliente && !e.registrar && e.tipo !== "bloco" ? link(e.passado ? "Abrir a reunião" : "Preparar a reunião", "#/reunioes/" + e.id, { "class": "ligacao", k: "ev-reuniao", on: { click: fecharFolha } }) : null,
    e.cliente ? link("Abrir ficha de " + e.cliente.nome, "#/clientes/" + e.cliente.id, { "class": "ligacao", on: { click: fecharFolha } }) : null,
    el("h3", { "class": "sec-t", text: "Remarcar" }),
    campo("Dia", data), el("div", { "class": "grade-2" }, [campo("Início", ini), campo("Fim", fim)]),
    seletores.no, erro, salvar,
    el("p", { "class": "nota sim", text: notaSimulacao("agenda") })
  ]);
}
function notaSimulacao(tipo) {
  if (DEMO || (ESTADO.inicio && ESTADO.inicio.simulado)) return "Simulação: nada vai para o Google Agenda. Só grava quando você toca em Salvar.";
  return "Só grava quando você toca em Salvar.";
}
/* cliente e negócio para ligar a um evento: listas carregadas do registro */
function seletoresCliente(cid, nid) {
  var cliente = el("select", { id: "sel-cliente", k: "sel-cliente" }, el("option", { value: "", text: "Sem cliente" }));
  var negocio = el("select", { id: "sel-negocio", k: "sel-negocio" }, el("option", { value: "", text: "Sem negócio" }));
  function negocios() {
    limpar(negocio).appendChild(el("option", { value: "", text: "Sem negócio" }));
    if (!cliente.value) return;
    api("GET", "/api/clientes/" + cliente.value).then(function (f) {
      f.negocios.forEach(function (n) { negocio.appendChild(el("option", { value: n.id, text: n.titulo + ", " + n.etapa, selected: String(n.id) === String(nid) ? true : null })); });
    });
  }
  api("GET", "/api/clientes").then(function (r) {
    r.clientes.forEach(function (x) { cliente.appendChild(el("option", { value: x.id, text: x.nome + (x.nome !== x.pessoa ? " (" + x.pessoa + ")" : ""), selected: String(x.id) === String(cid) ? true : null })); });
    negocios();
  });
  cliente.addEventListener("change", function () { nid = ""; negocios(); });
  return { cliente: cliente, negocio: negocio, no: el("div", { "class": "grade-2" }, [campo("Cliente", cliente), campo("Negócio", negocio)]) };
}
function folhaNovoEvento(dia) {
  var titulo = el("input", { type: "text", id: "nv-titulo", maxlength: "120", k: "nv-titulo" });
  var data = el("input", { type: "date", id: "nv-data", value: dia, k: "nv-data" });
  var ini = el("input", { type: "time", id: "nv-ini", value: "10:00", step: "300", k: "nv-ini" });
  var fim = el("input", { type: "time", id: "nv-fim", value: "10:30", step: "300", k: "nv-fim" });
  var local = el("input", { type: "text", id: "nv-local", maxlength: "120", k: "nv-local" });
  var sel = seletoresCliente("", "");
  var erro = erroCampo();
  var salvar = botao("Salvar", { "class": "bt cheio", k: "nv-salvar" }, function () {
    enviarFolha(salvar, erro, "POST", "/api/agenda", { titulo: titulo.value, data: data.value, inicio: ini.value, fim: fim.value, local: local.value, contato_id: sel.cliente.value || null, negocio_id: sel.negocio.value || null }, null, { "título": titulo, local: local });
  });
  abrirFolha("Novo evento", [campo("Título", titulo), campo("Dia", data), el("div", { "class": "grade-2" }, [campo("Início", ini), campo("Fim", fim)]), campo("Local", local), sel.no, erro, salvar,
    el("p", { "class": "nota sim", text: notaSimulacao("agenda") })]);
}
/* Agenda com cara de agenda (tarefa 14, 09/12 11h). Uma lista só, na ordem da hora: no celular é a lista do dia;
   no computador o CSS a coloca numa linha do tempo por hora (cada evento na altura da sua hora).
   O compromisso de agora (ou o próximo) ganha o selo "Agora" ou "Próximo" e um cartão em destaque. */
function ordenarEventos(evs) { return evs.slice().sort(function (a, b) { return a.inicio < b.inicio ? -1 : a.inicio > b.inicio ? 1 : (a.fim < b.fim ? -1 : 1); }); }
function marcarProximo(d) {
  if (!d.hoje) return null;
  var px = d.eventos.filter(function (e) { return e.agora; })[0] || d.eventos.filter(function (e) { return !e.passado; })[0] || null;
  if (px) px.prox = true;
  return px;
}
/* linha do tempo do dia: posição e colunas calculadas aqui; o CSS só desenha no computador.
   09/12 16h (vendedora, 11h17): horas sem compromisso viram uma faixa baixa "Livre", para o dia caber sem rolar.
   Hora com compromisso, ou com o Agora, mantém 1,6 px por minuto. */
var AG_PX = 1.6, AG_LIVRE = 36;
function linhaDoTempo(d, agora) {
  var evs = d.eventos, ini0 = 8 * 60, fim0 = 18 * 60, ag = agora ? min(agora) : -1;
  var vis = evs.map(function (e) {
    var a = min(e.inicio);
    return { e: e, a: a, b: Math.max(min(e.fim), a + 1) }; /* duração real: é ela que dá a altura e os cruzamentos */
  });
  vis.forEach(function (v) { ini0 = Math.min(ini0, Math.floor(v.a / 60) * 60); fim0 = Math.max(fim0, Math.ceil(v.b / 60) * 60); });
  /* trechos: hora cheia (com evento ou Agora) ou faixa livre (horas vazias seguidas) */
  var trechos = [];
  for (var h = ini0; h < fim0; h += 60) {
    var cheia = vis.some(function (v) { return v.a < h + 60 && v.b > h; }) || (d.hoje && ag >= h && ag < h + 60);
    var ult = trechos[trechos.length - 1];
    if (!cheia && ult && ult.livre) ult.b = h + 60;
    else trechos.push({ a: h, b: h + 60, livre: !cheia });
  }
  var y = 0;
  trechos.forEach(function (t) { t.y = y; t.px = t.livre ? AG_LIVRE : (t.b - t.a) * AG_PX; y += t.px; });
  function yDe(m) {
    for (var i = 0; i < trechos.length; i++) { var t = trechos[i]; if (m <= t.b || i === trechos.length - 1) return t.y + (Math.min(Math.max(m, t.a), t.b) - t.a) * t.px / (t.b - t.a); }
    return y;
  }
  /* colunas para eventos que se cruzam: cada grupo que se encosta divide a largura */
  var grupo = [], fimGrupo = -1, cols = [];
  function fechar() { grupo.forEach(function (v) { v.n = cols.length; }); grupo = []; cols = []; }
  vis.forEach(function (v) {
    if (v.a >= fimGrupo) fechar();
    var c = 0; while (c < cols.length && cols[c] > v.a) c++;
    cols[c] = v.b; v.c = c; grupo.push(v); fimGrupo = Math.max(fimGrupo, v.b);
  });
  fechar();
  var lista = el("ol", { "class": "dia-ag ag-linha", "aria-label": "Compromissos de " + d.rotulo + ", em ordem de hora" }, vis.map(function (v) {
    var li = linhaEvento(v.e);
    li.style.setProperty("--y", String(yDe(v.a))); li.style.setProperty("--alt", String(yDe(v.b) - yDe(v.a)));
    li.style.setProperty("--col", String(v.c)); li.style.setProperty("--cols", String(v.n));
    return li;
  }));
  var horas = [], reguas = [];
  trechos.forEach(function (t, i) {
    var s = el("span", { text: hh(t.a) }); s.style.setProperty("--y", String(t.y)); horas.push(s);
    var r = el("div", { "class": "ag-regua" + (t.livre ? " livre" : ""), "data-h": hh(t.a) }, t.livre ? el("span", { text: "Livre das " + hh(t.a) + " às " + hh(t.b) }) : null);
    r.style.setProperty("--y", String(t.y)); r.style.setProperty("--alt", String(t.px)); reguas.push(r);
    if (i === trechos.length - 1) { var f = el("span", { text: hh(t.b) }); f.style.setProperty("--y", String(y)); horas.push(f); }
  });
  var marca = null;
  if (d.hoje && agora && ag >= ini0 && ag <= fim0) {
    marca = el("div", { "class": "ag-agora", "aria-hidden": "true" }, el("span", { text: "Agora " + agora }));
    marca.style.setProperty("--y", String(yDe(ag)));
  }
  var caixa = el("div", { "class": "ag-tempo" }, [el("div", { "class": "ag-horas", "aria-hidden": "true" }, horas),
    el("div", { "class": "ag-reguas", "aria-hidden": "true" }, reguas), lista, marca]);
  caixa.style.setProperty("--h", String(y));
  return caixa;
}
TELAS.agenda = function () {
  var hoje = ESTADO.inicio.data;
  if (!AG.inicio) AG.inicio = hoje;
  var semana = AG.modo === "semana";
  var inicio = semana ? semanaDe(AG.inicio) : AG.inicio;
  return api("GET", "/api/agenda" + qs({ inicio: inicio, dias: semana ? 5 : 1 })).then(function (r) {
    var passo = semana ? 7 : 1;
    var nav = el("div", { "class": "nav-dias" }, [
      el("div", { "class": "segs", role: "group", "aria-label": "Ver" }, [["dia", "Dia"], ["semana", "Semana"]].map(function (m) {
        return el("button", { type: "button", "class": "seg", "aria-pressed": AG.modo === m[0] ? "true" : "false", k: "ag-" + m[0], on: { click: function () { AG.modo = m[0]; pintar(); } } }, m[1]);
      })),
      el("button", { type: "button", "class": "icb", "aria-label": semana ? "Semana anterior" : "Dia anterior", k: "ag-ant", on: { click: function () { AG.inicio = dataMais(AG.inicio, -passo); pintar(); } } }, icone("voltar")),
      el("button", { type: "button", "class": "icb", "aria-label": semana ? "Próxima semana" : "Próximo dia", k: "ag-prox", on: { click: function () { AG.inicio = dataMais(AG.inicio, passo); pintar(); } } }, icone("seta")),
      AG.inicio !== hoje ? el("button", { type: "button", "class": "bt pequeno", k: "ag-hoje", on: { click: function () { AG.inicio = hoje; pintar(); } } }, "Hoje") : null
    ]);
    AG.agora = r.agora || null;
    var dias = r.dias.map(function (d) {
      d.eventos = ordenarEventos(d.eventos);
      d.eventos.forEach(function (e) { e.hoje = !!d.hoje; });
      marcarProximo(d);
      var corpo = !d.eventos.length ? el("p", { "class": "nota", text: "Nada marcado" })
        : semana ? el("ol", { "class": "dia-ag" }, d.eventos.map(linhaEvento)) : linhaDoTempo(d, r.agora);
      return el("section", { "class": "dia-ag", "aria-label": d.rotulo }, [
        el("h2", null, [d.rotulo, d.hoje ? selo("neutro", "Hoje") : null]), corpo
      ]);
    });
    var cab = topo("Agenda", el("div", { "class": "fila" }, [el("p", { "class": "sub-topo", text: semana ? "Semana de " + rotuloDia(inicio) : rotuloDia(inicio) })]));
    var nr = ESTADO.contadores.agenda || 0;
    return [cab, el("main", null, [
      el("div", { "class": "fila" }, [nav, botao("Novo evento", { "class": "bt cheio pequeno", k: "novo-evento" }, function () { folhaNovoEvento(semana ? hoje : AG.inicio); }),
        link([icone("reuniao", 18), "Reuniões", nr ? el("span", { "class": "q-reu", text: nr + " para registrar" }) : null], "#/reunioes", { "class": "bt quieto pequeno", k: "ag-reunioes" })]),
      semana ? el("div", { "class": "semana" }, dias)
        : el("div", { "class": "ag-dia" }, el("div", { "class": "sec" }, dias))
    ])];
  });
};
