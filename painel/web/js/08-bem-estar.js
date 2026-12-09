/* ===================================================================== BEM-ESTAR
   Tarefa 14, pedido do Vini (princípio 12 e itens 21 a 24 do documento do produto). Só da vendedora.
   Na ordem dela: fim do dia e fechamento em três linhas; dia que não cabe e almoço protegido;
   uma dica por dia, que ela desliga; lembrete de conversa a cada 15 dias.
   Nada de saúde: o painel não pergunta como ela se sente e não guarda humor, sono ou sintoma.
   Reaproveita o Meu dia (montarDia, resolvidosDoDia, folhaFecharDia). Uma ação principal por vez. */
function cartaoBem(ic, titulo, k, filhos) {
  return el("section", { "class": "wid bem", "aria-label": titulo, k: k }, [
    el("div", { "class": "wid-cab" }, [icone(ic, 18), el("h2", { text: titulo })]),
    el("div", { "class": "bem-c" }, filhos)
  ]);
}
/* o fechamento começa pelo que ela resolveu; sem nada marcado, uma frase neutra, sem cara de dia perdido */
function fraseFechamento(r) {
  return r.total ? frasePronto(r) : "Seu dia terminou. Amanhã o painel começa pelo que ficou.";
}

TELAS["bem-estar"] = function () {
  var p;
  return api("GET", "/api/hoje").then(function (x) { p = x; return api("GET", "/api/bem-estar"); }).then(function (bem) {
    H.plano = p;
    var D = montarDia(p); H.D = D;
    var r = resolvidosDoDia(D), fechado = p.estado.fechado, J = D.J;
    var passou = D.agoraM >= J.fim, fechamento = passou || !!fechado;
    var cheio = "bt cheio", quieto = "bt quieto";

    /* 1. fim do dia e, depois dele, o fechamento em até três linhas */
    var horario = el("p", null, ["Das ", el("b", { text: hh(J.ini) }), " às ", el("b", { text: hh(J.fim) }), "."]);
    var dia = fechamento ? [
      el("p", { "class": "bem-t", text: fraseFechamento(r) }),
      r.total ? listaResolvidos(r, 3) : null,
      fechado ? el("p", { "class": "bem-m", text: "Dia fechado às " + fechado + "." })
        : botao("Fechar o dia", { "class": cheio, k: "bem-fechar" }, folhaFecharDia),
      horario
    ] : [
      horario,
      el("p", { "class": "bem-m", text: "Faltam " + dur(J.fim - D.agoraM) + ". Depois, aqui aparece o que você resolveu hoje." })
    ];

    /* 2. dia que não cabe, contado de agora até o fim (conta do servidor), e almoço protegido */
    var dc = bem.dia, adiar = dc.adiar;
    var almoco = J.a0 != null ? el("p", null, ["Almoço das ", el("b", { text: hh(J.a0) }), " às ", el("b", { text: hh(J.a1) }), ", sem tarefa."]) : null;
    var cabe = fechamento ? [el("p", { "class": "bem-m", text: "Depois das " + hh(J.fim) + ", o painel não sugere mais tarefa." }), almoco]
      : dc.cabe ? [el("p", null, [selo("ok", "Cabe"), el("span", { text: " Seu dia cabe no horário." })]), almoco]
      : [
        el("p", { "class": "bem-aviso", role: "status" }, [selo("urgente", "Não cabe"),
          el("span", { text: " Faltam " + dur(dc.precisa) + " de tarefas e sobram " + dur(dc.livre) + " até " + hh(J.fim) + "." })]),
        adiar.length ? el("p", { "class": "bem-m", text: "Sugestão: passar para amanhã" })
          : el("p", { "class": "bem-m", text: "O que falta é urgente. Veja a ordem em Tarefas." }),
        adiar.length ? el("ul", { "class": "bem-lista" }, adiar.slice(0, 3).map(function (x) { return el("li", { text: x.titulo }); })
          .concat(adiar.length > 3 ? [el("li", { "class": "mais", text: "e mais " + (adiar.length - 3) })] : [])) : null,
        adiar.length ? botao("Passar para amanhã", { "class": cheio, k: "bem-adiar" }, function () {
          var e = {}; adiar.forEach(function (x) { e[x.id] = "amanha"; });
          agir("POST", "/api/hoje", { estados: e, rotulo: plural(adiar.length, "item foi", "itens foram") + " para amanhã" });
        }) : link("Abrir Tarefas", "#/hoje", { "class": "bt cheio", k: "bem-tarefas" }),
        almoco
      ];

    /* 3. dica do dia, que ela desliga */
    var dica = bem.dica.ligada ? [
      el("p", { "class": "bem-t", text: bem.dica.texto }),
      botao("Desligar a dica", { "class": quieto, k: "bem-dica" }, function () { agir("POST", "/api/bem-estar", { dica: false }); })
    ] : [
      el("p", { "class": "bem-m", text: "Dica desligada." }),
      botao("Ligar a dica", { "class": quieto, k: "bem-dica" }, function () { agir("POST", "/api/bem-estar", { dica: true }); })
    ];

    /* 4. conversa com alguém de confiança, a cada 15 dias (o painel lembra; não conversa no lugar) */
    var conversa = bem.conversa.lembrar ? [
      el("p", { "class": "bem-t", text: "Que tal conversar com alguém de confiança sobre como vai o trabalho?" }),
      botao("Já conversei", { "class": quieto, k: "bem-conversa" }, function () { agir("POST", "/api/bem-estar", { conversa: "feito" }); })
    ] : [el("p", { "class": "bem-m", text: "Próximo lembrete em " + plural(bem.conversa.faltam, "dia", "dias") + "." })];

    return [topo("Bem-estar"), el("main", { "class": "bem-grade" }, [
      cartaoBem("relogio", fechamento ? "Fechamento do dia" : "Seu horário", "bem-dia", dia),
      cartaoBem("hoje", "Cabe no dia?", "bem-cabe", cabe),
      cartaoBem("nota", "Dica do dia", "bem-dica-c", dica),
      cartaoBem("clientes", "Conversa", "bem-conversa-c", conversa),
      el("p", { "class": "bem-rodape", text: "O que está aqui é só seu." })
    ])];
  });
};
