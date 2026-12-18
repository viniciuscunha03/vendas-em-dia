/* ------------------------------------------------------------------ proposta (tarefa 18, etapa 1, segunda parte)
   Decisões do Vini (17/12): a proposta é montada no painel; desconto só até um teto do dono (ainda sem valor: sem desconto).
   A Bia ajusta itens, quantidades e frete; o preço vem sempre da tabela, com a data dela; item sem preço trava; abaixo do
   pedido mínimo, só avisa. Daqui nada sai para o cliente: o envio é a terceira parte. Problema aberto aparece no alto,
   porque resolver vem antes de vender (descoberta de 16/12). */
var PT = { cid: null, itens: [], frete: "", conta: null, erro: "" };

function ptRecomecar(cid, p) {
  PT = { cid: cid, itens: p.itens.map(function (i) { return { codigo: i.codigo, produto: i.produto, quantidade: String(i.quantidade) }; }),
    frete: p.conta.frete ? p.conta.frete_rotulo.replace("R$ ", "") : "", conta: p.conta, erro: "", produtos: p.produtos, tabela: p.tabela_em_rotulo, rascunho: p.rascunho };
}
function quandoRascunho(r) { return /^\d{2}:\d{2}$/.test(r) ? "às " + r : /^\d/.test(r) ? "em " + r : r.toLowerCase(); }
function semPreco(c) { return (c.itens || []).filter(function (x) { return x.preco == null; }).length; }
function ptCorpo() { return { itens: PT.itens.map(function (i) { return { codigo: i.codigo, produto: i.produto, quantidade: i.quantidade }; }), frete: PT.frete }; }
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
      el("span", { "class": "m", text: sem ? "Sem preço na tabela" : conta ? conta.preco_rotulo + " por " + (!conta.unidade || conta.unidade === "un" ? "unidade" : conta.unidade) : "" })]),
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
    el("div", { "class": "pe-fixo" }, [
      /* revisor (18/12): no computador o total ficava abaixo da dobra; ele mora no pé, sempre à vista */
      /* revisor (18/12): com item sem preço, o total não pode parecer completo */
      el("p", { "class": "pt-pe-total" }, [el("span", { k: "pt-total-rot", text: semPreco(c) ? "Total, falta preço de " + plural(semPreco(c), "item", "itens") : "Total" }),
        el("b", { k: "pt-total", text: c.total_rotulo || "" })]),
      el("p", { "class": "pe-diz", text: "Guardar não envia nada ao cliente." }),
      botao("Guardar rascunho", { "class": "bt cheio", k: "pt-guardar" }, function () {
        api("POST", "/api/clientes/" + PT.cid + "/proposta/rascunho", ptCorpo()).then(function (x) {
          PT.conta = x.conta; PT.erro = ""; PT.mudou = false; PT.rascunho = { salvo_em_rotulo: "agora" }; avisar(x.mensagem, false); return atualizar();
        }, function (e) { PT.erro = e.message; atualizar(); });
      }),
      PT.rascunho ? botao("Descartar rascunho", { "class": "bt quieto", k: "pt-descartar" }, function () {
        api("POST", "/api/clientes/" + PT.cid + "/proposta/descartar", {}).then(function (x) { PT.cid = null; avisar(x.mensagem, false); return atualizar(); });
      }) : null])
  ])];
}
