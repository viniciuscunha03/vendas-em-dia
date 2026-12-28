/* ===================================================================== HOJE
   A tela Meu dia v3, alimentada pelo registro e pelos conectores. O encaixe dos horários acontece aqui;
   o que o vendedor muda (resultado, horário, reorganizar) é gravado no painel e entra no Desfazer. */
var CONTATO_ACAO = { contato: 1 };
var ORDEM_PRIO = { urgente: 0, hoje: 1, se_der_tempo: 2 };
var NOME_PRIO = { urgente: "Urgente", hoje: "Hoje", se_der_tempo: "Se der tempo" };
var H = { filtro: null, aberto: {}, plano: null };

/* 09/12 18h (revisor): o bloco que o servidor chama "Tarefas" tinha o mesmo nome da tela; aqui ele diz o que é */
function nomeBloco(t) { return t === "Tarefas" ? "Tarefas avulsas" : t; }
function montarDia(p) {
  var J = { ini: min(p.jornada.inicio), fim: min(p.jornada.fim), a0: p.jornada.almoco ? min(p.jornada.almoco.inicio) : null, a1: p.jornada.almoco ? min(p.jornada.almoco.fim) : null };
  var est = p.estado, agoraM = min(p.agora), ITEM = {}, B = [];
  p.blocos.forEach(function (b) {
    var resto = [];
    b.itens.forEach(function (it) {
      it.bloco = b.id;
      ITEM[it.id] = it;
      if (!b.unico && est.pede["i:" + it.id] != null) {
        B.push({ id: "i:" + it.id, tipo: "sugestao", categoria: b.categoria, titulo: it.titulo, pede: est.pede["i:" + it.id], mov: est.mov["i:" + it.id] || 0, unico: true, itens: [it] });
      } else resto.push(it);
    });
    if (resto.length) B.push({ id: b.id, tipo: b.tipo, categoria: b.categoria, titulo: nomeBloco(b.titulo), pede: est.pede[b.id] != null ? est.pede[b.id] : b.pede, fim: b.fim, mov: est.mov[b.id] || 0, unico: b.unico, itens: resto });
  });
  B.forEach(function (b) { b.itens.sort(function (x, y) { return ORDEM_PRIO[x.prioridade] - ORDEM_PRIO[y.prioridade]; }); });
  var ref = est.ref != null ? est.ref : agoraM;
  var base = Math.max(J.ini, teto(ref));
  function pend(b) { return b.itens.filter(function (it) { return it.estado === "pendente"; }); }
  function duracao(b) { if (b.tipo === "fixo") return b.fim - b.pede; var s = 0; pend(b).forEach(function (it) { s += it.duracao; }); return teto(s); }
  function prio(b) { var m = 2; pend(b).forEach(function (it) { m = Math.min(m, ORDEM_PRIO[it.prioridade]); }); return m; }
  var ocupa = [];
  if (J.a0 != null) ocupa.push([J.a0, J.a1]);
  B.forEach(function (b) { if (b.tipo === "fixo") ocupa.push([b.pede, b.fim]); });
  function livre(a, d) { return ocupa.every(function (o) { return a + d <= o[0] || a >= o[1]; }); }
  /* usuária de teste (13/12, cenário do detrator: "a nota baixa não sobe para o Agora"): no mesmo horário e com a mesma
     urgência, cliente com problema ou nota baixa vem antes do resto (ficava depois de registrar as reuniões) */
  function problema(b) { return b.categoria === "problema" ? 1 : 0; }
  var fila = B.filter(function (b) { return b.tipo !== "fixo" && pend(b).length; });
  fila.sort(function (x, y) { return (y.mov - x.mov) || (Math.max(x.pede, base) - Math.max(y.pede, base)) || (prio(x) - prio(y)) || (problema(y) - problema(x)); });
  var naoCabe = [];
  fila.forEach(function (b) {
    var d = duracao(b), t = teto(Math.max(b.pede, base));
    while (!livre(t, d) && t < 24 * 60) t += 5;
    if (t + d > J.fim) { naoCabe.push(b); b.ini = null; return; }
    b.ini = t; b.dur = d; ocupa.push([t, t + d]);
  });
  B.forEach(function (b) { if (b.tipo === "fixo") { b.ini = b.pede; b.dur = b.fim - b.pede; } });
  var linhas = B.filter(function (b) { return b.ini != null && (b.tipo === "fixo" ? b.fim > agoraM : pend(b).length); });
  linhas.sort(function (x, y) { return x.ini - y.ini; });
  // horas livres de 30 min ou mais e o almoço, para mostrar e para mover
  var livres = [], cursor = base, cheias = linhas.map(function (b) { return [b.ini, b.ini + b.dur]; });
  if (J.a0 != null) cheias.push([J.a0, J.a1]);
  cheias.sort(function (x, y) { return x[0] - y[0]; });
  cheias.forEach(function (c) { if (c[0] - cursor >= 30) livres.push([cursor, c[0]]); cursor = Math.max(cursor, c[1]); });
  if (J.fim - cursor >= 30) livres.push([cursor, J.fim]);
  var todos = Object.keys(ITEM).map(function (k) { return ITEM[k]; });
  var sug = todos.filter(function (it) { var b = blocoDe(it); return b && b.tipo !== "fixo" && it.acao.tipo !== "fechar"; });
  function blocoDe(it) { for (var i = 0; i < B.length; i++) if (B[i].itens.indexOf(it) >= 0) return B[i]; return null; }
  var c = { urgente: 0, hoje: 0, extra: 0, feito: 0, tentou: 0, total: 0, falta: 0 };
  sug.forEach(function (it) {
    if (it.estado === "amanha") return;
    c.total++;
    /* usuária de teste (15/12): a tentativa contava como feito no alto de Tarefas e não em Fechar o dia */
    if (soTentou(it)) c.tentou++; else if (it.estado === "feito") c.feito++;
    if (it.estado === "pendente") { if (it.prioridade === "urgente") c.urgente++; else if (it.prioridade === "hoje") c.hoje++; else c.extra++; c.falta += it.duracao; }
  });
  return { J: J, B: B, ITEM: ITEM, linhas: linhas, livres: livres, naoCabe: naoCabe, base: base, agoraM: agoraM, conta: c, pend: pend, blocoDe: blocoDe, refNula: est.ref == null, todos: todos, contatos: p.contatos };
}
function soTentou(it) { return it.estado === "sem_resposta" || /^(tentou|remarcou)$/.test(it.como || ""); }

function proximaAcao(D) {
  for (var i = 0; i < D.linhas.length; i++) {
    var b = D.linhas[i];
    if (b.tipo === "fixo") {
      if (b.ini <= D.agoraM + 15 && b.itens[0].estado === "pendente" && b.fim > D.agoraM) return { b: b, it: b.itens[0] };
      continue;
    }
    var p = D.pend(b);
    if (p.length) return { b: b, it: p[0] };
  }
  return null;
}

/* revisor (21/12): a falha do envio já virou aviso na tela (agir) e não fica erro de página solto; outra falha (no redesenho,
   por exemplo) continua aparecendo */
function jaAvisou(e) { if (!e || !e.avisado) throw e; }
function marcar(id, estado, rotulo, canal) {
  /* revisor (21/12): a marca de que ligou só sai depois que o servidor gravou a ligação; se falhar, o segundo toque ainda é Ligação */
  return agir("POST", "/api/hoje", { estados: (function () { var o = {}; o[id] = estado; return o; })(), rotulo: rotulo, canal: canal || "" })
    .then(function (r) { if (canal) LIGOU = null; return r; },
      function (e) { if (canal && !(e && e.avisado)) LIGOU = null; throw e; });  /* gravou e falhou depois: a ligação já está lá */
}
function botaoAnotarNoAviso(aid, nome) {
  var t = document.getElementById("torrada");
  if (!t || t.hidden) return;
  clearTimeout(TORRADA_T);
  /* usuária de teste (24/12): com o retorno cumprido, o aviso ficou longo e sumia em 7 s; a mesma conta do avisar */
  var sp = t.querySelector("span");
  TORRADA_T = setTimeout(function () { t.hidden = true; proximaDica(); }, Math.min(15000, Math.max(7000, (sp ? sp.textContent.length : 0) * 70)));
  t.appendChild(el("button", { type: "button", k: "aviso-anotar", on: { click: function () { t.hidden = true; folhaAnotarConversa(aid, nome); } } }, "Anotar a conversa"));
}
/* usuária de teste (22/12): anotou "ligar na sexta" e o aviso não oferecia marcar essa data. Um toque marca o retorno */
function botaoMarcarNoAviso(m) {
  var t = document.getElementById("torrada");
  if (!t || t.hidden) return;
  /* revisor (23/12): com próximo passo na ficha, o botão diz que troca */
  var verbo = m.troca ? "Trocar o retorno" : "Marcar retorno";
  /* revisor (23/12): a tela não dizia qual passo sai ao trocar; o aviso diz o retorno de agora */
  var sp = t.querySelector("span");
  if (m.troca && sp) sp.textContent = sp.textContent.replace(/\.?$/, ". Retorno de agora: " + m.troca.replace(/[.\s]+$/, "") + ".");
  /* revisor (24/12): aviso longo fica mais, pela mesma conta do avisar (uns 70 ms por letra, até 15 s) */
  clearTimeout(TORRADA_T);
  TORRADA_T = setTimeout(function () { t.hidden = true; proximaDica(); }, Math.min(15000, Math.max(7000, (sp ? sp.textContent.length : 0) * 70)));
  t.appendChild(el("button", { type: "button", k: "aviso-marcar", "aria-label": verbo + ", " + m.data_rotulo + ": " + m.passo + (m.troca ? ". Sai: " + m.troca : ""),
    on: { click: function () { t.hidden = true; agir("POST", "/api/clientes/" + m.contato_id + "/proximo", { proximo_passo: m.passo, proximo_data: m.data }).catch(jaAvisou); } } },
    verbo + ": " + m.data_rotulo));
}
function folhaAnotarConversa(aid, nome) {
  var texto = el("textarea", { id: "an-texto", rows: "4", k: "an-texto", placeholder: "O que vocês combinaram" });
  var erro = erroCampo();
  var ok = botao("Salvar na ficha", { "class": "bt cheio", k: "an-salvar" }, function () {
    enviarFolha(ok, erro, "POST", "/api/atividades/" + aid + "/conversa", { texto: texto.value }, function (r) { if (r && r.marcar) botaoMarcarNoAviso(r.marcar); }); });
  abrirFolha("O que conversou com " + nome, [el("label", { "for": "an-texto", "class": "so-leitor", text: "O que conversaram" }), texto, erro, ok]);
}
function abrirItem(it) {
  var a = it.acao;
  if (a.tipo === "email") location.hash = "#/caixa/" + a.conversa_id;
  else if (a.tipo === "pos" || a.tipo === "preparar") location.hash = "#/reunioes/" + a.evento_id;
  else if (a.tipo === "cobranca") folhaCobranca(a.combinado_id);
  else if (a.tipo === "fechar") folhaFecharDia();
  else if (a.tipo === "decidir_proposta" || a.tipo === "rever_proposta") folhaProposta(it);  /* usuária de teste (18/12): a vencida também mostra o Encerrar */
  else if (a.tipo === "evento" && !a.contato_id) location.hash = "#/agenda";
  /* usuária de teste (21/12): tocou na cobrança esperando a mensagem pronta e voltava para a ficha. Sem WhatsApp, a ficha;
     juntada a outro retorno do cliente (revisor), também a ficha */
  else if (a.tipo === "contato" && a.so_proposta) folhaWhatsApp(a.contato_id, false, function () { location.hash = "#/clientes/" + a.contato_id; });
  else if (a.contato_id) location.hash = "#/clientes/" + a.contato_id;
  else location.hash = "#/agenda";
}
function pedir(D, b, minutos, rotulo) {
  var o = {}, m = {};
  o[b.id] = minutos; m[b.id] = Date.now() % 1000000000;
  return agir("POST", "/api/hoje", { pede: o, mov: m, rotulo: rotulo });
}
function pedirItem(D, it, minutos, rotulo) {
  var b = D.blocoDe(it);
  var chave = b.unico ? b.id : "i:" + it.id, o = {}, m = {};
  o[chave] = minutos; m[chave] = Date.now() % 1000000000;
  return agir("POST", "/api/hoje", { pede: o, mov: m, rotulo: rotulo });
}

/* tarefa 18, etapa 3 (revisor e usuária de teste, 18/12): a caixa da linha da proposta não decide sozinha. Marcar fazia
   "Respondeu" e a proposta sumia de vez; na pergunta "Encerrar?", fazia Esperar mais. Ela abre as duas saídas, com o nome */
function encerrarProposta(it) {
  return agir("POST", "/api/negocios/" + it.acao.negocio_id + "/etapa", { etapa: "Encerrado" });
}
function folhaProposta(it) {
  var t = it.acao.tipo, ops;
  function ir(fn) { return function () { fecharFolha(); fn(); }; }
  var encerrar = opcao("Encerrar", "Sai das propostas em aberto", ir(function () { encerrarProposta(it); }), { k: "pr-encerrar" });
  if (t === "decidir_proposta") ops = [encerrar, opcao("Esperar mais", "Lembra em uma semana", ir(function () { marcar(it.id, "feito", "Esperar mais: " + it.titulo); }), { k: "pr-esperar" })];
  else if (t === "rever_proposta") ops = [opcao("Rever", "Montar com validade nova", ir(function () { location.hash = "#/proposta/" + it.acao.contato_id; }), { k: "pr-rever" }), encerrar];
  else ops = [opcao("Cobrei, sem resposta", null, ir(function () { marcar(it.id, "sem_resposta", "Sem resposta: " + it.titulo); }), { k: "pr-sem" }),
    opcao("Respondeu", null, ir(function () { marcar(it.id, "feito", "Respondeu: " + it.titulo); }), { k: "pr-respondeu" }),
    /* tarefa 18, etapa 6: a resposta já é o sim ou o não */
    /* revisor (19/12): a folha do aceite mostra o valor da proposta, como na tela Propostas */
    opcao("Aceitou", "Registrar a venda", function () {
      api("GET", "/api/clientes/" + it.acao.contato_id).then(function (f) {
        var n = (f.negocios || []).filter(function (x) { return x.id === it.acao.negocio_id; })[0];
        folhaAceitou(it.acao.negocio_id, it.titulo, n ? n.valor_rotulo || reaisBR(n.valor) : "");
      });
    }, { k: "pr-aceitou" }),
    opcao("Recusou", "Desistiu ou disse não: sai das propostas", function () { folhaRecusou(it.acao.negocio_id, it.titulo); }, { k: "pr-recusou" })];
  var nota = t === "contato" ? "Sem resposta, a proposta volta em uma semana. Respondeu, ela sai da cobrança." : "";
  abrirFolha(it.titulo, [el("p", { "class": "motivo", text: it.motivo }), nota ? el("p", { "class": "nota", text: nota }) : null, el("div", { "class": "opcoes" }, ops)]);
}
/* usuária de teste (28/12, nota 2): "Sem resposta" só existia no cartão Agora, e ela não achava onde marcar na lista. A caixa
   da linha do contato abre as duas saídas do cartão Agora (antes marcava Respondeu sem perguntar) */
function marcarContato(it, estado) {
  var lig = !!it.acao.contato_id && LIGOU === it.acao.contato_id ? "ligacao" : "";
  var rot = estado === "feito" ? (lig ? "Ligação com resposta: " : "Respondeu: ") : (lig ? "Ligação sem resposta: " : "Sem resposta: ");
  return marcar(it.id, estado, rot + it.titulo, lig)
    .then(function (r) { if (estado === "feito" && r && r.anotar) botaoAnotarNoAviso(r.anotar, it.titulo); return r; });
}
function folhaContato(it) {
  function ir(estado) { return function () { fecharFolha(); marcarContato(it, estado).catch(jaAvisou); }; }
  abrirFolha(it.titulo, [el("p", { "class": "motivo", text: it.motivo }), el("div", { "class": "opcoes" }, [
    opcao("Respondeu", "Conta como contato feito", ir("feito"), { k: "ct-respondeu" }),
    opcao("Sem resposta", "Tenta de novo depois", ir("sem_resposta"), { k: "ct-sem" })])]);
}
function daProposta(it) { return it.acao.tipo === "rever_proposta" || it.acao.tipo === "decidir_proposta" || (it.acao.tipo === "contato" && !!it.acao.negocio_id); }

function folhaDepois(D, it) {
  var tarde = Math.max(D.J.a1 || 13 * 60, teto(D.agoraM + 30));
  abrirFolha("Depois: " + it.titulo, [el("div", { "class": "opcoes" }, [
    opcao("Daqui a 30 min", hh(teto(D.agoraM + 30)), function () { fecharFolha(); pedirItem(D, it, teto(D.agoraM + 30), "Para daqui a 30 min"); }, { k: "depois-30" }),
    tarde < D.J.fim ? opcao("Hoje à tarde", hh(tarde), function () { fecharFolha(); pedirItem(D, it, tarde, "Para a tarde"); }, { k: "depois-tarde" }) : null,
    opcao("Amanhã", "", function () { fecharFolha(); marcar(it.id, "amanha", "Para amanhã"); }, { k: "depois-amanha" })
  ])]);
}
function folhaMover(D, b) {
  var ops = [
    opcao("30 min mais tarde", hh(b.ini + 30), function () { fecharFolha(); pedir(D, b, b.ini + 30, "30 min mais tarde"); }, { k: "mover-tarde" }),
    b.ini - 30 >= D.base ? opcao("30 min mais cedo", hh(b.ini - 30), function () { fecharFolha(); pedir(D, b, b.ini - 30, "30 min mais cedo"); }) : null,
    D.J.a1 && b.ini < D.J.a1 ? opcao("Depois do almoço", hh(D.J.a1), function () { fecharFolha(); pedir(D, b, D.J.a1, "Depois do almoço"); }, { k: "mover-almoco" }) : null,
    opcao("Amanhã", plural(D.pend(b).length, "item", "itens"), function () {
      fecharFolha(); var e = {}; D.pend(b).forEach(function (it) { e[it.id] = "amanha"; });
      agir("POST", "/api/hoje", { estados: e, rotulo: "Bloco para amanhã" });
    }, { k: "mover-amanha" })
  ];
  D.livres.forEach(function (l) { if (l[0] !== b.ini) ops.push(opcao("Livre às " + hh(l[0]), "até " + hh(l[1]), function () { fecharFolha(); pedir(D, b, l[0], "Para as " + hh(l[0])); })); });
  abrirFolha("Mudar horário: " + b.titulo, [el("div", { "class": "opcoes" }, ops)]);
}
function folhaReorganizar(D) {
  var extras = D.todos.filter(function (it) { return it.estado === "pendente" && it.prioridade === "se_der_tempo"; });
  abrirFolha("Reorganizar", [el("div", { "class": "opcoes" }, [
    opcao("Reencaixar a partir de agora", hh(D.agoraM), function () { fecharFolha(); agir("POST", "/api/hoje", { ref: D.agoraM, rotulo: "Reencaixado a partir de agora" }); }, { k: "reorg-agora" }),
    opcao("Empurrar tudo 30 min", "", function () {
      fecharFolha(); var o = {};
      D.linhas.forEach(function (b) { if (b.tipo !== "fixo") o[b.id] = Math.max(b.ini, D.agoraM) + 30; });
      agir("POST", "/api/hoje", { pede: o, rotulo: "Tudo 30 min mais tarde" });
    }, { k: "reorg-empurrar" }),
    opcao("Só o essencial hoje", extras.length ? plural(extras.length, "vai", "vão") + " para amanhã" : "nada a tirar", function () {
      fecharFolha(); var e = {}; extras.forEach(function (it) { e[it.id] = "amanha"; });
      agir("POST", "/api/hoje", { estados: e, rotulo: "Só o essencial" });
    }, { disabled: extras.length ? null : true, k: "reorg-essencial" }),
    H.plano && H.plano.prioridades ? opcao("Ver prioridades sugeridas", plural(H.plano.prioridades.itens.length, "sugestão", "sugestões"), function () {
      fecharFolha(); folhaPrioridades(H.plano.prioridades); }, { k: "reorg-prioridades" }) : null
  ])]);
}
/* o que a vendedora resolveu hoje: feitos e tentativas, sem o fechamento e sem compromisso fixo */
function resolvidosDoDia(D) {
  var r = { feitos: [], tentou: [], outros: [], faltam: [], ficam: [], amanha: 0, sem_passo: D.contatos.sem_passo };
  var comRetorno = {};  /* o retorno que já tem linha própria não conta de novo pelo e-mail respondido */
  D.todos.forEach(function (it) { if (it.acao.tipo === "contato") comRetorno[it.acao.contato_id] = 1; });
  D.todos.forEach(function (it) {
    var b = D.blocoDe(it);
    if (it.acao.tipo === "fechar" || !b || b.tipo === "fixo") return;
    /* revisor (15/12): ligação sem resposta, pela ficha ou pela lista, ganha o mesmo selo Tentou contato */
    if (soTentou(it)) r.tentou.push(it);
    else if (it.estado === "feito") r.feitos.push(it);
    else if (it.estado === "pendente") r.faltam.push(it);
    else if (it.estado === "amanha") r.amanha++;
    /* tudo o que o painel traz de novo amanhã, também o retorno vencido que continua depois da tentativa ou da anotação: a mesma
       conta e a mesma ordem na folha e no resumo do dia fechado (usuária de teste, 15/12: "com a Casa Pimenta são 18, não 17") */
    if (/^(pendente|amanha)$/.test(it.estado) || /^(tentou|segue)$/.test(it.como) || (it.segue && !comRetorno[it.acao.contato_id])) r.ficam.push(it);
  });
  /* usuária de teste (15/12): quem ela contatou sem estar na lista também conta */
  D.contatos.outros.forEach(function (x) { (x.como === "tentou" ? r.tentou : r.outros).push({ titulo: x.nome, estado: "feito", como: x.como, acao: { tipo: "contato", contato_id: x.id } }); });
  /* usuária de teste (17/12): Tarefas dizia 18 e o fechamento 19; a linha diz qual é o que não estava na lista */
  D.contatos.retornos.forEach(function (x) { r.ficam.push({ titulo: x.nome, motivo: "Não estava na lista de hoje. Próximo passo: " + x.passo, estado: "pendente", prioridade: "hoje", vence_hoje: x.vence_hoje, acao: { tipo: "contato", contato_id: x.id } }); });
  r.total = r.feitos.length + r.outros.length + r.tentou.length;
  return r;
}
/* usuária de teste (15/12: "no Fechar o dia aparece só o nome; queria ver o que fiz") */
function oQueFez(it) {
  if (it.como === "tentou" && it.id) return ": volta amanhã";
  if (it.estado !== "feito") return "";
  if (it.acao.tipo === "email") return ": e-mail respondido" + (it.segue ? ", o retorno continua" : "");
  if (it.acao.tipo === "pos") return it.motivo ? ": " + it.motivo : "";
  return { retorno: ": retorno feito", contato: ": contato feito", segue: ": contato feito" }[it.como] || "";
}
function listaResolvidos(r, max) {
  var its = r.feitos.concat(r.outros).map(function (it) { return [it, "ok", "Feito"]; }).concat(r.tentou.map(function (it) { return [it, "sim", "Tentou contato"]; }));
  var mostra = max ? its.slice(0, max) : its;
  var ul = el("ul", { "class": "resolvidos", "aria-label": "Resolvidos hoje" }, mostra.map(function (x) {
    return el("li", null, [selo(x[1], x[2]), el("span", { text: x[0].titulo + oQueFez(x[0]) })]);
  }));
  if (its.length > mostra.length) ul.appendChild(el("li", { "class": "mais", text: "e mais " + (its.length - mostra.length) }));
  return ul;
}
function frasePronto(r) {
  if (!r.total) return "Nenhum item marcado hoje.";
  /* usuária de teste (15/12): quem ela só tentou contatar não conta como resolvido */
  var t = r.tentou.length, f = r.feitos.length, x = r.outros.length, p = [];
  if (f) p.push("resolveu " + plural(f, "item", "itens"));
  if (x) p.push("contatou " + (f ? "mais " : "") + plural(x, "cliente", "clientes"));
  if (t) p.push("tentou contato com " + plural(t, "cliente", "clientes"));
  return "Você " + (p.length > 1 ? p.slice(0, -1).join(", ") + " e " + p[p.length - 1] : p[0]) + " hoje.";
}
/* o fechamento começa pelo que ela resolveu; sem nada marcado, uma frase neutra, sem cara de dia perdido.
   Mesma conta e mesma frase na aba Tarefas, no cartão Agora e na aba Bem-estar. */
function fraseFechamento(r, terminou) {
  if (r.total) return frasePronto(r);
  return (terminou ? "Seu dia terminou. " : "") + "Amanhã o painel começa pelo que ficou.";
}
/* há quanto tempo o cliente espera, sem culpa: "3 dias de atraso" vira "esperando há 3 dias" */
function esperaDe(it) {
  var m = /^(\d+) dias? de atraso$/.exec(it.selo || "");
  return m ? (it.rascunho ? "retorno atrasado há " : "esperando há ") + plural(+m[1], "dia", "dias") : (it.motivo || "");
}
/* em poucas palavras, o que o cliente espera (o nome sozinho não diz nada) */
function oQueEspera(it) {
  var t = it.acao.tipo;
  if (it.segue) return "retorno: " + it.segue;
  if (t === "email") return it.rascunho ? "falta mandar o e-mail" : "e-mail sem resposta";
  if (t === "contato") return "retorno combinado";
  if (t === "tarefa") return it.motivo || "";
  return "";
}
/* sobra de 17/12: o mesmo cliente aparecia em até quatro linhas no Fechar o dia. Cada cliente fica numa linha só, com o nome
   dele em negrito e o que fica de cada item embaixo; quem tem urgente aparece só nos urgentes (revisor, 18/12) */
function nomeDoItem(it) {
  var t = it.acao.tipo;
  if (t === "tarefa") return it.motivo || it.titulo;
  if (t === "pos") return String(it.motivo || "").split(",")[0] || it.titulo;
  if (t === "problema") return it.titulo.replace(/^Resolver o problema de /, "");
  return it.titulo;
}
function oQueFica(it) {
  var t = it.acao.tipo;
  if (t === "tarefa") return it.titulo;
  if (t === "problema") return "Problema aberto" + (it.motivo ? ": " + it.motivo.charAt(0).toLowerCase() + it.motivo.slice(1).replace(/\.$/, "") : "");
  if (t === "pos") return "Registrar a reunião de " + (String(it.motivo || "").split(", ")[1] || "");
  return "";
}
function textoDoItem(it, urgente) {
  var o = oQueFica(it);
  if (o) return o + (/de atraso$/.test(it.selo || "") ? ", " + esperaDe(it) : "");
  if (urgente) { var q = oQueEspera(it); q = q ? q.charAt(0).toUpperCase() + q.slice(1) : ""; return (q ? q + ", " : "") + esperaDe(it); }
  /* o motivo do item diz por quê; retorno combinado não vale para todo mundo (revisor, 17/12) */
  return it.segue ? "Retorno: " + it.segue : it.acao.tipo === "email" && !it.rascunho ? "E-mail: " + it.motivo : it.motivo;
}
function porCliente(its, urgente) {
  var linhas = [], de = {};
  its.forEach(function (it) {
    var chave = it.acao.contato_id ? "c" + it.acao.contato_id : "n" + nomeDoItem(it);
    if (!de[chave]) { de[chave] = { nome: nomeDoItem(it), partes: [], n: 0 }; linhas.push(de[chave]); }
    de[chave].partes.push(textoDoItem(it, urgente && it.prioridade === "urgente")); de[chave].n++;
  });
  return linhas;
}
function linhaQueFica(x) {
  return el("li", { "data-itens": String(x.n) }, [el("b", { text: x.nome })].concat(x.partes.filter(Boolean).map(function (p) { return el("span", { "class": "m", text: p }); })));
}
/* clientes com algum urgente: o que fica deles vai todo para a linha dos urgentes (menos o e-mail de quem ela contatou, que tem botão próprio) */
function clientesUrgentes(r) {
  var c = {}; r.ficam.forEach(function (it) { if (it.prioridade === "urgente" && it.acao.contato_id) c[it.acao.contato_id] = 1; }); return c;
}
function daLinhaUrgente(r) {
  var c = clientesUrgentes(r);
  return function (it) { return it.prioridade === "urgente" || (!!c[it.acao.contato_id] && !emailDeQuemContatou(it)); };
}
/* os urgentes que vão ficar para amanhã, em destaque antes de confirmar (não bloqueia o fechamento) */
function urgentesQueFicam(r) {
  var its = r.ficam.filter(daLinhaUrgente(r)), n = its.filter(function (it) { return it.prioridade === "urgente"; }).length;
  if (!n) return null;
  its.sort(function (a, b) { return (b.prioridade === "urgente") - (a.prioridade === "urgente"); });
  var linhas = porCliente(its, true);
  return el("section", { "class": "ficam-urg", "aria-label": "Urgentes que ficam para amanhã" }, [
    /* usuária de teste (18/12): "13 urgentes" e mais os outros não davam o total; a linha é por cliente, o título conta clientes */
    el("p", { "class": "ficam-tit" }, [selo("urgente", plural(linhas.length, "cliente com urgente fica", "clientes com urgente ficam") + " para amanhã")]),
    el("ul", null, linhas.map(linhaQueFica))
  ]);
}
/* usuária de teste (15/12, Quitanda do Ipê): ligou para o cliente e o e-mail dele ficou sem resposta, sem ninguém avisar.
   O urgente já está na lista dos urgentes que ficam. */
function emailDeQuemContatou(it) { return it.contatado_hoje && it.prioridade !== "urgente" && !it.segue; }
function emailsDeQuemContatou(r) {
  var its = r.ficam.filter(emailDeQuemContatou);
  return its.length ? el("section", { "class": "contatou-email", k: "fechar-emails", "aria-label": "E-mails parados de quem você contatou hoje" }, [
    el("p", { text: "Você contatou hoje, mas o e-mail ficou parado:" }),
    el("ul", null, its.map(function (it) {
      return el("li", null, [el("span", null, [el("b", { text: it.titulo }), el("span", { "class": "m", text: (it.rascunho ? "" : "Sem resposta: ") + it.motivo })]),
        botao(it.rascunho ? "Abrir" : "Responder", { "class": "bt quieto pequeno", k: "fechar-email:" + it.acao.conversa_id, "aria-label": (it.rascunho ? "Abrir o rascunho para " : "Responder o e-mail de ") + it.titulo }, function () { fecharFolha(); abrirItem(it); })]);
    }))]) : null;
}
/* usuária de teste (16/12): o fechamento não dizia quem ela contatou e ficou sem nada marcado. Marcar já traz o passo anotado na
   base, se houver, e volta para o fechamento */
function contatouSemPasso(r) {
  return r.sem_passo.length ? el("section", { "class": "contatou-email", k: "fechar-sem-passo", "aria-label": "Contatou hoje e ficou sem próximo passo" }, [
    el("p", { text: r.sem_passo.some(function (x) { return x.sem_data; }) ? "Contatou hoje e ficou sem próximo passo ou sem data:" : "Contatou hoje e ficou sem próximo passo:" }),
    el("ul", null, r.sem_passo.map(function (x) {
      return el("li", null, [el("span", null, [el("b", { text: x.nome }), x.sem_data ? el("span", { "class": "m", text: "Sem data: " + x.passo }) : null]), botao("Marcar", { "class": "bt quieto pequeno", k: "fechar-passo:" + x.id, "aria-label": "Marcar o próximo passo de " + x.nome },
        function () { folhaProximo({ id: x.id, proximo_passo: x.passo, proximo_data: x.data }, x.nome, folhaFecharDia); })]);
    }))]) : null;
}
/* usuária de teste (17/12): "17 itens passam para amanhã, quais?". Os urgentes e os e-mails de quem ela contatou já estão em cima; os do mesmo tipo, que a Bia
   não combinou com ninguém (parados e pedidos de nota), viram uma linha só com os nomes */
var JUNTOS = { cliente_parado: "Clientes parados", pedir_nota: "Pedir a nota" };
function quaisFicam(D, r) {
  var urgente = daLinhaUrgente(r);
  var outros = r.ficam.filter(function (it) { return !urgente(it) && !emailDeQuemContatou(it); }), acima = r.ficam.length - outros.length, juntos = {}, grupos = [];
  if (!outros.length) return null;
  var soltos = [];
  outros.forEach(function (it) {
    var b = it.id && D.blocoDe(it), nome = b && JUNTOS[b.categoria];
    if (nome && juntos[nome]) { juntos[nome].partes[0] += ", " + it.titulo; juntos[nome].n++; return; }
    if (nome) { juntos[nome] = { nome: nome, partes: [it.titulo], n: 1 }; grupos.push(juntos[nome]); return; }
    soltos.push(it);
  });
  var linhas = porCliente(soltos, false).concat(grupos);
  var dobra = el("details", { "class": "dobra quais-ficam" }, [
    el("summary", { k: "fechar-quais" }, acima ? "Ver " + (outros.length > 1 ? "os outros " + outros.length : "o outro") : "Ver quais"),
    el("ul", null, linhas.map(linhaQueFica))]);
  /* usuária de teste (17/12): no celular a lista abria atrás do botão Fechar o dia, e parecia que nada tinha aberto */
  dobra.addEventListener("toggle", function () { if (dobra.open) dobra.scrollIntoView({ block: "start" }); });
  return dobra;
}
/* usuária de teste (17/12): no dia seguinte, a surpresa de ver tudo atrasado; o aviso fica à vista, só quando algo com dia
   marcado para hoje vai atrasar (o servidor diz qual) */
function avisoAtrasa(r) {
  return r.ficam.some(function (it) { return it.vence_hoje; }) ? " O que era para hoje volta como atrasado." : "";
}
function folhaFecharDia() {
  var D = H.D, r = resolvidosDoDia(D), ficam = r.ficam.length;
  abrirFolha("Fechar o dia", [
    el("p", { "class": "resolveu", text: fraseFechamento(r, D.agoraM >= D.J.fim) }),
    r.total ? listaResolvidos(r) : null,
    urgentesQueFicam(r), emailsDeQuemContatou(r), contatouSemPasso(r),
    el("p", { "class": "nota", text: ficam ? plural(ficam, "item passa", "itens passam") + " para amanhã." + avisoAtrasa(r) + " Tudo já está gravado." : "Tudo já está gravado." }),
    quaisFicam(D, r),
    botao("Fechar o dia", { "class": "bt cheio largo", k: "fechar-sim" }, function () {
      fecharFolha(); var e = {}; r.faltam.forEach(function (it) { e[it.id] = "amanha"; }); e.fechar = "feito";
      agir("POST", "/api/hoje", { estados: e, fechado: hh(D.agoraM), rotulo: "Dia fechado" });
    })
  ]);
  /* usuária de teste (18/12): o foco no Fechar o dia, lá embaixo, abria a folha rolada para o fim; ela começa pelo que fez */
  FOLHA.scrollTop = 0;
}
function folhaPrioridades(p) {
  abrirFolha("Prioridades sugeridas", [
    el("p", { "class": "origem" }, [el("span", null, ["Sugestão do ", el("b", { text: p.origem }), ", às " + p.hora + "."])]),
    el("ol", { "class": "opcoes" }, p.itens.map(function (x, i) {
      return el("li", { "class": "papel" }, el("div", { "class": "vazio" }, [el("b", { text: (i + 1) + ". " + x.titulo }), x.porque]));
    }))
  ]);
}
function folhaAvisos(av) {
  abrirFolha(plural(av.length, "aviso", "avisos"), av.map(function (a) { return el("div", { "class": "papel vazio" }, [el("b", { text: a.titulo }), a.detalhe]); }));
}

function cartaoAgora(D, p) {
  var px = proximaAcao(D), c = D.conta;
  if (!px) {
    var fechado = p.estado.fechado, r = resolvidosDoDia(D), ficaram = r.ficam.length;
    var titulo = fechado ? fraseFechamento(r, true) : (D.naoCabe.length ? "O que falta não cabe hoje" : "Tudo visto por hoje");
    return el("section", { "class": "agora vazio" + (fechado ? " fechado" : ""), "aria-label": fechado ? "Dia fechado" : "Agora" }, [
      el("div", { "class": "agora-topo" }, el("span", { "class": "rot", text: fechado ? "Resumo do dia" : "Agora" })),
      el("h2", { text: titulo }),
      fechado ? (r.total ? listaResolvidos(r, 5) : null) : el("p", { "class": "motivo", text: "Nada pendente na agenda." }),
      fechado ? urgentesQueFicam(r) : null,
      fechado && ficaram ? el("p", { "class": "motivo", text: plural(ficaram, "item ficou", "itens ficaram") + " para amanhã." }) : null,
      fechado ? null : botao("Fechar o dia", { "class": "bt cheio", k: "ag-fechar" }, folhaFecharDia)
    ]);
  }
  var it = px.it, b = px.b, a = it.acao, urg = it.prioridade === "urgente";
  var atraso = b.tipo !== "fixo" ? D.agoraM - b.ini : 0;
  var botoes, card;
  function baixa(estado, rotulo, canal) { saiE(card, function () { H.entra = true; marcar(it.id, estado, rotulo, canal).catch(jaAvisou); }); }
  if (a.tipo === "cobranca") {
    botoes = el("div", { "class": "agora-botoes" }, [
      botao("Cobrar", { "class": "bt cheio", k: "ag-cobrar" }, function () { folhaCobranca(a.combinado_id); }),
      botao("Chegou", { k: "ag-chegou" }, function () { saiE(card, function () { H.entra = true; agir("POST", "/api/combinados/" + a.combinado_id, { cumprido: true }); }); }),
      botao("Depois", { k: "ag-depois" }, function () { folhaDepois(D, it); })
    ]);
  } else if (a.tipo === "decidir_proposta") {
    /* tarefa 18, etapa 3 (descoberta de 16/12): depois de 3 cobranças sem resposta, ela decide; não há um quarto "Sem resposta" */
    botoes = el("div", { "class": "agora-botoes" }, [
      botao("Encerrar", { "class": "bt cheio", k: "ag-encerrar" }, function () { saiE(card, function () { H.entra = true; encerrarProposta(it); }); }),
      botao("Esperar mais", { k: "ag-esperar" }, function () { baixa("feito", "Esperar mais: " + it.titulo); }),
      botao("Depois", { k: "ag-depois" }, function () { folhaDepois(D, it); })
    ]);
  } else if (a.tipo === "rever_proposta") {  /* revisor (18/12): quem não quer renovar encerra aqui mesmo */
    botoes = el("div", { "class": "agora-botoes" }, [
      botao("Rever proposta", { "class": "bt cheio", k: "ag-rever" }, function () { location.hash = "#/proposta/" + a.contato_id; }),
      botao("Encerrar", { k: "ag-encerrar" }, function () { saiE(card, function () { H.entra = true; encerrarProposta(it); }); }),
      botao("Depois", { k: "ag-depois" }, function () { folhaDepois(D, it); })
    ]);
  } else if (a.tipo === "contato") {
    botoes = el("div", { "class": "agora-botoes" }, [
      /* usuária de teste (21/12): o aviso não dizia que ficou como Ligação, e ela abria a ficha para conferir */
      /* usuária de teste (21/12): o Respondeu não pedia o que conversaram; o aviso oferece anotar, sem toque a mais para quem não quer */
      botao("Respondeu", { "class": "bt cheio", k: "ag-respondeu" }, function () { saiE(card, function () { H.entra = true; marcarContato(it, "feito").catch(jaAvisou); }); }),
      botao("Sem resposta", { k: "ag-sem" }, function () { saiE(card, function () { H.entra = true; marcarContato(it, "sem_resposta").catch(jaAvisou); }); }),
      botao("Depois", { k: "ag-depois" }, function () { folhaDepois(D, it); })
    ]);
  } else {
    var principal = { email: [it.rascunho ? "Abrir rascunho" : "Responder", function () { abrirItem(it); }], pos: ["Registrar reunião", function () { abrirItem(it); }],
      fechar: ["Fechar o dia", folhaFecharDia],
      problema: ["Resolvido", function () { baixa("feito", "Resolvido: " + it.titulo); }],
      /* tarefa 11, etapa 6: abre a mensagem pronta das duas perguntas; o registro só sai no Mandei */
      pedir_nota: ["Pedir a nota", function () { folhaWhatsApp(a.contato_id, true); }],
      evento: a.contato_id ? ["Terminou", function () { location.hash = "#/pos/" + a.evento_id; }] : ["Feito", function () { baixa("feito", "Feito: " + it.titulo); }] }[a.tipo]
      || ["Feito", function () { baixa("feito", "Feito: " + it.titulo); }];
    botoes = el("div", { "class": "agora-botoes dois" }, [
      botao(principal[0], { "class": "bt cheio", k: "ag-principal" }, principal[1]),
      botao("Depois", { k: "ag-depois", disabled: b.tipo === "fixo" ? true : null }, function () { folhaDepois(D, it); })
    ]);
  }
  var de = b.unico || b.titulo === "Tarefas" ? null : b.titulo;   /* rótulo igual ao nome da tela não diz nada */
  card = el("section", { "class": "agora" + (urg ? " urgente" : "") + (H.entra ? " entra" : ""), "aria-label": "Agora" }, [
    atraso >= 10 ? el("div", { "class": "atraso", role: "status" }, [el("span", { text: "Atrasou " + dur(atraso) }),
      botao("Reencaixar", { k: "ag-reencaixar" }, function () { agir("POST", "/api/hoje", { ref: D.agoraM, rotulo: "Reencaixado a partir de agora" }); })]) : null,
    el("div", { "class": "agora-topo" }, [el("span", { "class": "rot", text: "Agora" }), urg ? selo("urgente", it.selo || "Urgente", "Urgente") : null,
      it.prioridade === "se_der_tempo" ? selo("se_der_tempo", "Se der tempo") : null,
      b.ini > D.agoraM ? el("span", { "class": "hora", text: hh(b.ini) }) : null]),
    de ? el("p", { "class": "m", text: de }) : null,
    el("h2", null, el("button", { type: "button", "class": "agora-nome", k: "ag-nome", "aria-label": "Abrir: " + it.titulo, on: { click: function () { abrirItem(it); } } },
      [el("span", { "class": "txt", text: it.titulo }), icone("seta")])),
    el("p", { "class": "motivo", text: it.motivo }),
    it.mensagem && a.contato_id && a.tipo !== "cobranca" ? botao([el("span", { text: "Mensagem pronta" }), icone("seta", 20)], { "class": "bt largo agora-msg", k: "ag-msg" }, function () { folhaWhatsApp(a.contato_id); }) : null,
    botoes
  ]);
  H.entra = false;
  return card;
}

function caixaMarca(it, fixo) {
  var sim = it.estado !== "pendente", tentou = soTentou(it);
  var nota = it.acao.tipo === "pedir_nota", rever = it.acao.tipo === "rever_proposta", folha = daProposta(it) && !sim;
  var contato = it.acao.tipo === "contato" && !daProposta(it) && !sim;
  /* usuária de teste (28/12): depois do Sem resposta, o telefone na caixa parecia "ligar de novo"; o relógio diz "tenta depois" */
  /* usuária de teste (13/12, duas vezes): marcar "Mandar a tabela" avisava "Respondeu", e ela não respondeu nada; o aviso diz Feito */
  var nome = (nota ? (sim ? "Nota já pedida hoje: " : "Pedir a nota: ") : it.acao.tipo === "cobranca" ? "Cobrado: " : it.acao.tipo === "problema" ? "Resolvido: " : folha ? "Cobrança da proposta: " : "Feito: ") + it.titulo;
  /* revisor e usuária de teste (13/12): pedir a nota só conta com o Mandei; a caixa abre a mensagem pronta (botão, não caixa de marcar) */
  return el("button", { type: "button", "class": "marca" + (sim ? " sim" : "") + (rever ? " abre" : ""), role: nota || folha || contato ? null : "checkbox", "aria-checked": nota || folha || contato ? null : (sim ? "true" : "false"), "aria-haspopup": folha || contato ? "dialog" : null, "aria-label": tentou ? "Tentou contato: " + it.titulo : contato ? "Como foi o contato: " + it.titulo : nome, k: "marca:" + it.id,
    on: { click: function () {
      if (nota) { if (sim) avisar("Nota já pedida hoje", false); else folhaWhatsApp(it.acao.contato_id, true); return; }
      if (folha) { folhaProposta(it); return; }
      /* revisor (21/12): a caixa da lista também grava Ligação se ela tocou em Ligar ou copiou o número deste cliente (marcarContato) */
      if (contato) { folhaContato(it); return; }
      marcar(it.id, sim ? "pendente" : "feito", sim ? "Voltou para a lista: " + it.titulo : nome, "").catch(jaAvisou); } } }, el("i", null, icone(tentou ? "relogio" : rever ? "nota" : "check", 20)));
}
/* usuária de teste (17/12): o e-mail por mandar junto do retorno atrasado são duas coisas a fazer, e a linha mostra as duas (inteiro).
   No celular, "1 dia de atraso. Retorno combinado para 07/12:" ocupava a linha e cortava o que fazer */
function motivoNaLinha(it) { return String(it.motivo || "").replace("Retorno combinado para ", "Era para "); }
function linhaItem(D, it) {
  return el("li", { "class": "it " + it.prioridade + (it.estado !== "pendente" ? " pronto" : "") + (soTentou(it) ? " tentou" : "") }, [
    el("button", { type: "button", "class": "toca", k: "abre:" + it.id, on: { click: function () { abrirItem(it); } } }, [
      el("span", { "class": "txt" }, [el("span", { "class": "t", text: it.titulo }),
        /* 11/12 (vendedora, 04h18): no celular a linha do retorno atrasado quebra em 2 linhas e não corta antes da data */
        /* 12/12 (revisor, 05h36): com os dois tempos de espera, a linha também quebra em 2, sem perder o assunto */
        el("span", { "class": "m" + (/(^|\. )Retorno combinado/.test(it.motivo || "") || / do seu horário$/.test(it.selo || "") || it.acao.tipo === "problema" || it.acao.negocio_id ? " m2" : "") + (it.rascunho ? " inteiro" : "") }, [soTentou(it) ? "Tentou contato. " : it.selo && it.estado === "pendente" ? it.selo + ". " : "", motivoNaLinha(it)])]), icone("seta", 18)]),
    caixaMarca(it)
  ]);
}
function linhaBloco(D, b) {
  var p = D.pend(b), fixo = b.tipo === "fixo", it0 = b.itens[0];
  var pr = fixo ? "hoje" : ["urgente", "hoje", "se_der_tempo"][Math.min.apply(null, p.map(function (x) { return ORDEM_PRIO[x.prioridade]; }).concat([2]))];
  var atrasado = !fixo && b.ini < D.agoraM;
  var eAgora = !!(H.px && H.px.b === b); /* a agenda aponta a mesma primeira coisa do cartão Agora */
  var hora = fixo
    ? el("div", { "class": "h" }, [hh(b.ini), el("small", { text: hh(b.fim) })])
    : el("button", { type: "button", "class": "h", k: "hora:" + b.id, "aria-label": "Mudar horário: " + b.titulo + ", " + hh(b.ini) + (atrasado ? ", atrasado" : ""), on: { click: function () { folhaMover(D, b); } } }, hh(b.ini));
  var cx;
  if (b.unico || fixo) {
    cx = el("div", { "class": "cx" }, el("div", { "class": "cab" }, [
      el("button", { type: "button", "class": "toca", k: "abre:" + it0.id, on: { click: function () { abrirItem(it0); } } }, [
        el("span", { "class": "txt" }, [el("span", { "class": "t" }, [fixo ? el("span", { "class": "ic-fixo" }, icone("agenda", 16)) : null, b.titulo === it0.titulo ? it0.titulo : b.titulo]),
          el("span", { "class": "m" }, [eAgora ? selo("sim", "Agora") : null, pr === "urgente" ? selo("urgente", it0.selo || "Urgente", "Urgente") : null, it0.motivo])]), icone("seta", 18)]),
      fixo && !it0.acao.contato_id ? null : (fixo ? null : caixaMarca(it0, fixo))
    ]));
  } else {
    var aberto = !!H.aberto[b.id];
    var dentro = el("ul", { "class": "itens", id: "itens-" + b.id.replace(/[^a-z0-9-]/gi, "") , hidden: aberto ? null : true }, b.itens.filter(function (x) { return x.estado !== "amanha"; }).map(function (x) { return linhaItem(D, x); }));
    if (aberto) dentro.appendChild(el("li", null, el("button", { type: "button", "class": "mudar-h", k: "mudarh:" + b.id, on: { click: function () { folhaMover(D, b); } } }, "Mudar horário do bloco")));
    cx = el("div", { "class": "cx" }, [
      el("button", { type: "button", "class": "cab", "aria-expanded": aberto ? "true" : "false", "aria-controls": dentro.id, k: "bloco:" + b.id,
        on: { click: function () { H.aberto[b.id] = !aberto; pintar(); } } }, [
        el("span", { "class": "tx" }, [el("span", { "class": "t", text: b.titulo }),
          el("span", { "class": "m" }, [eAgora ? selo("sim", "Agora") : null, pr === "urgente" ? selo("urgente", "Urgente") : (pr === "se_der_tempo" ? selo("se_der_tempo", "Se der tempo") : null),
            /* o nome da tarefa de agora já está no cartão Agora: aqui só o selo e quantas faltam */
            el("span", { "class": "nw", text: plural(p.length, "pendente", "pendentes") })])]),
        el("span", { "class": "icb" }, icone("baixo", 20))]),
      dentro
    ]);
  }
  return el("li", { "class": "l " + (fixo ? "fixo " : "") + pr + (atrasado ? " atrasado" : "") }, [hora, cx]);
}
function agendaDoDia(D) {
  var L = [];
  D.linhas.forEach(function (b) { L.push({ t: b.ini, no: linhaBloco(D, b) }); });
  if (D.J.a0 != null && D.J.a1 > D.base) L.push({ t: D.J.a0, no: el("li", { "class": "l almoco" }, [el("div", { "class": "h", text: hh(D.J.a0) }), el("div", { "class": "vago" }, el("span", { text: "Almoço" }))]) });
  /* a faixa Livre que começa onde um compromisso termina não repete a hora (ela já aparece embaixo do compromisso) */
  var fins = {}; D.linhas.forEach(function (b) { if (b.tipo === "fixo") fins[b.ini + b.dur] = 1; });
  D.livres.forEach(function (l) { L.push({ t: l[0] + 0.5, no: el("li", { "class": "l livre" }, [el("div", { "class": "h", text: fins[l[0]] ? "" : hh(l[0]) }), el("div", { "class": "vago", text: "Livre até " + hh(l[1]) })]) }); });
  L.sort(function (a, b) { return a.t - b.t; });
  return el("ol", { "class": "linha", "aria-label": "Agenda de hoje" }, L.map(function (x) { return x.no; }));
}
function listaFiltrada(D) {
  var f = H.filtro;
  var its = D.todos.filter(function (it) {
    var b = D.blocoDe(it); if (!b || b.tipo === "fixo") return false;
    return f === "feito" ? (it.estado === "feito" || it.estado === "sem_resposta") : (it.estado === "pendente" && it.prioridade === f);
  });
  var titulo = { urgente: "Só urgentes", hoje: "Só de hoje", se_der_tempo: "Só se der tempo", feito: "Já feitos" }[f] + ": " + (f === "feito" ? D.conta.feito + (D.conta.tentou ? ". Tentou contato: " + D.conta.tentou : "") : its.length);
  var aviso = H.avisoNaLista ? avisoNoFluxo("", "filtro-aviso") : null;
  if (!aviso) H.avisoNaLista = false;
  return el("section", { "class": "filtro", "aria-label": titulo }, [
    el("div", { "class": "filtro-cab" }, [el("span", { text: titulo }), el("button", { type: "button", "class": "ligacao", k: "filtro-sair", on: { click: function () { H.avisoNaLista = false; H.filtro = null; pintar(); } } }, "Ver tudo")]),
    aviso,
    its.length ? el("ul", { "class": "itens" }, its.map(function (it) {
      var b = D.blocoDe(it);
      var li = linhaItem(D, it);
      /* usuária de teste (15/12): em Já feitos a hora prevista parecia a hora em que ela fez */
      if (f !== "feito") li.insertBefore(el("span", { "class": "hora-it", text: b.ini != null ? hh(b.ini) : "" }), li.firstChild);
      return li;
    })) : el("p", { "class": "vazio", text: "Nada aqui." })
  ]);
}
function contador(D, tipo, classe, rot, n, extra) {
  var ativo = H.filtro === tipo;
  return el("button", { type: "button", "class": "conta " + classe + (ativo ? " ativo" : ""), "aria-pressed": ativo ? "true" : "false", k: "conta-" + tipo,
    on: { click: function () {
      H.filtro = ativo ? null : tipo;
      /* usuária de teste (22/12): tocou em Feito, e a lista ficava embaixo do cartão Agora, tapada pelo aviso do Mandei.
         A tela vai até a lista, e o aviso entra nela com o Desfazer, que no celular é o único (revisor, 22/12) */
      H.avisoNaLista = !!H.filtro;
      pintar().then(function () { var s = document.querySelector("section.filtro"); if (s && H.filtro) s.scrollIntoView({ block: "start" }); });
    } } }, [el("span", { "class": "n" }, [String(n), extra || null]), el("span", { "class": "r", text: rot })]);
}
function fichaCurta(cid) {
  var resumo = el("summary", { k: "ficha-curta" }, "Ficha do cliente");
  var dentro = el("div", { "class": "dentro" }, el("p", { "class": "nota", text: "Carregando a ficha." }));
  var caixa = el("details", { "class": "ficha-curta", "aria-label": "Ficha do cliente", open: H.fichaFechada ? null : true }, [resumo, dentro]);
  caixa.addEventListener("toggle", function () { H.fichaFechada = !caixa.open; });
  api("GET", "/api/clientes/" + cid).then(function (f) {
    resumo.textContent = "Ficha de " + f.nome;
    limpar(dentro);
    junta(dentro, [
      /* 12/12 (usuária de teste, 06h13: "procurei um Ligar em Tarefas"): Ligar junto do Copiar; quem pediu para não ser
         chamado fica sem os dois, como na ficha */
      f.telefone && !(f.nao_chamar || f.pode_ligar === false) ? el("div", { "class": "proximo" }, [el("div", { "class": "tx" }, [el("div", { "class": "nota", text: "Telefone" }), el("b", { text: f.telefone })]),
        link("Ligar", "tel:" + f.telefone.replace(/[^\d+]/g, ""), { "class": "bt quieto pequeno", k: "ligar-tel", "aria-label": "Ligar para " + f.telefone, on: { click: function () { LIGOU = f.id; } } }),
        botao("Copiar", { "class": "bt quieto pequeno", k: "copiar-tel", "aria-label": "Copiar número " + f.telefone }, function () { LIGOU = f.id; copiar(f.telefone); })]) : null,
      el("dl", { "class": "dl" }, [
        el("dt", { text: "Próximo" }), el("dd", { text: f.proximo_passo ? f.proximo_passo + (f.proximo_rotulo ? ", " + f.proximo_rotulo.toLowerCase() : "") : f.espera_proposta ? linhaEspera(f.espera_proposta) : "Sem próximo passo" }),
        el("dt", { text: "Pedidos" }), el("dd", { text: f.pedidos.ultimo ? "Último em " + f.pedidos.ultimo.data_rotulo + ", " + f.pedidos.ultimo.valor_rotulo + ". " + plural(f.pedidos.quantidade, "pedido", "pedidos") + " em 12 meses." : "Nenhum pedido no Bling." }),
        el("dt", { text: "Último contato" }), el("dd", { text: f.ultimo_rotulo })
      ]),
      link("Abrir ficha completa", "#/clientes/" + cid, { "class": "ligacao", k: "abrir-ficha" })
    ]);
  }, function () { limpar(dentro); });
  return caixa;
}
/* celular (pedido da vendedora, 09/12 18h): só o telefone do cliente do Agora e Copiar, numa linha. Usuária de teste (21/12):
   "Copiar" na ficha e "Copiar número" aqui pareciam coisas diferentes; o nome é um só, o da ficha, que cabe ao lado do Ligar */
function linhaTelefone(cid) {
  var caixa = el("div", { "class": "tel-curto", hidden: true });
  api("GET", "/api/clientes/" + cid).then(function (f) {
    if (!f.telefone || f.nao_chamar || f.pode_ligar === false) return;
    junta(caixa, [el("span", null, [el("span", { "class": "nota", text: f.nome ? "Telefone de " + f.nome : "Telefone" }), el("b", { text: f.telefone })]),
      link("Ligar", "tel:" + f.telefone.replace(/[^\d+]/g, ""), { "class": "bt quieto pequeno", k: "ligar-tel", "aria-label": "Ligar para " + f.telefone, on: { click: function () { LIGOU = f.id; } } }),
      botao("Copiar", { "class": "bt quieto pequeno", k: "copiar-tel", "aria-label": "Copiar número " + f.telefone }, function () { LIGOU = f.id; copiar(f.telefone); })]);
    caixa.hidden = false;
  }, function () {});
  return caixa;
}
/* alvo: o texto na tela. Sem licença para copiar, ele já fica marcado (usuária de teste, 21/12) */
function copiar(texto, oque, alvo) {
  function ok() { avisar("Copiado", false); }
  function falhou() {
    if (alvo && window.getSelection) { window.getSelection().selectAllChildren(alvo); avisar("Não deu para copiar. O texto ficou marcado: copie com o menu.", false); }
    else avisar("Não deu para copiar. Selecione " + (oque || "o número") + ".", false);
  }
  if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(texto).then(ok, falhou);
  else falhou();
}

/* ------------------------------------------------------------------ dashboard: resumo de cada área
   Ordem dada pela vendedora (tarefa 14): Hoje, Caixa, Clientes, Agenda, Funil. Cada cartão diz o número
   e uma frase para decidir sem abrir; o cartão inteiro abre o módulo. */
function cartaoArea(k, ic, titulo, num, frase, destino, urgente) {
  var attrs = { "class": "cartao-area" + (urgente ? " urgente" : "") + (num === 0 ? " zerado" : ""), k: "res-" + k };
  var filhos = [el("span", { "class": "ca-topo" }, [icone(ic, 18), titulo]), el("span", { "class": "ca-num", text: String(num) }), el("span", { "class": "ca-frase", text: frase })];
  if (typeof destino === "function") return el("button", Object.assign({ type: "button", on: { click: destino } }, attrs), filhos);
  return el("a", Object.assign({ href: destino }, attrs), filhos);
}
function resumoAreas(D) {
  var ct = ESTADO.contadores || {}, c = D.conta, px = proximaAcao(D);
  var falta = totalTarefas(c);   /* mesma conta do menu e do Início */
  var fixos = D.linhas.filter(function (b) { return b.tipo === "fixo" && b.ini + b.dur > D.agoraM; });
  var prox = fixos[0];
  return el("nav", { "class": "resumo", "aria-label": "Resumo das áreas" }, [
    el("h2", { "class": "resumo-t", text: "Resumo do dia" }),
    cartaoArea("hoje", "tarefa", "Tarefas de hoje", falta,
      falta ? ((c.urgente ? plural(c.urgente, "urgente", "urgentes") + ". " : "") + (px ? "Primeira: " + px.it.titulo : "")) || "Veja o dia em horários" : "Nada urgente pendente",
      function () { var t = document.getElementById("t-agenda"); if (t) { t.setAttribute("tabindex", "-1"); t.scrollIntoView({ behavior: semMovimento() ? "auto" : "smooth", block: "start" }); t.focus({ preventScroll: true }); } },
      c.urgente > 0),
    cartaoArea("caixa", "caixa", "E-mail", ct.caixa || 0, ct.caixa ? plural(ct.caixa, "pessoa esperando resposta", "pessoas esperando resposta") : "Ninguém esperando resposta", "#/caixa", false),
    cartaoArea("clientes", "clientes", "Clientes", ct.clientes || 0, ct.clientes ? plural(ct.clientes, "retorno atrasado", "retornos atrasados") : "Nenhum retorno atrasado", "#/clientes", (ct.clientes || 0) > 0),
    cartaoArea("agenda", "agenda", "Agenda", fixos.length, prox ? "Próximo: " + hh(prox.ini) + ", " + prox.titulo : "Sem compromissos no resto do dia", "#/agenda", false),
    cartaoArea("funil", "funil", "Funil", ct.funil || 0, ct.funil ? plural(ct.funil, "negócio parado", "negócios parados") : "Todos os negócios andando", "#/funil", false)
  ]);
}
/* no alto de Tarefas, o que o Feito não conta: tentativas e quem mais ela contatou. Usuária de teste (17/12: "não diz quem" e "o
   Rafael que não atendeu sumiu dos pendentes"): um só vem pelo nome, e a tentativa diz que volta amanhã */
function maisContatos(r) {
  function quem(l) { return l.length === 1 ? l[0].titulo : plural(l.length, "cliente", "clientes"); }
  var p = [], volta = r.tentou.filter(function (it) { return it.como === "tentou" && /^c-/.test(it.id || ""); }).length;
  if (r.tentou.length) p.push("Tentou contato: " + quem(r.tentou) + (volta ? (volta === r.tentou.length ? ", volta" + (volta > 1 ? "m" : "") + " amanhã" : ", " + volta + (volta > 1 ? " voltam" : " volta") + " amanhã") : "") + ".");
  if (r.outros.length) p.push("Também contatou: " + quem(r.outros) + ".");
  return p.length ? el("span", { "class": "falta-mais", k: "mais-contatos", text: p.join(" ") }) : null;
}
TELAS.hoje = function (args) {
  /* vindo da ficha (#/hoje/<bloco>): o bloco já aberto e à vista, uma vez só (fechar depois continua valendo) */
  var abrir = args && args[0] ? decodeURIComponent(args[0]) : "";
  if (abrir) args[0] = "";
  return api("GET", "/api/hoje").then(function (p) {
    H.plano = p;
    /* usuária de teste (17/12): o painel ficou aberto e de manhã a tela ainda vinha filtrada como na véspera */
    if (H.dia && H.dia !== p.data) { H.filtro = null; H.aberto = {}; }
    H.dia = p.data;
    if (abrir) {
      H.aberto[abrir] = true;
      setTimeout(function () { var b = document.querySelector('[data-k="bloco:' + CSS.escape(abrir) + '"]'); if (b) b.scrollIntoView({ block: "center" }); }, 0);
    }
    var D = montarDia(p); H.D = D;
    if (D.refNula) api("POST", "/api/hoje", { inicial: true, ref: D.agoraM }).catch(function () {});
    var c = D.conta;
    var feitoPct = c.total ? Math.round(100 * c.feito / c.total) : 0;
    var barraI = el("i"); barraI.style.width = feitoPct + "%";
    var cab = el("header", { "class": "topo" }, el("div", { "class": "topo-dentro topo-hoje" }, [
      el("div", { "class": "topo-linha" }, [el("h1", { tabindex: "-1", id: "titulo-tela", text: p.dia_rotulo }), el("span", { "class": "relogio", text: p.agora })].concat(botoesTopo())),
      el("div", { "class": "contas", role: "group", "aria-label": "Filtrar a agenda" }, [
        contador(D, "urgente", "urg" + (c.urgente ? " tem" : ""), "Urgente", c.urgente),
        contador(D, "hoje", "hoje", "Hoje", c.hoje),
        /* a soma precisa fechar: o que não é urgente nem de hoje aparece com nome, só quando existe */
        !p.estado.fechado && c.extra ? contador(D, "se_der_tempo", "extra", "Se der tempo", c.extra) : null,
        /* dia fechado: o que ficou foi para amanhã, então "1 de 1" confundia; mostra só quantos foram feitos hoje */
        p.estado.fechado ? contador(D, "feito", "feito", "Feito hoje", c.feito)
          : (function () { var b = contador(D, "feito", "feito", "Feito", c.feito, el("small", { text: " de " + c.total })); b.appendChild(el("span", { "class": "barra-dia", "aria-hidden": "true" }, barraI)); return b; })()
      ]),
      el("div", { "class": "falta" }, [p.estado.fechado ? el("span", null, ["Dia fechado às ", el("b", { text: p.estado.fechado })])
          : el("span", null, ["Faltam ", el("b", { text: dur(c.falta) }), " de tarefas"]),
        maisContatos(resolvidosDoDia(D)),
        !p.estado.fechado && D.naoCabe.length ? el("button", { type: "button", "class": "nao-cabe", k: "nao-cabe", on: { click: function () {
          var e = {}; D.naoCabe.forEach(function (b) { D.pend(b).forEach(function (it) { e[it.id] = "amanha"; }); });
          agir("POST", "/api/hoje", { estados: e, rotulo: "O que não coube foi para amanhã" });
        } } }, plural(D.naoCabe.length, "bloco não cabe", "blocos não cabem") + ": para amanhã") : null,
        /* fechar o dia sem rolar: no celular o bloco do fechamento fica no fim da agenda */
        p.estado.fechado ? null : botao("Fechar o dia", { "class": "bt contorno pequeno", k: "topo-fechar" }, folhaFecharDia)])
    ]));
    var px = proximaAcao(D); H.px = px;
    var agora = cartaoAgora(D, p);
    /* uma primeira coisa só: o cartão Agora. As prioridades sugeridas ficam em Reorganizar. */
    var linhasAux = p.avisos.length ? el("div", { "class": "atalhos" }, [
      el("button", { type: "button", "class": "linha-aviso", k: "avisos", on: { click: function () { folhaAvisos(p.avisos); } } },
        [el("span", { "class": "q", text: p.avisos.length }), p.avisos.length === 1 ? "aviso" : "avisos", icone("seta", 18)])
    ]) : null;
    var agenda = el("section", { "class": "sec", "aria-labelledby": "t-agenda" }, [
      el("div", { "class": "sec-t" }, [el("h2", { id: "t-agenda", text: "Agenda até " + hh(D.J.fim) }),
        el("button", { type: "button", "class": "bt quieto pequeno", k: "reorganizar", on: { click: function () { folhaReorganizar(D); } } }, "Reorganizar")]),
      H.filtro ? listaFiltrada(D) : agendaDoDia(D)
    ]);
    /* no computador a ficha curta vem depois dos avisos; no celular o telefone vem logo abaixo do cartão Agora */
    var largoT = window.matchMedia("(min-width:900px)").matches, cidT = px && px.it.acao.contato_id;
    var dir = el("div", { "class": "hoje-dir" }, [CUMPRIR && CUMPRIR.cliente ? perguntaCombinado(CUMPRIR, CUMPRIR.cliente) : null, agora, cidT && !largoT ? linhaTelefone(cidT) : null, linhasAux, cidT && largoT ? fichaCurta(cidT) : null]);
    return [cab, el("main", null, el("div", { "class": "hoje-grade" }, [
      dir, agenda
    ]))];
  });
};
/* o relógio anda: a tela Hoje se atualiza a cada minuto quando nada está aberto */
setInterval(function () {
  if ((ESTADO.telaNome === "hoje" || ESTADO.telaNome === "inicio") && !(FOLHA && FOLHA.open) && document.visibilityState === "visible" && !document.querySelector("body.arrasto")) atualizar();
}, 60000);
