/* ===================================================================== INÍCIO (dashboard)
   Tarefa 14. Só resumo: a próxima ação e um widget por área (e-mail, agenda, tarefas, clientes, funil).
   Cada widget mostra até 3 linhas e abre o módulo completo. Ordem de peso dada pela vendedora:
   tarefas, e-mail, clientes, agenda, funil; avisos só no sino. */
function saudacao(agora) {
  var h = parseInt(String(agora || "12").split(":")[0], 10);
  return h < 12 ? "Bom dia" : (h < 18 ? "Boa tarde" : "Boa noite");
}
function widget(classe, ic, titulo, num, urg, destino, k, corpo) {
  return el("section", { "class": "wid " + classe, "aria-label": titulo }, [
    el("div", { "class": "wid-cab" }, [icone(ic, 18), el("h2", { text: titulo }),
      num != null ? el("span", { "class": "wn" + (urg ? " urg" : ""), text: String(num) }) : null,
      destino ? el("a", { href: destino, k: k }, "Abrir") : null]),
    corpo
  ]);
}
function linhaW(attrs, filhos) { return el(attrs.href ? "a" : "button", Object.assign({ "class": "wl" }, attrs.href ? {} : { type: "button" }, attrs), filhos); }
function vazioW(texto) { return el("p", { "class": "wid-vazio", text: texto }); }

/* linha do atalho Bem-estar: antes do fim, a hora do fim; depois, o que ela resolveu (mesma conta do fechamento) ou frase neutra */
function fraseAtalhoBem(D, p) {
  if (!p.estado.fechado && D.agoraM < D.J.fim) return "Seu dia termina às " + hh(D.J.fim);
  var r = resolvidosDoDia(D);
  return r.total ? frasePronto(r) : (p.estado.fechado ? "Dia fechado às " + p.estado.fechado : "Seu dia terminou às " + hh(D.J.fim));
}

TELAS.inicio = function () {
  /* uma chamada de cada vez: o painel local atende um pedido por vez no banco */
  var r = [];
  function pega(c) { return function () { return api("GET", c).then(function (x) { r.push(x); }); }; }
  return pega("/api/hoje")().then(pega("/api/caixa")).then(pega("/api/clientes")).then(pega("/api/funil")).then(function () {
    var p = r[0], caixa = r[1], cli = r[2], funil = r[3];
    H.plano = p;
    var D = montarDia(p); H.D = D; H.px = proximaAcao(D);
    if (D.refNula) api("POST", "/api/hoje", { inicial: true, ref: D.agoraM }).catch(function () {});
    var c = D.conta, nome = (ESTADO.inicio && ESTADO.inicio.vendedor) || "";

    var cab = el("header", { "class": "topo" }, el("div", { "class": "topo-dentro ini-topo" }, [
      el("h1", { tabindex: "-1", id: "titulo-tela" }, [saudacao(p.agora) + (nome ? ", " + nome : ""), el("span", { "class": "sub-ini", text: p.dia_rotulo + ", " + p.agora })]),
      el("button", { type: "button", "class": "sino", k: "avisos", "aria-label": p.avisos.length ? plural(p.avisos.length, "aviso", "avisos") : "Sem avisos",
        on: { click: function () { if (p.avisos.length) folhaAvisos(p.avisos); else avisar("Nenhum aviso agora.", false); } } },
        [icone("sino", 20), p.avisos.length ? el("span", { "class": "q", "aria-hidden": "true", text: p.avisos.length }) : null])
    ].concat(botoesTopo())));

    /* progresso do dia */
    var pct = c.total ? Math.round(100 * c.feito / c.total) : 0;
    var barra = el("i"); barra.style.width = pct + "%";
    var wDia = widget("w-dia", "relogio", "Seu dia", null, false, null, null, el("div", null, [
      el("div", { "class": "dia-w" }, [
        el("div", { "class": "leg" }, [el("span", null, [el("b", { text: c.feito + " de " + c.total }), " feitos"]),
          el("span", { text: p.estado.fechado ? "Dia fechado às " + p.estado.fechado : dur(c.falta) + " de tarefas, dia até " + hh(D.J.fim) })]),
        el("div", { "class": "trilho", "aria-hidden": "true" }, barra)]),
      /* os quatro números do dia, cada um abre a lista de Tarefas */
      el("div", { "class": "mini-n" }, [
        ["Urgentes", c.urgente, "urg"], ["Para hoje", c.hoje, ""], ["Se der tempo", c.extra, ""], ["Feitos", c.feito, "ok"]
      ].map(function (n) {
        return el("a", { href: "#/hoje", "class": "mn " + n[2], k: "w-dia-" + n[0].toLowerCase().replace(/ /g, "-") }, [el("b", { text: String(n[1]) }), el("span", { text: n[0] })]);
      })),
      /* atalho da aba Bem-estar no celular, sem passar de 7 abas na barra de baixo (no computador ela está na lateral) */
      linhaW({ href: "#/bem-estar", "class": "wl w-bem", k: "w-bem" }, [icone("bem", 18), el("span", { "class": "wt" }, [el("span", { "class": "w1", text: "Bem-estar" }),
        el("span", { "class": "w2", text: fraseAtalhoBem(D, p) })]), icone("seta", 18)])
    ]));

    /* tarefas: as 3 primeiras pendentes, urgentes antes */
    var pend = D.todos.filter(function (it) { var b = D.blocoDe(it); return it.estado === "pendente" && b && b.tipo !== "fixo"; })
      .sort(function (x, y) { return ORDEM_PRIO[x.prioridade] - ORDEM_PRIO[y.prioridade]; });
    var wTar = widget("w-tarefas", "tarefa", "Tarefas", ESTADO.contadores && ESTADO.contadores.hoje != null ? ESTADO.contadores.hoje : c.urgente + c.hoje, c.urgente > 0, "#/hoje", "w-abrir-hoje",
      pend.length ? el("div", { "class": "wid-lista" }, pend.slice(0, 3).map(function (it) {
        return linhaW({ k: "w-tar:" + it.id, on: { click: function () { abrirItem(it); } } }, [el("span", { "class": "wt" }, [el("span", { "class": "w1", text: it.titulo }),
          el("span", { "class": "w2" + (it.prioridade === "urgente" ? " urg" : ""), text: (it.prioridade === "urgente" ? "Urgente. " : "") + (it.motivo || NOME_PRIO[it.prioridade]) })])]);
      })) : vazioW("Nenhuma tarefa pendente."));

    /* e-mail: quem espera resposta, quem espera mais primeiro */
    var grupo = (caixa.grupos || []).filter(function (g) { return g.chave === "precisa"; })[0];
    var esperam = grupo ? grupo.conversas : [];
    var wEmail = widget("w-email", "email", "E-mail", esperam.length, false, "#/caixa", "w-abrir-caixa",
      esperam.length ? el("div", { "class": "wid-lista" }, esperam.slice(0, 3).map(function (cv) {
        return linhaW({ href: "#/caixa", k: "w-conv:" + cv.id }, [el("span", { "class": "wt" }, [el("span", { "class": "w1", text: (cv.cliente && cv.cliente.nome) || cv.de }),
          el("span", { "class": "w2", text: cv.assunto })]), el("span", { "class": "wd", text: cv.espera_real ? cv.espera_real.rotulo.replace("Espera há ", "há ") : cv.quando_rotulo })]);
      })) : vazioW("Ninguém esperando resposta."));

    /* agenda: as próximas horas do dia (compromissos e blocos de tarefa); o número conta só os compromissos */
    var fixos = D.linhas.filter(function (b) { return b.tipo === "fixo" && b.ini + b.dur > D.agoraM; });
    var proximas = D.linhas.filter(function (b) { return b.ini + b.dur > D.agoraM; });
    var wAg = widget("w-agenda", "agenda", "Agenda", fixos.length, false, "#/agenda", "w-abrir-agenda",
      proximas.length ? el("div", { "class": "wid-lista" }, proximas.slice(0, 3).map(function (b) {
        var it = b.itens[0] || {}, fixo = b.tipo === "fixo", n = fixo ? 0 : D.pend(b).length;
        return linhaW({ href: fixo ? "#/agenda" : "#/hoje", k: "w-ev:" + b.id }, [el("span", { "class": "wh", text: hh(b.ini) }),
          el("span", { "class": "wt" }, [el("span", { "class": "w1", text: b.titulo }),
            el("span", { "class": "w2", text: fixo ? "Compromisso" + (it.motivo ? ", " + it.motivo : "") : plural(n, "tarefa", "tarefas") + ", " + dur(b.dur) })])]);
      })) : vazioW("Nada mais na agenda de hoje."));

    /* clientes: retornos atrasados primeiro, depois os próximos */
    var lista = (cli.clientes || []).filter(function (x) { return !x.encerrado && x.proximo_data; });
    var atrasados = lista.filter(function (x) { return x.atrasado; });
    /* o selo diz o que o número conta: só os atrasados */
    var wCli = widget("w-clientes", "clientes", "Retomar", atrasados.length ? plural(atrasados.length, "atrasado", "atrasados") : null, atrasados.length > 0, "#/clientes", "w-abrir-clientes",
      lista.length ? el("div", { "class": "wid-lista" }, lista.slice(0, 4).map(function (x) {
        return linhaW({ href: "#/clientes/" + x.id, k: "w-cli:" + x.id }, [el("span", { "class": "wt" }, [el("span", { "class": "w1", text: x.nome }),
          el("span", { "class": "w2", text: [x.pessoa && x.pessoa !== x.nome ? x.pessoa : null, x.proximo_passo].filter(Boolean).join(". ") })]), el("span", { "class": "wd" + (x.atrasado ? " urg" : ""), text: x.proximo_rotulo })]);
      })) : vazioW("Nenhum retorno marcado."));

    /* funil: valor em aberto e barras por etapa */
    var etapas = (funil.etapas || []).filter(function (e) { return e.nome !== "Encerrado"; });
    var maior = Math.max.apply(null, etapas.map(function (e) { return e.valor; }).concat([1]));
    var parados = ESTADO.contadores ? ESTADO.contadores.funil || 0 : 0;
    var wFun = widget("w-funil", "funil", "Funil", null, false, "#/funil", "w-abrir-funil", el("div", null, [
      el("div", { "class": "wid-kpi" }, [el("b", { text: funil.aberto_rotulo || "R$ 0,00" }), el("span", { text: "em aberto" + (parados ? ", " + plural(parados, "negócio parado", "negócios parados") : "") })]),
      el("ul", { "class": "etapas-w" }, etapas.map(function (e) {
        var i = el("i"); i.style.width = Math.round(100 * e.valor / maior) + "%";
        return el("li", null, [el("span", { text: e.nome }), el("span", { "class": "tr", "aria-hidden": "true" }, i), el("span", { "class": "vv", text: plural(e.quantidade, "negócio", "negócios") + ", " + e.valor_rotulo })]);
      }))
    ]));

    var agora = el("div", { "class": "ini-agora" }, cartaoAgora(D, p));
    return [cab, el("main", { "class": "main-ini" }, el("div", { "class": "painel-ini" }, [agora, wDia, wTar, wEmail, wCli, wAg, wFun]))];
  });
};
