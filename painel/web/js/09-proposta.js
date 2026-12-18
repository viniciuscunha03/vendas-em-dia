/* ------------------------------------------------------------------ proposta (tarefa 18, etapa 1, segunda parte)
   Decisões do Vini (17/12): a proposta é montada no painel; desconto só até um teto do dono (ainda sem valor: sem desconto).
   A Bia ajusta itens, quantidades e frete; o preço vem sempre da tabela, com a data dela; item sem preço trava; abaixo do
   pedido mínimo, só avisa. Daqui nada sai para o cliente: o envio é a terceira parte. Problema aberto aparece no alto,
   porque resolver vem antes de vender (descoberta de 16/12). */
var PT = { cid: null, itens: [], frete: "", conta: null, erro: "" };

function ptRecomecar(cid, p) {
  PT = { cid: cid, itens: p.itens.map(function (i) { return { codigo: i.codigo, produto: i.produto, quantidade: String(i.quantidade) }; }),
    frete: p.conta.frete ? p.conta.frete_rotulo.replace("R$ ", "") : "", conta: p.conta, erro: "", produtos: p.produtos, tabela: p.tabela_em_rotulo, rascunho: p.rascunho,
    cond: { chegada: p.condicoes.chegada, pagamento: p.condicoes.pagamento, validade: p.condicoes.validade }, falta: p.falta, texto: p.texto };
}
function quandoRascunho(r) { return /^\d{2}:\d{2}$/.test(r) ? "às " + r : /^\d/.test(r) ? "em " + r : r.toLowerCase(); }
function semPreco(c) { return (c.itens || []).filter(function (x) { return x.preco == null; }).length; }
function ptCorpo() {
  return { itens: PT.itens.map(function (i) { return { codigo: i.codigo, produto: i.produto, quantidade: i.quantidade }; }), frete: PT.frete,
    chegada: PT.cond.chegada, pagamento: PT.cond.pagamento, validade: PT.cond.validade };
}
/* parte 3: chegada, pagamento e validade, e o texto que o cliente vai ler, do rascunho guardado */
function blocoCondicoes() {
  function data(k, rot) {
    var i = el("input", { type: "date", k: "pt-" + k, value: PT.cond[k] });
    i.addEventListener("change", function () { PT.cond[k] = i.value; PT.mudou = true; atualizar(); });
    return campo(rot, i);
  }
  var pag = el("input", { type: "text", k: "pt-pagamento", value: PT.cond.pagamento, maxlength: "120", placeholder: "Ex.: boleto em 28 dias", autocomplete: "off" });
  pag.addEventListener("change", function () { PT.cond.pagamento = pag.value; PT.mudou = true; atualizar(); });
  return el("section", { "class": "bloco-f pt-cond", "aria-label": "Condições" }, [el("h2", { text: "Condições" }),
    data("chegada", "Chega até"), campo("Pagamento", pag), data("validade", "Vale até")]);
}
function blocoTexto() {
  if (PT.mudou) return el("p", { "class": "nota", k: "pt-texto-guardar", text: "Guarde o rascunho para ver o texto que o cliente vai ler." });
  if (!PT.texto) return PT.falta && PT.falta.length ? el("section", { "class": "bloco-f", k: "pt-falta", "aria-label": "O que falta" }, [el("h2", { text: "Para ficar pronta" }),
    el("ul", { "class": "pt-falta" }, PT.falta.map(function (t) { return el("li", { text: t }); }))]) : null;
  return el("section", { "class": "bloco-f", "aria-label": "Como o cliente vai ler" }, [el("h2", { text: "Como o cliente vai ler" }),
    el("p", { "class": "pt-texto", k: "pt-texto", text: PT.texto }),
    /* nada sai daqui: o texto vai para a Caixa como rascunho, e ela envia lá, com o Enviar de sempre */
    botao([icone("email", 18), "Levar para o e-mail"], { "class": "bt contorno", k: "pt-email" }, function () {
      api("POST", "/api/clientes/" + PT.cid + "/proposta/email", {}).then(function (x) {
        /* revisor (18/12): o aviso flutuante cobria o Enviar no celular; a Caixa já diz "Rascunho da proposta" */
        PT.cid = null; location.hash = "#/caixa/" + x.conversa_id;
      }, function (e) { PT.erro = e.message; atualizar(); });
    }),
    el("p", { "class": "nota", text: "O e-mail abre na Caixa, para você conferir e enviar. Levar de novo troca o texto que ainda não saiu." })]);
}
function ptRecalcular() {
  return api("POST", "/api/clientes/" + PT.cid + "/proposta/calcular", ptCorpo()).then(function (c) { PT.conta = c; PT.erro = ""; },
    function (e) { PT.erro = e.message; }).then(atualizar);
}

TELAS.proposta = function (args) {
  var cid = parseInt(args[0], 10);
  var inicio = PT.cid === cid ? Promise.resolve() : api("GET", "/api/clientes/" + cid + "/proposta").then(function (p) { ptRecomecar(cid, p); });
  return Promise.all([inicio, api("GET", "/api/clientes/" + cid)]).then(function (x) { return telaProposta(x[1]); });
};

function linhaItemProposta(it, i) {
  var conta = PT.conta && PT.conta.itens[i] && PT.conta.itens[i].codigo === it.codigo ? PT.conta.itens[i] : null;
  var qtd = el("input", { type: "text", inputmode: "numeric", k: "pt-q:" + it.codigo, value: it.quantidade, "class": "pt-qtd",
    "aria-label": "Quantidade de " + it.produto, autocomplete: "off" });
  qtd.addEventListener("change", function () { PT.itens[i].quantidade = qtd.value.trim(); PT.mudou = true; ptRecalcular(); });
  var sem = conta && conta.preco == null;
  return el("li", { "class": "pt-item" + (sem ? " sem-preco" : ""), k: "pt-item:" + it.codigo }, [
    el("div", { "class": "pt-nome" }, [el("b", { text: it.produto }),
      el("span", { "class": "m", text: sem ? "Sem preço na tabela" : conta ? conta.preco_rotulo + " por " + (!conta.unidade || conta.unidade === "un" ? "unidade" : conta.unidade) : "" }),
      /* tarefa 18, etapa 5: só avisa, nunca muda o número */
      PT.conta && PT.conta.giro && PT.conta.giro[it.codigo] ? el("span", { "class": "pt-giro", k: "pt-giro:" + it.codigo, text: PT.conta.giro[it.codigo] }) : null]),
    qtd,
    el("span", { "class": "pt-valor", text: conta && conta.valor_rotulo ? conta.valor_rotulo : "" }),
    botao("Tirar", { "class": "bt quieto pequeno", k: "pt-tirar:" + it.codigo, "aria-label": "Tirar " + it.produto },
      function () { PT.itens.splice(i, 1); PT.mudou = true; ptRecalcular(); })]);
}

function telaProposta(f) {
  var c = PT.conta || { itens: [], trava: [], avisos: [] };
  var cab = topo("Proposta", el("p", { "class": "sub-topo", text: f.nome + (f.pessoa && f.pessoa !== f.nome ? ", " + f.pessoa : "") }),
    { href: "#/clientes/" + f.id, rot: "Ficha" });
  var ja = {}; PT.itens.forEach(function (i) { ja[i.codigo] = 1; });
  var faltam = (PT.produtos || []).filter(function (p) { return !ja[p.codigo]; });
  var escolha = el("select", { k: "pt-produto", "aria-label": "Produto para acrescentar" },
    [el("option", { value: "", text: "Outro produto" })].concat(faltam.map(function (p) { return el("option", { value: p.codigo, text: p.produto + ", " + p.preco_rotulo }); })));
  var frete = el("input", { type: "text", inputmode: "decimal", k: "pt-frete", value: PT.frete, placeholder: "0,00", autocomplete: "off" });
  frete.addEventListener("change", function () { PT.frete = frete.value.trim(); PT.mudou = true; ptRecalcular(); });
  var p = f.problema_aberto;
  return [cab, el("main", { "class": "pt-main" }, [
    p && p.texto ? el("div", { "class": "prob-f", k: "pt-problema" }, [el("p", { "class": "r" }, [icone("alerta", 14), el("span", { text: "Problema aberto: resolva antes de vender" })]),
      el("p", { "class": "tx-prob", text: p.texto })]) : null,
    el("p", { "class": "nota", k: "pt-origem", text: (PT.tabela ? "Preços da tabela de " + PT.tabela + ". " : "Sem tabela de preços. ") +
      (PT.rascunho ? "Rascunho guardado " + quandoRascunho(PT.rascunho.salvo_em_rotulo) + "." : "Começa pelo que o cliente compra.") }),
    /* revisor (18/12): mudança que ainda não foi guardada não pode parecer guardada */
    PT.mudou ? el("p", { "class": "pt-aviso", k: "pt-mudou", role: "status", text: "Você mudou a proposta e ainda não guardou." }) : null,
    el("section", { "class": "bloco-f", "aria-label": "Itens da proposta" }, [
      el("h2", { text: "Itens" }),
      PT.itens.length ? el("ul", { "class": "pt-itens" }, PT.itens.map(linhaItemProposta)) : el("p", { "class": "nota", text: "Nenhum item ainda." }),
      faltam.length ? el("div", { "class": "pt-mais" }, [escolha, botao("Acrescentar", { "class": "bt quieto", k: "pt-acrescentar" }, function () {
        var pr = faltam.filter(function (x) { return x.codigo === escolha.value; })[0];
        if (!pr) { escolha.focus(); return; }
        PT.itens.push({ codigo: pr.codigo, produto: pr.produto, quantidade: "1" }); PT.mudou = true; ptRecalcular();
      })]) : null]),
    el("section", { "class": "bloco-f pt-conta", "aria-label": "Total da proposta" }, [
      campo("Frete (R$)", frete),
      el("dl", { "class": "pt-soma" }, [el("dt", { text: "Itens" }), el("dd", { k: "pt-subtotal", text: c.subtotal_rotulo || "" }),
        el("dt", { text: "Frete" }), el("dd", { text: c.frete_rotulo || "" })]),
      PT.erro ? el("p", { "class": "erro-campo", role: "alert", k: "pt-erro", text: PT.erro }) : null,
      c.trava.length ? el("div", { "class": "pt-trava", k: "pt-trava", role: "status" }, [el("b", { text: "Ainda não dá para enviar:" }),
        el("ul", null, c.trava.map(function (t) { return el("li", { text: t }); }))]) : null,
      c.avisos.length ? el("p", { "class": "pt-aviso", k: "pt-aviso", text: c.avisos.join(" ") }) : null]),
    blocoCondicoes(), blocoTexto(),
    el("div", { "class": "pe-fixo" }, [
      /* revisor (18/12): no computador o total ficava abaixo da dobra; ele mora no pé, sempre à vista */
      /* revisor (18/12): com item sem preço, o total não pode parecer completo */
      el("p", { "class": "pt-pe-total" }, [el("span", { k: "pt-total-rot", text: semPreco(c) ? "Total, falta preço de " + plural(semPreco(c), "item", "itens") : "Total" }),
        el("b", { k: "pt-total", text: c.total_rotulo || "" })]),
      el("p", { "class": "pe-diz", text: "Guardar não envia nada ao cliente; o envio vem depois." }),
      botao("Guardar rascunho", { "class": "bt cheio", k: "pt-guardar" }, function () {
        api("POST", "/api/clientes/" + PT.cid + "/proposta/rascunho", ptCorpo()).then(function (x) {
          PT.cid = null; avisar(x.mensagem, false); return atualizar();  /* lê de novo: o texto e o que falta vêm do guardado */
        }, function (e) { PT.erro = e.message; atualizar(); });
      }),
      PT.rascunho ? botao("Descartar rascunho", { "class": "bt quieto", k: "pt-descartar" }, function () {
        api("POST", "/api/clientes/" + PT.cid + "/proposta/descartar", {}).then(function (x) { PT.cid = null; avisar(x.mensagem, false); return atualizar(); });
      }) : null])
  ])];
}
