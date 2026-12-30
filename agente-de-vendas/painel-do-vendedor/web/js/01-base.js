/* Vendas em Dia: painel do vendedor. Interface única, usada pelo aplicativo (fala com o servidor local)
   e pela demonstração (fala com o backend dentro do navegador, window.BackendDemo).
   Regra de ouro: todo dado entra na tela por textContent; nunca se monta HTML a partir de texto. */
"use strict";

var ESTADO = { inicio: null, csrf: "", rota: "", tela: null, dica: false, contadores: {} };
var DEMO = !!window.BackendDemo;

/* ------------------------------------------------------------------ elementos */
function el(tag, attrs, filhos) {
  var e = document.createElement(tag), k;
  if (attrs) for (k in attrs) {
    if (!Object.prototype.hasOwnProperty.call(attrs, k) || attrs[k] == null || attrs[k] === false) continue;
    if (k === "class") e.className = attrs[k];
    else if (k === "text") e.textContent = String(attrs[k]);
    else if (k === "on") { for (var ev in attrs.on) e.addEventListener(ev, attrs.on[ev]); }
    else if (k === "k") e.dataset.k = attrs[k];
    else if (k === "value") e.value = attrs[k];
    else e.setAttribute(k, attrs[k] === true ? "" : String(attrs[k]));
  }
  junta(e, filhos);
  return e;
}
function junta(e, filhos) {
  if (filhos == null) return;
  if (!Array.isArray(filhos)) filhos = [filhos];
  filhos.forEach(function (f) {
    if (f == null || f === false) return;
    if (Array.isArray(f)) junta(e, f);
    else e.appendChild(typeof f === "object" ? f : document.createTextNode(String(f)));
  });
}
function limpar(e) { while (e.firstChild) e.removeChild(e.firstChild); return e; }

var ICONES = {
  hoje: "M4 6h16v14H4zM4 10h16M8 3v4M16 3v4M8.5 15l2 2 4-4",
  caixa: "M4 13l2.5-8h11L20 13v6H4zM4 13h5l1 2h4l1-2h5",
  agenda: "M4 6h16v14H4zM4 10h16M8 3v4M16 3v4M8 14h3M13 14h3M8 17h3",
  clientes: "M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM3 20c0-3.3 2.7-6 6-6s6 2.7 6 6M16 11a3 3 0 1 0 0-6M17 14c2.4.4 4 2.8 4 6",
  funil: "M4 5h4v14H4zM10 5h4v9h-4zM16 5h4v5h-4z",
  numeros: "M5 20V11M10 20V5M15 20v-7M20 20v-4M3 20h19",
  conexoes: "M9 7V3M15 7V3M7 7h10v4a5 5 0 0 1-10 0zM12 16v5",
  busca: "M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13zM15.5 15.5L20 20",
  mais: "M4 7h16M4 12h16M4 17h16",
  seta: "M9 6l6 6-6 6",
  baixo: "M6 9l6 6 6-6",
  voltar: "M15 6l-6 6 6 6",
  check: "M5 12.5l4.5 4.5L19 7.5",
  x: "M6 6l12 12M18 6L6 18",
  whats: "M5 19l1.3-3.6A7.5 7.5 0 1 1 9 18.3zM9.5 9.5c.3 2 2 3.8 4 4.2",
  email: "M4 6h16v12H4zM4 7l8 6 8-6",
  tel: "M7 4h3l1.5 4-2 1.3a10 10 0 0 0 5.2 5.2L16 12.5l4 1.5v3c0 1-1 2-2 2C10.3 19 5 13.7 5 6c0-1 1-2 2-2z",
  tarefa: "M5 6h14M5 12h14M5 18h9",
  registrar: "M5 19h4L19 9l-4-4L5 15zM13 7l4 4",
  alca: "M9 6h.01M15 6h.01M9 12h.01M15 12h.01M9 18h.01M15 18h.01",
  alerta: "M12 4l9 16H3zM12 10v4M12 17h.01",
  reuniao: "M4 7h11v10H4zM15 10l5-3v10l-5-3",
  nota: "M6 4h9l3 3v13H6zM9 10h6M9 14h6",
  pedido: "M6 7h12l-1 13H7zM9 7a3 3 0 0 1 6 0",
  sair: "M14 5h5v14h-5M10 8l-4 4 4 4M6 12h10",
  tema: "M12 4a8 8 0 1 0 8 8 6 6 0 0 1-8-8z",
  mover: "M5 12h14M15 8l4 4-4 4",
  desfazer: "M9 7L5 11l4 4M5 11h9a5 5 0 0 1 0 10h-2",
  sugestao: "M12 3v5M12 16v5M3 12h5M16 12h5M7 7l2 2M15 15l2 2M7 17l2-2M15 9l2-2",
  transcricao: "M6 3h12v18H6zM9 8h6M9 12h6M9 16h4",
  relogio: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5l3 2",
  pasta: "M3 6h6l2 2h10v11H3z",
  arquivo: "M6 3h8l4 4v14H6zM14 3v4h4M12 17v-6M9 14l3-3 3 3",
  lixo: "M5 7h14M10 11v6M14 11v6M7 7l1 13h8l1-13M9 7V4h6v3",
  citar: "M5 5h14v10H10l-5 4z",
  cima: "M6 15l6-6 6 6",
  inicio: "M4 4h7v7H4zM13 4h7v4h-7zM13 10h7v10h-7zM4 13h7v7H4z",
  bem: "M5 19C5 10 11 5 20 4c-1 9-6 15-15 15zM5 19l8-8",
  sino: "M6 16V11a6 6 0 0 1 12 0v5l2 2H4zM10 20a2 2 0 0 0 4 0"
};
function icone(nome, tam) {
  var ns = "http://www.w3.org/2000/svg";
  var s = document.createElementNS(ns, "svg");
  s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("width", tam || 22); s.setAttribute("height", tam || 22);
  s.setAttribute("aria-hidden", "true"); s.setAttribute("focusable", "false");
  var p = document.createElementNS(ns, "path");
  p.setAttribute("d", ICONES[nome] || ""); p.setAttribute("fill", "none"); p.setAttribute("stroke", "currentColor");
  p.setAttribute("stroke-width", nome === "alca" ? "3" : "2"); p.setAttribute("stroke-linecap", "round"); p.setAttribute("stroke-linejoin", "round");
  s.appendChild(p);
  return s;
}
function botao(texto, attrs, aoClicar) {
  attrs = attrs || {};
  var b = el("button", Object.assign({ type: "button", "class": "bt" }, attrs), texto);
  if (aoClicar) b.addEventListener("click", aoClicar);
  return b;
}
function link(texto, href, attrs) { return el("a", Object.assign({ href: href }, attrs || {}), texto); }
function plural(n, um, muitos) { return n + " " + (n === 1 ? um : muitos); }
function selo(classe, texto, leitor) { return el("span", { "class": "selo " + classe }, [leitor ? el("span", { "class": "so-leitor", text: leitor + ": " }) : null, texto]); }

/* ------------------------------------------------------------------ comunicação com o backend */
function ErroApi(msg, status, recomecar, dados) { this.message = msg; this.status = status; this.recomecar = !!recomecar; this.dados = dados || {}; }
/* revisor (15/12): o Desfazer fora do aviso (Reunião registrada e quadro Entrou agora) só vale enquanto aquela gravação
   for a última; depois de outra, ele desfaria a coisa errada. Guarda o caminho da última gravação que se desfaz. */
var ULTIMA_GRAVACAO = "";
function ultimaFoiReuniao(id) { return new RegExp("^/api/pos/" + (id || "\\d+") + "/confirmar$").test(ULTIMA_GRAVACAO); }
function api(metodo, caminho, corpo) {
  return pedirAoPainel(metodo, caminho, corpo).then(function (d) {
    if (metodo !== "GET") { if (caminho === "/api/desfazer") ULTIMA_GRAVACAO = ""; else if (d && d.desfazer) ULTIMA_GRAVACAO = caminho; }
    return d;
  });
}
function pedirAoPainel(metodo, caminho, corpo) {
  if (DEMO) {
    return window.BackendDemo.tratar(metodo, caminho, corpo).then(function (r) { return trata(r.status, r.dados); });
  }
  var op = { method: metodo, credentials: "same-origin", headers: {} };
  if (metodo !== "GET") {
    op.headers["Content-Type"] = "application/json";
    op.headers["X-CSRF"] = ESTADO.csrf;
    op.body = JSON.stringify(corpo || {});
  }
  return fetch(caminho, op).then(function (r) {
    return r.json().catch(function () { return { ok: false, erro: "Resposta inválida do painel." }; })
      .then(function (d) { return trata(r.status, d); });
  }, function () { throw new ErroApi("O painel não respondeu. Ele ainda está aberto no computador?", 0); });
}
function trata(status, d) {
  if (status === 401 && !DEMO) { mostrarEntrada(); throw new ErroApi(d.erro || "Entre com a sua senha.", 401); }
  if (status >= 400 || (d && d.ok === false && d.erro)) throw new ErroApi((d && d.erro) || "Não deu certo.", status, DEMO && d && d.recomecar, d);
  return d;
}
function qs(o) {
  var p = []; for (var k in o) if (o[k] != null && o[k] !== "") p.push(encodeURIComponent(k) + "=" + encodeURIComponent(o[k]));
  return p.length ? "?" + p.join("&") : "";
}

/* o combinado que segue aberto depois de resolver o problema ou registrar a conversa, e pode ser o mesmo assunto: a ficha
   pergunta, e ela cumpre com um toque (usuária de teste, 15/12). Vale até a próxima ação ou troca de tela. */
var CUMPRIR = null, CUMPRIR_VOLTA = null;
window.addEventListener("hashchange", function () { CUMPRIR = null; });
/* com a pergunta na ficha, o aviso não repete o combinado (revisor, 15/12) */
function avisarFeito(r) {
  CUMPRIR = (r && r.cumprir) || null;
  if (r && r.mensagem) avisar(CUMPRIR && document.querySelector(".porque-f") ? r.mensagem.replace(". Ainda aberto: " + CUMPRIR.texto, "") : r.mensagem, !!r.desfazer);
}
/* a mesma pergunta fora da ficha (Tarefas e Reunião registrada), com o nome do cliente (usuária de teste, 17/12) */
function perguntaCombinado(k, cliente) {
  return el("div", { "class": "cumprir-junto", k: "cumprir-fora", role: "group", "aria-label": k.passo ? "O próximo passo está feito?" : "Também cumpriu este combinado?" }, [
    el("p", null, [k.passo ? "Isso cumpre o próximo passo de " + cliente + "? " : "Também cumpriu o combinado" + (cliente ? " com " + cliente : "") + "? ", el("b", { text: k.texto })]),
    el("div", { "class": "cumprir-bts" }, [
      k.passo ? botao([icone("check", 18), "Passo feito"], { "class": "bt contorno pequeno", k: "cumprir-fora-sim", "aria-label": "Passo feito: " + k.texto }, function () { agir("POST", "/api/clientes/" + k.cid + "/proximo", { feito: true, de: k.texto }).catch(function () { CUMPRIR = null; atualizar(); }); })
        : botao([icone("check", 18), "Cumpri"], { "class": "bt contorno pequeno", k: "cumprir-fora-sim", "aria-label": "Cumpri: " + k.texto }, function () { agir("POST", "/api/combinados/" + k.id, { cumprido: true }); }),
      botao("Ainda não", { "class": "bt quieto pequeno", k: "cumprir-fora-nao" }, function () { CUMPRIR = null; atualizar(); })])]);
}
/* ações que mudam algo: mostram aviso com Desfazer e redesenham */
function agir(metodo, caminho, corpo, depois) {
  return api(metodo, caminho, corpo).then(function (r) {
    avisarFeito(r);
    return atualizar().then(function () { if (depois) depois(r); return r; });
  }, function (e) { avisar(e.message, false); if (e && e.recomecar) botaoRecomecarNoAviso(); if (e && typeof e === "object") e.avisado = true; throw e; });
}
function desfazer() {
  var desfeita = ULTIMA_GRAVACAO;
  return api("POST", "/api/desfazer", {}).then(function (r) {
    /* usuária de teste (11/12, 15h36): depois do Desfazer, o quadro "Entrou agora" não pode seguir listando o que saiu */
    if (typeof FICHA_ENTROU !== "undefined") FICHA_ENTROU = null;
    FEITO_LEVADO = null;
    /* desfeita a reunião, nada do que ela criou continua na tela (revisor, 17/12); desfeito só o último campo confirmado,
       a tela volta ao que os toques de antes criaram (sobra de 17/12) */
    var volta = DESFAZ_POS && DESFAZ_POS.caminho === desfeita ? DESFAZ_POS : null;
    PASSO_POS = volta ? volta.passo : null; CRIADO_POS = volta ? volta.criado : null; DESFAZ_POS = null;
    CUMPRIR = null; /* revisor (15/12): desfeito o Resolvido, a pergunta do combinado também sai */
    if (typeof PESSOAL_POS !== "undefined") PESSOAL_POS = null;  /* revisor (23/12): desfeito o Confirmar, o aviso da parte pessoal sai */
    /* usuária de teste (22/12): desfeito o Cumpri (os três, os dois ou sem a tarefa), a pergunta volta como estava */
    var cumpriVolta = CUMPRIR_VOLTA && CUMPRIR_VOLTA.caminho === desfeita;
    if (cumpriVolta) CUMPRIR = CUMPRIR_VOLTA.cumprir;
    CUMPRIR_VOLTA = null;
    /* usuária de teste (22/12): o Desfazer do Cumpri volta só o Cumpri; o problema segue resolvido, e a tela diz */
    avisar(r.mensagem + (cumpriVolta && r.ok ? ". O problema segue resolvido" : ""), false);
    /* revisor (22/12): desfeito o cadastro, a proposta do cliente que saiu não tem mais o que mostrar: volta a Propostas */
    if (desfeita === "/api/clientes/novo" && /^#\/proposta\//.test(location.hash)) { location.hash = "#/propostas"; return; }
    return atualizar();
  }, function (e) { avisar(e.message, false); });
}

/* ------------------------------------------------------------------ aviso com Desfazer */
var TORRADA_T = null;
/* tarefa 16 (11/12 7h, vendedora): no celular o aviso flutuante cobria o começo de "Por que falar hoje" na ficha.
   Lá o aviso entra no fluxo da página, dentro do quadro Entrou agora (ver avisoNoFluxo). Uma ação nova o desfaz.
   Rodada das 10h de 11/12 (vendedora, 10h08): no computador (1280 px) ele cobria o topo de "Por que falar hoje";
   agora fica no quadro também no computador. */
var TORRADA_FLUXO = null;
function avisoNoFluxo(prefixo, k, longo) {
  var t = document.getElementById("torrada");
  /* usuária de teste (14/12, 10h15): o aviso do Confirmar tudo começa por "Reunião registrada" e traz o Levado para a
     ficha no meio; ficava flutuando sobre o quadro no computador */
  if (t && !t.hidden && t.textContent.indexOf(prefixo) !== -1) {
    var sp = t.querySelector("span");
    /* com "longo", o Desfazer fica o mesmo tempo que ficaria no aviso flutuante (o do Enviar da Caixa, 27/12); sem ele, 7 s */
    var txt = sp ? sp.textContent : t.textContent, comD = !!t.querySelector("[data-k=desfazer]");
    TORRADA_FLUXO = { texto: txt, desfazer: comD, ate: longo ? TORRADA_DESDE + duracaoAviso(txt, comD) : Date.now() + 7000 };
    t.hidden = true; clearTimeout(TORRADA_T);
  }
  var a = TORRADA_FLUXO;
  if (!a || Date.now() >= a.ate) { TORRADA_FLUXO = null; return null; }
  /* revisor (22/12 e 24/12): o aviso guardado de uma tela não aparece em outra; só onde o texto dele traz o prefixo */
  if (a.texto.indexOf(prefixo) === -1) return null;
  var caixa = el("div", { "class": "aviso-fluxo", role: "status", k: k }, [el("span", { text: a.texto }),
    a.desfazer ? el("button", { type: "button", k: k + "-desfazer", on: { click: function () { TORRADA_FLUXO = null; desfazer(); } } }, "Desfazer") : null]);
  /* revisor (14/12): aos 7 s o aviso sumia e a ficha pulava embaixo do dedo. O texto fica, calmo, e só o Desfazer sai */
  setTimeout(function () { if (TORRADA_FLUXO === a) TORRADA_FLUXO = null; if (caixa.parentNode) { caixa.classList.add("passou"); proximaDica(); } }, a.ate - Date.now());
  return caixa;
}
/* sessão das 10h de 14/12 (revisor): em 390 px o aviso flutuante do Confirmar tudo cobria o Ver ficha e o Desfazer da tela
   "Reunião registrada". Lá o flutuante sai e o trecho a partir do prefixo vira texto fixo da tela (não some nem faz a
   tela pular). Usuária de teste (15/12): a ficha aberta dali não repete o aviso, que empurrava o que ela deve para fora
   da tela; o Desfazer fica na Reunião registrada e no quadro Entrou agora, enquanto for a última gravação. */
var FEITO_LEVADO = null;
function trechoFixoDoAviso(prefixo, id) {
  var t = document.getElementById("torrada");
  if (t && !t.hidden && t.textContent.indexOf(prefixo) !== -1) {
    var sp = t.querySelector("span"), texto = sp ? sp.textContent : t.textContent;
    t.hidden = true; clearTimeout(TORRADA_T);
    FEITO_LEVADO = { id: id, texto: texto.slice(texto.indexOf(prefixo)) };
  }
  return FEITO_LEVADO && FEITO_LEVADO.id === id ? FEITO_LEVADO.texto : "";
}
/* a tela já diz o mesmo que o aviso e tem o próprio Desfazer: o flutuante sai */
function avisoJaNaTela(prefixo, temDesfazer) {
  var t = document.getElementById("torrada");
  if (temDesfazer && t && !t.hidden && t.textContent.indexOf(prefixo) === 0) { t.hidden = true; clearTimeout(TORRADA_T); proximaDica(); }
}
/* usuária de teste (15/12: "o aviso me segue para a tela seguinte e fica em cima do Enviar"): trocou de tela, o aviso sai.
   Quem avisa e já troca de tela no mesmo passo (Levar para a ficha) não conta (troca na mesma hora). */
var TORRADA_DESDE = 0;
window.addEventListener("hashchange", function () {
  var t = document.getElementById("torrada");
  if (t && !t.hidden && Date.now() - TORRADA_DESDE > 300) { t.hidden = true; clearTimeout(TORRADA_T); }
});
/* usuária de teste (17/12): confirmou um campo da reunião e o aviso tapou o Confirmar o resto, com o Desfazer no lugar dele.
   Com botões presos no pé da tela, o aviso fica acima deles */
function subirTorrada() {
  var t = document.getElementById("torrada"), pe = document.querySelector(".pe-fixo"), y = pe ? pe.getBoundingClientRect().top : -1;
  /* usuária de teste (30/12): o aviso cobria a fila "Confirmar depois / Confirmar só este" do campo aberto, grudada acima do pé */
  /* revisor (30/12): vários campos podem estar abertos; vale a fila mais alta entre as da metade de baixo da tela */
  Array.prototype.forEach.call(document.querySelectorAll(".rev.aberto > .rev-edita > .fila"), function (fila) {
    var yf = fila.getBoundingClientRect().top;
    if (yf > window.innerHeight / 2 && yf < window.innerHeight && (y <= 0 || yf < y)) y = yf;
  });
  t.style.bottom = y > 0 && y < window.innerHeight ? Math.round(window.innerHeight - y + 8) + "px" : "";
}
/* revisor (28/12): texto que aparece dentro da tela redesenhada nasce pronto e o leitor de tela não lê; ele é dito também
   neste lugar escondido, que existe desde o começo da página */
function anunciar(texto) {
  var a = document.getElementById("anuncio");
  if (!a) return;
  a.textContent = "";
  setTimeout(function () { a.textContent = texto; }, 50);
}
function avisar(texto, comDesfazer) {
  var t = document.getElementById("torrada");
  TORRADA_DESDE = Date.now();
  TORRADA_FLUXO = null;
  limpar(t);
  t.appendChild(el("span", { text: texto }));
  /* usuária de teste (20/12): depois do Mandei, o Desfazer aparece junto da pergunta da ficha; diz o que desfaz */
  var rotulo = /^Mensagem registrada/.test(texto) ? "Desfazer o Mandei" : "Desfazer";
  if (comDesfazer) t.appendChild(el("button", { type: "button", k: "desfazer", on: { click: function () { t.hidden = true; desfazer(); } } }, rotulo));
  t.hidden = false;
  subirTorrada();
  clearTimeout(TORRADA_T);
  TORRADA_T = setTimeout(function () { t.hidden = true; proximaDica(); }, duracaoAviso(texto, comDesfazer));
}
/* aviso longo fica mais (usuária de teste e revisor, 22/12): uns 70 ms por letra, até 15 segundos */
function duracaoAviso(texto, comDesfazer) {
  return Math.min(15000, Math.max(comDesfazer ? 7000 : 4000, String(texto || "").length * 70));
}

/* ------------------------------------------------------------------ folha (diálogo nativo) */
var FOLHA, FOLHA_VOLTA = null;
function abrirFolha(titulo, corpo, aoFechar) {
  FOLHA = FOLHA || document.getElementById("folha");
  if (FOLHA.open) FOLHA.close();
  FOLHA_VOLTA = document.activeElement;
  limpar(FOLHA);
  FOLHA.appendChild(el("div", { "class": "puxador", "aria-hidden": "true" }));
  FOLHA.appendChild(el("div", { "class": "folha-cab" }, [
    el("h2", { id: "folha-titulo", text: titulo }),
    el("button", { type: "button", "class": "icb", "aria-label": "Fechar", k: "fechar-folha", on: { click: fecharFolha } }, icone("x"))
  ]));
  FOLHA.appendChild(el("div", { "class": "folha-corpo" }, corpo));
  FOLHA.onclose = function () { if (aoFechar) aoFechar(); if (FOLHA_VOLTA && document.contains(FOLHA_VOLTA)) FOLHA_VOLTA.focus(); };
  FOLHA.showModal();
  var foco = FOLHA.querySelector("[autofocus]") || FOLHA.querySelector(".folha-corpo button, .folha-corpo input, .folha-corpo textarea, .folha-corpo select");
  if (foco) foco.focus();
}
function fecharFolha() { if (FOLHA && FOLHA.open) FOLHA.close(); }
function opcao(texto, sub, fn, attrs) {
  return el("button", Object.assign({ type: "button", "class": "opcao", on: { click: fn } }, attrs || {}), [el("span", { text: texto }), sub ? el("span", { "class": "sub", text: sub }) : null]);
}
function campo(rotulo, controle, id) {
  controle.id = controle.id || id || ("c" + Math.random().toString(36).slice(2, 8));
  return el("div", { "class": "campo" }, [el("label", { "for": controle.id, text: rotulo }), controle]);
}
function erroCampo() { return el("p", { "class": "erro-campo", role: "alert" }); }
/* usuária de teste (24/12): "nada avisa antes de gravar". Enquanto ela digita, o painel diz se o texto tem parte pessoal
   (a mesma regra do servidor, servidor/sensivel.py) e o que vai acontecer com ela. É só um aviso: se o painel não responder,
   ele some, e a regra de verdade continua no servidor ao gravar. */
/* revisor (25/12): com a recusa do servidor na tela, nenhum aviso aparece (nem o que ainda estava esperando) até ela digitar de novo */
var PESSOAL_RECUSA_NA_TELA = false;
function avisoPessoal(controle, frase) {
  var nota = el("p", { "class": "nota aviso-pessoal", "aria-live": "polite", hidden: true });
  nota.id = "pessoal-" + Math.random().toString(36).slice(2, 8);
  controle.setAttribute("aria-describedby", nota.id);
  var espera = null, vez = 0;
  function conferir() {
    var t = controle.value, minha = ++vez;
    if (!t.trim()) { nota.hidden = true; nota.textContent = ""; return; }
    api("POST", "/api/pessoal", { texto: t }).then(function (r) {
      if (minha !== vez || PESSOAL_RECUSA_NA_TELA) return;
      var apareceu = r.pessoal && nota.hidden;
      nota.textContent = r.pessoal ? frase : ""; nota.hidden = !r.pessoal;
      /* usuária de teste (25/12): no celular o aviso ficava atrás do pé fixo; ele sobe até a vista (html tem scroll-padding) */
      if (apareceu && document.activeElement === controle) acimaDoPe(nota);
    }, function () { if (minha === vez) { nota.hidden = true; nota.textContent = ""; } });
  }
  nota.conferir = conferir;  /* para a tela pedir de novo, sem ela digitar (revisor, 25/12) */
  controle.addEventListener("input", function () { PESSOAL_RECUSA_NA_TELA = false; clearTimeout(espera); espera = setTimeout(conferir, 400); });
  if (controle.value.trim()) setTimeout(conferir, 0);
  return nota;
}
/* o elemento fica à vista acima do pé fixo e das abas de baixo, que no celular somam mais que o scroll-padding da página,
   e acima da fila de botões grudada do campo aberto da reunião (30/12). Com manterTopo (campo que acabou de abrir),
   rola só até onde o começo do elemento continua abaixo do topo fixo */
function acimaDoPe(elemento, manterTopo) {
  if (!manterTopo) elemento.scrollIntoView({ block: "nearest" });
  var limite = window.innerHeight;
  Array.prototype.forEach.call(document.querySelectorAll(".pe-fixo, .abas, .rev.aberto > .rev-edita > .fila"), function (e) {
    if (elemento.contains(e)) return;
    var r = e.getBoundingClientRect();
    var pos = getComputedStyle(e).position;
    if (e.offsetHeight && (pos === "fixed" || pos === "sticky") && r.top > window.innerHeight / 2) limite = Math.min(limite, r.top);
  });
  var caixa = elemento.getBoundingClientRect(), falta = caixa.bottom - (limite - 8);
  if (manterTopo) {
    var topo = document.querySelector(".topo"), cima = (topo ? Math.max(0, topo.getBoundingClientRect().bottom) : 0) + 8;
    falta = caixa.top < cima ? caixa.top - cima : Math.min(falta, caixa.top - cima);
    if (falta < 0 && caixa.top >= cima) falta = 0;
  }
  if (falta) window.scrollBy(0, falta);
}
var PESSOAL_SAI = "Este campo tem uma parte pessoal. Ela sai ao gravar: o painel não guarda dado sensível.";
var PESSOAL_TIRE = "Este texto tem uma parte pessoal. Tire antes de gravar: o painel não guarda dado sensível.";
/* envia um formulário de folha: mostra erro dentro da folha, fecha só se deu certo */
function enviarFolha(botaoEnviar, erro, metodo, caminho, corpo, depois, campos) {
  botaoEnviar.disabled = true; erro.textContent = "";
  Object.keys(campos || {}).forEach(function (k) { campos[k].removeAttribute("aria-invalid"); campos[k].removeAttribute("aria-describedby"); });
  return api(metodo, caminho, corpo).then(function (r) {
    fecharFolha();
    avisarFeito(r);
    return atualizar().then(function () { if (depois) depois(r); });
  }, function (e) {
    botaoEnviar.disabled = false; erro.textContent = e.message;
    /* usuária de teste (22/12): "Tire a parte pessoal do título" aparecia longe do Título; o erro vai para baixo do campo
       que ele cita, o campo fica marcado e recebe o foco */
    var msg = String(e.message || ""), alvo = Object.keys(campos || {}).filter(function (k) { return msg.indexOf(" do " + k + ":") >= 0; })[0];
    if (campos && !erro._lugar) erro._lugar = { pai: erro.parentNode, antes: erro.nextSibling };
    if (alvo) {
      erro.id = erro.id || "erro-" + Math.random().toString(36).slice(2, 8);
      campos[alvo].parentNode.after(erro);
      campos[alvo].setAttribute("aria-invalid", "true");
      campos[alvo].setAttribute("aria-describedby", erro.id);
      campos[alvo].focus();
    } else if (erro._lugar) {
      erro._lugar.pai.insertBefore(erro, erro._lugar.antes);  /* revisor (22/12): o outro erro volta para perto do Salvar */
    }
    erro.scrollIntoView({ block: "nearest" }); /* o botão fica preso no pé: o erro precisa aparecer acima dele */
  });
}

/* ------------------------------------------------------------------ datas na tela */
var DIAS_C = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"];
var MESES_C = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
function dataMais(d, n) { var x = new Date(d + "T12:00:00"); x.setDate(x.getDate() + n); return x.toISOString().slice(0, 10); }
function rotuloDia(d) { var x = new Date(d + "T12:00:00"); return DIAS_C[x.getDay()] + ", " + x.getDate() + " " + MESES_C[x.getMonth()]; }
function min(h) { var p = String(h || "").split(":"); return (parseInt(p[0], 10) || 0) * 60 + (parseInt(p[1], 10) || 0); }
function hh(m) { m = Math.max(0, Math.round(m)); var a = Math.floor(m / 60), b = m % 60; return (a < 10 ? "0" : "") + a + ":" + (b < 10 ? "0" : "") + b; }
/* espaço que não quebra (\u00a0): "7 h 20" e "30 min" nunca partem no meio da linha (revisor, 21h25) */
/* 10/12 10h (revisor): o mesmo para dinheiro, "R$ 1.500,00" nunca parte entre o "R$" e o número */
function reais(t) { return String(t).replace(/R\$ /g, "R$\u00a0"); }
function dur(m) { var e = "\u00a0"; if (m < 60) return m + e + "min"; var a = Math.floor(m / 60), b = m % 60; return a + e + "h" + (b ? e + (b < 10 ? "0" : "") + b : ""); }
function teto(m) { return Math.ceil(m / 5) * 5; }
function dataCurta(d) { if (!d) return ""; var p = String(d).split("-"); return p.length === 3 ? parseInt(p[2], 10) + "/" + parseInt(p[1], 10) : d; }
function semMovimento() { return window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches; }
/* tira um elemento com a animação de saída e depois executa a ação */
function saiE(no, fn) {
  if (!no || semMovimento()) { fn(); return; }
  no.classList.add("sai");
  setTimeout(fn, 140);
}

/* ------------------------------------------------------------------ casca: faixa, navegação, topo */
var NAV = [
  { r: "inicio", rot: "Início", ic: "inicio" },
  { r: "hoje", rot: "Tarefas", ic: "hoje", conta: "hoje" },
  { r: "caixa", rot: "Caixa", longo: "Caixa de entrada", ic: "caixa", conta: "caixa" },
  { r: "agenda", rot: "Agenda", ic: "agenda", conta: "agenda" },
  { r: "reunioes", rot: "Reuniões", ic: "reuniao", conta: "agenda" },
  { r: "clientes", rot: "Clientes", ic: "clientes", conta: "clientes", alerta: true },
  { r: "funil", rot: "Funil", ic: "funil", conta: "funil", alerta: true }
];
/* decisão do Vini (18/12, 14h29): a proposta ganha entrada no menu do computador, logo depois do Funil. No celular a barra
   de baixo segue com 7 abas: lá ela fica no Mais, e no Funil e na Caixa pelo botão de cada negócio ou e-mail */
var NAV_PROPOSTAS = { r: "propostas", rot: "Propostas", ic: "nota" };
var NAV_MAIS = [{ r: "bem-estar", rot: "Bem-estar", ic: "bem" }, { r: "numeros", rot: "Números do mês", ic: "numeros" }, { r: "conexoes", rot: "Conexões", ic: "conexoes" }];
var NOME_CONTA = { hoje: ["pendência", "pendências"], caixa: ["para responder", "para responder"], agenda: ["reunião para registrar", "reuniões para registrar"],
  clientes: ["retorno atrasado", "retornos atrasados"], funil: ["negócio sem movimento", "negócios sem movimento"] };

function rotaBase() { return (ESTADO.rota.split("/")[0]) || "inicio"; }
function contaNav(item) {
  var n = ESTADO.contadores[item.conta];
  if (!n) return null;
  return el("span", { "class": "conta-nav" + (item.alerta ? " alerta" : ""), "aria-hidden": "true", text: n > 99 ? "99+" : n });
}
function rotuloNav(item, longo) {
  var n = item.conta ? ESTADO.contadores[item.conta] : 0;
  return (longo && item.longo ? item.longo : item.rot) + (n ? ", " + n + " " + NOME_CONTA[item.conta][n === 1 ? 0 : 1] : "");
}
function desenharCasca() {
  var base = rotaBase();
  var f = document.getElementById("faixa");
  limpar(f);
  f.appendChild(el("span", { text: "Protótipo em teste, acompanhado pela Lumina" }));
  f.appendChild(el("span", { "class": "sim", text: DEMO ? "Demonstração sem senha" : (ESTADO.inicio && ESTADO.inicio.simulado ? "Simulado" : "") }));
  if (DEMO && !window.BackendDemo.armazena) f.appendChild(el("span", { "class": "sim", text: "Este navegador não guarda a demonstração" }));
  var lat = limpar(document.getElementById("lateral"));
  lat.appendChild(el("div", { "class": "marca-p", text: "Vendas em Dia" }));
  lat.appendChild(el("div", { "class": "emp", text: ESTADO.inicio ? ESTADO.inicio.empresa + ", " + ESTADO.inicio.vendedor : "" }));
  lat.appendChild(el("button", { type: "button", "class": "buscar", k: "lat-buscar", on: { click: abrirBusca } }, [icone("busca", 18), "Buscar", el("kbd", { text: "/" })]));
  NAV.concat([NAV_PROPOSTAS, null], NAV_MAIS).forEach(function (it) {
    if (!it) { lat.appendChild(el("div", { "class": "lat-sep", "aria-hidden": "true" })); return; }
    /* 11/12: a Agenda mostra o número (reuniões para registrar), o mesmo do Início e da tela da Agenda */
    lat.appendChild(el("a", { "class": "lat", href: "#/" + it.r, "aria-current": base === it.r || base === "proposta" && it.r === "propostas" ? "page" : null, "aria-label": rotuloNav(it, true), k: "lat-" + it.r },
      [icone(it.ic), el("span", { text: it.longo || it.rot }), it.conta ? contaNav(it) : null]));
  });
  lat.appendChild(el("div", { "class": "pe" }, [
    ESTADO.inicio && ESTADO.inicio.relogio_simulado ? el("button", { type: "button", "class": "lat", k: "lat-relogio", on: { click: folhaRelogio } }, [icone("relogio"), el("span", { text: "Relógio: " + ESTADO.inicio.dia_rotulo })]) : null,
    el("button", { type: "button", "class": "lat", k: "lat-tema", on: { click: folhaTema } }, [icone("tema"), "Tema"]),
    DEMO ? el("button", { type: "button", "class": "lat", k: "lat-recomecar", on: { click: folhaRecomecarDemo } }, [icone("desfazer"), "Recomeçar"])
      : el("button", { type: "button", "class": "lat", k: "lat-sair", on: { click: sair } }, [icone("sair"), "Sair"])
  ]));
  var abas = limpar(document.getElementById("abas"));
  NAV.forEach(function (it) {
    abas.appendChild(el("a", { "class": "aba", href: "#/" + it.r, "aria-current": base === it.r ? "page" : null, "aria-label": rotuloNav(it), k: "aba-" + it.r },
      [icone(it.ic), el("span", { "class": "rot", text: it.rot }), contaNav(it)]));
  });
}
/* botões de busca e "Mais" no topo de cada tela (no celular) */
function botoesTopo() {
  return [
    el("button", { type: "button", "class": "icb so-celular", "aria-label": "Buscar cliente, empresa ou e-mail", k: "topo-buscar", on: { click: abrirBusca } }, icone("busca")),
    el("button", { type: "button", "class": "icb so-celular", "aria-label": "Mais: propostas, bem-estar, números, conexões e tema", k: "topo-mais", on: { click: folhaMais } }, icone("mais"))
  ];
}
function topo(titulo, extra, voltar) {
  return el("header", { "class": "topo" }, el("div", { "class": "topo-dentro" }, [
    voltar ? el("a", { "class": "voltar", href: voltar.href, k: "voltar" }, [icone("voltar", 20), voltar.rot]) : null,
    el("div", { "class": "topo-linha" }, [el("h1", { tabindex: "-1", id: "titulo-tela", text: titulo })].concat(botoesTopo())),
    extra || null
  ]));
}

function folhaMais() {
  abrirFolha("Mais", [el("div", { "class": "opcoes" }, [
    opcao("Propostas", "Nova proposta e as que estão em aberto", function () { fecharFolha(); location.hash = "#/propostas"; }, { k: "mais-propostas" }),
    opcao("Bem-estar", "", function () { fecharFolha(); location.hash = "#/bem-estar"; }, { k: "mais-bem-estar" }),
    opcao("Números do mês", "", function () { fecharFolha(); location.hash = "#/numeros"; }, { k: "mais-numeros" }),
    opcao("Conexões", "", function () { fecharFolha(); location.hash = "#/conexoes"; }, { k: "mais-conexoes" }),
    opcao("Tema", nomeTema(), folhaTema, { k: "mais-tema" }),
    ESTADO.inicio && ESTADO.inicio.relogio_simulado ? opcao("Relógio da demonstração", ESTADO.inicio.dia_rotulo, folhaRelogio, { k: "mais-relogio" }) : null,
    opcao("Ver as dicas de novo", "", function () { fecharFolha(); api("POST", "/api/preferencias", { dicas: 0 }).then(function () { ESTADO.inicio.prefs.dicas = 0; proximaDica(); }); }),
    DEMO ? opcao("Recomeçar demonstração", "", folhaRecomecarDemo) : opcao("Sair", "", sair, { k: "mais-sair" })
  ])]);
}
function nomeTema() { return { auto: "Automático", claro: "Claro", escuro: "Escuro" }[(ESTADO.inicio && ESTADO.inicio.prefs.tema) || "auto"]; }
function aplicarTema(t) {
  if (t === "claro" || t === "escuro") document.documentElement.setAttribute("data-tema", t);
  else document.documentElement.removeAttribute("data-tema");
}
function folhaTema() {
  var atual = (ESTADO.inicio && ESTADO.inicio.prefs.tema) || "auto";
  abrirFolha("Tema", [el("div", { "class": "opcoes" }, [["auto", "Automático", "Segue o aparelho"], ["claro", "Claro", ""], ["escuro", "Escuro", ""]].map(function (o) {
    return opcao(o[1], o[2], function () {
      api("POST", "/api/preferencias", { tema: o[0] }).then(function () { ESTADO.inicio.prefs.tema = o[0]; aplicarTema(o[0]); fecharFolha(); avisar("Tema: " + o[1], false); });
    }, { "aria-current": atual === o[0] ? "true" : null, k: "tema-" + o[0] });
  }))]);
}
function folhaRecomecarDemo() {
  abrirFolha("Recomeçar demonstração", [
    el("p", { text: "Volta todos os dados fictícios ao começo. O que você fez aqui se perde." }),
    botao("Recomeçar", { "class": "bt perigo", k: "recomecar-sim" }, function () { window.BackendDemo.recomecar(); fecharFolha(); location.hash = "#/hoje"; iniciar(); })
  ]);
}
function sair() { EMAIL_NO_MEIO = {}; api("POST", "/api/sair", {}).then(function () { location.hash = "#/hoje"; mostrarEntrada(); }); }

/* ------------------------------------------------------------------ busca global */
function abrirBusca() {
  var entrada = el("input", { type: "search", id: "busca-q", autocomplete: "off", placeholder: "Nome, loja ou e-mail", autofocus: true, k: "busca-q" });
  var res = el("div", { "class": "sec", "aria-live": "polite" });
  var t = null;
  entrada.addEventListener("input", function () {
    clearTimeout(t);
    t = setTimeout(function () {
      var q = entrada.value.trim();
      if (q.length < 2) { limpar(res); return; }
      api("GET", "/api/busca" + qs({ q: q })).then(function (r) {
        limpar(res);
        var grupos = [["Clientes", r.clientes, function (x) { return "#/clientes/" + x.id; }],
          ["Empresas", r.empresas, function (x) { return x.contato_id ? "#/clientes/" + x.contato_id : "#/clientes"; }],
          ["E-mails", r.emails, function (x) { return "#/caixa/" + x.id; }]];
        var total = 0;
        grupos.forEach(function (g) {
          if (!g[1].length) return;
          total += g[1].length;
          res.appendChild(el("h3", { "class": "sec-t", text: g[0] }));
          res.appendChild(el("ul", { "class": "lista" }, g[1].map(function (x) {
            return el("li", null, el("a", { "class": "lin", href: g[2](x), on: { click: fecharFolha } }, [el("div", { "class": "tx" }, [
              el("div", { "class": "nome", text: x.nome }), el("div", { "class": "b", text: x.detalhe || "" })]), icone("seta", 18)]));
          })));
        });
        if (!total) res.appendChild(el("p", { "class": "vazio", text: "Nada encontrado para " + q + "." }));
      });
    }, 150);
  });
  abrirFolha("Buscar", [el("div", { "class": "busca-caixa" }, [el("label", { "for": "busca-q", "class": "so-leitor", text: "Buscar cliente, empresa ou e-mail" }), icone("busca", 20), entrada]), res]);
}

/* ------------------------------------------------------------------ dicas da primeira vez */
/* tarefa 12, etapa 13: a dica fica no pé da tela e cobria o "Próximo passo" da ficha. Na ficha ela não aparece;
   se já estava aberta, some sem contar como vista e volta na próxima tela. Nenhum toque a mais. */
/* 09/12 16h (tarefa 14, item 8a): na Agenda a dica tomava o topo da tela e falava de outras telas; lá ela também
   fica guardada e volta na tela seguinte, sem contar como vista. */
/* 09/12 21h: o mesmo na Bem-estar, que já tem a Dica do dia (duas dicas empilhadas, e a de uso fala de outra tela). */
/* 10/12 10h: o mesmo em Números do mês e Conexões (a dica falava do cartão Agora, que não existe lá, e ficava acima do título). */
/* 10/12 18h (recado do Vini: "ajustar as telas com a caixa de dicas"): a dica 1 falava do cartão Agora em todas as
   telas, inclusive Caixa, Funil, Pós-venda, Clientes e Reuniões, que não têm esse cartão. Agora cada dica só aparece
   na tela de que fala (Agora no Início e em Tarefas, nome do cliente em Clientes, transcrição em Reuniões); nas
   outras ela espera, sem contar como vista, e aparece quando a vendedora chega à tela certa. Nenhum toque a mais. */
function naFicha() { return /^clientes\/\d+/.test(ESTADO.rota || "") || /^(agenda|bem-estar|numeros|conexoes)/.test(ESTADO.rota || ""); }
var DICAS = [
  { t: "O cartão Agora mostra a próxima ação. Dê o resultado e vem a seguinte.", telas: /^(inicio|hoje)$/ },
  { t: "Toque no nome do cliente para abrir a ficha, com pedidos e histórico.", telas: /^clientes$/ },
  { t: "Depois da reunião, traga a transcrição. O painel sugere e só grava com o seu sim.", telas: /^reunioes$/ }
];
function dicaForaDaTela(n) {
  if (naFicha()) return true;
  var rota = (ESTADO.rota || "inicio").split("/");
  return !DICAS[n].telas.test(rota[0]) || rota.length > 1 && rota[1] !== "";
}
function dicaNaTela() {
  var d = document.getElementById("dica");
  if (!d || !ESTADO.inicio) return;
  var n = ESTADO.inicio.prefs.dicas || 0;
  if (n >= DICAS.length) return;
  if (dicaForaDaTela(n)) { if (!d.hidden) { d.hidden = true; ESTADO.dica = false; } }
  else proximaDica();
}
function proximaDica() {
  var d = document.getElementById("dica");
  if (!ESTADO.inicio) return;
  var n = ESTADO.inicio.prefs.dicas || 0;
  var torr = document.getElementById("torrada");
  if (n >= DICAS.length || !torr.hidden || ESTADO.dica) return;
  if (dicaForaDaTela(n)) return;
  ESTADO.dica = true;
  function guardar(v) { ESTADO.inicio.prefs.dicas = v; ESTADO.dica = false; d.hidden = true; api("POST", "/api/preferencias", { dicas: v }).catch(function () {}); }
  limpar(d);
  d.appendChild(el("p", { "class": "q", text: "Dica " + (n + 1) + " de " + DICAS.length }));
  d.appendChild(el("p", { text: DICAS[n].t }));
  d.appendChild(el("div", { "class": "ac" }, [
    el("button", { type: "button", k: "dica-pular", on: { click: function () { guardar(DICAS.length); } } }, "Pular dicas"),
    el("button", { type: "button", k: "dica-ok", on: { click: function () { guardar(n + 1); } } }, "Entendi")
  ]));
  d.hidden = false;
}

/* ------------------------------------------------------------------ entrada com senha (só no aplicativo) */
function mostrarEntrada() {
  document.getElementById("app").hidden = true;
  var r = limpar(document.getElementById("entrada"));
  r.hidden = false;
  api("GET", "/api/sessao").then(function (s) {
    var nova = !s.senha_definida;
    var senha = el("input", { type: "password", autocomplete: nova ? "new-password" : "current-password", required: true, minlength: nova ? "8" : null, k: "senha" });
    var senha2 = nova ? el("input", { type: "password", autocomplete: "new-password", required: true, k: "senha2" }) : null;
    var erro = erroCampo();
    var enviar = botao(nova ? "Criar senha e entrar" : "Entrar", { type: "submit", "class": "bt cheio", k: "entrar" });
    var form = el("form", { novalidate: true }, [campo(nova ? "Senha nova, com 8 ou mais letras ou números" : "Senha", senha, "senha"),
      senha2 ? campo("Repita a senha", senha2, "senha2") : null, erro, enviar]);
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      erro.textContent = "";
      if (nova && senha.value !== senha2.value) { erro.textContent = "As duas senhas não são iguais."; return; }
      enviar.disabled = true;
      fetch(nova ? "/api/senha" : "/api/entrar", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ senha: senha.value }) })
        .then(function (x) { return x.json().then(function (d) { return [x.status, d]; }); })
        .then(function (p) {
          enviar.disabled = false;
          if (p[0] !== 200) { erro.textContent = p[1].erro || "Não deu certo."; senha.value = ""; senha.focus(); return; }
          ESTADO.csrf = p[1].csrf; r.hidden = true; iniciar();
        }, function () { enviar.disabled = false; erro.textContent = "O painel não respondeu."; });
    });
    junta(r, [el("p", { "class": "marca-p", text: "Vendas em Dia" }),
      el("h1", { text: nova ? "Crie a senha do painel" : "Entre no painel" }),
      el("p", { "class": "nota", text: nova ? "A senha protege os dados dos clientes neste computador. Guarde-a com você: ela não fica escrita em lugar nenhum." : "A sessão fecha sozinha depois de 30 minutos parada." }),
      form]);
    senha.focus();
  });
}

/* ------------------------------------------------------------------ rotas */
var TELAS = {};
function irPara() {
  var h = location.hash.replace(/^#\/?/, "");
  ESTADO.rotaAntes = ESTADO.rota || "";  /* a montagem da proposta volta para a tela de onde veio (Propostas ou Funil) */
  ESTADO.rota = h || "inicio";
  /* revisor (14/12): o caminho de volta das listas de Números (voltar "Números" e o foco no item) vale só
     entre a ficha aberta por ela e Números; qualquer outra tela apaga */
  if (typeof NUM !== "undefined" && NUM.volta && ESTADO.rota !== "numeros" && ESTADO.rota !== "clientes/" + NUM.volta.cid) NUM.volta = null;
  var partes = ESTADO.rota.split("/");
  var tela = TELAS[partes[0]] || TELAS.inicio;
  if (ESTADO.telaNome !== partes[0]) window.scrollTo(0, 0);
  ESTADO.telaNome = partes[0];
  ESTADO.foco = true;
  dicaNaTela();
  /* rodada das 6h de 11/12 (vendedora, 05h: "o ícone de Tarefas diz 16 e o Início diz 15"): ações que mudam de tela sem
     passar por atualizar() (Levar para a ficha troca o próximo passo do cliente e tira um item do dia) deixavam o número
     do menu velho. A cada troca de tela os contadores vêm de novo do servidor, junto com a tela. */
  return api("GET", "/api/contadores").then(function (c) { ESTADO.contadores = c; }, function () {})
    .then(function () { return desenhar(tela, partes.slice(1)); });
}
function desenhar(tela, args) {
  ESTADO.tela = function () { return tela(args || []); };
  return pintar();
}
/* 10/12 12h: só a tela pedida por último é desenhada. Sem isso, trocar de tela rápido (Clientes e logo Agenda)
   deixava a resposta mais lenta, de uma tela já deixada, cobrir a tela certa. */
var PINTURA = 0;
function pintar() {
  desenharCasca();
  var tela = document.getElementById("tela"), vez = ++PINTURA;
  /* carregamento: só aparece se demorar mais de 200 ms, para não piscar */
  var espera = setTimeout(function () { tela.classList.add("carregando"); tela.setAttribute("aria-busy", "true"); }, 200);
  function pronto() { clearTimeout(espera); tela.classList.remove("carregando"); tela.removeAttribute("aria-busy"); }
  function velha() { if (vez === PINTURA) return false; clearTimeout(espera); return true; }
  return Promise.resolve(ESTADO.tela()).then(function (no) {
    if (velha()) return;
    pronto();
    var m = limpar(tela);
    junta(m, no);
    subirTorrada();
    document.title = (document.getElementById("titulo-tela") || { textContent: "Painel" }).textContent + ", Vendas em Dia";
    if (ESTADO.foco) { ESTADO.foco = false; var t = document.getElementById("titulo-tela"); if (t) t.focus({ preventScroll: true }); }
  }, function (e) {
    if (velha()) return;
    pronto();
    var m = limpar(tela);
    m.appendChild(topo("Não deu certo"));
    m.appendChild(el("main", null, quadroDeErro(e, function () { pintar(); })));
  });
}
/* recado do Vini (21/12): na demonstração, a falha inesperada (dados guardados de antes, quebrados) oferece Recomeçar,
   em vez de só "Pedido inválido". Tentar de novo segue ao lado, porque a falha pode ser passageira. */
function quadroDeErro(e, tentar) {
  var recomecar = DEMO && e && e.recomecar;
  return el("div", { "class": "papel vazio erro-tela", role: "alert" }, [el("b", { text: (e && e.message) || String(e) }),
    recomecar ? botao("Recomeçar demonstração", { "class": "bt cheio", k: "erro-recomecar" }, folhaRecomecarDemo) : null,
    botao("Tentar de novo", { "class": recomecar ? "bt contorno" : "bt cheio", k: "tentar" }, tentar)]);
}
function botaoRecomecarNoAviso() {
  var t = document.getElementById("torrada");
  /* revisor (22/12): é uma saída de recuperação; fica o mesmo tempo do Desfazer */
  clearTimeout(TORRADA_T);
  TORRADA_T = setTimeout(function () { t.hidden = true; proximaDica(); }, 7000);
  t.appendChild(el("button", { type: "button", k: "aviso-recomecar", on: { click: function () { t.hidden = true; folhaRecomecarDemo(); } } }, "Recomeçar"));
}
/* 09/12 17h (revisor): o número de Tarefas no menu é a mesma conta do cartão Tarefas do Início e da tela Tarefas:
   pendentes de hoje (urgentes, para hoje e se der tempo), sem contar o Fechar o dia.
   10/12 12h: a conta sai pronta do servidor (/api/contadores); a tela não recalcula mais. */
function totalTarefas(c) { return c.urgente + c.hoje + c.extra; }
/* depois de cada ação: contadores e tela de novo, devolvendo o foco ao mesmo controle */
function atualizar() {
  var ativo = document.activeElement, k = ativo && ativo.dataset ? ativo.dataset.k : null, y = window.scrollY;
  var juntoAntes = !!document.querySelector("[data-k=f-junto]");
  return api("GET", "/api/contadores").then(function (c) {
    ESTADO.contadores = c;
    if (!ESTADO.tela) return;
    /* usuária de teste (26/12): a tela sabe que é a mesma de antes, desenhada de novo depois de uma ação */
    ESTADO.repintando = true;
    var fim = function () { ESTADO.repintando = false; };
    var p = pintar(); p.then(fim, fim);
    return p.then(function () {
      window.scrollTo(0, y);
      /* revisor e usuária de teste (20/12): no celular a pergunta única nascia sob o topo fixo; ela aparece inteira, abaixo dele */
      var junto = !juntoAntes && document.querySelector("[data-k=f-junto]");
      if (junto && junto.getBoundingClientRect().top < 140) junto.scrollIntoView({ block: "start" });
      subirTorrada();
      /* usuária de teste (21/12): no celular o aviso com Desfazer tapava os botões da pergunta da ficha; ela sobe acima dele */
      var bts = document.querySelector("[data-k=f-cumprir] .cumprir-bts, [data-k=f-junto] .cumprir-bts, [data-k=f-passo-feito] .cumprir-bts"),
        tor = document.getElementById("torrada");
      if (bts && tor && !tor.hidden) {
        var falta = bts.getBoundingClientRect().bottom - tor.getBoundingClientRect().top + 8;
        if (falta > 0) window.scrollBy(0, falta);
      }
      if (k && !(FOLHA && FOLHA.open)) { var a = document.querySelector("[data-k='" + k.replace(/['\\]/g, "") + "']"); if (a) a.focus({ preventScroll: true }); }
    });
  });
}

function iniciar() {
  document.getElementById("app").hidden = false;
  return api("GET", "/api/inicio").then(function (ini) {
    ESTADO.inicio = ini; ESTADO.contadores = ini.contadores;
    aplicarTema(ini.prefs.tema);
    return irPara().then(function () { setTimeout(proximaDica, 300); });
  }, function (e) {
    /* sem o começo não há menu: a falha aparece no lugar da tela, e não numa página em branco */
    var tela = limpar(document.getElementById("tela"));
    tela.appendChild(el("main", null, quadroDeErro(e, function () { iniciar(); })));
  });
}

document.addEventListener("keydown", function (ev) {
  var alvo = ev.target, campoTexto = alvo && /^(INPUT|TEXTAREA|SELECT)$/.test(alvo.tagName);
  if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "z" && !campoTexto) { ev.preventDefault(); desfazer(); }
  else if (ev.key === "/" && !campoTexto && !(FOLHA && FOLHA.open)) { ev.preventDefault(); abrirBusca(); }
});
window.addEventListener("hashchange", irPara);
window.addEventListener("DOMContentLoaded", function () {
  if (DEMO) { iniciar(); return; }
  api("GET", "/api/sessao").then(function (s) {
    if (s.logado) { ESTADO.csrf = s.csrf; iniciar(); } else mostrarEntrada();
  }, function (e) { document.body.textContent = e.message; });
});
