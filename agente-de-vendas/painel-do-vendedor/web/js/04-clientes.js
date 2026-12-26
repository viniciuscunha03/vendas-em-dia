/* ===================================================================== CLIENTES E FICHA
   Tarefa 14: cara de ferramenta de clientes. Computador: lista à esquerda (busca no alto, grupos
   "Retorno atrasado", "Sem próximo passo", "Próximos contatos" e "Não chamar", nesta ordem) e a ficha à direita; sem cliente
   escolhido, abre o de retorno mais atrasado. Celular: lista e ficha em tela cheia, como antes. */
var CL = { q: "", aberto: null };
/* 09/12 15h (Bia confundiu os números): "há 17 dias" é o último contato; "atrasado 6 dias" é o retorno combinado */
function ultimoContato(r) { return !r || /^nunca/i.test(r) ? "nenhum contato ainda" : "último contato " + r.charAt(0).toLowerCase() + r.slice(1); }
function rotuloRetorno(r, atrasado) { return atrasado && /^Atrasado/.test(r) ? "Retorno a" + r.slice(1) : r; }
/* 11/12 (vendedora, 04h18): o atraso mostra o combinado e a data, igual a Tarefas; a data vem antes do texto longo */
function linhaAtraso(x) { return x.proximo_rotulo + ". " + (x.retorno_motivo || x.proximo_passo || "próximo contato"); }
function combinadoPara(iso) { var p = String(iso || "").split("-"); return p.length === 3 ? ", combinado para " + p[2] + "/" + p[1] : ""; }
/* sobra de 19/12 (usuária de teste e revisor): depois da proposta, sem passo, a lista e a ficha dizem que espera a resposta e o
   dia em que a cobrança aparece em Tarefas (o servidor decide pelo mesmo critério de Tarefas) */
function sugerida(x) { return !x.encerrado && !x.atrasado && !x.proximo_passo && !x.proximo_rotulo && !!x.passo_sugerido; }
function quandoCobrar(e) { var r = e && e.cobrar_rotulo; return !r ? "" : r === "Hoje" ? "hoje" : r === "Amanhã" ? "amanhã" : "em " + r; }
/* revisor (20/12): o verbo segue o que Tarefas vai pedir naquele dia (cobrar, rever a proposta vencida ou decidir se encerra) */
var VERBO_ESPERA = { cobrar: "cobrar", rever: "rever a proposta", decidir: "decidir se encerra" };
function linhaEspera(e) { var q = quandoCobrar(e); return "Esperando a proposta" + (q ? ", " + (VERBO_ESPERA[e.acao] || "cobrar") + " " + q : ""); }
function fraseEspera(e, pessoa) {
  var q = quandoCobrar(e), hoje = e.cobrar_rotulo === "Hoje", onde = "em Tarefas" + (e.onde ? ", em " + e.onde : ""), quem = String(pessoa || "").split(" ")[0] || "o cliente";
  if (e.acao === "rever") return hoje ? "A proposta venceu: reveja hoje " + onde : "Sem resposta, Tarefas pede " + q + " para rever a proposta vencida";
  if (e.acao === "decidir") return hoje ? "Três cobranças sem resposta: decida hoje se encerra, " + onde : "Três cobranças sem resposta: Tarefas pergunta " + q + " se encerra";
  return hoje ? "A cobrança está hoje " + onde : "Se " + quem + " não responder, a cobrança aparece em Tarefas " + q;
}
function linhaCliente(x, ativa) {
  return el("li", null, el("a", { "class": "lin cli" + (ativa ? " ativa" : "") + (x.atrasado && !x.encerrado ? " atrasado" : ""), href: "#/clientes/" + x.id, k: "cli:" + x.id, "aria-current": ativa ? "true" : null }, [
    el("div", { "class": "tx" }, [
      el("div", { "class": "t1" }, [el("span", { "class": "nome", text: x.nome }),
        x.novo ? el("span", { "class": "selo sim", k: "cli-novo:" + x.id, text: "Novo" }) : null]),
      el("div", { "class": "b", text: (x.nome !== x.pessoa ? x.pessoa + ", " : "") + ultimoContato(x.ultimo_rotulo) }),
      /* usuária de teste (13/12): achado pelo segundo contato, a linha diz por quê */
      x.achado ? el("div", { "class": "b achado", k: "cli-achado:" + x.id, text: x.achado }) : null,
      /* usuária de teste e revisor (20/12): a sugestão longa perdia o que importa ("1000 caixas"); duas linhas, como o atraso */
      el("div", { "class": "b" + (x.atrasado && !x.encerrado ? " atrasado" : sugerida(x) ? " sugerido" : ""), k: sugerida(x) ? "cli-sugestao:" + x.id : null }, x.encerrado ? "Não chamar" : x.atrasado ? [icone("alerta", 14), linhaAtraso(x)] : (x.proximo_passo || x.proximo_rotulo ? (x.proximo_rotulo ? x.proximo_rotulo + ": " : "Sem data: ") + (x.proximo_passo || "próximo contato") : x.passo_sugerido ? "Sugestão para " + x.passo_sugerido.data_rotulo + ": " + x.passo_sugerido.passo
        : x.espera_proposta ? linhaEspera(x.espera_proposta) : "Sem próximo passo")),
      /* usuária de teste (20/12): com passo marcado, a proposta sem resposta sumia da lista; vem depois do passo (revisor) */
      x.proximo_passo && x.espera_proposta && quandoCobrar(x.espera_proposta) && !x.encerrado && !/proposta|or[cç]amento|tabela/i.test(x.proximo_passo) ?
        el("div", { "class": "b", k: "cli-proposta:" + x.id, text: "Proposta sem resposta: " + (VERBO_ESPERA[x.espera_proposta.acao] || "cobrar") + " " + quandoCobrar(x.espera_proposta) }) : null
    ]), icone("seta", 18)]));
}
/* a lista em grupos, na ordem do servidor (atrasados primeiro, do mais atrasado para o menos) */
function gruposClientes(clientes, ativa) {
  /* usuária de teste (15/12: "sem próximo passo foi lá para o fim da lista, tenho medo de esquecer"): grupo próprio, antes dos
     que já têm data */
  var gs = [["atrasado", "Retorno atrasado"], ["sem", "Sem próximo passo marcado ou sem data"], ["proximos", "Próximos contatos"], ["encerrado", "Não chamar"]];
  var de = function (x) { return x.encerrado ? "encerrado" : x.atrasado ? "atrasado" : x.proximo_data || (!x.proximo_passo && x.espera_proposta) ? "proximos" : "sem"; };  /* passo sem data não aparece em dia nenhum (usuária de teste, 17/12) */
  var saida = [];
  gs.forEach(function (g) {
    var xs = clientes.filter(function (x) { return de(x) === g[0]; });
    if (!xs.length) return;
    var id = "cl-g-" + g[0];
    saida.push(el("h2", { "class": "cl-grupo" + (g[0] === "atrasado" ? " urgente" : ""), id: id }, [g[0] === "atrasado" ? icone("alerta", 16) : null, g[1], el("span", { "class": "n", text: String(xs.length) })]));
    saida.push(el("ul", { "class": "lista", "aria-labelledby": id }, xs.map(function (x) { return linhaCliente(x, x.id === ativa); })));
  });
  return saida;
}
function resumoClientes(r) {
  var atrasados = r.clientes.filter(function (x) { return x.atrasado && !x.encerrado; }).length;
  return plural(r.total, "cliente", "clientes") + (atrasados ? ", " + plural(atrasados, "retorno atrasado", "retornos atrasados") : "");
}
function listaClientes(r, ativa) {
  var busca = el("input", { type: "search", id: "cl-q", value: CL.q, placeholder: "Nome, loja ou e-mail", autocomplete: "off", k: "cl-q" });
  var corpo = el("div", { "class": "cl-corpo", id: "cl-lista" }, gruposClientes(r.clientes, ativa));
  var t = null;
  busca.addEventListener("input", function () {
    clearTimeout(t);
    t = setTimeout(function () {
      CL.q = busca.value;
      api("GET", "/api/clientes" + qs({ q: CL.q })).then(function (r2) {
        limpar(corpo); junta(corpo, gruposClientes(r2.clientes, ativa));
        var tot = document.getElementById("cl-total"); if (tot) tot.textContent = resumoClientes(r2);
        if (!r2.total) corpo.appendChild(el("p", { "class": "papel vazio", role: "status", text: "Ninguém com esse nome. Confira a grafia ou busque pela loja." }));
      });
    }, 120);
  });
  return el("div", { "class": "sec" }, [el("div", { "class": "busca-caixa" }, [el("label", { "for": "cl-q", "class": "so-leitor", text: "Buscar cliente" }), icone("busca", 20), busca]),
    r.clientes.length || CL.q ? corpo : el("div", { "class": "papel vazio" }, [el("b", { text: "Nenhum cliente ainda" }), "Os clientes chegam pelos pedidos do Bling."])]);
}
TELAS.clientes = function (args) {
  var id = args[0] ? parseInt(args[0], 10) : null;
  var largo = window.matchMedia("(min-width:900px)").matches;
  /* 10/12 18h (vendedora, 17h24): no celular a ficha abre do topo, mesmo tocando num cliente lá embaixo da lista */
  if (id && !largo) { if (CL.aberto !== id) { CL.aberto = id; window.scrollTo(0, 0); } return telaFicha(id); }
  if (!id && !largo) CL.aberto = null;
  return api("GET", "/api/clientes" + qs({ q: CL.q })).then(function (r) {
    if (!largo) return [topo("Clientes", el("p", { "class": "sub-topo", id: "cl-total", text: resumoClientes(r) })), el("main", null, listaClientes(r, null))];
    /* no computador, sem cliente escolhido, a ficha do retorno mais atrasado já vem aberta */
    /* usuária de teste (26/12): registrou na ficha que abriu sozinha e, ao desenhar de novo, a lista tinha mudado de ordem e
       a ficha pulava para outro cliente. Depois de uma ação, fica a mesma ficha enquanto ela estiver na lista */
    if (!id && ESTADO.repintando && CL.aberto && r.clientes.some(function (c) { return c.id === CL.aberto; })) id = CL.aberto;
    if (!id && r.clientes.length) id = r.clientes[0].id;
    if (CL.aberto !== id) { CL.aberto = id; window.scrollTo(0, 0); }
    var lado = el("div", { "class": "lado-lista" }, [el("p", { "class": "cl-total", id: "cl-total", text: resumoClientes(r) }), listaClientes(r, id)]);
    if (!id) return [topo("Clientes"), el("main", null, el("div", { "class": "dois-paineis cl-ferramenta" }, [lado,
      el("div", { "class": "papel vazio", role: "status" }, [el("b", { text: "Nenhum cliente ainda" }), "Os clientes chegam pelos pedidos do Bling."])]))];
    return telaFicha(id, lado);
  });
};

var ICONE_TIPO = { anotacao: "nota", reuniao: "reuniao", ligacao: "tel", email: "email", whatsapp: "whats", tarefa: "tarefa", pedido: "pedido" };
function reaisBR(v) { return "R$ " + Number(v || 0).toFixed(2).replace(".", ",").replace(/\B(?=(\d{3})+(?!\d))/g, "."); }
/* 09/12 15h (devolução do Vini): a ficha é uma coluna só, de cima para baixo, e cada dado aparece uma vez.
   1. Cabeçalho: pessoa, telefone, e-mail, etapa e valor em aberto (antes ficavam numa coluna à direita).
   2. Por que falar hoje: próximo passo (vermelho só se atrasado, com triângulo e texto) e as ações numa linha.
   3. Antes de ligar: último pedido, o que costuma comprar e os pedidos anteriores (junta o antigo bloco Pedidos).
   4. Tarefas e linha do tempo (sem os pedidos, que já estão em Antes de ligar). */
function cabecalhoFicha(f) {
  var quem = [f.nome !== f.pessoa ? f.pessoa + (f.cargo ? ", " + f.cargo.toLowerCase() : "") : (f.roteiro === "consumidor" ? "Consumidor" : ""),
    f.empresa && f.empresa.nome !== f.nome ? f.empresa.nome : "", f.cidade || ""].filter(Boolean).join(", ");
  /* usuária de teste (19/12): a venda aceita (Ativo, Comprou) já não está em aberto */
  var aberto = f.negocios.reduce(function (s, n) { return s + (n.etapa === "Ativo" || n.etapa === "Comprou" ? 0 : Number(n.valor || 0)); }, 0);
  var dias = f.negocios.length === 1 ? f.negocios[0].dias_na_etapa : null;
  /* 10/12 17h (vendedora, 16h30): quem pediu para não ser chamado tem UMA etiqueta só, "Pediu para não ser chamado",
     no lugar da etapa; o telefone fica sem Ligar e sem Copiar */
  var nc = f.nao_chamar || f.pode_ligar === false;
  return el("section", { "class": "bloco-f cl-cab", "aria-label": "Contato" }, [
    quem ? el("p", { "class": "cl-quem", text: quem }) : null,
    el("div", { "class": "cl-contato" }, [
      el("span", { "class": "cl-tel" }, f.telefone ? [icone("tel", 18), el("b", { text: f.telefone }),
        /* 10/12 (vendedora, 15h24): quem pediu para não ser chamado fica sem Ligar (e, desde as 17h, sem Copiar) */
        nc ? null : link("Ligar", "tel:" + f.telefone.replace(/[^\d+]/g, ""), { "class": "ligacao", k: "f-ligar", "aria-label": "Ligar para " + f.telefone, on: { click: function () { LIGOU = f.id; } } }),
        nc ? null : el("button", { type: "button", "class": "ligacao", k: "f-copiar", "aria-label": "Copiar número " + f.telefone, on: { click: function () { LIGOU = f.id; copiar(f.telefone); } } }, "Copiar")] : [icone("tel", 18), "Sem telefone"]),
      el("span", { "class": "cl-mail" }, [icone("email", 18), el("span", { text: f.email || "Sem e-mail" })])]),
    /* sobra da tarefa 16 (usuária de teste, 12/12 04h): o Pietro, só para entrega, como segundo contato, com Ligar */
    (f.outros_contatos || []).length ? el("ul", { "class": "cl-outros", "aria-label": "Outros contatos", k: "f-outros" }, f.outros_contatos.map(function (o, i) {
      return el("li", null, [el("span", { "class": "cl-outro-tx", text: o.texto }),
        el("span", { "class": "cl-tel" }, [icone("tel", 18), el("b", { text: o.telefone }),
          nc ? null : link("Ligar", "tel:" + o.telefone.replace(/[^\d+]/g, ""), { "class": "ligacao", k: "f-outro-ligar:" + i, "aria-label": "Ligar para " + o.telefone, on: { click: function () { LIGOU = f.id; } } }),
          nc ? null : el("button", { type: "button", "class": "ligacao", k: "f-outro-copiar:" + i, "aria-label": "Copiar número " + o.telefone, on: { click: function () { LIGOU = f.id; copiar(o.telefone); } } }, "Copiar")])]);
    })) : null,
    el("div", { "class": "cl-etapa" }, [
      nc ? el("span", { "class": "selo-etapa", k: "f-nao-chamar", text: "Pediu para não ser chamado" }) : el("span", { "class": "selo-etapa", text: f.encerrado ? "Não chamar" : f.etapa }),
      f.negocios.length ? el("span", null, ["Em aberto ", el("b", { text: reaisBR(aberto) }), dias != null ? /* usuária de teste (20/12): "há 0 dias" soava estranho */ (dias > 0 ? ", há " + plural(dias, "dia", "dias") + " nesta etapa" : ", nesta etapa desde hoje") : ""]) : null,
      f.negocios.length ? link("Ver no funil", "#/funil", { "class": "ligacao", k: "f-funil", on: { click: function () { FN.funil = f.negocios[0].funil; } } }) : null]),
    /* 11/12 (vendedora, 10h08: "falei ou não falei com a Simone?"): a ficha diz o último contato com a data, da mesma conta da lista */
    el("p", { "class": "nota", k: "f-ultimo", text: ultimoContatoFicha(f) })]);
}
function ultimoContatoFicha(f) {
  if (!f.ultimo_dia) return "Nenhum contato registrado ainda.";
  return "Último contato em " + f.ultimo_dia + ", " + f.ultimo_rotulo.charAt(0).toLowerCase() + f.ultimo_rotulo.slice(1) + ".";
}
/* usuária de teste (14/12 e 15/12: "o que eu devo fica longe do começo da ficha, com 20 segundos eu não acho"): os
   combinados atrasados e os de hoje, com quem deve, abrem "Por que falar hoje". O que já é o próximo passo, com a mesma
   data, entra na conta e não repete na lista (revisor, 15/12: com outra data repete, senão adiar o próximo passo
   escondia o atraso). Quem pediu para não ser chamado segue vendo os combinados só no bloco Combinados. */
function vencendo(f) { return f.nao_chamar ? [] : f.combinados_vencendo || []; }
function ehProximoPasso(f, texto, data) { return texto === f.proximo_passo && data === f.proximo_data; }
function listaVencendo(f) {
  /* o combinado da pergunta Também cumpriu?, logo acima, não repete aqui */
  var todos = vencendo(f).filter(function (k) { return !CUMPRIR || k.id !== CUMPRIR.id; }), atr = todos.filter(function (k) { return k.atrasado; }).length, hj = todos.length - atr;
  var l = todos.filter(function (k) { return !ehProximoPasso(f, k.texto, k.data); }), mostra = l.length > 5 ? 4 : 5;
  if (!l.length) return null;
  return el("div", { "class": "vence-f", k: "f-vencendo" }, [
    el("p", { "class": "r" + (atr ? " atrasado" : "") }, [atr ? icone("alerta", 14) : null,
      (atr ? plural(atr, "combinado atrasado", "combinados atrasados") + (hj ? " e " + hj + " para hoje" : "") : plural(hj, "combinado para hoje", "combinados para hoje"))]),
    el("ul", null, l.slice(0, mostra).map(function (k) { return el("li", null, [k.texto, el("span", { "class": "nota" + (k.quem === "Cliente" ? " dele" : ""), text: k.quando_rotulo })]); })),
    l.length > mostra ? el("p", { "class": "nota", text: "e mais " + (l.length - mostra) + " em Combinados" }) : null]);
}
/* usuária de teste (15/12: "se eu ligar sem rolar, passo vergonha"): o problema aberto, com o Resolvido da etapa 12 da tarefa
   12, sai de Antes de ligar e vem primeiro. Vale também para quem pediu para não ser chamado: resolver não é contato. */
function blocoProblema(f, naPergunta) {
  var p = f.problema_aberto;
  return p && p.texto ? el("div", { "class": "prob-f", k: "f-problema-aberto" }, [
    el("div", null, [el("p", { "class": "r" }, [icone("alerta", 14), el("span", { text: "Problema aberto " + (p.quando_rotulo || "") })]),
      el("p", { "class": "nota prazo" + (p.urgente ? " atrasado" : ""), k: "f-problema-prazo", text: p.prazo_rotulo })]),
    /* sobra de 19/12: o "Resolve" do passo parecia este; o passo virou "Passo feito". "Problema resolvido" não cabe no
       celular sem empurrar o Registrar contato para fora da primeira tela (test_antes_de_ligar) */
    naPergunta ? null : botao([icone("check", 18), "Resolvido"], { "class": "bt quieto pequeno", k: "f-resolvido", "aria-label": "Problema resolvido: " + p.texto },
      function () { agir("POST", "/api/problemas/" + p.id, { resolvido: true }); }),
    naPergunta ? null : el("p", { "class": "tx-prob", text: p.texto })]) : null;  /* com a pergunta única, o texto não repete (usuária de teste, 20/12) */
}
/* usuária de teste (15/12): "Por que falar hoje e embaixo Amanhã, é hoje ou amanhã?". Só diz hoje quando há motivo hoje. */
function motivoHoje(f) { return !!(vencendo(f).length || f.nota_baixa || f.problema_aberto || f.espera || f.atrasado || f.proximo_rotulo === "Hoje"); }
function perguntaCumprir(f) {
  var k = CUMPRIR && f.combinados.nos.abertos.filter(function (x) { return x.id === CUMPRIR.id; })[0];
  /* usuária de teste (21/12: "pareceu dar baixa três vezes"): logo depois do Resolvido, combinado e próximo passo numa pergunta */
  var passo = k && CUMPRIR.passo_junto && CUMPRIR.passo_junto === f.proximo_passo ? CUMPRIR.passo_junto : "";
  /* usuária de teste (21/12): a tarefa sua da mesma entrega, já vencida, vem junto (só quando é uma; o servidor escolhe) */
  /* revisor (22/12): o Cumpri que falhou não deixa a volta guardada. Só a falha já avisada fica quieta (revisor, 21/12) */
  function semVolta(e) { CUMPRIR_VOLTA = null; if (!e || !e.avisado) throw e; }
  function guardaVolta() { CUMPRIR_VOLTA = { caminho: "/api/clientes/" + f.id + "/resolver-junto", cumprir: CUMPRIR }; }
  var t = passo && CUMPRIR.tarefa_junto && (f.tarefas || []).some(function (x) { return x.id === CUMPRIR.tarefa_junto.id; }) ? CUMPRIR.tarefa_junto : null;
  if (passo) return el("div", { "class": "cumprir-junto", k: "f-cumprir", role: "group", "aria-label": t ? "Também cumpriu o combinado, o próximo passo e a tarefa?" : "Também cumpriu o combinado e o próximo passo?" }, [
    el("p", { text: "Também cumpriu?" }),
    el("ul", { "class": "junto-l" }, [el("li", null, ["Combinado: ", el("b", { text: k.texto })]), el("li", null, ["Próximo passo: ", el("b", { text: passo })]),
      t ? el("li", { k: "f-cumprir-tarefa" }, ["Tarefa: ", el("b", { text: t.texto })]) : null]),
    el("div", { "class": "cumprir-bts" }, [
      botao([icone("check", 18), t ? "Cumpri os três" : "Cumpri os dois"], { "class": "bt contorno pequeno", k: "f-cumprir-tudo" }, function () {
        guardaVolta(); agir("POST", "/api/clientes/" + f.id + "/resolver-junto", { passo: passo, combinado_id: k.id, tarefa_id: t ? t.id : null }).catch(semVolta); }),
      /* revisor (22/12): com a tarefa junto, fechar só o combinado e o passo segue com um toque */
      /* usuária de teste (22/12): "dois primeiros" a fazia contar a lista; diz o que fica de fora */
      t ? botao("Cumpri sem a tarefa", { "class": "bt quieto pequeno", k: "f-cumprir-dois" }, function () {
        guardaVolta(); agir("POST", "/api/clientes/" + f.id + "/resolver-junto", { passo: passo, combinado_id: k.id }).catch(semVolta); }) : null,
      /* só o combinado: não pergunta do passo de novo (usuária de teste, 20/12: "já respondi") */
      botao("Só o combinado", { "class": "bt quieto pequeno", k: "f-cumprir-sim", "aria-label": "Só o combinado cumprido: " + k.texto }, function () {
        api("POST", "/api/combinados/" + k.id, { cumprido: true }).then(function (r) { CUMPRIR = null; avisar(r.mensagem, !!r.desfazer); return atualizar(); },
          function (e) { avisar(e.message, false); }); }),
      botao("Ainda não", { "class": "bt quieto pequeno", k: "f-cumprir-nao" }, function () { CUMPRIR = null; atualizar(); })])]);
  return k ? el("div", { "class": "cumprir-junto", k: "f-cumprir", role: "group", "aria-label": "Também cumpriu este combinado?" }, [
    el("p", null, ["Também cumpriu o combinado? ", el("b", { text: k.texto })]),
    botao([icone("check", 18), "Cumpri"], { "class": "bt contorno pequeno", k: "f-cumprir-sim", "aria-label": "Cumpri: " + k.texto }, function () { agir("POST", "/api/combinados/" + k.id, { cumprido: true }); })]) : null;
}
/* sobra de 19/12 (usuária de teste: "três perguntas sobre a mesma coisa"): com o problema aberto e uma pergunta de cumprir
   (passo ou combinado), a ficha pergunta uma vez só, com o que fecha junto. "Só o problema" mantém a pergunta do passo. */
function itensJunto(f) {
  if (!f.problema_aberto || !CUMPRIR || (CUMPRIR.passo && CUMPRIR.texto !== f.proximo_passo)) return null;
  var passo = CUMPRIR.passo ? CUMPRIR.texto : "", k = CUMPRIR.passo ? f.combinado_junto : CUMPRIR;
  if (!CUMPRIR.passo && !(f.combinados.nos.abertos.some(function (x) { return x.id === CUMPRIR.id; }))) return null;
  return { passo: passo, combinado: k && k.texto !== passo ? k : null };
}
function perguntaJunto(f, j) {
  /* usuária de teste (20/12): logo depois de uma mensagem ou e-mail, o mais provável é Ainda não (o cliente ainda não
     respondeu); o destaque vai para ele. Depois de Registrar contato (a conversa aconteceu), para Resolvi tudo */
  var p = f.problema_aberto, deMensagem = !!(CUMPRIR && CUMPRIR.passo && !CUMPRIR.cid);  /* _com_passo: sem cid */
  return el("div", { "class": "cumprir-junto", k: "f-junto", role: "group", "aria-label": "O que você fez resolve tudo isto?" }, [
    el("p", { text: "O que você fez agora resolve tudo isto?" }),
    el("ul", { "class": "junto-l" }, [el("li", null, ["Problema: ", el("b", { text: p.texto })]),
      j.passo ? el("li", null, ["Próximo passo: ", el("b", { text: j.passo })]) : null,
      j.combinado ? el("li", null, ["Combinado: ", el("b", { text: j.combinado.texto })]) : null]),
    el("div", { "class": "cumprir-bts" }, ordemJunto(deMensagem, [
      botao([icone("check", 18), "Resolvi tudo"], { "class": "bt " + (deMensagem ? "quieto" : "contorno") + " pequeno", k: "f-junto-sim" }, function () {
        agir("POST", "/api/clientes/" + f.id + "/resolver-junto", { problema_id: p.id, passo: j.passo, combinado_id: j.combinado ? j.combinado.id : null }); }),
      /* usuária de teste (20/12: "já respondi que só o problema, por que perguntar do passo de novo?"): fecha só o problema e
         não pergunta mais nada; o aviso lembra o combinado que segue aberto (sobra do revisor) */
      botao("Só o problema", { "class": "bt quieto pequeno", k: "f-junto-problema", "aria-label": "Só o problema resolvido: " + p.texto }, function () {
        api("POST", "/api/problemas/" + p.id, { resolvido: true }).then(function (r) { CUMPRIR = null; avisar(r.mensagem, !!r.desfazer); return atualizar(); },
          function (e) { avisar(e.message, false); }); }),
      botao("Ainda não", { "class": "bt " + (deMensagem ? "contorno" : "quieto") + " pequeno", k: "f-junto-nao" }, function () { CUMPRIR = null; atualizar(); })]))]);
}
/* revisor (21/12): com o destaque no Ainda não, ele vem primeiro; no fim, descia sozinho para a linha de baixo em 390 px */
function ordemJunto(deMensagem, bts) { return deMensagem ? [bts[2], bts[0], bts[1]] : bts; }
function blocoPorQue(f, escreveu) {
  var acoes = el("div", { "class": "acoes-ficha" }, [
    /* 10/12 18h (vendedora, 17h24): quem pediu para não ser chamado não tem ação em destaque nem "Mudar" o próximo passo */
    botao([icone("registrar", 20), "Registrar contato"], { "class": f.nao_chamar ? "bt quieto" : "bt cheio", k: "f-registrar" }, function () { folhaRegistrar(f); }),
    botao([icone("whats", 20), "WhatsApp"], { "class": "bt quieto", k: "f-whats", disabled: f.whatsapp ? null : true }, function () { folhaWhatsApp(f.id); }),
    botao([icone("email", 20), "E-mail"], { "class": "bt quieto", k: "f-email", disabled: f.email && f.pode_email !== false ? null : true,
      title: f.nao_chamar ? "Pediu para não ser chamado" : null }, function () { folhaEmail(f); }),
    botao([icone("tarefa", 20), "Tarefa"], { "class": "bt quieto", k: "f-tarefa" }, function () { folhaTarefa("/api/clientes/" + f.id + "/tarefa", "", f.nao_chamar ? "Pediu para não ser chamado: só tarefa sua, sem contato com ele." : ""); })
  ]);
  var pr = f.proxima_reuniao, junto = itensJunto(f);
  var titulo = f.nao_chamar ? "Próximo passo" : f.encerrado ? "Não chamar" : motivoHoje(f) ? "Por que falar hoje" : "Próximo passo";
  return el("section", { "class": "bloco-f porque-f", "aria-label": titulo }, [
    el("h2", { text: titulo }),
    junto ? perguntaJunto(f, junto) : perguntaCumprir(f), blocoProblema(f, !!junto), listaVencendo(f),
    /* usuária de teste (13/12, cenário do detrator): a nota baixa que espera a ligação vem antes do próximo passo */
    f.nota_baixa ? el("div", { "class": "proximo", k: "f-nota-baixa" }, [el("div", { "class": "tx" }, [
      el("div", { text: f.nota_baixa.texto }),
      f.nota_baixa.motivo ? el("div", { "class": "d nb-linha", text: "Motivo: " + f.nota_baixa.motivo }) : null,
      el("div", { "class": "d nb-linha" + (f.nota_baixa.urgente ? " atrasado" : ""), k: "f-nota-baixa-prazo" }, [f.nota_baixa.urgente ? icone("alerta", 14) : null,
        f.nota_baixa.passou ? f.nota_baixa.prazo_rotulo : "Prazo: até " + f.nota_baixa.prazo])])]) : null,
    el("div", { "class": "proximo" }, [el("div", { "class": "tx" }, [
      f.passo_seguinte ? null : el("div", { k: "f-passo-texto", text: f.proximo_passo || (f.espera_proposta ? "Esperando a resposta da proposta" : "Nenhum próximo passo combinado") }),
      !f.proximo_passo && !f.passo_seguinte && f.espera_proposta && quandoCobrar(f.espera_proposta) ? el("div", { "class": "d", k: "f-cobrar" },
        fraseEspera(f.espera_proposta, f.pessoa)) : null,
      /* usuária de teste (20/12): em Tarefas o bloco vinha fechado e ela procurava; o link abre o bloco */
      !f.proximo_passo && !f.passo_seguinte && f.espera_proposta && f.espera_proposta.onde_bloco ?
        link("Ver em Tarefas", "#/hoje/" + encodeURIComponent(f.espera_proposta.onde_bloco), { "class": "bt contorno pequeno", k: "f-ver-tarefas" }) : null,
      f.proximo_rotulo ? el("div", { "class": "d" + (f.atrasado ? " atrasado" : "") }, [f.atrasado ? icone("alerta", 14) : null, (vencendo(f).length && !f.atrasado ? "Próximo passo: " + f.proximo_rotulo.charAt(0).toLowerCase() + f.proximo_rotulo.slice(1) : rotuloRetorno(f.proximo_rotulo, f.atrasado)) + (f.atrasado ? combinadoPara(f.proximo_data) : "")]) : null,
      /* revisor (20/12): com passo marcado, a proposta sem resposta sumia da ficha; uma linha embaixo, se o passo não for ela */
      f.proximo_passo && f.espera_proposta && quandoCobrar(f.espera_proposta) && !/proposta|or[cç]amento|tabela/i.test(f.proximo_passo) ?
        el("div", { "class": "d", k: "f-cobrar-tambem" }, "Também: proposta sem resposta; Tarefas lembra de " + (VERBO_ESPERA[f.espera_proposta.acao] || "cobrar") + " " + quandoCobrar(f.espera_proposta)) : null]),
      f.passo_seguinte ? el("div", { "class": "passo-seguinte", k: "f-seguinte" }, [
        el("p", null, ["Próximo passo sugerido, para " + f.passo_seguinte.data_rotulo + ": ", el("b", { text: f.passo_seguinte.passo })]),
        /* usuária de teste (20/12): "Lembrar em 11/12" parecia alarme; o botão marca o próximo passo para o dia */
        botao("Marcar para " + f.passo_seguinte.data_rotulo, { "class": "bt contorno pequeno", k: "f-seguinte-marcar", "aria-label": "Marcar o próximo passo para " + f.passo_seguinte.data_rotulo + ": " + f.passo_seguinte.passo },
          function () { agir("POST", "/api/clientes/" + f.id + "/proximo", { proximo_passo: f.passo_seguinte.passo, proximo_data: f.passo_seguinte.data }); })]) : null,
      !junto && CUMPRIR && CUMPRIR.passo && CUMPRIR.texto === f.proximo_passo ? el("div", { "class": "cumprir-junto", k: "f-passo-feito", role: "group", "aria-label": "O próximo passo está feito?" }, [
        el("p", { text: CUMPRIR.cid ? "O que você fez agora cumpre este passo?" : "A mensagem que você mandou cumpre este passo?" }),
        el("div", { "class": "cumprir-bts" }, [botao([icone("check", 18), "Passo feito"], { "class": "bt contorno pequeno", k: "f-passo-feito-sim", "aria-label": "Passo feito: " + f.proximo_passo }, function () { agir("POST", "/api/clientes/" + f.id + "/proximo", { feito: true }); }),
          botao("Ainda não", { "class": "bt quieto pequeno", k: "f-passo-feito-nao" }, function () { CUMPRIR = null; atualizar(); })])]) : null,
      el("div", { "class": "proximo-bts" }, [f.nao_chamar ? null : botao("Mudar", { "class": "bt quieto pequeno", k: "f-proximo", "aria-label": "Mudar o próximo passo" }, function () { folhaProximo(f); }), escreveu])]),
    /* usuária de teste (16/12): "voltei à ficha e nada ali dizia que havia um e-mail começado" */
    EMAIL_NO_MEIO[f.id] && !f.nao_chamar ? botao([icone("email", 18), "Continuar o e-mail que você começou"], { "class": "bt quieto pequeno", k: "f-email-meio" }, function () { folhaEmail(f); }) : null,
    acoes,
    /* tarefa 18: montar a proposta a partir da ficha; quem pediu para não ser chamado não recebe proposta. Usuária de teste
       (18/12, duas vezes): no celular ficava lá embaixo e passava despercebido; vem logo depois das ações */
    /* tarefa 18, etapa 2 (usuária de teste, 18/12): a ficha diz quando a proposta saiu */
    f.proposta && f.proposta.enviada ? el("p", { "class": "nota", k: "f-proposta-enviada", text: "Proposta de " + f.proposta.valor_rotulo + " enviada em " + f.proposta.enviada + (f.proposta.resultado ? ", " + f.proposta.resultado : f.proposta.encerrada ? ", encerrada em " + f.proposta.encerrada : "") + "." }) : null,
    f.nao_chamar ? null : link([icone("nota", 18), f.proposta && f.proposta.rascunho ? "Continuar a proposta de " + f.proposta.rascunho : f.proposta && f.proposta.enviada ? "Montar outra proposta" : "Montar proposta"], "#/proposta/" + f.id,
      { "class": "bt contorno pequeno", k: "f-proposta" }),
    /* tarefa 11, etapa 2: a nota que o cliente deu (0 a 6 vira "Ligar" em Tarefas, com prazo de 2 dias úteis) */
    /* etapas 3 e 4 (usuária de teste, 12/12 10h20): pedir e registrar juntos, sob "Nota do cliente"; a trava aparece antes de tocar */
    blocoNotaCliente(f),
    f.nao_chamar ? el("p", { "class": "nota", k: "f-nao-chamar-nota", text: "Ligação, WhatsApp e e-mail ficam desligados." }) : null,
    pr ? link([icone("reuniao", 18), "Preparar a reunião de " + pr.data_rotulo + ", " + pr.inicio], "#/reunioes/" + pr.id, { "class": "bt quieto pequeno", k: "f-preparar" }) : null]);
}
/* pedidos dentro de Antes de ligar: total do ano e os anteriores ao último (o último já está no alto do bloco) */
function pedidosAntes(f, bloco) {
  var pd = f.pedidos, ant = pd.lista.slice(1), partes = [];
  if (!pd.ultimo) return bloco;
  partes.push(el("p", { "class": "antes-ano" }, ["Nos últimos 12 meses: ", el("b", { text: pd.total_rotulo }), " em " + plural(pd.quantidade, "pedido", "pedidos") + "."]));
  if (ant.length) partes.push(el("details", { "class": "dobra" }, [el("summary", { k: "f-pedidos" }, "Ver " + (ant.length === 1 ? "o pedido anterior" : "os " + ant.length + " pedidos anteriores")),
    el("ul", { "class": "pedidos-l" }, ant.map(function (p) { return el("li", null, [el("span", { text: p.data_rotulo + ", nº " + p.numero }), el("b", { text: p.valor_rotulo })]); }))]));
  if (!bloco) bloco = el("section", { "class": "bloco-f antes", "aria-label": "Antes de ligar", k: "f-antes" }, [el("h2", { text: "Antes de ligar" }),
    el("p", { "class": "antes-ped" }, [el("b", { text: "Último pedido" }), ", " + pd.ultimo.data_rotulo + ", " + pd.ultimo.valor_rotulo])]);
  junta(bloco, partes);
  return bloco;
}
/* lado pessoal "a confirmar" gravado antes de 11/12 (desde a sessão das 13h30, marcar e levar para a ficha já confirma):
   Confirmar ou Não é isso, na linha do tempo e no quadro Entrou agora */
var PESSOAL_AC = "Lado pessoal, a confirmar";
function aConfirmar(a) { return a.titulo === PESSOAL_AC && a.tipo === "anotacao"; }
function botoesPessoal(a, pre) {
  return el("div", { "class": "fila", k: pre + "pessoal:" + a.id }, [
    botao("Confirmar", { "class": "bt contorno pequeno", k: pre + "pessoal-sim:" + a.id, "aria-label": "Confirmar: " + a.corpo },
      function () { agir("POST", "/api/atividades/" + a.id + "/pessoal", { confirmar: true }); }),
    botao("Não é isso", { "class": "bt quieto pequeno", k: pre + "pessoal-nao:" + a.id, "aria-label": "Tirar da ficha: " + a.corpo },
      function () { agir("POST", "/api/atividades/" + a.id + "/pessoal", { confirmar: false }); })]);
}
/* o quadro Entrou agora some quando ela sai desta ficha */
window.addEventListener("hashchange", function () {
  if (typeof FICHA_ENTROU !== "undefined" && FICHA_ENTROU && !new RegExp("^#/clientes/" + FICHA_ENTROU.cid + "(/|$)").test(location.hash)) FICHA_ENTROU = null;
});
/* usuária de teste (25/12): "Ligação" aparecia duas vezes, no título e na linha de baixo ("Ligação, Você"). O que o título
   já começa dizendo sai da linha de baixo; fica só o resto, e nada se o título diz tudo ("WhatsApp" pelo WhatsApp) */
function origemDoEvento(a) {
  var t = String(a.titulo || "").toLowerCase(), partes = [a.tipo_rotulo, a.origem_rotulo].filter(function (x, i, l) { return x && l.indexOf(x) === i; });
  return partes.filter(function (x) { return t.indexOf(x.toLowerCase()) !== 0; }).join(", ");
}
function telaFicha(id, lado) {
  return api("GET", "/api/clientes/" + id).then(function (f) {
    /* usuária de teste (14/12): quem veio de Números (lista de quem não comprou) volta para Números */
    var deNumeros = !!NUM.volta && NUM.volta.cid === f.id;
    var cab = topo(f.nome, null, lado ? null : deNumeros ? { href: "#/numeros", rot: "Números" } : { href: "#/clientes", rot: "Clientes" });
    var tarefas = f.tarefas.length ? el("section", { "class": "bloco-f", "aria-label": "Tarefas" }, [el("h2", null, ["Tarefas", el("span", { "class": "dir", text: String(f.tarefas.length) })])].concat(f.tarefas.map(function (t) {
      return el("div", { "class": "tarefa-l" }, [el("div", { "class": "tx" }, [el("b", { text: t.titulo }), el("div", { "class": "nota", text: t.vence ? "Para " + t.vence_rotulo.toLowerCase() : "" })]),
        el("button", { type: "button", "class": "marca", role: "checkbox", "aria-checked": "false", "aria-label": "Feito: " + t.titulo, k: "tarefa:" + t.id,
          on: { click: function () { agir("POST", "/api/tarefas/" + t.id, { feito: true }); } } }, el("i", null, icone("check", 20)))]);
    }))) : null;
    /* usuária de teste (15/12: "o mesmo assunto em 6 lugares"): o problema aberto já está no alto da ficha; entra na história quando resolvido */
    var evs = f.linha.filter(function (a) { return a.tipo !== "pedido" && !(f.problema_aberto && a.id === f.problema_aberto.id); });
    var linha = el("section", { "class": "bloco-f", "aria-label": "Linha do tempo" }, [el("h2", { text: "Linha do tempo" }),
      evs.length ? el("ol", { "class": "tempo" }, evs.map(function (a) {
        return el("li", { "class": "ev-t" }, [el("span", { "class": "ic" }, icone(ICONE_TIPO[a.tipo] || "nota", 18)),
          el("div", { "class": "l1" }, [el("b", { text: a.titulo }), el("span", { "class": "q", text: a.quando_rotulo })]),
          a.corpo ? el("div", { "class": "c", text: a.corpo }) : null,
          origemDoEvento(a) ? el("div", { "class": "o", k: "ev-origem", text: origemDoEvento(a) }) : null,
          /* rodada das 5h de 11/12 (vendedora: "não achei onde confirmar"): o lado pessoal a confirmar se resolve aqui */
          aConfirmar(a) ? botoesPessoal(a, "") : null,
          a.tirar ? botao("Tirar, foi engano", { "class": "bt quieto pequeno tirar", k: "f-tirar", "aria-label": "Tirar, foi engano: " + a.titulo + " de hoje" }, function () { agir("POST", "/api/clientes/" + f.id + "/tirar", {}); }) : null]);
      })) : el("p", { "class": "nota", text: "Nenhum contato registrado ainda." })]);
    var pr = f.proxima_reuniao;
    var combs = blocoCombinados(f.combinados, pr ? "Combinados abertos antes da reunião de " + pr.data_rotulo : "Combinados", !!pr);
    /* tarefa 16 (11/12): o que acabou de entrar pela revisão da reunião, no alto da ficha. Rodada das 6h de 11/12
       (vendedora, 05h: "Confirmar fica no meio da linha do tempo, longe do Entrou agora"): o lado pessoal a confirmar
       tem Confirmar e Não é isso também aqui. O quadro fica enquanto ela está nesta ficha, para ver o que confirmou. */
    var veio = typeof FICHA_ENTROU !== "undefined" && FICHA_ENTROU && FICHA_ENTROU.cid === f.id ? FICHA_ENTROU.itens : null;
    var abertos = f.linha.filter(aConfirmar);
    /* usuária de teste (15/12: "um textão sem respiro" antes do que importa): com mais de 4 itens, o aviso resume e a lista
       abre com um toque; nunca esconde um lado pessoal que espera o Confirmar dela */
    if (veio && FICHA_ENTROU.dobra == null) FICHA_ENTROU.dobra = veio.length > 4 && !abertos.length;  /* decidido ao abrir: não dobra na frente dela */
    var dobra = veio && FICHA_ENTROU.dobra;
    function listaEntrou(ul) { return dobra ? el("details", { "class": "dobra" }, [el("summary", { k: "f-entrou-ver" }, "Ver os " + veio.length + " itens que entraram"), ul]) : ul; }
    /* revisor (15/12): é na ficha que ela percebe o erro; o Desfazer do Confirmar tudo fica aqui enquanto for a última gravação */
    var desf = veio && ultimaFoiReuniao() ? botao("Desfazer", { "class": "bt quieto pequeno", k: "f-entrou-desfazer" }, function () { desfazer(); }) : null;
    var entrou = veio && veio.length ? el("section", { "class": "bloco-f", "aria-label": "Entrou agora pela reunião", k: "f-entrou" }, [el("h2", { text: "Entrou agora pela reunião" }),
      avisoNoFluxo("Levado para a ficha", "f-entrou-aviso"),
      el("div", { "class": "entrou-l" }, [listaEntrou(el("ul", null, veio.map(function (t) {
        if (t.indexOf(PESSOAL_AC + ": ") !== 0) return el("li", { text: t });
        var corpo = t.slice(PESSOAL_AC.length + 2);
        var a = abertos.filter(function (x) { return x.corpo === corpo; })[0];
        if (a) return el("li", null, [el("span", { text: t }), botoesPessoal(a, "entrou-")]);
        var ok = f.linha.some(function (x) { return x.tipo === "anotacao" && x.titulo === "Lado pessoal" && x.corpo === corpo; });
        return el("li", { text: (ok ? "Lado pessoal, confirmado: " : "Lado pessoal, tirado da ficha: ") + corpo });
      }))), desf])]) : null;
    var col = el("div", { "class": "ficha-col" }, [cabecalhoFicha(f), entrou].concat(f.espera ? [blocoPorQue(f, null), blocoEspera(f)] : [blocoPorQue(f, blocoEspera(f))]).concat([f.nao_chamar || f.pode_ligar === false ? null : pedidosAntes(f, blocoAntesDeLigar(f)), combs, tarefas, linha]));
    if (lado) return [cab, el("main", null, el("div", { "class": "dois-paineis cl-ferramenta" }, [lado, el("div", { "class": "cl-ficha", "aria-label": "Ficha de " + f.nome, role: "region" }, col)]))];
    return [cab, el("main", null, col)];
  });
}

/* tarefa 12: "Antes de ligar", no topo da ficha. Só leitura, nenhum toque a mais: último pedido com os itens e,
   ao lado de cada um, quanto o cliente costuma pedir por mês (pedidos.giro, regra de servidor/giro.py). Quando o
   pedido passa de duas vezes a média de verdade (compara antes de arredondar), diz quantas vezes, com ícone e texto
   (nunca só cor), em cor neutra, e sugere o que perguntar. Com média conhecida, diz por volta de quando a pessoa
   deve precisar de novo (data do pedido + quantidade / média por mês, em dias). Itens nulos ou sem quantidade
   são ignorados; sem item válido, não há tabela. Sem pedido e sem nada abaixo, o bloco some.
   Lugares já previstos, que só aparecem quando a ficha trouxer o dado (etapas 4 e 5 da tarefa 12):
   f.ultimo_combinado ({ texto, quando_rotulo }). "O que a pessoa contou" espera a tarefa 8. */
var DIAS_MES = 30.4375; /* o mesmo de servidor/giro.py */
function numBR(n) { return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, "."); }
function vezesBR(r) { return r >= 10 ? numBR(r) : String(Math.round(r * 10) / 10).replace(".", ","); }
function ddmmMais(iso, dias) {
  var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || "");
  if (!m) return "";
  var d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3] + dias));
  return ("0" + d.getUTCDate()).slice(-2) + "/" + ("0" + (d.getUTCMonth() + 1)).slice(-2);
}
function blocoAntesDeLigar(f) {
  var pd = f.pedidos || {}, ult = pd.ultimo, giros = {};
  (pd.giro || []).forEach(function (g) { if (g && g.produto) giros[g.produto] = g; });
  var partes = [];
  /* usuária de teste (15/12): a ficha mandava perguntar se as caixas eram "para estoque ou para uma ocasião" no pedido que
     chegou com defeito. Reclamação depois do último pedido: pergunta primeiro se ficou resolvido. */
  var recl = ult && (f.linha || []).filter(function (a) {
    return a.tipo !== "pedido" && (a.quando || "").slice(0, 10) >= ult.data && /^(reclamou|reclamação|problema aberto)/i.test(a.titulo || "");
  })[0];
  if (recl && (f.linha || []).some(function (a) { return /^Problema resolvido/.test(a.titulo || "") && a.quando >= recl.quando; })) recl = null;
  var itens = ult && Array.isArray(ult.itens) ? ult.itens.filter(function (i) { return i && i.produto && Number(i.quantidade) > 0; }) : [];
  if (itens.length) {
    var sit = pd.lista && pd.lista[0] && pd.lista[0].situacao;
    var aberto = sit && /aberto/i.test(sit);
    var mostra = itens.slice(0, 4), acima = null, volta = null;
    /* 09/12 15h (revisor): sem média em nenhum produto, a coluna "Costuma pedir" sai e uma frase explica o porquê */
    var comMedia = mostra.some(function (i) { var g = giros[i.produto]; return g && g.por_mes > 0; });
    var novos = mostra.every(function (i) { var g = giros[i.produto]; return !g || g.pedidos === 1; });
    var linhas = mostra.map(function (i) {
      var q = Number(i.quantidade), g = giros[i.produto], pm = g && g.por_mes > 0 ? g.por_mes : 0;
      var razao = pm ? q / pm : 0;
      if (razao > 2 && (!acima || razao > acima.razao)) acima = { produto: i.produto, razao: razao };
      if (pm && typeof ult.dias === "number") {
        var dur = Math.round(q / pm * DIAS_MES);
        if (!volta || dur - ult.dias < volta.falta) volta = { produto: i.produto, dur: dur, falta: dur - ult.dias, razao: razao };
      }
      return el("tr", null, [
        el("th", { scope: "row", text: i.produto }),
        el("td", { "class": "q" }, [el("b", { text: numBR(q) + (i.unidade ? " " + (i.unidade === "un" ? "un." : i.unidade) : "") }),
          razao > 2 ? el("span", { "class": "acima" }, [icone("alerta", 14), vezesBR(razao) + " vezes"]) : null]),
        comMedia ? el("td", { "class": "g", text: pm ? numBR(pm) + " por mês" : g && g.pedidos === 1 ? "Primeira compra" : "Sem média" }) : null]);
    });
    partes.push(el("p", { "class": "antes-ped" }, [el("b", { text: aberto ? "Pedido em aberto" : "Último pedido" }),
      ", " + ult.data_rotulo + (ult.valor_rotulo ? ", " + ult.valor_rotulo : "") + (typeof ult.dias === "number" ? " (há " + plural(ult.dias, "dia", "dias") + ")" : "")]));
    partes.push(el("table", { "class": "antes-t" }, [
      el("thead", null, el("tr", null, [el("th", { scope: "col", text: "Produto" }), el("th", { scope: "col", "class": "q", text: "Pediu" }),
        comMedia ? el("th", { scope: "col", "class": "g", text: "Costuma pedir" }) : null])),
      el("tbody", null, linhas)]));
    if (!comMedia) partes.push(el("p", { "class": "nota", text: novos
      ? (mostra.length > 1 ? "Primeira compra destes produtos: ainda não dá para saber quanto costuma pedir." : "Primeira compra deste produto: ainda não dá para saber quanto costuma pedir.")
      : "Ainda não dá para saber quanto costuma pedir destes produtos." }));
    if (itens.length > mostra.length) partes.push(el("p", { "class": "nota", text: "e mais " + plural(itens.length - mostra.length, "item", "itens") + " no pedido" }));
    var varios = mostra.length > 1;
    if (acima) partes.push(el("p", { "class": "antes-aviso" }, [icone("alerta", 18),
      el("span", { text: "Bem acima do normal" + (varios ? " em " + acima.produto : "") + " (" + vezesBR(acima.razao) + " vezes). "
        + (recl ? "Houve reclamação em " + recl.quando_rotulo + ": antes de falar de estoque, pergunte se ficou resolvido." : "Vale perguntar se é para estoque ou para uma ocasião.") })]));
    if (volta && !aberto) {
      var quem = varios ? " (" + volta.produto + ")" : "";
      /* etapa 13: pedido bem acima do normal não vira data longe (pode ser estoque ou ocasião): lembrete de 30 dias */
      var grande = volta.razao > 2 && volta.falta > 0;
      partes.push(el("p", { "class": "antes-volta" }, [icone("relogio", 18), el("span", { text: grande
        ? (ult.dias < 30 ? "Vale confirmar como está o estoque por volta de " + ddmmMais(ult.data, 30) + " (30 dias depois do pedido)" + quem + "."
          : "Já passou de 30 dias: vale confirmar como está o estoque" + quem + ".")
        : volta.falta > 0 ? "Deve precisar de novo por volta de " + ddmmMais(ult.data, volta.dur) + quem + "."
        : "Pela média, já deve estar precisando de novo" + quem + "." })]));
    }
  }
  /* usuária de teste (14/12): o último combinado só aparece quando diz algo que "Por que falar hoje", logo acima, não disse */
  var uc = f.ultimo_combinado;
  if (uc && (ehProximoPasso(f, uc.texto, uc.prazo) || vencendo(f).some(function (k) { return k.id === uc.id; }))) uc = null;
  /* usuária de teste (15/12): com um combinado aberto só, o bloco Combinados, logo abaixo, já diz ele inteiro */
  var abertosC = f.combinados ? f.combinados.nos.abertos.length + f.combinados.cliente.abertos.length : 0;
  if (uc && uc.texto && abertosC !== 1) partes.push(el("p", { "class": "antes-l" }, [
    el("span", { "class": "r", text: "Último combinado" + (uc.quando_rotulo ? ": " + uc.quando_rotulo.charAt(0).toLowerCase() + uc.quando_rotulo.slice(1) : "") }), uc.texto]));
  /* tarefa 12, etapa 5: o que a pessoa contou (lado pessoal confirmado pela vendedora, com Desfazer na linha do tempo), só para lembrar */
  var ct = f.contou && f.contou.itens && f.contou.itens.length ? f.contou : null;
  if (ct) partes.push(el("div", { "class": "antes-contou", k: "f-contou" }, [el("p", { "class": "antes-l" }, [el("span", { "class": "r", text: "Para lembrar na conversa" })]),
    el("ul", null, ct.itens.map(function (t) { return el("li", { text: t }); })),
    ct.mais ? el("p", { "class": "nota", text: "e mais " + plural(ct.mais, "coisa", "coisas") + " na linha do tempo" }) : null]));
  if (!partes.length) return null;
  return el("section", { "class": "bloco-f antes", "aria-label": "Antes de ligar", k: "f-antes" }, [el("h2", { text: "Antes de ligar" })].concat(partes));
}

/* tarefa 9: o painel não lê o WhatsApp. "Cliente escreveu" marca a espera à mão em um toque;
   depois do envio, "Respondeu?" fecha (Sim), mantém (Não) ou pergunta amanhã (Depois). Promessa não é resposta. */
function blocoEspera(f) {
  var e = f.espera, p = f.pessoa.split(" ")[0];
  if (!e) return botao([icone("relogio", 20), "Cliente escreveu"], { "class": "bt quieto", k: "f-escreveu", "aria-label": "Cliente escreveu: marcar que espera resposta" },
    function () { agir("POST", "/api/clientes/" + f.id + "/escreveu", { canal: "whatsapp" }); });
  var resp = function (r) { return function () { agir("POST", "/api/clientes/" + f.id + "/respondeu", { resposta: r }); }; };
  return el("section", { "class": "bloco-f espera-f", "aria-label": "Esperando resposta" }, [
    el("h2", null, [icone("relogio", 18), p + " espera resposta"]),
    el("p", { "class": "nota", text: "Espera marcada por você " + (e.hoje ? "às " + e.hora : "em " + e.desde_rotulo) + "." }),
    e.promessa ? el("p", { "class": "promessa-f" }, [el("b", { text: "Promessa não é resposta. " }), "\u201c" + e.promessa + "\u201d virou combinado até " + e.promessa_prazo + "."]) : null,
    e.pergunta ? el("div", { role: "group", "aria-labelledby": "f-resp-p" }, [el("p", { id: "f-resp-p", "class": "pergunta-f", text: "Respondeu o que " + p + " pediu?" }),
      el("div", { "class": "grade-3" }, [botao("Sim", { "class": "bt cheio", k: "f-resp-sim" }, resp("sim")),
        botao("Não", { "class": "bt quieto", k: "f-resp-nao" }, resp("nao")), botao("Depois", { "class": "bt quieto", k: "f-resp-depois" }, resp("depois"))])]) : null]);
}

function blocoNotaCliente(f) {
  var pn = f.pedir_nota || {}, pede = !f.nao_chamar && f.whatsapp && pn.pode;
  return el("div", { "class": "nota-cli", role: "group", "aria-labelledby": "f-nota-t" }, [
    el("p", { "class": "r", id: "f-nota-t", text: "Nota (de 0 a 10) e reclamação" }),
    el("div", { "class": "nota-cli-bts" }, [
      pede ? el("button", { type: "button", "class": "ligacao", k: "f-pedir-nota", on: { click: function () { folhaWhatsApp(f.id, true); } } }, "Pedir pelo WhatsApp") : null,
      el("button", { type: "button", "class": "ligacao", k: "f-nota", "aria-label": "Registrar a nota que o cliente deu", on: { click: function () { folhaNota(f); } } }, "Registrar a nota"),
      /* sobra da tarefa 11 (usuária de teste, 13/12): a reclamação vira problema aberto pela ficha */
      el("button", { type: "button", "class": "ligacao", k: "f-problema", "aria-label": "Registrar uma reclamação do cliente", on: { click: function () { folhaProblema(f); } } }, "Registrar reclamação")]),
    !pede && pn.motivo && !f.nao_chamar ? el("p", { "class": "nota", k: "f-pedir-trava", text: "Ainda não dá para pedir a nota: " + pn.motivo.charAt(0).toLowerCase() + pn.motivo.slice(1) }) : null]);  /* usuária de teste (13/12): "Pedir a nota: você registrou" soava estranho */
}
function folhaNota(f) {
  var nota = el("select", { k: "nota-n" }, [el("option", { value: "", text: "Escolha" })].concat([10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0].map(function (n) { return el("option", { value: String(n), text: String(n) }); })));
  var motivo = el("textarea", { rows: "3", maxlength: "500", placeholder: "O que o cliente disse", k: "nota-motivo" });
  var erro = erroCampo();
  var salvar = botao("Salvar", { "class": "bt cheio", k: "nota-salvar" }, function () {
    if (nota.value === "") { erro.textContent = "Escolha a nota de 0 a 10."; return; }
    enviarFolha(salvar, erro, "POST", "/api/clientes/" + f.id + "/nota", { nota: +nota.value, motivo: motivo.value });
  });
  /* usuária de teste (12/12, 06h48): quem pediu para não ser chamado fica sabendo antes de salvar */
  abrirFolha("Nota do cliente", [el("p", { "class": "nota", k: "nota-aviso", text: f.nome + (f.nao_chamar ? ". Pediu para não ser chamado: a nota fica só no histórico, sem ligação." : ". De 0 a 6, entra em Tarefas para você ligar em até 2 dias úteis.") }),
    campo("Nota, de 0 a 10", nota), campo("Motivo, nas palavras do cliente", motivo), erro, salvar]);
}
function folhaProblema(f) {
  var texto = el("textarea", { rows: "3", maxlength: "500", placeholder: "O que aconteceu, nas palavras do cliente", k: "problema-texto" });
  var erro = erroCampo();
  var salvar = botao("Salvar", { "class": "bt cheio", k: "problema-salvar" }, function () {
    if (!texto.value.trim()) { erro.textContent = "Escreva o que aconteceu."; return; }
    enviarFolha(salvar, erro, "POST", "/api/clientes/" + f.id + "/problema", { texto: texto.value });
  });
  abrirFolha("Reclamação de " + f.nome, [el("p", { "class": "nota", k: "problema-aviso", text: "Vira problema aberto em Tarefas. O prazo é de 2 dias úteis. Enquanto estiver aberto, a nota não pode ser pedida." }),
    campo("O que aconteceu", texto), erro, salvar]);
}
/* usuária de teste (17/12): amanhã ou daqui a uma semana num toque, sem abrir o calendário */
function atalhosDeData(data, k, mudou) {
  return el("div", { "class": "fila" }, [["Amanhã", 1], ["Em uma semana", 7]].map(function (x) {
    var d = dataMais(ESTADO.inicio.data, x[1]);
    if (/^Dom|^Sáb/.test(rotuloDia(d))) { if (x[1] === 1) x[0] = "Segunda"; d = dataMais(d, /^Dom/.test(rotuloDia(d)) ? 1 : 2); }  /* fim de semana não é dia de trabalho */
    return botao(x[0] + ", " + d.slice(8, 10) + "/" + d.slice(5, 7), { "class": "bt quieto pequeno", k: k + x[1] }, function () { data.value = d; if (mudou) mudou(); });
  }));
}
/* a mesma Bia: salvou a Casa Pimenta com o passo e sem a data, e o cliente sumiu dos dias. O primeiro Salvar avisa e oferece a
   data; o segundo, já escrito Salvar sem data, grava assim mesmo. falta() devolve true quando é para parar no aviso. */
function avisoSemData(passo, data, salvar, comAtalhos) {
  var avisou = false, caixa = el("div", { "class": "sem-data", k: "sem-data", role: "status" });
  function limpa() { if (!avisou) return; avisou = false; limpar(caixa); salvar.textContent = "Salvar"; }
  data.addEventListener("input", limpa); passo.addEventListener("input", limpa);
  return { caixa: caixa, limpa: limpa, falta: function () {
    if (!passo.value.trim() || data.value) return false;
    if (avisou) return Date.now() - avisou < 800;  /* o segundo de dois toques com pressa não salva sem data (usuária de teste) */
    avisou = Date.now(); salvar.textContent = "Salvar sem data";
    junta(caixa, [el("p", { text: "Sem data, este passo não aparece em dia nenhum. Para quando?" }), comAtalhos ? atalhosDeData(data, "sd-em-", limpa) : null]);
    caixa.scrollIntoView({ block: "center" }); return true;
  } };
}
var LIGOU = null; /* o último cliente em que ela tocou em Ligar ou em Copiar o telefone (usuária de teste, 21/12: no computador, ela copia o número e liga do celular) */
/* usuária de teste (25/12): depois de registrar, o contato novo ficava lá embaixo e ela rolava para conferir; a tela leva até ele */
/* revisor (26/12): se o registro abriu uma pergunta no alto da ficha (resolve o problema? o passo ficou feito?), ela vem antes */
function mostrarContatoNovo() {
  var pergunta = document.querySelector("[data-k=f-junto], [data-k=f-passo-feito], [data-k=f-cumprir]");
  if (pergunta) { pergunta.scrollIntoView({ block: "nearest" }); return; }
  var ev = document.querySelector("section[aria-label='Linha do tempo'] .ev-t");
  if (!ev) return;
  ev.classList.add("ev-novo");  /* usuária de teste (26/12): depois do pulo, dizer qual é o contato que ela acabou de registrar */
  ev.scrollIntoView({ block: "center" });
}
function folhaRegistrar(f) {
  var tipos = [["whatsapp", "WhatsApp"], ["ligacao", "Ligação"], ["email", "E-mail"], ["reuniao", "Reunião"], ["anotacao", "Anotação"]];
  /* usuária de teste (13/12, nota baixa): com a ligação da nota esperando, a folha já vem em Ligação e diz o que acontece */
  /* usuária de teste (15/12: "vem marcado WhatsApp mesmo quando liguei"): tocou em Ligar neste cliente, vem Ligação */
  var nb = f.nota_baixa, padrao = nb || LIGOU === f.id ? "ligacao" : "whatsapp";
  var grupo = el("div", { "class": "radios", role: "radiogroup", "aria-label": "Como foi" }, tipos.map(function (t) {
    return el("label", null, [el("input", { type: "radio", name: "reg-tipo", value: t[0], checked: t[0] === padrao ? true : null, k: "reg-" + t[0] }), t[1]]);
  }));
  /* usuária de teste (15/12: "abri e salvei com pressa e o retorno virou feito sem eu ter falado com ela"): quando Respondeu dá
     baixa em algo, ela escolhe o resultado; um toque a mais, de propósito. Sem nada a dar baixa, Respondeu segue marcado */
  var venceu = !f.nao_chamar && !!f.proximo_data && (f.atrasado || f.proximo_rotulo === "Hoje"), escolher = venceu || !!nb;
  var res = el("div", { "class": "radios", role: "radiogroup", "aria-label": "Resultado" }, [["respondeu", "Respondeu"], ["sem_resposta", "Sem resposta"], ["", "Só anotar"]].map(function (t, i) {
    return el("label", null, [el("input", { type: "radio", name: "reg-res", value: t[0], checked: i === 0 && !escolher ? true : null, k: "reg-res-" + (t[0] || "anotar") }), t[1]]);
  }));
  var texto = el("textarea", { id: "reg-texto", rows: "3", maxlength: "2000", placeholder: "O que conversaram", k: "reg-texto" });
  /* usuária de teste (15/12): o próximo passo vencido vinha escrito de novo e a cliente seguia atrasada depois da ligação */
  var passo = el("input", { type: "text", id: "reg-passo", maxlength: "140", value: venceu ? "" : f.proximo_passo || "", k: "reg-passo" });
  var data = el("input", { type: "date", id: "reg-data", value: venceu ? "" : f.proximo_data || "", k: "reg-data" });
  /* a frase acompanha o Resultado (usuária de teste, 15/12: com Sem resposta marcado, a tela ainda falava do Respondeu) */
  var notaVenceu = venceu ? el("p", { "class": "nota reg-venceu", k: "reg-venceu", role: "status" }) : null;
  function explicar() {
    if (!notaVenceu) return;
    var m = res.querySelector("input:checked"), oque = "\"" + (f.proximo_passo || "O retorno") + "\"";
    notaVenceu.textContent = !m ? oque + " está esperando." : m.value === "respondeu" ? oque + " fica feito. Escreva só o que vem depois, se tiver." : !m.value ? oque + " continua esperando. Fica só a anotação, não conta como contato." : oque + " continua esperando. Para remarcar, escolha a data nova.";
  }
  /* em tela de 320 x 568 a frase abria atrás do Salvar, que fica preso no pé */
  res.addEventListener("change", function () { explicar(); if (notaVenceu) notaVenceu.scrollIntoView({ block: "nearest" }); }); explicar();
  var erro = erroCampo(), erroRes = erroCampo();
  res.addEventListener("change", function () { erroRes.textContent = ""; });
  var salvar = botao("Salvar", { "class": "bt cheio", k: "reg-salvar" }, function () {
    var tp = FOLHA.querySelector("input[name=reg-tipo]:checked"), rs = FOLHA.querySelector("input[name=reg-res]:checked");
    if (!rs) { erroRes.textContent = "Escolha o resultado."; erroRes.scrollIntoView({ block: "center" }); return; }
    /* com o retorno vencido e sem resposta, o passo novo fica com a data do retorno: nada se perde (revisor, 17/12) */
    if (!f.nao_chamar && (passo.value.trim() !== (f.proximo_passo || "") || (f.proximo_data && !data.value)) && !(venceu && rs.value !== "respondeu") && semData.falta()) return;
    LIGOU = null; /* vale para este registro só */
    enviarFolha(salvar, erro, "POST", "/api/clientes/" + f.id + "/registrar", { tipo: tp ? tp.value : "", resultado: rs ? rs.value : "", texto: texto.value, proximo_passo: f.nao_chamar ? "" : passo.value, proximo_data: f.nao_chamar ? "" : data.value }, mostrarContatoNovo);
  });
  var semData = avisoSemData(passo, data, salvar, true);
  abrirFolha("Registrar contato", [el("p", { "class": "nota", text: f.nome }),
    nb ? el("p", { "class": "nota", k: "reg-nota-baixa", text: "Ligação com Respondeu tira de Tarefas o Ligar sobre a " + nb.nota + "." }) : null,
    el("fieldset", { "class": "campo", style: null }, [el("legend", { "class": "rot", text: "Como foi" }), grupo]),
    el("fieldset", { "class": "campo" }, [el("legend", { "class": "rot", text: "Resultado" }), res]), erroRes,
    notaVenceu, /* logo depois do Resultado, que é o que ela explica, e à vista em tela baixa (revisor, 15/12) */
    campo("Anotação", texto),
    /* quem pediu para não ser chamado: registra o contato que houve, sem marcar o próximo (o servidor também recusa) */
    f.nao_chamar ? el("p", { "class": "nota", k: "reg-sem-proximo", text: "Pediu para não ser chamado: sem próximo passo." }) : campo("Próximo passo", passo),
    f.nao_chamar ? null : campo("Data do próximo passo", data), semData.caixa, erro, salvar]);
}
/* nome e depois: quando a folha abre de fora da ficha (Fechar o dia), diz de quem é e volta para onde estava */
function folhaProximo(f, nome, depois) {
  var passo = el("input", { type: "text", id: "px-passo", maxlength: "140", value: f.proximo_passo || "", k: "px-passo" });
  var data = el("input", { type: "date", id: "px-data", value: f.proximo_data || "", k: "px-data" });
  var erro = erroCampo();
  var salvar = botao("Salvar", { "class": "bt cheio", k: "px-salvar" }, function () {
    if (depois && !passo.value.trim()) { erro.textContent = "Escreva o que fazer."; passo.focus(); return; }  /* vindo do fechamento, em branco não marca nada */
    if (semData.falta()) return;
    enviarFolha(salvar, erro, "POST", "/api/clientes/" + f.id + "/proximo", { proximo_passo: passo.value, proximo_data: data.value }, depois); });
  var semData = avisoSemData(passo, data, salvar, false), atalhos = atalhosDeData(data, "px-em-", semData.limpa);
  abrirFolha("Próximo passo", [nome ? el("p", { "class": "nota", text: nome }) : null, campo("O que fazer", passo), campo("Quando", data), atalhos, semData.caixa, erro, salvar]);
}
/* Descoberta de 16/12, defeito 3: fechar o e-mail no meio apagava o texto. Fica guardado por cliente até enviar, só neste
   aparelho e enquanto o painel estiver aberto. */
var EMAIL_NO_MEIO = {};
function folhaEmail(f) {
  var pronto = "Oi, " + f.pessoa.split(" ")[0] + ", tudo bem?\n\n\n\n" + ESTADO.inicio.vendedor + ", " + ESTADO.inicio.empresa, antes = EMAIL_NO_MEIO[f.id], enviado = false;
  var assunto = el("input", { type: "text", id: "em-assunto", maxlength: "160", k: "em-assunto", value: antes ? antes.assunto : "" });
  var corpo = el("textarea", { id: "em-corpo", rows: "7", k: "em-corpo", value: antes ? antes.corpo : pronto });
  function guardar() {
    if (enviado || (!assunto.value.trim() && corpo.value === pronto)) { delete EMAIL_NO_MEIO[f.id]; return; }
    EMAIL_NO_MEIO[f.id] = { assunto: assunto.value, corpo: corpo.value };
    if (!enviar.disabled) atualizar().then(function () { avisar("Texto guardado. Continue quando puder.", false); });
  }
  var erro = erroCampo();
  var enviar = botao("Enviar", { "class": "bt cheio", k: "em-enviar" }, function () { enviarFolha(enviar, erro, "POST", "/api/clientes/" + f.id + "/email", { assunto: assunto.value, corpo: corpo.value }, function () { enviado = true; delete EMAIL_NO_MEIO[f.id]; }); }); /* a folha fecha antes ou depois daqui */
  abrirFolha("E-mail para " + f.pessoa, [el("p", { "class": "nota", text: "Para: " + f.email + (antes ? ". Continue o texto que você começou." : "") }), campo("Assunto", assunto), campo("Texto", corpo), erro, enviar,
    el("p", { "class": "nota sim", text: DEMO || (ESTADO.inicio && ESTADO.inicio.simulado) ? "Simulação: o e-mail não sai do computador." : "Só envia quando você toca em Enviar." })], guardar);
}

/* WhatsApp: o painel prepara a mensagem; o vendedor envia no aplicativo e volta para marcar Mandei */
/* tarefa 11, etapas 3 e 4: com pesquisa, a mesma folha pede a nota; o servidor trava (problema aberto, nota baixa sem
   ligação, 90 dias) e só registra no Mandei, o sim da vendedora */
function folhaWhatsApp(cid, pesquisa, seFalhar) {
  var base = "/api/clientes/" + cid + (pesquisa ? "/pesquisa" : "/whatsapp");
  api("GET", base).then(function (w) {
    if (seFalhar && !w.telefone) { seFalhar(); return; }
    if (pesquisa && !w.pode) {
      abrirFolha("Pedir a nota", [el("p", { k: "pq-motivo", text: w.motivo }), botao("Entendi", { "class": "bt cheio", k: "pq-ok" }, fecharFolha)]);
      return;
    }
    var texto = el("textarea", { id: "wa-texto", rows: "6", k: "wa-texto", value: w.texto });
    var erro = erroCampo();
    var passo2 = el("div", { "class": "sec", hidden: true });
    var abrir = botao([icone("whats", 20), "Abrir no WhatsApp"], { "class": "bt cheio", k: "wa-abrir" }, function () {
      erro.textContent = "";
      api("POST", "/api/clientes/" + cid + "/whatsapp/abrir", { texto: texto.value, pesquisa: pesquisa ? true : null }).then(function (r) {
        limpar(passo2);
        junta(passo2, [
          r.simulado ? el("div", { "class": "simulacao", role: "status" }, [el("b", { text: "Simulação: nada foi aberto." }),
            el("span", { text: "No aparelho, este botão abriria a conversa com " + r.telefone + " no WhatsApp, com o texto acima já escrito. Você confere e envia por lá." }),
            el("code", { text: r.endereco.split("?")[0].replace(/^[a-z]+:\/\//, "") }),
            el("details", { "class": "dobra" }, [el("summary", null, "Ver o endereço completo"), el("code", { text: r.endereco })])]) : null,
          el("p", { text: "Enviou a mensagem para o cliente?" }),
          el("div", { "class": "grade-2" }, [
            botao("Mandei", { "class": "bt cheio", k: "wa-mandei" }, function (ev) { enviarFolha(ev.currentTarget, erro, "POST", base, { texto: texto.value }); }),
            botao("Ainda não", { k: "wa-ainda" }, fecharFolha)])
        ]);
        passo2.hidden = false; abrir.hidden = true;
        var m = passo2.querySelector("[data-k=wa-mandei]"); if (m) m.focus();
      }, function (e) { erro.textContent = e.message; });
    });
    abrirFolha(pesquisa ? "Pedir a nota" : "Mensagem pronta", [
      pesquisa ? el("p", { "class": "origem", k: "pq-origem" }, [el("span", { text: "Duas perguntas. Edite à vontade." })])
        /* usuária de teste (19/12): a nota do problema, que é a base da mensagem, ficava cortada; aqui a linha quebra */
        : el("p", { "class": "origem quebra", k: "wa-origem" }, [el("span", null, [w.hora ? "Sugestão do " : "", el("b", { text: w.origem }), w.hora ? ", às " + w.hora : "", ". De: " + w.fontes.join(", ") + ". Edite à vontade."])]),
      !pesquisa && w.passo ? el("p", { "class": "nota", k: "wa-passo", text: "Próximo passo: " + w.passo + "." }) : null,
      el("label", { "for": "wa-texto", "class": "so-leitor", text: "Texto da mensagem" }), texto, erro, abrir, passo2
    ]);
  }, function (e) { if (seFalhar) seFalhar(e); else avisar(e.message, false); });
}
