/* ------------------------------------------------------------------ proposta (tarefa 18, etapa 1, segunda parte)
   Decisões do Vini (17/12): a proposta é montada no painel; desconto só até um teto do dono (ainda sem valor: sem desconto).
   A Bia ajusta itens, quantidades e frete; o preço vem sempre da tabela, com a data dela; item sem preço trava; abaixo do
   pedido mínimo, só avisa. Daqui nada sai para o cliente: o envio é a terceira parte. Problema aberto aparece no alto,
   porque resolver vem antes de vender (descoberta de 16/12). */
var PT = { cid: null, itens: [], frete: "", conta: null, erro: "" };

function ptRecomecar(cid, p) {
  PT = { cid: cid, itens: p.itens.map(function (i) { return { codigo: i.codigo, produto: i.produto, quantidade: String(i.quantidade) }; }),
    frete: ptFreteDaConta(p.conta), conta: p.conta, erro: "", produtos: p.produtos, tabela: p.tabela_em_rotulo, rascunho: p.rascunho, comecouVazia: !p.itens.length,
    datas: p.datas_entre || {}, cond: { chegada: p.condicoes.chegada, pagamento: p.condicoes.pagamento, validade: p.condicoes.validade }, falta: p.falta, texto: p.texto, substitui: p.substitui || "" };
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
    /* usuária de teste (28/12): a data com erro fica marcada, como a quantidade e o frete */
    /* usuária de teste (29/12): o erro dos 60 dias, ao guardar, também marca a Vale até */
    /* usuária de teste (29/12): a data que voltou depois de 31/02 está certa; a frase avisa, mas o campo não fica marcado */
    var errada = ((PT.erro || "").indexOf(rot + ":") === 0 && !/Voltou a /.test(PT.erro)) || (k === "validade" && /^A validade/.test(PT.erro || ""));
    /* usuária de teste (29/12): o calendário do aparelho já não oferece dia passado nem validade além de 60 dias */
    var i = el("input", { type: "date", k: "pt-" + k, value: PT.cond[k], min: PT.datas.min || null, max: k === "validade" ? PT.datas.validade_max || null : null, "aria-invalid": errada ? "true" : null, "aria-describedby": errada ? "pt-erro" : null });
    i.addEventListener("change", function () {  /* refaz o aviso das datas na hora */
      /* data impossível (31/02): o navegador deixa o campo vazio; a data de antes fica e o erro diz qual campo */
      /* usuária de teste (28/12, 10h): no meio da digitação a data passa por um dia que não existe (31 de fevereiro); com o
         cursor no campo, o erro espera ela sair dele */
      if (i.validity && i.validity.badInput) { if (ptCursorNaData(i)) { i.dataset.refazer = "1"; ptSemGuardado(); ptAvisoDatasDepois(i, true); return; } PT.erro = rot + ": data inválida."; ptRefazer(atualizar); return; }
      PT.cond[k] = i.value; PT.mudou = true;
      /* usuária de teste (29/12): escreveu uma data que existe e a frase vermelha da data impossível ficava até guardar */
      if ((PT.erroData || "").indexOf(rot + ":") === 0) { PT.erroData = ""; ptSemErroDeData(rot); }
      if (i.getAttribute("aria-invalid")) ptTirarMarca(i);
      /* revisor (28/12): pelo teclado, cada parte da data (dia, mês, ano) dispara a mudança, e redesenhar tirava o cursor do
         campo. Com o cursor nele, só o aviso das datas muda no lugar; a tela se refaz ao sair */
      if (ptCursorNaData(i)) { i.dataset.refazer = "1"; ptSemGuardado(); ptAvisoDatasDepois(i, false); return; }
      ptRecalcularDatas();
    });
    i.addEventListener("focus", function () { i.dataset.cursor = "1"; i.dataset.antes = PT.cond[k] || ""; });
    i.addEventListener("keydown", function (ev) { if (ev.key !== "Tab") i.dataset.digitou = "1"; });
    i.addEventListener("blur", function () {
      delete i.dataset.cursor; delete i.dataset.digitou;
      if (!i.dataset.refazer) return;
      delete i.dataset.refazer;
      /* revisor (29/12): a conta é refeita com a data que voltou; sem isso, o aviso das datas ficava com a data de passagem */
      if (i.validity && i.validity.badInput) { ptDataImpossivel(k, rot, i.dataset.antes); ptRefazer(ptRecalcularDatas); return; }
      ptRefazer(ptRecalcularDatas);
    });
    return campo(rot, i);
  }
  var pag = el("input", { type: "text", k: "pt-pagamento", value: PT.cond.pagamento, maxlength: "120", placeholder: "Ex.: boleto em 28 dias", autocomplete: "off" });
  pag.addEventListener("change", function () { PT.cond.pagamento = pag.value; PT.mudou = true; ptRefazer(atualizar); });
  return el("section", { "class": "bloco-f pt-cond", "aria-label": "Condições" }, [el("h2", { text: "Condições" }),
    data("chegada", "Chega até"), campo("Pagamento", pag), data("validade", "Vale até"),
    /* usuária de teste (19/12): o aviso das datas fica junto delas, e não no quadro do frete */
    PT.conta && PT.conta.aviso_datas ? el("p", { "class": "pt-aviso", k: "pt-datas", role: "status", text: PT.conta.aviso_datas }) : null]);
}
/* revisor (19/12): no celular o aviso nascia embaixo do pé fixo do Total; ele vem para o meio da tela */
function ptRecalcularDatas() {
  return ptRecalcular().then(function () { var a = document.querySelector("[data-k=pt-datas]"); if (a) a.scrollIntoView({ block: "center" }); });
}
/* usuária de teste (29/12): no meio da digitação a data passa por dias que ela não escreveu (31/02 passa por 10/02 e 03/02), e
   o aviso mostrava essas datas. O aviso espera uma pausa na digitação; com a data impossível, ele sai até ela acertar */
var PT_AVISO_PAUSA_MS = 700;
function ptAvisoDatasDepois(i, impossivel) {
  clearTimeout(PT.avisoDepois);
  PT.avisoVez = {};  /* revisor (29/12): a conta pedida antes e ainda sem resposta também deixa de valer */
  if (impossivel) { var a = document.querySelector("[data-k=pt-datas]"); if (a) a.remove(); return; }
  PT.avisoDepois = setTimeout(function () { ptAvisoDatasNoLugar(i); }, PT_AVISO_PAUSA_MS);
}
function ptAvisoDatasNoLugar(i) {
  var corpo = ptCorpo(), vez = PT.avisoVez;
  api("POST", "/api/clientes/" + PT.cid + "/proposta/calcular", corpo).then(function (c) {
    if (!i.isConnected || PT.avisoVez !== vez || JSON.stringify(ptCorpo()) !== JSON.stringify(corpo)) return;  /* tela redesenhada ou data mudou no meio */
    PT.conta = c;
    var sec = i.closest(".pt-cond"), a = sec && sec.querySelector("[data-k=pt-datas]");
    if (!sec) return;
    if (!c.aviso_datas) { if (a) a.remove(); return; }
    if (!a) { a = el("p", { "class": "pt-aviso", k: "pt-datas", role: "status" }); sec.appendChild(a); }
    a.textContent = c.aviso_datas;
  }, function () {});  /* o erro aparece ao sair do campo, quando a tela se refaz */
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
    el("p", { "class": "nota", text: "O e-mail abre na Caixa, para você conferir e enviar. Levar de novo troca o texto que ainda não saiu; o que você mudou à mão fica guardado lá." })]);
}
/* usuária de teste (25/12): com o cursor num campo, o primeiro toque em Guardar não guardava: sair do campo redesenhava a tela
   e o botão tocado sumia. Se ela está tocando no pé (Guardar, Descartar), a tela não é redesenhada agora: o toque segue, e o
   que ela mudou já está guardado em PT para o botão usar */
function ptRefazer(fazer) {
  var cid = PT.cid, vez = PT.refazer = {};
  PT_GUARDADO = null;  /* mudou depois de guardar: o pé volta ao lembrete */
  function agora() {
    if (PT.refazer !== vez || PT.cid !== cid) return;
    PT.refazer = null;
    if (ptAdiarComCursorNaData()) return;
    /* revisor (25/12): o que ela digita no campo novo enquanto a conta se refaz não se perde nem se mistura com o valor
       antigo: a tela nova devolve ao campo o texto e a seleção de agora */
    var a = document.activeElement, k = a && a.tagName === "INPUT" && a.type === "text" ? a.dataset.k : null, enviado = ptValorGuardado(k);
    Promise.resolve(fazer()).then(function () {
      if (!k || a.isConnected) return;  /* "a" é o campo da tela velha, com o que ela digitou até a troca */
      var b = document.querySelector("[data-k='" + k.replace(/['\\]/g, "") + "']");
      if (!b || b !== document.activeElement) return;
      /* revisor (25/12): com o Enter o cursor fica no campo e a tela nova voltava ao texto dela ("03"), sem o formato da
         conta ("3"). Se o campo diz o mesmo que foi para a conta (ela não digitou nada depois), fica o formato da conta */
      /* sessão de 29/12: com tudo marcado (Control+A) e nada digitado ainda, a tela nova também fica toda marcada; sem isso, o
         que ela digitava se juntava ao valor velho ("45,9050,00") */
      var tudo = a.value.length > 0 && a.selectionStart === 0 && a.selectionEnd === a.value.length;
      if (a.value === enviado) { if (tudo) b.select(); else b.setSelectionRange(b.value.length, b.value.length); return; }
      if (b.value !== a.value) b.value = a.value;
      b.setSelectionRange(a.selectionStart, a.selectionEnd);  /* com o "selecionar tudo" que ela já fez, digitar troca o valor */
    });
  }
  /* revisor (25/12): tocou no pé sem guardar (no total, ou arrastou para fora do botão): a conta é refeita logo depois */
  /* usuária de teste (27/12): esperar 800 ms fazia o total demorar um segundo. A conta é refeita assim que o toque termina
     (o clique chega depois do Guardar, que já cancelou a conta); os 800 ms ficam só para o toque que não vira clique */
  if (Date.now() - (PT.tocouNoPe || 0) < 1500) { PT.depoisDoToque = agora; setTimeout(agora, 800); return; }
  /* usuária de teste (25/12): tocar de um campo no outro (da quantidade no frete) perdia o cursor: a tela era redesenhada
     antes de o toque chegar ao campo novo. Redesenhando depois, o cursor vai para o campo tocado, já na tela nova */
  setTimeout(agora, 0);
}
/* usuária de teste (27/12): com o erro da quantidade, ela não achava qual era. A tela marca a quantidade que a conta recusa
   (mesma regra do servidor: inteiro de 1 a 1.000.000); quem decide continua sendo o servidor */
function ptQtdErrada(it) {
  if (!/^Quantidade inválida/.test(PT.erro || "")) return false;
  var v = String(it.quantidade || "").trim();
  return !/^[+-]?[0-9]{1,9}$/.test(v) || +v < 1 || +v > 1000000;
}
/* usuária de teste (27/12): o aviso não dizia de qual produto era a quantidade; com uma só marcada, diz o nome */
function ptErroComProduto() {
  /* usuária de teste (27/12): "Valor inválido" não dizia que era o frete */
  if (ptFreteErrado() && /^Valor inválido/.test(PT.erro)) return PT.erro.replace(/^Valor inválido/, "Frete inválido");
  var erradas = PT.itens.filter(ptQtdErrada);
  return erradas.length === 1 ? PT.erro.replace(/^Quantidade inválida/, "Quantidade inválida em " + erradas[0].produto) : PT.erro;
}
/* tira a marca do campo e, sem outro campo marcado, esconde o aviso do pé (a conta confere de novo ao sair ou guardar) */
function ptTirarMarca(campo) {
  campo.removeAttribute("aria-invalid"); campo.removeAttribute("aria-describedby");
  var e = document.getElementById("pt-erro");
  if (!e || e.hidden || document.querySelector(".pt-main [aria-invalid=true]")) return;
  /* revisor (27/12): sem o aviso, o lembrete volta ao pé */
  e.hidden = true;
  e.after(el("p", { "class": "pe-diz", k: "pt-lembrete", text: PT_LEMBRETE }));
}
var PT_LEMBRETE = "Guardar não envia nada ao cliente; o envio vem depois.";
/* o aviso de guardado fica no pé por 6 segundos e volta a ser o lembrete; qualquer mudança na tela também o tira */
var PT_GUARDADO_MS = 6000, PT_GUARDADO = null;
function ptGuardadoAgora() { return !!(PT_GUARDADO && PT_GUARDADO.cid === PT.cid && Date.now() - PT_GUARDADO.em < PT_GUARDADO_MS); }
function ptVoltarLembrete() {
  var de = PT_GUARDADO;
  setTimeout(function () {
    var g = document.querySelector("[data-k=pt-guardado]");
    if (PT_GUARDADO !== de || !g) return;
    g.replaceWith(el("p", { "class": "pe-diz", k: "pt-lembrete", text: PT_LEMBRETE }));
  }, PT_GUARDADO_MS);
}
function ptFreteErrado() { return /^(Valor|Frete)/.test(PT.erro || ""); }
/* depois do Guardar com erro, o cursor vai ao campo errado, no meio da tela (no celular, acima do pé) */
function ptIrAoErro() {
  var q = document.querySelector(".pt-qtd[aria-invalid=true], [data-k=pt-frete][aria-invalid=true], .pt-cond input[type=date][aria-invalid=true]");
  if (q) { q.focus({ preventScroll: true }); q.scrollIntoView({ block: "center" }); }
}
/* o que a conta recebeu daquele campo (null se o campo não é quantidade nem frete) */
function ptValorGuardado(k) {
  if (k === "pt-frete") return PT.frete;
  var it = k && k.indexOf("pt-q:") === 0 ? PT.itens.filter(function (x) { return "pt-q:" + x.codigo === k; })[0] : null;
  return it ? it.quantidade : null;
}
/* Guardar e Descartar desenham a tela de novo do que foi guardado: a conta pendente não é mais preciso */
function ptSemRefazer() { PT.refazer = null; PT.depoisDoToque = null; }
function ptFimDoToque() {
  setTimeout(function () { var f = PT.depoisDoToque; PT.depoisDoToque = null; if (f) f(); }, 0);
}
document.addEventListener("click", ptFimDoToque);
document.addEventListener("pointercancel", ptFimDoToque);
function ptRecalcular() {
  var corpo = ptCorpo(), enviado = JSON.stringify(corpo);
  return api("POST", "/api/clientes/" + PT.cid + "/proposta/calcular", corpo).then(function (c) {
    PT.conta = c; PT.erro = PT.erroData || "";
    /* a tela mostra as quantidades e o frete como a conta entendeu ("03" vira "3", "5" vira "5,00"), se nada mudou no meio */
    if (JSON.stringify(ptCorpo()) !== enviado) return;
    PT.itens.forEach(function (it, i) { var x = c.itens[i]; if (x && x.codigo === it.codigo) it.quantidade = String(x.quantidade); });
    if (PT.frete !== "") PT.frete = ptFreteDaConta(c);
  }, function (e) { PT.erro = e.message; }).then(function () { if (!ptAdiarComCursorNaData()) return atualizar(); });
}
/* usuária de teste (28/12, 10h): mudou uma data e tocou direto na outra para digitar; a tela se refazia (pela saída da
   primeira) já no meio da digitação da segunda, e o campo era trocado. Depois que ela começa a digitar numa data, a tela espera
   ela sair dela. Só entrar na data (pelo Tab, vindo do frete) não segura a conta: o total muda na hora */
function ptAdiarComCursorNaData() {
  var a = document.querySelector(".pt-cond input[type=date][data-cursor][data-digitou]");
  if (!a) return false;
  a.dataset.refazer = "1";
  return true;
}
/* o Chrome, ao completar uma parte da data pelo teclado (o mês) e passar para a próxima, avisa a mudança com o cursor fora de
   qualquer campo (document.activeElement é a página), sem tirar o cursor de fato. Quem diz se o cursor está na data é ela
   mesma: entrou (focus) e ainda não saiu (blur) */
/* revisor (29/12): saiu de uma data impossível (31/02) direto para a outra data; a tela esperava, o erro se perdia e ficava o
   valor de passagem do meio da digitação (03/02). Volta a data de quando ela entrou no campo, e o erro fica até ela mudar essa
   data de novo, mesmo que a conta seja refeita no meio */
function ptDataImpossivel(k, rot, antes) {
  if (antes == null) antes = PT.cond[k] || "";  /* revisor (29/12): sem a data de quando entrou, fica a que está guardada na tela */
  PT.cond[k] = antes;
  /* usuária de teste (29/12): a frase diz qual data voltou */
  PT.erroData = PT.erro = rot + (antes ? ": data inválida. Voltou a " + antes.split("-").reverse().join("/") + "." : ": data inválida.");
}
/* usuária de teste (29/12): mudou a data com o rascunho guardado e o verde "guardado" continuava, como se a data nova já
   estivesse guardada; com a primeira mudança, o pé volta ao lembrete */
function ptSemErroDeData(rot) {
  if ((PT.erro || "").indexOf(rot + ":") !== 0) return;
  PT.erro = "";
  var e = document.querySelector("[data-k=pt-erro]");
  if (e) e.remove();
}
function ptSemGuardado() {
  if (!PT_GUARDADO) return;
  PT_GUARDADO = null;
  var g = document.querySelector("[data-k=pt-guardado]");
  if (g) g.replaceWith(el("p", { "class": "pe-diz", k: "pt-lembrete", text: PT_LEMBRETE }));
}
function ptCursorNaData(i) { return !!i.dataset.cursor && i.isConnected; }
function ptFreteDaConta(c) { return c.frete ? c.frete_rotulo.replace("R$ ", "") : c.frete_informado ? "0,00" : ""; }

TELAS.proposta = function (args) {
  var cid = parseInt(args[0], 10);
  var inicio = PT.cid === cid ? Promise.resolve() : api("GET", "/api/clientes/" + cid + "/proposta").then(function (p) { ptRecomecar(cid, p); });
  return Promise.all([inicio, api("GET", "/api/clientes/" + cid)]).then(function (x) { return telaProposta(x[1]); });
};

function linhaItemProposta(it, i) {
  var conta = PT.conta && PT.conta.itens[i] && PT.conta.itens[i].codigo === it.codigo ? PT.conta.itens[i] : null;
  var qtd = el("input", { type: "text", inputmode: "numeric", k: "pt-q:" + it.codigo, value: it.quantidade, "class": "pt-qtd",
    "aria-label": "Quantidade de " + it.produto, autocomplete: "off",
    "aria-invalid": ptQtdErrada(it) ? "true" : null, "aria-describedby": ptQtdErrada(it) ? "pt-erro" : null });
  /* usuária de teste (27/12): corrigiu para 25 e o vermelho e o aviso ficavam até guardar de novo. Com o número certo, a marca
     sai na hora; sem nenhum campo marcado, o aviso também (a conta e o servidor conferem de novo ao sair ou guardar) */
  qtd.addEventListener("input", function () {
    if (qtd.getAttribute("aria-invalid") !== "true" || ptQtdErrada({ quantidade: qtd.value })) return;
    ptTirarMarca(qtd);
  });
  qtd.addEventListener("change", function () { PT.itens[i].quantidade = qtd.value.trim(); PT.mudou = true; ptRefazer(ptRecalcular); });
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

/* a montagem volta para a tela de onde veio: Propostas, Funil ou o e-mail da Caixa (usuária de teste e revisor, 19/12) */
var VOLTA_PROPOSTA = { propostas: "Propostas", funil: "Funil", caixa: "Caixa" };
function voltaDaProposta(f) {
  var antes = ESTADO.rotaAntes || "", de = antes.split("/")[0];
  if (VOLTA_PROPOSTA[de]) PT.volta = { href: "#/" + antes, rot: VOLTA_PROPOSTA[de] };
  else if (de !== "proposta" && de !== "") PT.volta = null;
  return PT.volta || { href: "#/clientes/" + f.id, rot: "Ficha" };
}
function telaProposta(f) {
  var c = PT.conta || { itens: [], trava: [], avisos: [] };
  var cab = topo("Proposta", el("p", { "class": "sub-topo", text: f.nome + (f.pessoa && f.pessoa !== f.nome ? ", " + f.pessoa : "") }), voltaDaProposta(f));
  var ja = {}; PT.itens.forEach(function (i) { ja[i.codigo] = 1; });
  var faltam = (PT.produtos || []).filter(function (p) { return !ja[p.codigo]; });
  var escolha = el("select", { k: "pt-produto", "aria-label": "Produto para acrescentar" },
    [el("option", { value: "", text: PT.itens.length ? "Outro produto" : "Escolha o produto" })].concat(faltam.map(function (p) { return el("option", { value: p.codigo, text: p.produto + ", " + p.preco_rotulo }); })));
  var frete = el("input", { type: "text", inputmode: "decimal", k: "pt-frete", value: PT.frete, placeholder: "0 se for grátis", autocomplete: "off",
    "aria-invalid": ptFreteErrado() ? "true" : null, "aria-describedby": ptFreteErrado() ? "pt-erro" : null });
  frete.addEventListener("change", function () { clearTimeout(PT.freteVivo); PT.frete = frete.value.trim(); PT.mudou = true; ptRefazer(ptRecalcular); });
  /* usuária de teste (24/12): o total só mudava ao sair do campo; agora muda enquanto ela digita, sem redesenhar a tela
     (o teclado do celular fica aberto). Valor ainda incompleto não mostra erro: o erro vem ao sair do campo, como antes */
  frete.addEventListener("input", function () {
    clearTimeout(PT.freteVivo);
    PT.freteVivo = setTimeout(function () {
      var corpo = ptCorpo(); corpo.frete = frete.value.trim();
      api("POST", "/api/clientes/" + PT.cid + "/proposta/calcular", corpo).then(function (c) {
        if (!frete.isConnected || frete.value.trim() !== corpo.frete) return;  /* revisor (25/12): tela redesenhada no meio */
        var tot = document.querySelector("[data-k=pt-total]"), fr = document.querySelector("[data-k=pt-frete-valor]");
        if (tot) tot.textContent = c.total_rotulo || "";
        if (fr) fr.textContent = c.frete_rotulo || "";
        /* revisor (27/12): como na quantidade, o frete certo tira a marca na hora */
        if (frete.getAttribute("aria-invalid") === "true") ptTirarMarca(frete);
      }, function () {});
    }, 300);
  });
  var p = f.problema_aberto;
  return [cab, el("main", { "class": "pt-main" }, [
    /* usuária de teste (23/12): o aviso flutuante do cadastro tapava o frete; ele entra no alto da tela, com o Desfazer */
    avisoNoFluxo("Cliente cadastrado: ", "pt-cadastrado"),
    p && p.texto ? el("div", { "class": "prob-f", k: "pt-problema" }, [el("p", { "class": "r" }, [icone("alerta", 14), el("span", { text: "Problema aberto: resolva antes de vender" })]),
      el("p", { "class": "tx-prob", text: p.texto })]) : null,
    el("p", { "class": "nota", k: "pt-origem", text: (PT.tabela ? "Preços da tabela de " + PT.tabela + ". " : "Sem tabela de preços. ") +
      (PT.rascunho ? "Rascunho guardado " + quandoRascunho(PT.rascunho.salvo_em_rotulo) + "." :
        /* usuária de teste (22/12): cliente novo nunca comprou; a frase do que ele compra não faz sentido */
        PT.comecouVazia ? "Escolha os produtos abaixo." : "Começa pelo que o cliente compra.") }),
    /* usuária de teste (24/12): a proposta nova fica no lugar da que está em aberto; antes, a antiga sumia sem aviso */
    PT.substitui ? el("p", { "class": "pt-aviso", k: "pt-substitui", text: "Este cliente já tem uma proposta em aberto: " + PT.substitui + ". Ao enviar esta, ela fica no lugar da antiga." }) : null,
    /* revisor (18/12): mudança que ainda não foi guardada não pode parecer guardada */
    PT.mudou ? el("p", { "class": "pt-aviso", k: "pt-mudou", role: "status", text: "Você mudou a proposta e ainda não guardou." }) : null,
    el("section", { "class": "bloco-f", "aria-label": "Itens da proposta" }, [
      el("h2", { text: "Itens" }),
      /* usuária de teste (24/12): vazia, dizia "nenhum item" duas vezes; o que trava, no quadro do total, já diz */
      PT.itens.length ? el("ul", { "class": "pt-itens" }, PT.itens.map(linhaItemProposta)) : null,
      faltam.length ? el("div", { "class": "pt-mais" }, [escolha, botao("Acrescentar", { "class": "bt quieto", k: "pt-acrescentar" }, function () {
        var pr = faltam.filter(function (x) { return x.codigo === escolha.value; })[0];
        if (!pr) { escolha.focus(); return; }
        PT.itens.push({ codigo: pr.codigo, produto: pr.produto, quantidade: "1" }); PT.mudou = true;
        /* usuária de teste (24/12): o produto entrava com 1 e o aviso de pedido mínimo vinha antes de ela dizer a quantidade;
           o cursor já vai para a quantidade do produto novo, com o 1 marcado para ela digitar por cima */
        ptRecalcular().then(function () {
          var q = document.querySelector("[data-k='pt-q:" + pr.codigo.replace(/['\\]/g, "") + "']");
          if (q) { q.focus(); q.select(); q.scrollIntoView({ block: "center" }); }
        });
      })]) : null]),
    el("section", { "class": "bloco-f pt-conta", "aria-label": "Total da proposta" }, [
      campo("Frete (R$)", frete),
      el("dl", { "class": "pt-soma" }, [el("dt", { text: "Itens" }), el("dd", { k: "pt-subtotal", text: c.subtotal_rotulo || "" }),
        el("dt", { text: "Frete" }), el("dd", { k: "pt-frete-valor", text: c.frete_rotulo || "" })]),
      c.trava.length ? el("div", { "class": "pt-trava", k: "pt-trava", role: "status" }, [el("b", { text: "Ainda não dá para enviar:" }),
        el("ul", null, c.trava.map(function (t) { return el("li", { text: t }); }))]) : null,
      c.avisos.length ? el("p", { "class": "pt-aviso", k: "pt-aviso", text: c.avisos.join(" ") }) : null]),
    blocoCondicoes(), blocoTexto(),
    el("div", { "class": "pe-fixo", on: { pointerdown: function () { PT.tocouNoPe = Date.now(); } } }, [
      /* revisor (18/12): no computador o total ficava abaixo da dobra; ele mora no pé, sempre à vista */
      /* revisor (18/12): com item sem preço, o total não pode parecer completo */
      el("p", { "class": "pt-pe-total" }, [el("span", { k: "pt-total-rot", text: semPreco(c) ? "Total, falta preço de " + plural(semPreco(c), "item", "itens") : "Total" }),
        el("b", { k: "pt-total", text: c.total_rotulo || "" })]),
      /* usuária de teste (27/12): no celular o erro ficava atrás da barra do Total; ele mora no pé, no lugar do lembrete */
      PT.erro ? el("p", { "class": "erro-campo", role: "alert", k: "pt-erro", id: "pt-erro", text: ptErroComProduto() })
        : ptGuardadoAgora() ? el("p", { "class": "pe-diz pe-guardado", k: "pt-guardado", text: PT_GUARDADO.texto })
        : el("p", { "class": "pe-diz", k: "pt-lembrete", text: PT_LEMBRETE }),
      botao("Guardar rascunho", { "class": "bt cheio", k: "pt-guardar" }, function () {
        ptSemRefazer();
        /* usuária de teste (28/12): 31/02 digitado no campo de data sumia ao guardar, sem erro (o navegador deixa o campo vazio) */
        var ruim = [["chegada", "Chega até"], ["validade", "Vale até"]].map(function (d) {
          return d.concat(document.querySelector("[data-k=pt-" + d[0] + "]")); }).filter(function (d) { return d[2] && d[2].validity && d[2].validity.badInput; })[0];
        /* revisor (29/12): a mesma frase e a mesma data de volta que ao sair do campo, e a conta refeita com ela */
        if (ruim) { ptDataImpossivel(ruim[0], ruim[1], ruim[2].dataset.antes); ptRecalcular().then(ptIrAoErro); return; }
        api("POST", "/api/clientes/" + PT.cid + "/proposta/rascunho", ptCorpo()).then(function (x) {
          /* usuária de teste (idade 3): no celular o aviso flutuante cobria o campo de data; o "guardado" fica no pé, no lugar do lembrete */
          PT_GUARDADO = { texto: x.mensagem + ".", em: Date.now(), cid: PT.cid }; PT.cid = null; ptVoltarLembrete(); anunciar(PT_GUARDADO.texto); return atualizar();  /* lê de novo: o texto e o que falta vêm do guardado */
        }, function (e) {  /* revisor (25/12): com erro, a conta à vista vem refeita do que está na tela, e o erro fica */
          PT.erroData = "";  /* revisor (29/12): o erro de data antigo não volta no lugar deste */
          return ptRecalcular().then(function () { PT.erro = e.message; return atualizar(); }).then(ptIrAoErro);
        });
      }),
      PT.rascunho ? botao("Descartar rascunho", { "class": "bt quieto", k: "pt-descartar" }, function () {
        ptSemRefazer();
        api("POST", "/api/clientes/" + PT.cid + "/proposta/descartar", {}).then(function (x) { PT.cid = null; avisar(x.mensagem, false); return atualizar(); });
      }) : null])
  ])];
}

/* ------------------------------------------------------------------ tela Propostas (tarefa 18, etapa 4)
   Decisão do Vini (18/12, 14h29): a proposta precisa de uma entrada visível, e não só o link dentro da ficha. Em cima, a
   Nova proposta, que pede o cliente (busca por nome) e abre a mesma tela de montar; abaixo, o que está em aberto: o que
   falta terminar e o que espera o cliente. Quem pediu para não ser chamado não aparece (o servidor já tira). */
function linhaPropostas(x, href, b, alerta) {
  /* etapa 6: a proposta enviada abre as saídas (aceitou, recusou, ficha); a por terminar abre direto */
  var attrs = { "class": "lin pr-lin", href: href, k: "pr:" + (x.negocio_id ? "n" + x.negocio_id : "c" + x.contato_id) };
  if (x.negocio_id) attrs.on = { click: function (ev) { ev.preventDefault(); folhaDaProposta(x); } };
  return el("li", null, el("a", attrs, [
    el("div", { "class": "tx" }, [
      el("div", { "class": "t1" }, [el("span", { "class": "nome", text: x.nome }), el("span", { "class": "q", text: x.valor_rotulo })]),
      el("div", { "class": "b" + (alerta ? " atrasado" : "") }, alerta ? [icone("alerta", 14), b] : [b])]),
    icone("seta", 18)]));
}
function folhaNovaProposta(clientes) {
  var q = el("input", { type: "search", id: "np-q", placeholder: "Nome da loja ou da pessoa", autocomplete: "off", k: "np-q" });
  var res = el("ul", { "class": "lista", k: "np-lista" });
  function sem(t) { return String(t || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, ""); }
  function mostrar() {
    var t = sem(q.value.trim());
    var achados = clientes.filter(function (c) { return !t || sem(c.nome).indexOf(t) >= 0 || sem(c.pessoa).indexOf(t) >= 0; });
    limpar(res);
    achados.slice(0, 8).forEach(function (c) {
      res.appendChild(el("li", null, el("a", { "class": "lin", href: "#/proposta/" + c.id, k: "np:" + c.id, on: { click: fecharFolha } }, [
        el("div", { "class": "tx" }, [el("div", { "class": "nome", text: c.nome }), c.pessoa !== c.nome ? el("div", { "class": "b", text: c.pessoa }) : null]),
        icone("seta", 18)])));
    });
    if (!achados.length) res.appendChild(el("li", { "class": "nota", text: "Nenhum cliente com esse nome." }));
  }
  q.addEventListener("input", mostrar);
  abrirFolha("Nova proposta", [campo("Para qual cliente?", q, "np-q"), res,
    el("p", { "class": "nota", text: "Quem pediu para não ser chamado não aparece aqui." }),
    botao([icone("clientes", 18), "Ainda não é cliente: cadastrar"], { "class": "bt contorno", k: "np-cadastrar" }, function () { folhaClienteNovo(q.value.trim()); })]);
  mostrar();
}
/* decisão do Vini (21/12): quem ainda não é cliente também recebe proposta. Pede só o que a proposta usa; o nome digitado
   na busca já vem no campo da loja (a maior parte das propostas é para lojistas). Cadastrou, abre a montagem da proposta, com Desfazer no aviso. */
function folhaClienteNovo(nome) {
  function entrada(k, tipo, extra) { return el("input", Object.assign({ type: tipo, k: k, autocomplete: "off" }, extra || {})); }
  var loja = entrada("cn-loja", "text", { value: nome || "" }), pessoa = entrada("cn-pessoa", "text");
  var tel = entrada("cn-tel", "tel", { inputmode: "tel", placeholder: "DDD e número" }), email = entrada("cn-email", "email", { inputmode: "email" });
  var erro = erroCampo();
  var ok = botao("Cadastrar e montar a proposta", { "class": "bt cheio", k: "cn-ok" }, function () {
    ok.disabled = true; erro.textContent = "";
    api("POST", "/api/clientes/novo", { pessoa: pessoa.value, loja: loja.value, telefone: tel.value, email: email.value }).then(function (r) {
      fecharFolha();
      location.hash = "#/proposta/" + r.id;
      avisar(r.mensagem, true);
    }, function (e) {
      ok.disabled = false; erro.textContent = e.message;
      /* usuária de teste (22/12): o aviso do número que parece CPF ficava longe do Telefone. O erro de um campo vai para baixo
         dele, que fica marcado e com o foco; os outros ficam perto do botão */
      [tel, email].forEach(function (x) { x.removeAttribute("aria-invalid"); x.removeAttribute("aria-describedby"); });
      var msg = String(e.message || ""), alvo = /CPF|Telefone com DDD/.test(msg) ? tel : /^E-mail/.test(msg) ? email : null;
      if (alvo) {
        erro.id = erro.id || "cn-erro";
        alvo.parentNode.after(erro); alvo.setAttribute("aria-invalid", "true"); alvo.setAttribute("aria-describedby", erro.id); alvo.focus();
        /* revisor (23/12): ao corrigir o campo, a marca sai */
        alvo.addEventListener("input", function () { alvo.removeAttribute("aria-invalid"); }, { once: true });
      }
      else if (erro.parentNode !== jaE.parentNode || erro.nextSibling !== jaE) jaE.before(erro);
      /* usuária de teste (22/12): já é cliente; a proposta dele fica a um toque, sem voltar à busca */
      limpar(jaE);
      if (e.dados && e.dados.cliente_id) jaE.appendChild(botao("Montar a proposta de " + e.dados.cliente_nome, { "class": "bt contorno", k: "cn-ja" },
        function () { fecharFolha(); location.hash = "#/proposta/" + e.dados.cliente_id; }));
    });
  });
  var jaE = el("div", { k: "cn-ja-lugar" });
  abrirFolha("Cliente novo", [campo("Loja (em branco, se for pessoa)", loja), campo("Nome da pessoa", pessoa), campo("Telefone", tel), campo("E-mail", email),
    el("p", { "class": "nota", text: "Telefone ou e-mail: basta um, para mandar a proposta." }), erro, jaE, ok]);
}
/* auditor (24/12) e usuária de teste: o topo misturava "clientes responderam" com "propostas esperando". Conta só propostas,
   a mesma unidade das três listas; com um grupo só, uma frase curta. Usuária de teste (26/12): "em aberto" com um rascunho
   confundia (para ela, em aberto é o que está com o cliente); com vários grupos, só o total e os grupos */
function resumoPropostas(nT, nR, nE) {
  var partes = [[nT, "para terminar"], [nR, "com resposta do cliente"], [nE, "esperando o cliente"]].filter(function (p) { return p[0]; });
  var total = nT + nR + nE;
  if (!total) return "Nenhuma proposta em aberto";
  if (partes.length === 1) return plural(total, "proposta ", "propostas ") + partes[0][1];
  return plural(total, "proposta: ", "propostas: ") + partes.map(function (p) { return p[0] + " " + p[1]; }).join(", ");
}
TELAS.propostas = function () {
  return api("GET", "/api/propostas").then(function (r) {
    var nT = r.terminar.length, nR = r.respondeu.length, nE = r.esperando.length;
    var sub = resumoPropostas(nT, nR, nE);
    return [topo("Propostas", el("p", { "class": "sub-topo", k: "pr-resumo", text: sub })), el("main", { "class": "pr-main" }, [
      botao([icone("nota", 18), "Nova proposta"], { "class": "bt cheio", k: "pr-nova" }, function () { folhaNovaProposta(r.clientes); }),
      nT ? el("section", { "aria-label": "Para terminar" }, [el("h2", { "class": "sec-t", text: "Para terminar" }),
        el("ul", { "class": "lista", k: "pr-terminar" }, r.terminar.map(function (x) {
          return linhaPropostas(x, x.conversa_id ? "#/caixa/" + x.conversa_id : "#/proposta/" + x.contato_id, x.situacao, false);
        }))]) : null,
      /* revisor (19/12): quem respondeu espera a vendedora, não o contrário; vem antes e separado */
      nR ? el("section", { "aria-label": "O cliente respondeu" }, [el("h2", { "class": "sec-t", text: "O cliente respondeu: sua vez" }),
        el("ul", { "class": "lista", k: "pr-respondeu" }, r.respondeu.map(function (x) { return linhaPropostas(x, "#/clientes/" + x.contato_id, x.situacao, false); }))]) : null,
      nE ? el("section", { "aria-label": "Esperando o cliente" }, [el("h2", { "class": "sec-t", text: "Esperando o cliente" }),
        el("ul", { "class": "lista", k: "pr-esperando" }, r.esperando.map(function (x) { return linhaPropostas(x, "#/clientes/" + x.contato_id, x.situacao, x.alerta); }))]) : null,
      !nT && !nR && !nE ? el("div", { "class": "papel vazio", role: "status" }, [el("b", { text: "Nenhuma proposta em aberto" }), "Toque em Nova proposta para começar."]) : null
    ])];
  });
};

/* ------------------------------------------------------------------ aceita ou recusada (tarefa 18, etapa 6)
   O motivo da recusa em um toque; aceita pede só o valor final, que pode ficar em branco (vale o da proposta).
   A lista de motivos é a do servidor (MOTIVOS_RECUSA em servidor/nucleo.py; um teste confere que são iguais). */
var MOTIVOS_RECUSA = ["Preço", "Prazo de entrega", "Comprou de outro", "Não precisa agora", "Sem resposta"];
function folhaAceitou(nid, nome, valorRotulo) {
  var valor = el("input", { type: "text", inputmode: "decimal", k: "ac-valor", autocomplete: "off", placeholder: valorRotulo ? valorRotulo.replace("R$ ", "") : "" });
  var erro = erroCampo();
  var ok = botao("Confirmar venda", { "class": "bt cheio", k: "ac-ok" }, function () {
    enviarFolha(ok, erro, "POST", "/api/negocios/" + nid + "/proposta", { resultado: "aceita", valor: valor.value });
  });
  abrirFolha("Aceitou: " + nome, [campo("Valor final (R$)", valor), el("p", { "class": "nota", text: valorRotulo ? "Em branco, fica o valor da proposta: " + valorRotulo + "." : "Em branco, fica o valor da proposta." }), erro, ok]);
}
function folhaRecusou(nid, nome) {
  abrirFolha("Recusou: " + nome, [el("p", { "class": "nota", text: "Por quê? Um toque registra e tira das propostas em aberto." }),
    el("div", { "class": "opcoes" }, MOTIVOS_RECUSA.map(function (m) {
      return opcao(m, null, function () { fecharFolha(); agir("POST", "/api/negocios/" + nid + "/proposta", { resultado: "recusada", motivo: m }); }, { k: "rc:" + m });
    }))]);
}
function folhaDaProposta(x) {
  /* revisor (19/12): ir à ficha passou de 1 para 2 toques, em troca de registrar o resultado sem sair daqui */
  abrirFolha(x.nome, [el("p", { "class": "motivo", text: x.valor_rotulo + ". " + x.situacao }), el("div", { "class": "opcoes" }, [
    /* usuária de teste (27/12): ela tocava no Bistrô para ler o que ele respondeu e não achava; a resposta por e-mail abre na Caixa */
    x.resposta_conversa_id ? opcao("Ver a resposta", "Abre o e-mail na Caixa, para responder", function () {
      fecharFolha(); location.hash = "#/caixa/" + x.resposta_conversa_id; }, { k: "pr-resposta" }) : null,
    opcao("Aceitou", "Registrar a venda com o valor final", function () { folhaAceitou(x.negocio_id, x.nome, x.valor_rotulo); }, { k: "pr-aceitou" }),
    opcao("Recusou", "Desistiu ou disse não: sai das propostas", function () { folhaRecusou(x.negocio_id, x.nome); }, { k: "pr-recusou" }),
    opcao("Ver a ficha", null, function () { fecharFolha(); location.hash = "#/clientes/" + x.contato_id; }, { k: "pr-ficha" })])]);
}
