/* ===================================================================== BEM-ESTAR
   Tarefa 14, pedido do Vini (princípio 12 e itens 21 a 24 do documento do produto). Só da vendedora.
   Na ordem dela: fim do dia e fechamento em três linhas; dia que não cabe e almoço protegido;
   uma dica por dia, que ela desliga; lembrete de conversa a cada 15 dias.
   Nada de saúde: o painel não pergunta como ela se sente e não guarda humor, sono ou sintoma.
   Reaproveita o Meu dia (montarDia, resolvidosDoDia, folhaFecharDia). Uma ação principal por vez. */
function cartaoBem(ic, titulo, k, filhos) {
  return el("section", { "class": "wid bem" + (k === "bem-dia" ? " bem-dia" : ""), "aria-label": titulo, k: k }, [
    el("div", { "class": "wid-cab" }, [icone(ic, 18), el("h2", { text: titulo })]),
    el("div", { "class": "bem-c" }, filhos)
  ]);
}
/* fraseFechamento (o que ela resolveu, ou frase neutra) mora em 02-hoje.js, igual para Tarefas e Bem-estar */

/* tarefa 10, etapa 5 (sessão das 04h de 12/12): ela escreve o próprio horário; a espera dos clientes e o "seu dia cabe"
   passam a contar por ele. O servidor confere de novo (servidor/espera.py, validar_jornada). */
function folhaHorario(jor, limite) {
  var a = jor.almoco || null;
  var ini = el("input", { type: "time", value: jor.inicio, step: "900", k: "hor-ini" });
  var fim = el("input", { type: "time", value: jor.fim, step: "900", k: "hor-fim" });
  var temAlmoco = el("input", { type: "checkbox", k: "hor-tem-almoco" }); temAlmoco.checked = !!a;
  var aIni = el("input", { type: "time", value: a ? a.inicio : "12:00", step: "900", k: "hor-alm-ini" });
  var aFim = el("input", { type: "time", value: a ? a.fim : "13:00", step: "900", k: "hor-alm-fim" });
  var linhaAlm = el("div", { "class": "grade-2" }, [campo("Almoço das", aIni), campo("às", aFim)]);
  function mostrarAlm() { linhaAlm.hidden = !temAlmoco.checked; }
  temAlmoco.addEventListener("change", mostrarAlm); mostrarAlm();
  var erro = erroCampo();
  var salvar = botao("Salvar", { "class": "bt cheio", k: "hor-salvar" }, function () {
    enviarFolha(salvar, erro, "POST", "/api/bem-estar", { jornada: { inicio: ini.value, fim: fim.value,
      almoco: temAlmoco.checked ? { inicio: aIni.value, fim: aFim.value } : null } });
  });
  abrirFolha("Seu horário de trabalho", [
    el("p", { "class": "nota", text: "A espera dos clientes conta só dentro deste horário, de segunda a sexta. Quem espera " + limite + " h ou mais dele vira urgente em Tarefas." }),
    el("div", { "class": "grade-2" }, [campo("Começo", ini), campo("Fim", fim)]),
    el("label", { "class": "ficha-marca" }, [temAlmoco, el("span", { text: "Tenho horário de almoço" })]),
    linhaAlm, erro, salvar
  ]);
}

TELAS["bem-estar"] = function () {
  var p;
  return api("GET", "/api/hoje").then(function (x) { p = x; return api("GET", "/api/bem-estar"); }).then(function (bem) {
    H.plano = p;
    var D = montarDia(p); H.D = D;
    var r = resolvidosDoDia(D), fechado = p.estado.fechado, J = D.J;
    var passou = D.agoraM >= J.fim, fechamento = passou || !!fechado;
    var cheio = "bt cheio", quieto = "bt quieto";

    /* 1. seu dia num cartão só (09/12 21h, passada de usabilidade): horário, se cabe, almoço; depois do fim, o fechamento.
       Uma ação principal por vez: Passar para amanhã (dia que não cabe) ou Fechar o dia (depois do fim), nunca as duas. */
    var horario = el("p", null, ["Das ", el("b", { text: hh(J.ini) }), " às ", el("b", { text: hh(J.fim) }),
      fechamento || !bem.dia.cabe ? "." : ". Termina em " + dur(J.fim - D.agoraM) + "."]);
    /* no "não cabe" o tempo que sobra já vem na linha do aviso; o horário não repete (revisor, 21h17) */
    var dc = bem.dia, adiar = dc.adiar;
    var almoco = J.a0 != null ? el("p", null, ["Almoço das ", el("b", { text: hh(J.a0) }), " às ", el("b", { text: hh(J.a1) }), ", sem tarefa."]) : null;
    var dia = fechamento ? [
      el("p", { "class": "bem-t", text: fraseFechamento(r, true) }),
      r.total ? listaResolvidos(r, 3) : null,
      fechado ? el("p", { "class": "bem-m", text: "Dia fechado às " + fechado + "." })
        : botao("Fechar o dia", { "class": cheio, k: "bem-fechar" }, folhaFecharDia),
      horario,
      el("p", { "class": "bem-m", text: "Depois das " + hh(J.fim) + ", o painel não sugere mais tarefa." })
    ] : dc.cabe ? [
      horario,
      el("p", null, [selo("ok", "Cabe"), el("span", { text: " Seu dia cabe no horário." })]),
      almoco,
      el("p", { "class": "bem-m", text: "Às " + hh(J.fim) + ", aqui aparece o que você resolveu." })
    ] : [
      horario,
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
      cartaoBem("relogio", fechamento ? "Fechamento do dia" : "Seu dia", "bem-dia", dia.concat([
        /* tarefa 10, etapa 6: o aviso de quem espera demais só liga depois que ela escreve o próprio horário */
        bem.horario_configurado ? null : el("p", { "class": "bem-m", k: "bem-horario-nota", text: "Confirme seu horário e o painel avisa quem espera resposta há " + bem.limite_atraso_h + " h ou mais dele." }),
        botao(bem.horario_configurado ? "Mudar meu horário" : "Confirmar meu horário", { "class": quieto, k: "bem-horario" }, function () { folhaHorario(bem.jornada, bem.limite_atraso_h); })])),
      cartaoBem("nota", "Dica do dia", "bem-dica-c", dica),
      cartaoBem("clientes", "Conversa", "bem-conversa-c", conversa),
      el("p", { "class": "bem-rodape", text: "O que está aqui é só seu." })
    ])];
  });
};
