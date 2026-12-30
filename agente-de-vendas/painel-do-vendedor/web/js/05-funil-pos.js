/* ===================================================================== FUNIL */
var FN = { funil: "lojistas", dados: null };
var NOME_FUNIL = { lojistas: "Lojistas", consumidor: "Consumidor" };
function moverNegocio(n, etapa) { return agir("POST", "/api/negocios/" + n.id + "/etapa", { etapa: etapa }); }
function folhaMoverNegocio(n, atual) {
  abrirFolha("Mover: " + n.titulo, [el("p", { "class": "nota", text: (n.cliente ? n.cliente.nome + ". " : "") + "Agora em " + atual + "." }),
    el("div", { "class": "opcoes" }, FN.dados.etapas.map(function (e) {
      return opcao(e.nome, e.nome === atual ? "agora" : "", function () { fecharFolha(); if (e.nome !== atual) moverNegocio(n, e.nome); },
        { "aria-current": e.nome === atual ? "true" : null, k: "etapa-" + e.nome });
    }))]);
}
function cartaoNegocio(n, etapa) {
  var alca = el("button", { type: "button", "class": "alca", "aria-label": "Mover " + n.titulo + (n.cliente ? ", " + n.cliente.nome : "") + ". Arraste ou toque para escolher a etapa", k: "alca:" + n.id,
    on: { click: function () { if (!ARR.moveu) folhaMoverNegocio(n, etapa); } } }, icone("alca", 20));
  armarArrasto(alca, n, etapa);
  return el("li", { "class": "card" + (n.parado ? " parado" : ""), "data-negocio": n.id }, [
    el("a", { "class": "abre", href: n.cliente ? "#/clientes/" + n.cliente.id : "#/funil", k: "neg:" + n.id }, [
      el("b", { text: n.titulo }), n.cliente ? el("span", { "class": "cl", text: n.cliente.nome }) : null,
      el("span", { "class": "vl", text: n.valor_rotulo }),
      n.parado ? el("span", { "class": "pa" }, [icone("alerta", 14), "Sem movimento há " + plural(n.dias_na_etapa, "dia", "dias")])
        /* usuária de teste (25/12): "Nesta etapa há 0 dias" no dia em que entrou */
        : el("span", { "class": "di", k: "neg-dias:" + n.id, text: n.dias_na_etapa > 0 ? "Nesta etapa há " + plural(n.dias_na_etapa, "dia", "dias") : "Nesta etapa desde hoje" }),
      n.proximo ? el("span", { "class": "px" }, [icone("tarefa", 14), el("span", null, [el("span", { "class": "so-leitor", text: "Próximo passo: " }), n.proximo])]) : null]),
    el("div", { "class": "lado" }, [alca]),
    /* decisão do Vini (18/12, 14h29): no negócio em conversa, a proposta sai daqui, já com o cliente escolhido */
    n.proposta && n.cliente ? el("a", { "class": "bt contorno pequeno card-prop", href: "#/proposta/" + n.cliente.id, k: "neg-prop:" + n.id,
      "aria-label": "Enviar proposta para " + n.cliente.nome }, [icone("nota", 16), "Enviar proposta"]) : null
  ]);
}
var FORA_DO_ABERTO = ["Ativo", "Comprou", "Encerrado"];
TELAS.funil = function () {
  return api("GET", "/api/funil" + qs({ funil: FN.funil })).then(function (r) {
    FN.dados = r;
    var parados = 0;
    r.etapas.forEach(function (e) { e.negocios.forEach(function (n) { if (n.parado) parados++; }); });
    var cols = el("div", { "class": "funil", role: "list", "aria-label": "Etapas do funil" }, r.etapas.map(function (e) {
      return el("section", { "class": "coluna", role: "listitem", "data-etapa": e.nome, "aria-label": e.nome + ", " + plural(e.quantidade, "negócio", "negócios") + ", " + e.valor_rotulo }, [
        el("div", { "class": "col-cab" }, [el("h2", { text: e.nome }), e.quantidade ? el("div", { "class": "v", text: plural(e.quantidade, "negócio", "negócios") + ", " + e.valor_rotulo }) : null]),
        el("ul", { "class": "cards" }, e.negocios.length ? e.negocios.map(function (n) { return cartaoNegocio(n, e.nome); }) : el("li", { "class": "nota", text: "Nenhum negócio" }))
      ]);
    }));
    /* 10/12 18h (vendedora): o em aberto não soma Ativo, Comprou e Encerrado; a tela diz isso */
    var cab = topo("Funil", el("p", { "class": "sub-topo", text: "Em aberto: " + r.aberto_rotulo + (parados ? ". " + plural(parados, "negócio sem movimento", "negócios sem movimento") : "") }));
    var fora = FORA_DO_ABERTO.filter(function (n) { return r.etapas.some(function (e) { return e.nome === n; }); });
    var notaAberto = fora.length ? el("p", { "class": "nota", k: "funil-aberto-nota", text: "O em aberto não soma " + nomesComE(fora) + ": ali o negócio já terminou." }) : null;
    return [cab, el("main", null, [
      el("div", { "class": "funil-topo" }, [el("div", { "class": "segs", role: "group", "aria-label": "Funil" }, r.funis.map(function (f) {
        return el("button", { type: "button", "class": "seg", "aria-pressed": f === r.funil ? "true" : "false", k: "funil-" + f, on: { click: function () { FN.funil = f; pintar(); } } }, NOME_FUNIL[f] || f);
      })),
      el("p", { "class": "nota", text: "Arraste pela alça ou toque nela para mudar de etapa." })]),
      notaAberto,
      cols
    ])];
  });
};
/* arrastar entre colunas, com ponteiro (mouse e toque). Sem arrastar, o toque na alça abre a lista de etapas. */
var ARR = { moveu: false };
function armarArrasto(alca, n, etapa) {
  alca.addEventListener("pointerdown", function (ev) {
    if (ev.button !== 0) return;
    ARR = { n: n, etapa: etapa, x: ev.clientX, y: ev.clientY, moveu: false, id: ev.pointerId, alca: alca, alvo: null, fant: null };
    alca.setPointerCapture(ev.pointerId);
  });
  alca.addEventListener("pointermove", function (ev) {
    if (!ARR.n || ARR.id !== ev.pointerId) return;
    if (!ARR.moveu && Math.abs(ev.clientX - ARR.x) + Math.abs(ev.clientY - ARR.y) < 8) return;
    if (!ARR.moveu) {
      ARR.moveu = true; document.body.classList.add("arrasto");
      alca.closest(".card").classList.add("arrastando");
      ARR.fant = el("div", { "class": "fantasma", "aria-hidden": "true" }, [n.titulo, el("small", { text: "Solte na etapa" })]);
      document.body.appendChild(ARR.fant);
    }
    ARR.fant.style.transform = "translate(" + (ev.clientX + 12) + "px," + (ev.clientY + 12) + "px)";
    var sob = document.elementFromPoint(ev.clientX, ev.clientY), col = sob && sob.closest ? sob.closest(".coluna") : null;
    document.querySelectorAll(".coluna.alvo").forEach(function (c) { c.classList.remove("alvo"); });
    ARR.alvo = col ? col.dataset.etapa : null;
    if (col) col.classList.add("alvo");
    var sm = ARR.fant.querySelector("small"); sm.textContent = ARR.alvo ? (ARR.alvo === etapa ? "Fica em " + etapa : "Vai para " + ARR.alvo) : "Solte na etapa";
    /* as etapas quebram em linhas: perto da borda de cima ou de baixo, a página rola */
    if (ev.clientY > window.innerHeight - 40) window.scrollBy(0, 12); else if (ev.clientY < 40) window.scrollBy(0, -12);
  });
  function fim(ev) {
    if (!ARR.n || ARR.id !== ev.pointerId) return;
    var a = ARR;
    document.body.classList.remove("arrasto");
    if (a.fant) a.fant.remove();
    document.querySelectorAll(".coluna.alvo").forEach(function (c) { c.classList.remove("alvo"); });
    var card = alca.closest(".card"); if (card) card.classList.remove("arrastando");
    ARR = { moveu: a.moveu };
    setTimeout(function () { ARR.moveu = false; }, 0);
    if (a.moveu && ev.type === "pointerup" && a.alvo && a.alvo !== a.etapa) moverNegocio(a.n, a.alvo);
  }
  alca.addEventListener("pointerup", fim);
  alca.addEventListener("pointercancel", fim);
}

/* ===================================================================== PÓS-REUNIÃO
   A sugestão aparece como um cartão de revisão: cada campo em texto, legível de relance. Tocar no campo abre a
   edição ali mesmo. "Confirmar tudo" é a ação dominante; confirmar um campo só fica dentro da edição dele.
   Nada é gravado sem o toque em Confirmar. */
var NOME_CAMPO = { resumo: "Resumo", quer: "O que o cliente quer", objecoes: "Objeções", combinados: "Combinados", etapa: "Etapa do negócio", tarefa: "Próxima tarefa", email: "E-mail de acompanhamento" };
var TIPO_COMB = [["tarefa", "Tarefa"], ["bloco", "Tarefa e tempo na agenda"], ["reuniao", "Próxima reunião"]];
var ICONE_COMB = { tarefa: "tarefa", bloco: "agenda", reuniao: "reuniao", aguardando: "relogio" };
var POS = { id: null, rasc: null, abertos: {}, origem: false, combs: null };
function irConversa(id, fala) {
  RE.volta = { id: id, href: "#/pos/" + id, rot: "Sugestão" };
  location.hash = "#/reunioes/" + id + "/leitura/" + fala;
}
function verNaConversa(id, falas, rotulo, k) {
  if (!falas || !falas.length) return null;
  return el("a", { "class": "ver-trecho", href: "#/reunioes/" + id + "/leitura/" + falas[0], k: k, "aria-label": "Ver na conversa: " + rotulo,
    on: { click: function (ev) { ev.preventDefault(); if (POS.salvar) POS.salvar(); irConversa(id, falas[0]); } } }, [icone("citar", 16), "Ver na conversa"]);
}
/* item da sugestão no cartão de revisão: a linha inteira leva ao trecho da conversa de onde veio */
function itemComTrecho(id, falas, texto, meta, ic, k) {
  var dentro = [ic ? el("span", { "class": "ic" }, icone(ic, 18)) : null,
    el("span", { "class": "tx" }, [el("span", { "class": "t", text: texto }), meta ? el("span", { "class": "m", text: meta }) : null,
      falas && falas.length ? el("span", { "class": "vc", "aria-hidden": "true" }, [icone("citar", 14), "Ver na conversa"]) : null])];
  if (!falas || !falas.length) return el("li", { "class": "rev-it" }, dentro);
  return el("li", null, el("a", { "class": "rev-it ligado", href: "#/reunioes/" + id + "/leitura/" + falas[0], k: k, "aria-label": texto + ". Ver na conversa",
    on: { click: function (ev) { ev.preventDefault(); if (POS.salvar) POS.salvar(); irConversa(id, falas[0]); } } }, dentro));
}
function metaComb(x) {
  var tipo = x.quem === "Cliente" ? "aguardando o cliente" : { tarefa: "tarefa", bloco: "tarefa e tempo na agenda", reuniao: "próxima reunião" }[x.tipo] || "tarefa";
  var ag = x.agenda && (x.tipo === "bloco" || x.tipo === "reuniao") && x.quem === "Nós" ? (x.tipo === "reuniao" ? "Reunião " : "Agenda ") + rotuloDia(x.agenda.data) + ", " + x.agenda.inicio : "";
  return [x.quem + ", " + tipo, x.tipo === "reuniao" && x.quem === "Nós" ? "" : (x.data ? "até " + dataCurta(x.data) : "sem data"), ag ? ag.charAt(0).toLowerCase() + ag.slice(1) : ""].filter(Boolean).join(", ");
}
/* "Bia e Marta", "Bia, Marta e Seu Dito" */
function nomesComE(l) { return l.length > 1 ? l.slice(0, -1).join(", ") + " e " + l[l.length - 1] : l.join(""); }
/* conferência: a análise é desta conversa? Data, quem fala e trechos colados. Se não bater, "Confirmar tudo" fica desligado. */
/* tarefa 16, item 4: o que a análise sugere para a ficha. Rodada das 4h de 11/12 (vendedora, 10/12 às 18h26: "passar para a
   ficha ainda é comigo, um por um"): cada item vem marcado, ela desmarca o que não quer e "Levar para a ficha" grava tudo
   num toque só (etapa, lado pessoal a confirmar, lembrete e o registro da reunião na linha do tempo). Depois abre a ficha. */
var FICHA_ENTROU = null;
/* rodada das 5h de 11/12 (vendedora, 04h18: "Levar para a ficha só aparece rolando"): a mesma ação fica também no pé fixo,
   ao lado de "Confirmar tudo", e usa as marcas do bloco (o lado pessoal continua desmarcado de início). */
var LEVAR_FICHA = null;
/* rodada das 10h de 11/12 (vendedora, 06h20: "a caixa do 2021 fica fora da tela quando leio o pé"): no celular o lado
   pessoal a confirmar também aparece no pé fixo, com a mesma marca do bloco (marcar num lugar marca no outro). */
var PE_PESSOAL = null;
/* rodada das 11h de 11/12 (vendedora, 10h21: "não sei se Confirmar tudo leva o pessoal junto"; "o pé ocupa 44% da tela"):
   frase mais curta, dizendo que o lado pessoal não vai no Confirmar tudo. */
/* usuária de teste (12/12, 11h: "dois Levar para a ficha e um Confirmar tudo, não sei qual tocar"): Confirmar tudo leva
   junto o que está marcado no bloco da ficha; o bloco da revisão perde o botão próprio e fica um Levar para a ficha só. */
/* usuária de teste (16/12): a frase era comprida; saiu a repetição, ficou a promessa do lado pessoal */
var PE_DIZ = "Confirmar tudo grava a revisão, com as tarefas e sem enviar nada ao cliente, e leva à ficha o marcado; o lado pessoal só se marcar. Levar para a ficha não confirma as tarefas.";
var PE_DIZ_SO = "Confirmar tudo grava a revisão inteira, com as tarefas e sem enviar nada ao cliente.";
/* sobra de 17/12: com um campo já gravado, o botão diz Confirmar o resto e a frase acima dele diz o mesmo */
function peDiz(frase, resto) { return resto ? frase.replace(/^Confirmar tudo grava a revisão( inteira)?/, "Confirmar o resto grava o que falta da revisão") : frase; }
/* usuária de teste (12/12, 11h): marcou o lado pessoal, tocou Confirmar tudo e as caixas voltaram desmarcadas.
   As marcas desta reunião ficam guardadas enquanto a página está aberta, para a tela seguinte mostrar o que ela marcou. */
var MARCAS_POS = {};
/* o que está marcado no bloco da ficha, no formato de /api/pos/N/ficha, para o Confirmar tudo levar junto */
var MARCAS_FICHA = null;
function blocoFicha(f, id, cliente, gravados, comBotao) {
  LEVAR_FICHA = null; PE_PESSOAL = null; MARCAS_FICHA = null;
  if (!f) return null;
  var levada = gravados.indexOf("ficha") >= 0, marcas = [], noPe = [], pareados = [], resumoPe = null;
  function contarPe() {
    if (!resumoPe) return;
    var n = pareados.filter(function (x) { return x.checked; }).length;
    resumoPe.textContent = "Lado pessoal: " + n + " de " + pareados.length + " marcado" + (pareados.length > 1 ? "s" : "") + ". Só vai se marcar.";
  }
  function caixa(nome, i, texto, k) {
    /* decisão do orquestrador (11/12, 4h, privacidade e voz da vendedora): o lado pessoal vem desmarcado; ela marca o que quer */
    var guardada = (MARCAS_POS[id] || {})[k];
    var liga = !levada && (guardada != null ? guardada : nome !== "pessoal");
    var guardar = function () { (MARCAS_POS[id] = MARCAS_POS[id] || {})[k] = c.checked; };
    var c = el("input", { type: "checkbox", checked: liga ? true : null, disabled: levada ? true : null, k: k, "aria-label": "Levar para a ficha: " + texto });
    c.checked = liga;
    marcas.push({ nome: nome, i: i, c: c });
    if (nome === "pessoal" && !levada) {
      var m = el("input", { type: "checkbox", k: "pe-" + k, "aria-label": "Levar para a ficha: " + texto });
      m.checked = liga;
      m.addEventListener("change", function () { c.checked = m.checked; guardar(); contarPe(); });
      c.addEventListener("change", function () { m.checked = c.checked; guardar(); contarPe(); });
      pareados.push(m);
      noPe.push(el("label", { "class": "pe-marca" }, [m, el("span", { text: texto })]));
    }
    if (nome !== "pessoal") c.addEventListener("change", guardar);
    return el("li", null, el("label", { "class": "ficha-marca" }, [c, el("span", { text: texto })]));
  }
  function grupo(rot, nome, itens, k) {
    return itens.length ? el("div", { "class": "ficha-grupo", k: k }, [el("b", { text: rot }),
      el("ul", null, itens.map(function (t, i) { return caixa(nome, i, t, k + ":" + i); }))]) : null;
  }
  var erro = erroCampo();
  var bt = null;
  function marcadas() {
    var corpo = { etapa: false, dados: [], pessoal: [], lembretes: [] };
    marcas.forEach(function (m) { if (!m.c.checked) return; if (m.nome === "etapa") corpo.etapa = true; else corpo[m.nome].push(m.i); });
    return corpo;
  }
  function levar(b) {
    var corpo = marcadas();
    erro.textContent = ""; if (bt) bt.disabled = true; if (b) b.disabled = true;
    api("POST", "/api/pos/" + id + "/ficha", corpo).then(function (x) {
      FICHA_ENTROU = { cid: x.cliente_id, itens: x.entrou };
      avisar(x.mensagem, x.desfazer);
      location.hash = "#/clientes/" + x.cliente_id;
    }, function (e) { erro.textContent = e.message; if (bt) bt.disabled = false; if (b) b.disabled = false; });
  }
  if (!levada) {
    if (comBotao) {
      bt = botao("Levar para a ficha", { "class": "bt cheio", k: "pos-levar-ficha" }, function () { levar(null); });
    }
    LEVAR_FICHA = levar;
    MARCAS_FICHA = marcadas;
  }
  var sec = el("section", { "class": "papel ficha-sugere", "aria-label": "Para conferir na ficha", k: "pos-ficha-sugere" }, [
    el("h2", { "class": "rot", text: "Para conferir na ficha do cliente" }),
    el("p", { "class": "nota", k: "pos-ficha-nota", text: levada ? "Já levado para a ficha." : comBotao ? "Marque o que vai para a ficha. O lado pessoal só entra se você marcar."
      : "Marque o que vai para a ficha. Vai junto no " + ((gravados || []).length ? "Confirmar o resto" : "Confirmar tudo") + "; o lado pessoal só entra se você marcar." }),
    f.etapa ? grupo("Etapa", "etapa", ["Está em " + f.etapa.atual + ". A conversa sugere " + f.etapa.sugerida + "."], "ficha-etapa") : null,
    f.tarefa_antiga ? el("div", { "class": "ficha-grupo", k: "ficha-tarefa-antiga" }, [
      el("b", { text: (f.tarefa_antiga.outras || []).length ? "Tarefas que já estavam abertas" : "Tarefa que já estava aberta" }),
      el("ul", null, [f.tarefa_antiga].concat(f.tarefa_antiga.outras || []).map(function (t) { return el("li", { text: t.titulo + ". " + t.nota }); }))]) : null,
    grupo("Dado novo para a ficha", "dados", f.dados || [], "ficha-dados"),
    grupo("Lado pessoal: marque o que guardar", "pessoal", f.pessoal, "ficha-pessoal"),
    grupo("Lembrete (não é tarefa)", "lembretes", f.lembretes, "ficha-lembretes"),
    erro,
    bt,
    levada && cliente ? link("Ver na ficha", "#/clientes/" + cliente.id, { "class": "bt quieto", k: "pos-ver-ficha" }) : null]);
  /* as caixas do pé nascem junto com as do bloco (acima) */
  /* rodada das 11h de 11/12 (vendedora, 10h21: o pé ocupava 44% da tela em 390 px): as caixas ficam numa linha que abre e fecha */
  if (noPe.length) {
    resumoPe = el("summary", { k: "pos-pe-pessoal-abre" });
    PE_PESSOAL = el("details", { "class": "pe-pessoal", k: "pos-pe-pessoal" }, [resumoPe, el("div", { "class": "pe-marcas" }, noPe)]);
    contarPe();
  }
  return sec;
}
function blocoConferencia(id, k, origemTexto) {
  if (!k) return null;
  /* revisor (28/12): sem horário não dá para dizer que não bate nem que nada aparece; só que não dá para conferir */
  var soSemHora = k.sem_hora && k.motivos.length === 1;
  var falt = k.bate ? null : el("div", { "class": "conf-motivos", role: "alert" }, [el("b", null, [icone("alerta", 18), soSemHora ? "Não dá para conferir com a conversa colada" : "A análise não bate com a conversa colada"]),
    el("ul", null, k.motivos.map(function (m) { return el("li", { text: m }); })),
    soSemHora ? null : el("p", { "class": "nota", text: "Confira na conversa. Você ainda pode corrigir e confirmar campo por campo." })]);
  return el("section", { "class": "papel conferir" + (k.bate ? "" : " nao-bate"), "aria-label": "Conferir com a conversa", k: "pos-conferir" }, [
    k.exemplo ? el("p", { "class": "conf-exemplo", k: "pos-exemplo" }, [icone("sugestao", 18), el("span", null, [el("b", { text: "Análise de exemplo. " }),
      origemTexto === "colado" ? "Nesta demonstração o assistente não lê o texto colado: a análise é de exemplo, preparada para a conversa de teste. Confira antes de gravar."
        : "Nesta demonstração o assistente não lê a conversa: esta análise foi preparada para a conversa de teste. Confira antes de gravar."])]) : null,
    falt,
    el("dl", { "class": "conf-dados" }, [
      el("dt", { text: "Data" }), el("dd", { k: "conf-data", text: k.data_reuniao + ". " + (k.data_conversa ? "Na conversa: " + k.data_conversa +
        (k.motivos.some(function (m) { return m.indexOf("A conversa colada é de") === 0; }) ? ", não bate" : "") : "A conversa não diz a data") }),
      el("dt", { text: "Falam" }), el("dd", { k: "conf-falam", text: k.falantes.length ? nomesComE(k.falantes) : "Sem nomes na conversa" }),
      el("dt", { text: "Trechos" }), el("dd", { k: "conf-trechos-n", text: k.sem_hora ? "A conversa não tem horários para apontar os trechos" : k.itens ? k.achados + " de " + k.itens + " itens aparecem na conversa" : "Sem itens para conferir" })]),
    k.trechos.length ? el("ul", { "class": "conf-trechos" }, k.trechos.map(function (x, i) {
      return el("li", null, el("a", { href: "#/reunioes/" + id + "/leitura/" + x.fala, k: "conf-trecho-" + i,
        on: { click: function (ev) { ev.preventDefault(); if (POS.salvar) POS.salvar(); irConversa(id, x.fala); } } }, [
        el("span", { "class": "m", text: x.rotulo + ": " + x.texto }),
        el("q", { text: (x.falante ? x.falante + ": " : "") + x.trecho })]));
    })) : null,
    (k.nao_achei || []).length ? el("ul", { "class": "conf-trechos conf-sem-prova", k: "conf-sem-prova" }, k.nao_achei.map(function (x) {
      return el("li", null, [el("span", { "class": "m", text: x.rotulo + ": " + x.texto }), k.sem_hora ? null : el("span", { "class": "nota", text: "Não achei na conversa." })]);  /* revisor (28/12): sem horário, a linha Trechos já diz, uma vez */
    })) : null]);
}
/* descoberta de 16/12, defeito 6: o próximo passo que a conversa não tratou continua na ficha; um toque troca pela tarefa nova */
/* campo a campo: a mesma frase do servidor (frase_criado), com o que todos os toques criaram */
function somarCriado(id, antes, agora) {
  if (!antes) return Object.assign({ id: id }, agora);
  var t = { id: id, tarefas: antes.tarefas + agora.tarefas, eventos: antes.eventos + agora.eventos, cobrancas: antes.cobrancas.concat(agora.cobrancas), proxima: agora.proxima || antes.proxima };
  var dias = t.cobrancas.slice().sort().filter(function (d, i, l) { return l.indexOf(d) === i; }).map(function (d) { return +d.slice(8) + "/" + d.slice(5, 7); });
  t.frase = [t.tarefas ? plural(t.tarefas, "tarefa", "tarefas") : "", t.eventos ? plural(t.eventos, "evento na agenda", "eventos na agenda") : "",
    dias.length ? plural(t.cobrancas.length, "cobrança", "cobranças") + " em " + dias.join(", ") : ""].filter(Boolean).join(", ");
  return t;
}
var PASSO_POS = null, CRIADO_POS = null, DESFAZ_POS = null, PESSOAL_POS = null;
/* usuária de teste (23/12): a frase diz de qual campo a parte pessoal saiu, e não fica miúda */
function frasePessoalPos(campos) {
  var c = (campos || []).map(function (x) { return "\u201c" + x + "\u201d"; });
  var onde = c.length > 1 ? " de " + c.slice(0, -1).join(", ") + " e " + c[c.length - 1] : c.length ? " de " + c[0] : " do texto";
  return "Uma parte pessoal saiu" + onde + ": o painel não guarda dado sensível. Confira se o que é de negócio ficou.";
}
/* usuária de teste (23/12): corrigiu o combinado e o aviso vermelho da parte pessoal continuou; ao escrever, ele sai */
document.addEventListener("input", function () {
  var e = document.querySelector(".pos-main .erro-campo");
  if (e && /^Tire a parte pessoal/.test(e.textContent)) e.textContent = "";
});  /* o que a confirmação criou, para a tela Reunião registrada não mudar de frase a cada toque */
function perguntaPasso(id, passoAgora) {
  /* revisor (17/12): só enquanto o passo da ficha ainda é aquele; o que ela escreveu depois não se apaga */
  var p = PASSO_POS && PASSO_POS.id === id && PASSO_POS.texto === passoAgora ? PASSO_POS : null;
  return p ? el("section", { "class": "papel passo-pos", k: "pos-passo", "aria-label": "O próximo passo de antes da reunião" }, [
    el("p", null, ["O próximo passo da ficha continua: ", el("b", { text: p.texto + "." })]),
    p.fica ? null : el("p", { text: "A reunião resolveu isso?" }),
    p.fica ? null : el("div", { "class": "fila" }, [
      botao("Resolveu", { "class": "bt contorno", k: "pos-passo-sim" }, function () {
        PASSO_POS = null;
        agir("POST", "/api/clientes/" + p.cid + "/proximo", { feito: true, de: p.texto, proximo_passo: p.depois.passo, proximo_data: p.depois.data }).catch(function () { atualizar(); });
      }),
      botao("Ainda não", { "class": "bt quieto", k: "pos-passo-nao" }, function () { p.fica = true; atualizar(); })])]) : null;
}
TELAS.pos = function (args) {
  PESSOAL_RECUSA_NA_TELA = false;  /* tela redesenhada: a recusa de antes não está mais nela */
  var id = parseInt(args[0], 10);
  if (POS.id !== id) POS = { id: id, rasc: null, abertos: {}, origem: false, combs: null };
  return api("GET", "/api/pos/" + id).then(function (r) {
    var s = r.sugestao, livre = r.proposta_livre;
    var c = s ? s.conteudo : { resumo: "", quer: "", objecoes: "", combinados: [], etapa: r.negocio ? r.negocio.etapa : "", tarefa: { titulo: "", data: "" }, email: { assunto: "", corpo: "" } };
    var orig = { quer: c.quer || "", objecoes: c.objecoes || "" };
    if (POS.rasc) c = Object.assign({}, c, POS.rasc); /* o que já foi editado nesta tela não se perde */
    if (!POS.combs) POS.combs = (c.combinados && c.combinados.length ? c.combinados : (s ? [] : [{ quem: "Nós", tipo: "tarefa", texto: "", data: "" }])).map(function (x) { return Object.assign({}, x); });
    var gravados = s ? s.gravados : [];
    var ctl = {};
    function area(k, v, linhas) { ctl[k] = el("textarea", { id: "pos-" + k, rows: String(linhas || 3), k: "pos-" + k, value: v || "" }); return ctl[k]; }
    /* combinados: uma linha estruturada e editável por combinado */
    var combs = el("div", { id: "pos-combinados", "class": "combs-ed" });
    function semData(x) { return String(x.texto || "").trim() && !x.data && !(x.tipo === "reuniao" && x.quem === "Nós"); }
    function desenharCombs() {
      limpar(combs);
      POS.combs.forEach(function (x, i) {
        if (!x.agenda && (x.tipo === "bloco" || x.tipo === "reuniao")) x.agenda = { data: x.data || livre.data, inicio: livre.inicio, fim: hh(min(livre.inicio) + (x.tipo === "reuniao" ? 30 : 45)) };
        var n = i + 1;
        var t = el("input", { type: "text", value: x.texto, maxlength: "200", id: "comb-t-" + i, k: "comb-t-" + i, on: { input: function () { x.texto = t.value; } } });
        var quem = el("div", { "class": "segs", role: "group", "aria-label": "Quem faz, combinado " + n }, ["Nós", "Cliente"].map(function (q) {
          return el("button", { type: "button", "class": "seg", "aria-pressed": x.quem === q ? "true" : "false", k: "comb-quem-" + i + "-" + q,
            on: { click: function () { x.quem = q; if (q === "Cliente") x.tipo = "aguardando"; else if (x.tipo === "aguardando") x.tipo = "tarefa"; desenharCombs(); var b = combs.querySelector("[data-k='comb-quem-" + i + "-" + q + "']"); if (b) b.focus(); } } }, q);
        }));
        var tipo = x.quem === "Nós" ? el("select", { id: "comb-tipo-" + i, k: "comb-tipo-" + i, on: { change: function () { x.tipo = tipo.value; desenharCombs(); var b = document.getElementById("comb-tipo-" + i); if (b) b.focus(); } } },
          TIPO_COMB.map(function (o) { return el("option", { value: o[0], text: o[1], selected: x.tipo === o[0] ? true : null }); })) : null;
        var data = el("input", { type: "date", value: x.data || "", id: "comb-d-" + i, k: "comb-d-" + i, on: { change: function () { x.data = data.value; if (x.tipo === "reuniao" && x.agenda) x.agenda.data = data.value; var pg = combs.querySelector("[data-k='comb-pergunta-" + i + "']"); if (pg) pg.hidden = !!data.value; } } });
        var agenda = null;
        if (x.quem === "Nós" && (x.tipo === "bloco" || x.tipo === "reuniao")) {
          var dur = min(x.agenda.fim) - min(x.agenda.inicio);
          var ad = el("input", { type: "date", value: x.agenda.data, id: "comb-ad-" + i, k: "comb-ad-" + i, on: { change: function () { x.agenda.data = ad.value; if (x.tipo === "reuniao") { x.data = ad.value; data.value = ad.value; } } } });
          var ai = el("input", { type: "time", value: x.agenda.inicio, step: "300", id: "comb-ai-" + i, k: "comb-ai-" + i, on: { change: function () { x.agenda.inicio = ai.value; x.agenda.fim = hh(min(ai.value) + (dur > 0 ? dur : 30)); af.value = x.agenda.fim; } } });
          var af = el("input", { type: "time", value: x.agenda.fim, step: "300", id: "comb-af-" + i, k: "comb-af-" + i, on: { change: function () { x.agenda.fim = af.value; } } });
          agenda = el("div", { "class": "comb-agenda" }, [
            el("p", { "class": "nota", text: x.tipo === "bloco" ? "Tempo na agenda: primeiro horário livre antes do prazo. Mude se quiser." : "Reunião com o cliente. O convite só sai quando você tocar em Enviar." }),
            el("div", { "class": "grade-3" }, [campo(x.tipo === "bloco" ? "Dia na agenda" : "Dia", ad), campo("Início", ai), campo("Fim", af)])]);
        }
        combs.appendChild(el("fieldset", { "class": "comb-ed", "data-i": i }, [
          el("legend", { "class": "rot", text: "Combinado " + n }),
          campo("O quê", t),
          avisoPessoal(t, PESSOAL_TIRE),
          el("div", { "class": "comb-linha" }, [quem, tipo ? el("label", { "class": "so-leitor", "for": "comb-tipo-" + i, text: "Tipo do combinado " + n }) : null, tipo]),
          x.tipo === "reuniao" && x.quem === "Nós" ? null : campo("Até quando", data),
          /* sessão das 13h30 de 11/12 (gabarito da Boa Mesa): combinado vago, sem data, vira pergunta à vendedora */
          semData(x) ? el("p", { "class": "nota comb-pergunta", k: "comb-pergunta-" + i, text: x.pergunta || "A conversa não diz quando. Escolha a data." }) : null,
          agenda,
          el("div", { "class": "fila" }, [verNaConversa(id, x.falas, x.texto, "comb-ver-" + i),
            botao("Tirar este", { "class": "bt quieto pequeno", k: "comb-tirar-" + i }, function () { POS.combs.splice(i, 1); desenharCombs(); })])
        ]));
      });
      combs.appendChild(botao("Acrescentar combinado", { "class": "bt quieto pequeno", k: "comb-mais" }, function () {
        POS.combs.push({ quem: "Nós", tipo: "tarefa", texto: "", data: dataMais(ESTADO.inicio.data, 1) }); desenharCombs();
        var f = document.getElementById("comb-t-" + (POS.combs.length - 1)); if (f) f.focus();
      }));
    }
    desenharCombs();
    var etapa = el("select", { id: "pos-etapa", k: "pos-etapa" }, r.etapas.map(function (e) { return el("option", { value: e, text: e + (r.negocio && e === r.negocio.etapa ? " (atual)" : ""), selected: e === c.etapa ? true : null }); }));
    var tarefaT = el("input", { type: "text", id: "pos-tarefa", value: (c.tarefa || {}).titulo || "", maxlength: "140", k: "pos-tarefa" });
    var tarefaD = el("input", { type: "date", value: (c.tarefa || {}).data || "", "aria-label": "Data da próxima tarefa", k: "pos-tarefa-d" });
    var emailA = el("input", { type: "text", id: "pos-email", value: (c.email || {}).assunto || "", "aria-label": "Assunto", k: "pos-email-a", maxlength: "160" });
    var emailC = el("textarea", { rows: "7", value: (c.email || {}).corpo || "", "aria-label": "Texto do e-mail", k: "pos-email-c" });
    var erro = erroCampo();
    function combinadosValidos() {
      return POS.combs.filter(function (x) { return String(x.texto || "").trim(); }).map(function (x) {
        var o = { quem: x.quem, tipo: x.quem === "Cliente" ? "aguardando" : x.tipo, texto: x.texto, data: x.data || "" };
        if (x.quem === "Nós" && (x.tipo === "bloco" || x.tipo === "reuniao") && x.agenda) o.agenda = { data: x.agenda.data, inicio: x.agenda.inicio, fim: x.agenda.fim };
        if (o.tipo === "reuniao" && o.agenda) o.data = o.agenda.data;
        return o;
      });
    }
    function valores() {
      return { resumo: ctl.resumo.value, quer: ctl.quer.value, objecoes: ctl.objecoes.value, combinados: combinadosValidos(),
        etapa: etapa.value, tarefa: { titulo: tarefaT.value, data: tarefaD.value, falas: (c.tarefa || {}).falas }, email: { assunto: emailA.value, corpo: emailC.value } };
    }
    POS.salvar = function () { var v = valores(); delete v.combinados; POS.rasc = v; };
    function emailVazio(v) { return !String(v.email.assunto || "").trim() && !String(v.email.corpo || "").trim(); }
    function confirmar(quais, tudo) {
      erro.textContent = "";
      var v = valores();
      POS.salvar();
      if (quais.indexOf("combinados") >= 0 && !v.combinados.length) quais = quais.filter(function (q) { return q !== "combinados"; });
      /* sessão das 13h30 de 11/12 (vendedora, 11h21: "o e-mail vem em branco e Confirmar tudo nunca passa"): e-mail
         todo em branco é e-mail que ela não quer mandar (a Simone prefere WhatsApp); Confirmar tudo segue sem ele. */
      if (quais.length > 1 && emailVazio(v)) quais = quais.filter(function (q) { return q !== "email"; });
      if (!r.negocio) quais = quais.filter(function (q) { return q !== "etapa"; });
      var pend = quais.filter(function (q) { return gravados.indexOf(q) < 0; });
      quais.forEach(function (q) { delete POS.abertos[q]; });
      var corpo = { campos: v, quais: pend, encerrar: quais.length > 1 || !!tudo };  /* revisor (13/12): Confirmar o resto com um campo só também encerra e leva a ficha */
      if (corpo.encerrar && marcasFicha) corpo.ficha = marcasFicha();  /* Confirmar tudo leva junto o marcado no bloco da ficha */
      api("POST", "/api/pos/" + id + "/confirmar", corpo).then(function (x) {
        /* confirmando campo a campo, a tela contava só o que o último toque criou (usuária de teste, 17/12) */
        var antes = CRIADO_POS && CRIADO_POS.id === id ? CRIADO_POS : null;
        /* sobra de 17/12: desfazer só o último campo apagava da tela o que os toques de antes criaram; o Desfazer volta um passo */
        DESFAZ_POS = { caminho: "/api/pos/" + id + "/confirmar", criado: CRIADO_POS, passo: PASSO_POS };
        if (x.criado && x.criado.frase) CRIADO_POS = somarCriado(id, antes, x.criado);
        if (pend.indexOf("tarefa") >= 0) PASSO_POS = x.cumprir && r.cliente ? { id: id, cid: r.cliente.id, texto: x.cumprir.texto, depois: x.cumprir.depois } : null;
        /* usuária de teste (23/12): na tela Reunião registrada o aviso sumia, e o resumo saía cortado calado; depois, a frase não dizia o campo */
        if (x.pessoal) PESSOAL_POS = { id: id, campos: (PESSOAL_POS && PESSOAL_POS.id === id ? PESSOAL_POS.campos : []).concat((x.pessoal_campos || []).filter(function (c) { return !PESSOAL_POS || PESSOAL_POS.id !== id || PESSOAL_POS.campos.indexOf(c) < 0; })) };
        if (x.ficha_entrou && x.ficha_entrou.length && r.cliente) FICHA_ENTROU = { cid: r.cliente.id, itens: x.ficha_entrou };  /* Ver ficha mostra o que entrou */
        avisar(x.mensagem, x.desfazer);
        /* usuária de teste (16/12): o Falta levar para a ficha está no alto, e a tela ficava embaixo */
        return atualizar().then(function () { if (document.querySelector(".feito-tela")) window.scrollTo(0, 0); });
      }, function (e) {
        erro.textContent = e.message;
        /* revisor (25/12): com a recusa vermelha, o aviso junto do campo repetia a mesma coisa; fica um recado só.
           Ao digitar de novo, a recusa sai e o aviso volta se ainda houver parte pessoal */
        PESSOAL_RECUSA_NA_TELA = /^Tire a parte pessoal/.test(e.message || "");  /* revisor (25/12): outro erro no lugar da recusa solta os avisos */
        /* com outro erro, cada aviso confere de novo e volta se o texto ainda tiver parte pessoal (revisor, 25/12) */
        Array.prototype.forEach.call(document.querySelectorAll(".pos-main .aviso-pessoal"), function (n) {
          if (PESSOAL_RECUSA_NA_TELA) { n.hidden = true; n.textContent = ""; } else if (n.conferir) n.conferir();
        });
        /* usuária de teste (23/12): no celular o combinado recusado ficava fora da vista. O número conta só os preenchidos
           (revisor): a linha certa fica marcada e recebe o foco */
        var m = /^Tire a parte pessoal do combinado (\d+)/.exec(e.message || ""), alvo = null;
        if (m) {
          var cheios = POS.combs.map(function (x, i) { return String(x.texto || "").trim() ? i : -1; }).filter(function (i) { return i >= 0; });
          alvo = document.getElementById("comb-t-" + cheios[+m[1] - 1]);
        }
        if (alvo) { alvo.setAttribute("aria-invalid", "true"); alvo.focus(); alvo.scrollIntoView({ block: "center" });
          alvo.addEventListener("input", function () { alvo.removeAttribute("aria-invalid"); }, { once: true }); }
        else { var b = document.querySelector("[data-k=pos-tudo]"); if (b) b.focus(); } });
    }
    /* o texto que aparece no cartão de revisão, a partir do que está nos campos agora */
    function previa(k, v) {
      if (k === "combinados") return v.combinados.length ? plural(v.combinados.length, "combinado", "combinados") : "";
      if (k === "etapa") { var at = r.negocio ? r.negocio.etapa : ""; return (r.negocio ? r.negocio.titulo + ": " : "") + (v.etapa === at ? "fica em " + at : at + " para " + v.etapa); }
      if (k === "tarefa") return v.tarefa.titulo ? v.tarefa.titulo + (v.tarefa.data ? ", até " + dataCurta(v.tarefa.data) : "") : "";
      if (k === "email") return v.email.assunto || v.email.corpo ? [v.email.assunto, v.email.corpo.split("\n").filter(function (l) { return l.trim(); }).slice(0, 2).join("\n")].filter(Boolean).join("\n") : "";
      return v[k] || "";
    }
    /* usuária de teste (30/12): depois de gravar, o campo dizia só "5 combinados" e a data que ela mudou sumia.
       Gravado, cada combinado aparece com o prazo, só para ler (sem link nem botão) */
    function combinadosGravados() {
      var l = POS.combs.filter(function (x) { return String(x.texto || "").trim(); });
      return l.length ? el("ul", { "class": "rev-itens" }, l.map(function (x, i) {
        return itemComTrecho(id, null, x.texto, metaComb(x), ICONE_COMB[x.quem === "Cliente" ? "aguardando" : x.tipo] || "tarefa", "grav-comb-" + i);
      })) : null;
    }
    /* itens com trecho de origem, mostrados abaixo do campo (fora do botão que abre a edição) */
    function trechos(k, v) {
      if (k === "combinados") {
        var l = POS.combs.filter(function (x) { return String(x.texto || "").trim(); });
        return l.length ? el("ul", { "class": "rev-itens" }, l.map(function (x, i) {
          return itemComTrecho(id, x.falas, x.texto, metaComb(x), ICONE_COMB[x.quem === "Cliente" ? "aguardando" : x.tipo] || "tarefa", "ver-comb-" + i);
        })) : null;
      }
      if ((k === "quer" || k === "objecoes") && Array.isArray(c[k + "_itens"]) && v[k] === orig[k]) {
        var its = c[k + "_itens"].filter(function (x) { return x.falas && x.falas.length; });
        return its.length ? el("ul", { "class": "rev-itens" }, c[k + "_itens"].map(function (x, i) {
          return itemComTrecho(id, x.falas, x.texto, "", null, "ver-" + k + "-" + i);
        })) : null;
      }
      if (k === "tarefa" && v.tarefa.falas && v.tarefa.falas.length && v.tarefa.titulo) {
        return el("ul", { "class": "rev-itens so-link" }, el("li", null, verNaConversa(id, v.tarefa.falas, v.tarefa.titulo, "ver-tarefa")));
      }
      return null;
    }
    var controles = {
      resumo: function () { return [el("label", { "for": "pos-resumo", "class": "so-leitor", text: NOME_CAMPO.resumo }), area("resumo", c.resumo, 6), avisoPessoal(ctl.resumo, PESSOAL_SAI)]; },
      quer: function () { return [el("label", { "for": "pos-quer", "class": "so-leitor", text: NOME_CAMPO.quer }), area("quer", c.quer, 3), avisoPessoal(ctl.quer, PESSOAL_SAI)]; },
      objecoes: function () { return [el("label", { "for": "pos-objecoes", "class": "so-leitor", text: NOME_CAMPO.objecoes }), area("objecoes", c.objecoes, 3), avisoPessoal(ctl.objecoes, PESSOAL_SAI)]; },
      combinados: function () { return combs; },
      etapa: function () { return [el("label", { "for": "pos-etapa", "class": "so-leitor", text: NOME_CAMPO.etapa }), etapa]; },
      tarefa: function () { return [el("label", { "for": "pos-tarefa", "class": "so-leitor", text: NOME_CAMPO.tarefa }), tarefaT, avisoPessoal(tarefaT, PESSOAL_TIRE), tarefaD]; },
      email: function () { return r.nao_chamar ? [] : [emailA, emailC, el("p", { "class": "nota", text: "Confirmar guarda como rascunho na caixa de entrada. Só envia quando você tocar em Enviar." })]; }
    };
    /* revisor (29/12): "mudado" compara com o que a tela abriu, para valer também para Tirar este, Nós ou Cliente e
       Acrescentar combinado, e para sumir quando ela volta ao texto de antes */
    function mudouCampo(k) { return JSON.stringify(valores()[k]) !== JSON.stringify(JSON.parse(POS.inicial)[k]); }
    var semSugestao = !s, mostrarDepois = [], abrirCampo = {};
    /* o rascunho promete prazos da análise: não sai se ela não bate; e quem pediu para não ser chamado não recebe e-mail */
    var emailDesligado = r.nao_chamar ? "pediu para não ser chamado." : s && r.conferencia && !r.conferencia.bate ? r.conferencia.motivos[0] : "";
    function linhaRevisao(k) {
      if (k === "etapa" && !r.negocio) return null;
      var feito = gravados.indexOf(k) >= 0;
      var aberto = !feito && (semSugestao || !!POS.abertos[k]);
      var val = el("span", { "class": "rev-val" });
      var lista = el("div", { "class": "rev-lista" });
      /* usuária de teste (26/12): fechado depois de mudar, o campo diz que a mudança ficou e ainda falta confirmar */
      var mudou = el("span", { "class": "rev-mudou", hidden: true }, selo("aviso", "Mudado, falta confirmar"));
      var nota = k === "email" && !feito ? el("span", { "class": "nota", text: r.nao_chamar ? "Desligado: pediu para não ser chamado." : emailDesligado ? "Desligado: a análise não bate com a conversa." : "Vai como rascunho. Só envia quando você tocar em Enviar." }) : null;
      function mostrar() {
        var v = valores(), t = previa(k, v), tr = feito ? (k === "combinados" ? combinadosGravados() : null) : trechos(k, v);
        val.textContent = t || "Vazio. Toque para escrever.";
        val.classList.toggle("vazio-campo", !t);
        val.hidden = !!(tr && k !== "combinados" && k !== "tarefa");
        mudou.hidden = feito || !edita.hidden || !mudouCampo(k);
        junta(limpar(lista), tr);
      }
      var edita = el("div", { "class": "rev-edita", id: "edita-" + k, hidden: aberto ? null : true }, [
        controles[k](),
        el("div", { "class": "fila" }, [
          /* usuária de teste (25/12): "Pronto" ao lado de "Confirmar só este" parecia confirmar; (26/12) "Fechar sem gravar" soava
             como jogar fora. Fechar guarda o que ela escreveu aqui, e a confirmação fica para depois */
          semSugestao ? null : botao("Confirmar depois", { "class": "bt quieto pequeno", k: "pronto-" + k }, function () { alternar(false); }),
          /* usuária de teste (30/12): em Combinados, "Confirmar só este" parecia gravar só o combinado mexido e gravava todos; (revisor) texto curto que cabe numa linha em 360 px */
          r.nao_chamar && k === "email" ? null : botao(k === "combinados" ? "Confirmar todos" : "Confirmar só este", { "class": "bt cheio pequeno", k: "conf-" + k, "aria-label": k === "combinados" ? "Confirmar todos os combinados" : "Confirmar " + NOME_CAMPO[k],
            disabled: emailDesligado && k === "email" ? true : null, "aria-describedby": emailDesligado && k === "email" ? "pos-email-motivo" : null },
            function () { if (!(emailDesligado && k === "email")) confirmar([k]); })
        ]),
        emailDesligado && k === "email" && !r.nao_chamar ? el("p", { "class": "conf-desligado", id: "pos-email-motivo", k: "pos-email-motivo",
          text: "Rascunho de e-mail desligado: " + emailDesligado }) : null
      ]);
      var li;
      function alternar(abrir) {
        POS.abertos[k] = abrir;
        li.classList.toggle("aberto", abrir);
        ver.setAttribute("aria-expanded", abrir ? "true" : "false");
        edita.hidden = !abrir; lista.hidden = abrir; if (abrir) mudou.hidden = true;
        if (abrir) { var f = edita.querySelector("textarea, input, select"); if (f) f.focus({ preventScroll: true });
          /* usuária de teste (29/12): no celular, "Confirmar depois" e "Confirmar só este" ficavam atrás do pé fixo */
          acimaDoPe(li, true);
          var torr = document.getElementById("torrada"); if (torr && !torr.hidden) subirTorrada(); }
        else { POS.salvar(); mostrar(); ver.focus(); }
      }
      abrirCampo[k] = function () { if (edita.hidden) alternar(true); };
      var rot = el("span", { "class": "rev-rot" }, [NOME_CAMPO[k], feito ? selo("ok", "Gravado") : mudou]);
      var ver = feito
        ? el("div", { "class": "rev-ver" }, [rot, val])
        : el("button", { type: "button", "class": "rev-ver", k: "ver-" + k, "aria-expanded": aberto ? "true" : "false", "aria-controls": "edita-" + k,
            on: { click: function () { alternar(edita.hidden); } } }, [rot, val,
              /* usuária de teste (23/12): fechado, o campo não parecia editável; a palavra Editar diz que dá para mudar */
              el("span", { "class": "rev-editar", "aria-hidden": "true", text: k === "email" && emailDesligado ? "Ver" : "Editar" }), nota]);  /* revisor (24/12): e-mail desligado não se edita */
      lista.hidden = aberto;
      li = el("li", { "class": "rev" + (feito ? " gravado" : "") + (aberto ? " aberto" : ""), "data-campo": k }, [ver, feito && k !== "combinados" ? null : lista, feito ? null : edita]);
      mostrarDepois.push(mostrar);
      return li;
    }
    var naoBate = !!(s && r.conferencia && !r.conferencia.bate);
    var todos = r.campos.filter(function (k) { return gravados.indexOf(k) < 0 && !(k === "etapa" && !r.negocio) && !(k === "email" && r.nao_chamar); });
    var cab = topo("Registrar reunião", el("p", { "class": "sub-topo", text: r.evento.titulo + ", " + r.evento.data_rotulo + ", " + r.evento.inicio }), { href: "#/reunioes/" + id, rot: "Reunião" });
    if (r.evento.registrado) {
      var frase = CRIADO_POS && CRIADO_POS.id === id ? CRIADO_POS.frase : "";
      POS = { id: null, rasc: null, abertos: {}, origem: false, combs: null };
      var rascunho = gravados.indexOf("email") >= 0 ? r.rascunho_id : null;
      var levadoDito = trechoFixoDoAviso("Levado para a ficha", id);
      avisoJaNaTela("Reunião registrada", ultimaFoiReuniao(id));  /* no celular ele cobria o Abrir rascunho (usuária de teste, 17/12) */
      var convite = r.criados.filter(function (k) { return k.tipo === "reuniao" && k.agenda && k.agenda.convite === "rascunho"; })[0];
      /* sessão das 04h de 12/12 (usuária de teste: "depois do Confirmar tudo achei que tinha acabado; o bloco fica lá embaixo"):
         o que falta levar para a ficha é dito logo abaixo do "Reunião registrada", com o botão de levar em destaque. */
      var fichaFalta = gravados.indexOf("ficha") < 0 ? blocoFicha(r.ficha, id, r.cliente, gravados, true) : null;
      var mk = fichaFalta ? MARCAS_FICHA() : null, nadaMarcado = !!mk && !mk.etapa && !mk.dados.length && !mk.lembretes.length && !mk.pessoal.length;
      var falta = fichaFalta ? [r.ficha.etapa ? "a etapa sugerida" : "", r.ficha.dados.length ? plural(r.ficha.dados.length, "dado novo", "dados novos") : "",
        r.ficha.lembretes.length ? plural(r.ficha.lembretes.length, "lembrete", "lembretes") : "",
        nadaMarcado && r.ficha.pessoal.length ? r.ficha.pessoal.length + " do lado pessoal" : ""].filter(Boolean) : [];
      /* quando falta levar algo, o bloco empurrava o Ver ficha duas telas para baixo no celular: ele sobe (revisor, 14/12) */
      var verFicha = r.cliente ? link("Ver ficha", "#/clientes/" + r.cliente.id, { "class": "bt quieto", k: "pos-ficha" }) : null;
      /* com a pergunta do próximo passo acima dos atalhos, o Ver ficha também sobe */
      var pergunta = perguntaPasso(id, r.proximo_passo), noAlto = fichaFalta || pergunta;
      /* revisor (12/12, 04h49): o bloco vem logo abaixo do aviso, com um botão só de levar; atalhos e tarefas criadas depois */
      /* usuária de teste (17/12): "já desmarquei tudo e tenho que dizer de novo". Nada marcado: a tela só confirma, e o bloco fica dobrado */
      if (nadaMarcado) fichaFalta = el("details", { "class": "dobra levar-depois" }, [el("summary", { k: "pos-levar-depois" }, "Levar algo para a ficha"), fichaFalta]);
      return [cab, el("main", { "class": "pos-main" }, [el("div", { "class": "feito-tela", role: "status" }, [el("span", { "class": "marca-ok", "aria-hidden": "true" }, icone("check", 22)),
        el("b", { text: "Reunião registrada" }), el("span", { "class": "nota", text: (frase ? "Criado: " + frase + "." : "O registro está na ficha do cliente.") + (rascunho ? " O e-mail ficou guardado, sem enviar." : "") }),
        PESSOAL_POS && PESSOAL_POS.id === id ? el("p", { "class": "pos-pessoal", k: "pos-pessoal" }, [icone("alerta", 18), el("span", { text: frasePessoalPos(PESSOAL_POS.campos) })]) : null,
        fichaFalta ? el("p", { "class": "falta-ficha", k: "pos-falta-ficha" }, [el("b", { text: nadaMarcado ? "Na ficha ficou só o registro da reunião" : "Falta levar para a ficha" }),
          el("span", { text: (falta.length ? (falta.length > 1 ? falta.slice(0, -1).join(", ") + " e " + falta[falta.length - 1] : falta[0]).replace(/^./, function (c) { return nadaMarcado ? "Ficaram de fora: " + c : c.toUpperCase(); }) + ". " : "")
            + (nadaMarcado ? "" : "Confira logo abaixo o que vai.") }),
          /* usuária de teste (17/12): o Não levar ficava duas telas para baixo */
          nadaMarcado ? null : botao("Não levar", { "class": "bt contorno pequeno", k: "pos-nao-levar" }, function () { agir("POST", "/api/pos/" + id + "/ficha", { dispensar: true }); })]) : null,
        noAlto ? verFicha : null]),
        pergunta,
        CUMPRIR && CUMPRIR.id && !pergunta ? perguntaCombinado(CUMPRIR, "") : null,
        fichaFalta,
        el("div", { "class": "feito-criados" }, [
        /* revisor (14/12, 11h05): os atalhos vêm antes da lista, para o Ver ficha ficar acima da barra de abas no celular */
        el("div", { "class": "fila" }, [
          convite ? botao("Enviar convite para " + (r.cliente ? r.cliente.pessoa.split(" ")[0] : "o cliente"), { "class": fichaFalta ? "bt quieto" : "bt cheio", k: "pos-convite" }, function () { agir("POST", "/api/agenda/" + convite.agenda.id + "/convite", {}); }) : null,
          rascunho ? link("Abrir rascunho do e-mail", "#/caixa/" + rascunho, { "class": convite || fichaFalta ? "bt quieto" : "bt cheio", k: "pos-rascunho", on: { click: function () { CX.grupo = "precisa"; } } }) : null,
          link("Ver em Tarefas", "#/hoje", { "class": "bt quieto", k: "pos-hoje" }),
          noAlto ? null : verFicha,
          ultimaFoiReuniao(id) ? botao("Desfazer", { "class": "bt quieto", k: "pos-desfazer" }, function () { desfazer(); }) : null]),
        /* revisor (14/12, 10h49): o que foi para a ficha, fixo e logo depois dos botões, sem empurrar o Ver ficha */
        (function (lev) { return lev ? el("p", { "class": "nota", k: "pos-feito-levado", text: lev + "." }) : null; })(levadoDito),
        r.criados.length || (frase && CRIADO_POS.proxima) ? el("ul", { "class": "combs criados" }, [frase && CRIADO_POS.proxima ? el("li", { "class": "rev-it", k: "pos-proxima" }, [el("span", { "class": "ic" }, icone("tarefa", 18)),
          el("div", { "class": "tx" }, [el("span", { "class": "t", text: CRIADO_POS.proxima.titulo }), el("span", { "class": "m", text: "Próxima tarefa, até " + CRIADO_POS.proxima.data.slice(8).replace(/^0/, "") + "/" + CRIADO_POS.proxima.data.slice(5, 7) })])]) : null].concat(r.criados.map(function (k) {
          /* 12/12 (revisor, 04h49): prazo que já passou não aparece como se estivesse em dia */
          return el("li", { "class": "rev-it" }, [el("span", { "class": "ic" }, icone(ICONE_COMB[k.tipo] || "tarefa", 18)), el("div", { "class": "tx" }, [el("span", { "class": "t", text: k.texto }),
            k.atrasado ? selo("urgente", "Prazo já passou") : null,
            el("span", { "class": "m", text: k.quem === "Cliente" ? "Aguardando o cliente até " + k.data_rotulo + (r.nao_chamar ? ". Sem cobrança: pediu para não ser chamado." : ". Cobrança em Tarefas a partir do dia seguinte.") :
              (k.agenda ? (k.tipo === "reuniao" ? "Reunião " : "Na agenda ") + k.agenda.data_rotulo + ", " + k.agenda.inicio + (k.tipo === "reuniao" ? (k.agenda.convite === "enviado" ? ". Convite enviado" : ". Convite não enviado") : ". Tarefa até " + k.data_rotulo) : "Tarefa até " + k.data_rotulo) })])]);
        }))) : null])])];
    }
    var origem;
    if (s) {
      var txt = el("span", { "class": "txt" }, ["Sugestão do ", el("b", { text: s.origem }), ", às " + s.hora + ". De: " + s.fontes.join(" e ") + (gravados.length ? ". Parte já gravada; o resto espera você." : ". Nada foi gravado ainda.")]);  /* usuária de teste (18/12) */
      origem = el("button", { type: "button", "class": "origem-caixa", k: "pos-origem", "aria-expanded": POS.origem ? "true" : "false",
        on: { click: function () { POS.origem = !POS.origem; origem.setAttribute("aria-expanded", POS.origem ? "true" : "false"); } } }, [icone("sugestao", 18), txt]);
    } else {
      origem = el("p", { "class": "origem-caixa" }, [icone("sugestao", 18), el("span", { "class": "txt", text: "Sem sugestão do assistente. Escreva o que foi combinado e confirme." })]);
    }
    var linhas = r.campos.map(linhaRevisao);
    var nomeTudo = todos.length && gravados.length ? "Confirmar o resto" : "Confirmar tudo";
    var fichaBloco = blocoFicha(r.ficha, id, r.cliente, gravados, false), levarPe = LEVAR_FICHA, pePessoal = PE_PESSOAL, marcasFicha = MARCAS_FICHA;
    /* rodada das 11h de 11/12 (vendedora, 10h21: "Confirmar tudo parece não fazer nada, o aviso fica muito abaixo"):
       o que falta para Confirmar tudo aparece no pé, junto do botão, e o toque leva ao campo. Mesmas regras do servidor. */
    function faltando() {
      var v = valores(), l = [];
      function vazio(x) { return !String(x || "").trim(); }
      todos.forEach(function (k) {
        if (k === "resumo" || k === "quer" || k === "objecoes") { if (vazio(v[k])) l.push({ k: k, f: ctl[k], t: { resumo: "o resumo", quer: "o que o cliente quer", objecoes: "as objeções" }[k] }); }
        else if (k === "tarefa") {
          if (vazio(v.tarefa.titulo)) l.push({ k: k, f: tarefaT, t: "a próxima tarefa" });
          if (vazio(v.tarefa.data)) l.push({ k: k, f: tarefaD, t: "a data da próxima tarefa" });
        } else if (k === "combinados") {
          POS.combs.forEach(function (x, i) { if (semData(x)) l.push({ k: k, f: document.getElementById("comb-d-" + i), t: "a data de \u201c" + x.texto.slice(0, 40) + (x.texto.length > 40 ? "..." : "") + "\u201d" }); });
        } else if (k === "email" && !emailVazio(v)) {
          if (vazio(v.email.assunto)) l.push({ k: k, f: emailA, t: "o assunto do e-mail" });
          if (vazio(v.email.corpo)) l.push({ k: k, f: emailC, t: "o texto do e-mail" });
        }
      });
      return l;
    }
    var peFalta = el("p", { "class": "pe-falta", id: "pos-pe-falta", k: "pos-pe-falta", role: "status", hidden: true });
    function mostrarFalta() {
      var l = naoBate ? [] : faltando();
      peFalta.hidden = !l.length;
      var nomes = l.map(function (x) { return x.t; });
      if (nomes.length > 2) nomes = [nomes[0], "mais " + (nomes.length - 1)];
      peFalta.textContent = l.length ? "Falta preencher " + nomesComE(nomes) + "." : "";
      return l;
    }
    function tocarTudo() {
      if (naoBate) return;
      var l = mostrarFalta();
      if (!l.length) { confirmar(todos, true); return; }
      abrirCampo[l[0].k]();
      l[0].f.focus({ preventScroll: true });
      l[0].f.scrollIntoView({ block: "center" });
    }
    if (!POS.inicial) POS.inicial = JSON.stringify(valores());
    mostrarDepois.forEach(function (f) { f(); }); /* todos os campos já existem: a prévia sai do valor atual */
    /* revisor (30/12): andando com Tab, o campo que recebe o foco fica acima da fila grudada e do pé fixo. Só foco de
       teclado (:focus-visible): no toque, rolar no meio do toque fazia o dedo soltar em outro lugar */
    function focoAVista(ev) {
      var a = ev.target, teclado = true;
      try { teclado = a.matches(":focus-visible"); } catch (e) { /* navegador sem :focus-visible: segue como teclado */ }
      if (teclado && a.closest && !a.closest(".pe-fixo, .abas")) acimaDoPe(a);
    }
    var principal = el("main", { "class": "pos-main", on: { input: mostrarFalta, change: mostrarFalta, focusin: focoAVista } }, [
      origem,
      blocoConferencia(id, s ? r.conferencia : null, r.transcricao_origem),
      r.transcricao ? link([icone("transcricao", 18), "Ler a conversa inteira"], "#/reunioes/" + id + "/leitura", { "class": "ligacao ler-tudo", k: "pos-ler",
        on: { click: function () { POS.salvar(); RE.volta = { id: id, href: "#/pos/" + id, rot: "Sugestão" }; } } }) : null,
      el("ul", { "class": "revisao", "aria-label": "Revisão da reunião" }, linhas),
      fichaBloco,
      naoBate ? el("p", { "class": "conf-desligado", id: "pos-tudo-motivo", k: "pos-tudo-motivo", text: nomeTudo + " desligado: " + r.conferencia.motivos[0] }) : null,
      el("div", { "class": "pe-fixo" + (levarPe ? " com-ficha" : "") }, [
        /* rodada das 6h de 11/12 (vendedora, 05h: "o pé não diz se Levar para a ficha também confirma as tarefas") */
        levarPe ? pePessoal : null,
        el("p", { "class": "pe-diz", k: "pos-pe-diz", id: "pos-pe-diz", text: peDiz(levarPe ? PE_DIZ : PE_DIZ_SO, nomeTudo !== "Confirmar tudo") }),
        peFalta,
        erro,
        /* sessão das 13h30 de 11/12 (usuária de teste: "Confirmar tudo (6) com 5 combinados, não sei o que é o 6"):
           o número contava partes da revisão, não combinados; com parte já gravada, o botão diz que grava o resto */
        botao(nomeTudo, { "class": "bt cheio", k: "pos-tudo", disabled: todos.length && !naoBate ? null : true,
          "aria-describedby": naoBate ? "pos-tudo-motivo" : "pos-pe-diz" }, tocarTudo),
        levarPe ? botao("Levar para a ficha", { "class": "bt contorno", k: "pos-levar-pe", disabled: naoBate ? true : null,
          "aria-describedby": naoBate ? "pos-tudo-motivo" : "pos-pe-diz" }, function (ev) { if (!naoBate) levarPe(ev && ev.currentTarget); }) : null,
        s ? botao("Descartar", { "class": "bt quieto", k: "pos-descartar" }, function () { agir("POST", "/api/pos/" + id + "/descartar", {}); })
          : botao("Marcar feita", { "class": "bt quieto", k: "pos-concluir" }, function () { agir("POST", "/api/pos/" + id + "/concluir", {}); })
      ])
    ]);
    mostrarFalta();
    /* a altura do pé fixo (que muda com o "Falta preencher") vai para --pe-ocupa, onde a fila do campo aberto gruda */
    var peFixo = principal.querySelector(".pe-fixo"), obsPe = window.ResizeObserver ? new ResizeObserver(medirPe) : null;
    function medirPe() {
      if (!peFixo.isConnected) { if (obsPe && document.querySelector(".pe-fixo") !== peFixo) obsPe.disconnect(); return; }
      var b = parseFloat(getComputedStyle(peFixo).bottom) || 0;
      document.documentElement.style.setProperty("--pe-ocupa", Math.ceil(peFixo.offsetHeight + b) + "px");
    }
    if (obsPe) obsPe.observe(peFixo);
    /* usuária de teste (11/12, 14h35): a pergunta da data ficava escondida nos combinados fechados; combinado sem data
       já abre os combinados e o pé já diz o que falta, antes do primeiro toque */
    if (!naoBate && todos.indexOf("combinados") >= 0 && POS.combs.some(semData)) { abrirCampo.combinados(); mostrarFalta(); }
    return [cab, principal];
  });
};
