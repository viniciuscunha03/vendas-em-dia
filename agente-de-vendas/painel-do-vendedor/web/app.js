/* ---- 01-base.js ---- */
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

/* ---- 02-hoje.js ---- */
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

/* ---- 02a-inicio.js ---- */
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
  return pega("/api/hoje")().then(pega("/api/caixa")).then(pega("/api/clientes")).then(pega("/api/funil"))
    .then(pega("/api/agenda" + qs({ inicio: ESTADO.inicio.data, dias: 1 }))).then(function () {
    var p = r[0], caixa = r[1], cli = r[2], funil = r[3], ag = r[4];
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
      /* 09/12 17h (item 8b): os quatro números (urgentes, para hoje, se der tempo, feitos) saíram daqui:
         o cartão Tarefas já mostra quantas são e quais são urgentes, e "feitos" está na barra acima. */
      /* 24/12 (usuária de teste, 23/12): Propostas achável no celular sem abrir o menu, primeiro dos atalhos (revisor: com a dica aberta ficava abaixo da dobra); a barra segue com 7 abas (Vini, 18/12) */
      linhaW({ href: "#/propostas", "class": "wl w-bem w-prop", k: "w-propostas" }, [icone("nota", 18), el("span", { "class": "wt" }, [el("span", { "class": "w1", text: "Propostas" }),
        el("span", { "class": "w2", text: "Nova proposta e as que estão em aberto" })]), icone("seta", 18)]),
      /* atalho da aba Bem-estar no celular, sem passar de 7 abas na barra de baixo (no computador ela está na lateral) */
      linhaW({ href: "#/bem-estar", "class": "wl w-bem", k: "w-bem" }, [icone("bem", 18), el("span", { "class": "wt" }, [el("span", { "class": "w1", text: "Bem-estar" }),
        el("span", { "class": "w2", text: fraseAtalhoBem(D, p) })]), icone("seta", 18)]),
      /* 10/12 15h (sobra da vendedora): Números do mês achável no celular sem abrir o menu (no computador está na lateral) */
      linhaW({ href: "#/numeros", "class": "wl w-bem w-num", k: "w-numeros" }, [icone("numeros", 18), el("span", { "class": "wt" }, [el("span", { "class": "w1", text: "Números do mês" }),
        el("span", { "class": "w2", text: "Quanto vendeu e quem comprou" })]), icone("seta", 18)])
    ]));

    /* tarefas: as 3 primeiras pendentes, urgentes antes */
    var pend = D.todos.filter(function (it) { var b = D.blocoDe(it); return it.estado === "pendente" && b && b.tipo !== "fixo"; })
      .sort(function (x, y) { return ORDEM_PRIO[x.prioridade] - ORDEM_PRIO[y.prioridade]; });
    var wTar = widget("w-tarefas", "tarefa", "Tarefas", totalTarefas(c), c.urgente > 0, "#/hoje", "w-abrir-hoje",
      pend.length ? el("div", null, [
        /* o único lugar do Início com a conta de urgentes (antes repetida no cartão Seu dia) */
        /* 09/12 17h (revisor): as três partes somam o selo; o selo mais os feitos dá o total do "0 de N feitos" do Seu dia */
        el("p", { "class": "wid-resumo" }, [c.urgente ? el("span", { "class": "urg", text: plural(c.urgente, "urgente", "urgentes") }) : null,
          [c.urgente ? "" : null, c.hoje ? c.hoje + " para hoje" : null, c.extra ? c.extra + " se der tempo" : null].filter(function (x) { return x !== null; }).join(", ")]),
        el("div", { "class": "wid-lista" }, pend.slice(0, 3).map(function (it) {
        return linhaW({ k: "w-tar:" + it.id, on: { click: function () { abrirItem(it); } } }, [el("span", { "class": "wt" }, [el("span", { "class": "w1", text: it.titulo }),
          el("span", { "class": "w2" + (it.prioridade === "urgente" ? " urg" : ""), text: (it.prioridade === "urgente" ? "Urgente. " : "") + (it.motivo || NOME_PRIO[it.prioridade]) })])]);
      }))]) : vazioW("Nenhuma tarefa pendente."));

    /* e-mail: quem espera resposta, quem espera mais primeiro */
    var grupo = (caixa.grupos || []).filter(function (g) { return g.chave === "precisa"; })[0];
    var esperam = grupo ? grupo.conversas : [];
    var wEmail = widget("w-email", "email", "E-mail", esperam.length, false, "#/caixa", "w-abrir-caixa",
      esperam.length ? el("div", { "class": "wid-lista" }, esperam.slice(0, 3).map(function (cv) {
        return linhaW({ href: "#/caixa", k: "w-conv:" + cv.id }, [el("span", { "class": "wt" }, [el("span", { "class": "w1", text: (cv.cliente && cv.cliente.nome) || cv.de }),
          el("span", { "class": "w2", text: cv.assunto })]), el("span", { "class": "wd", text: cv.espera_real ? cv.espera_real.rotulo.replace("Espera há ", "há ") : cv.quando_rotulo })]);
      })) : vazioW("Ninguém esperando resposta."));

    /* agenda: os compromissos de hoje (reuniões e eventos), como na tela Agenda; blocos de tarefa ficam em Tarefas.
       09/12 17h (item 8b): antes mostrava blocos de tarefa e só contava os compromissos. Sem registro vem primeiro. */
    var diaAg = (ag && ag.dias || []).filter(function (d) { return d.hoje; })[0] || { eventos: [] };
    var comp = ordenarEventos(diaAg.eventos.filter(function (e) { return e.tipo !== "bloco" && (!e.passado || e.registrar); }));
    comp = comp.filter(function (e) { return e.registrar; }).concat(comp.filter(function (e) { return !e.registrar; }));
    /* 11/12 11h (vendedora, 10h21: "3 na tela, 2 no Início, nada no menu"): o número do cartão é o mesmo do menu e da
       tela da Agenda, as reuniões para registrar (/api/contadores). As de outros dias ganham uma linha para Reuniões. */
    var nrAg = ESTADO.contadores ? ESTADO.contadores.agenda || 0 : 0;
    var regOutros = nrAg - comp.filter(function (e) { return e.registrar; }).length;
    var linhasAg = comp.slice(0, 3).map(function (e) {
        var quem = [e.cliente ? e.cliente.pessoa : null, e.local].filter(Boolean).join(", ");
        return linhaW({ href: e.registrar ? "#/reunioes/" + e.id : "#/agenda", k: "w-ev:" + e.id }, [el("span", { "class": "wh", text: e.inicio }),
          el("span", { "class": "wt" }, [el("span", { "class": "w1", text: e.titulo }),
            el("span", { "class": "w2" + (e.registrar ? " urg" : ""), text: e.registrar ? "Falta registrar a reunião" : (quem || "Até " + e.fim) })])]);
    });
    if (regOutros > 0) linhasAg.unshift(linhaW({ href: "#/reunioes", k: "w-ag-registrar" }, [el("span", { "class": "wt" }, [
      el("span", { "class": "w1", text: plural(regOutros, "reunião de outro dia", "reuniões de outros dias") }), el("span", { "class": "w2", text: "Para registrar, em Reuniões" })])]));
    var wAg = widget("w-agenda" + (nrAg ? " tem-reg" : ""), "agenda", "Agenda", nrAg, false, "#/agenda", "w-abrir-agenda",
      linhasAg.length ? el("div", { "class": "wid-lista" }, linhasAg) : vazioW("Nenhum compromisso no resto do dia."));

    /* clientes: retornos atrasados primeiro, depois os próximos */
    var lista = (cli.clientes || []).filter(function (x) { return !x.encerrado && x.proximo_data; });
    var atrasados = lista.filter(function (x) { return x.atrasado; });
    /* o selo diz o que o número conta: só os atrasados */
    var wCli = widget("w-clientes", "clientes", "Retomar", atrasados.length ? plural(atrasados.length, "atrasado", "atrasados") : null, atrasados.length > 0, "#/clientes", "w-abrir-clientes",
      lista.length ? el("div", { "class": "wid-lista" }, lista.slice(0, 4).map(function (x) {
        return linhaW({ href: "#/clientes/" + x.id, k: "w-cli:" + x.id }, [el("span", { "class": "wt" }, [el("span", { "class": "w1", text: x.nome }),
          el("span", { "class": "w2", text: [x.pessoa && x.pessoa !== x.nome ? x.pessoa : null, x.atrasado && x.retorno_motivo ? x.retorno_motivo : x.proximo_passo].filter(Boolean).join(". ") })]), el("span", { "class": "wd" + (x.atrasado ? " urg" : ""), text: x.proximo_rotulo })]);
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

    var agora = el("div", { "class": "ini-agora" }, [CUMPRIR && CUMPRIR.cliente ? perguntaCombinado(CUMPRIR, CUMPRIR.cliente) : null, cartaoAgora(D, p),
      /* usuária de teste (17/12): no celular, o telefone de quem é o próximo, como em Tarefas */
      H.px && H.px.it.acao.contato_id && !window.matchMedia("(min-width:900px)").matches ? linhaTelefone(H.px.it.acao.contato_id) : null]);
    return [cab, el("main", { "class": "main-ini" }, el("div", { "class": "painel-ini" }, [agora, wDia, wTar, wEmail, wCli, wAg, wFun]))];
  });
};

/* ---- 03-caixa-agenda.js ---- */
/* ===================================================================== CAIXA DE ENTRADA */
var CX = { grupo: "precisa" };
/* tarefa 14: linha com cara de e-mail. Quem escreveu, a loja, a prévia em uma linha e a hora.
   A marca "espera resposta" é bolinha + nome em negrito + texto para leitor de tela (nunca só cor). */
function linhaConversa(c, ativa) {
  var espera = c.estado === "precisa";
  var pessoa = c.cliente && c.cliente.pessoa && c.cliente.pessoa !== c.de ? c.cliente.pessoa : null;
  return el("li", null, el("a", { "class": "lin conv" + (ativa ? " ativa" : "") + (espera ? " espera" : ""), href: "#/caixa/" + c.id, "aria-current": ativa ? "true" : null, k: "conv:" + c.id }, [
    el("span", { "class": "marca-conv", "aria-hidden": "true" }),
    el("div", { "class": "tx" }, [
      el("div", { "class": "t1" }, [espera ? el("span", { "class": "so-leitor", text: "Espera resposta: " }) : null,
        /* com o selo "Espera há ...", a hora ao lado repetiria a mesma informação: fica só o selo */
        el("span", { "class": "nome", text: pessoa || c.de }), c.espera_real ? null : el("span", { "class": "q", text: c.quando_rotulo })]),
      el("div", { "class": "loja" }, [pessoa ? el("span", { "class": "lj", text: c.de }) : null, el("span", { "class": "as", text: c.assunto })]),
      el("div", { "class": "b", text: c.trecho }),
      chipsConversa(c)
    ])]));
}
/* no "Responder", há quanto tempo o cliente espera (tempo de relógio, tarefa 14) e quantas mensagens mandou seguidas, escrito.
   Quem não espera resposta não mostra tempo. */
function chipsConversa(c) {
  /* tarefa 10, etapas 6 e 8: com o horário confirmado, o tempo no horário dela vem junto, e quem passou do limite é urgente */
  var esp = c.espera_real ? c.espera_real.rotulo + (c.espera_horario ? ", " + c.espera_horario : "") : null;
  var seg = c.seguidas >= 2 ? c.seguidas + " mensagens seguidas" : null;
  var itens = [c.atrasada ? selo("urgente", "Urgente") : null, esp ? selo("neutro espera", esp) : null, seg ? selo("neutro", seg) : null,
    c.rascunho ? selo("sim", "Rascunho") : null, !c.cliente ? selo("neutro", "Sem cliente") : null].filter(Boolean);
  return itens.length ? el("div", { "class": "chips" }, itens) : null;
}
function listaCaixa(r, ativa) {
  var g = r.grupos.filter(function (x) { return x.chave === CX.grupo; })[0] || r.grupos[0];
  return el("div", { "class": "sec" }, [
    el("div", { "class": "segs", role: "group", "aria-label": "Separar conversas" }, r.grupos.map(function (x) {
      return el("button", { type: "button", "class": "seg", "aria-pressed": x.chave === g.chave ? "true" : "false", k: "grupo-" + x.chave, "aria-label": x.titulo + ", " + x.conversas.length,
        on: { click: function () { CX.grupo = x.chave; if (ESTADO.rota !== "caixa") location.hash = "#/caixa"; else pintar(); } } }, [{ precisa: "Responder", aguardando: "Aguardando", outros: "Outros" }[x.chave] || x.titulo, el("span", { "class": "n", text: x.conversas.length })]);
    })),
    g.conversas.length ? el("ul", { "class": "lista", "aria-label": g.titulo }, g.conversas.map(function (c) { return linhaConversa(c, c.id === ativa); }))
      : el("div", { "class": "papel vazio", role: "status" }, [el("b", { text: g.chave === "precisa" ? "Nada esperando resposta" : "Nenhuma conversa aqui" }),
        g.chave === "precisa" ? "As conversas respondidas estão em Aguardando cliente." : ""])
  ]);
}
/* depois do Enviar: no lugar da resposta, o que saiu e o caminho para a próxima (abrir não envia nada) */
function conversaEnviada(c, proxima, celular) {
  var nomeProx = proxima ? ((proxima.cliente && proxima.cliente.pessoa) || proxima.de) : null;
  var prox = proxima ? link(["Abrir a próxima: " + nomeProx, icone("seta", 18)], "#/caixa/" + proxima.id, { "class": "bt quieto", k: "conv-proxima" })
    : el("p", { "class": "nota", text: "Nada mais esperando resposta." });
  /* usuária de teste (15/12): no celular o aviso preto tapava o Abrir a próxima por 7 segundos; aqui ele entra na tela, por
     último, para o texto dele ficar onde estava o Enviar (o segundo de dois toques seguidos não abre nem manda nada).
     Usuária de teste (idade 3, 27/12): no computador o aviso flutuante cobria o Abrir a próxima e a pergunta do passo em
     telas de 600 a 800 px de altura; vale o mesmo aviso na tela em toda largura */
  var aviso = avisoNoFluxo(": " + CX.enviada.nome, "conv-aviso", true);
  /* usuária de teste (17/12): respondeu a Loja Ninho e no dia seguinte foi cobrada do retorno que era aquele e-mail */
  var env = CX.enviada, pergunta = env.passo ? el("div", { "class": "cumprir-junto", k: "conv-passo", role: "group", "aria-label": "O próximo passo está feito?" }, [
    el("p", null, ["Esta resposta cumpre o próximo passo? ", el("b", { text: env.passo })]),
    el("div", { "class": "cumprir-bts" }, [botao([icone("check", 18), "Passo feito"], { "class": "bt contorno pequeno", k: "conv-passo-sim", "aria-label": "Passo feito: " + env.passo }, function () {
      var de = env.passo; env.passo = "";
      agir("POST", "/api/clientes/" + c.cliente.id + "/proximo", { feito: true, de: de }).then(focarEnviada, function () { atualizar().then(focarEnviada); });
    }), botao("Ainda não", { "class": "bt quieto pequeno", k: "conv-passo-nao" }, function () { env.passo = ""; atualizar().then(focarEnviada); })])]) : null;
  /* no computador de tela baixa o Abrir a próxima ficava abaixo da dobra depois do Enviar: a página sobe o que falta */
  if (!celular) requestAnimationFrame(function () {
    var b = document.querySelector("[data-k=conv-enviada]");
    var falta = b ? b.getBoundingClientRect().bottom - window.innerHeight + 16 : 0;
    if (falta > 0) window.scrollBy(0, falta);
  });
  return el("div", { "class": "compor enviada" + (celular ? " compor-preso" : ""), k: "conv-enviada", tabindex: "-1",
    role: "group", "aria-label": "Resposta enviada para " + CX.enviada.nome }, aviso ? [pergunta, prox, aviso] : [
    el("p", { "class": "enviada-tx", role: "status" }, [icone("check", 18), el("span", { text: "Resposta enviada para " + CX.enviada.nome + "." })]), pergunta, prox]);
}
/* revisor (27/12): o Enviar (e a pergunta do passo) sai da tela e o foco caía no começo da página. Ele vai para o bloco da
   conversa enviada: o leitor de tela lê o aviso, e o próximo Tab chega à pergunta ou ao Abrir a próxima (focar não abre nada) */
function focarEnviada() {
  var b = document.querySelector("[data-k=conv-enviada]");
  if (b) b.focus({ preventScroll: true });
}
/* o segundo de dois toques seguidos no Enviar caía no que subia para o lugar dele (atalho do cliente ou Abrir a próxima), e a
   vendedora perdia o aviso com Desfazer de vista: por menos de 1 segundo a tela não aceita toque (revisor, 16/12) */
function descansarToque() {
  document.body.classList.add("sem-toque");
  setTimeout(function () { document.body.classList.remove("sem-toque"); }, 800);
}
/* usuária de teste (17/12): no dia seguinte o rascunho da reunião ainda dizia "conversa de hoje" e fotos "até amanhã" */
function diasNoTexto(t, certo) {
  return ["ontem", "hoje", "amanhã"].filter(function (d) { return d !== certo; }).filter(function (d) { return new RegExp("(^|[^a-zà-ú])" + d + "(?![a-zà-ú])", "i").test(t || ""); })
    .map(function (d) { return "\u201c" + d + "\u201d"; }).join(" e ");
}
function telaConversa(c, proxima) {
  /* sobra de 17/12: o aviso diz quando foi a reunião ("ontem, 17/12"); reunião de hoje não pede acerto */
  var quando = c.rascunho_reuniao || "";
  function avisoDoDia(txt) {
    /* usuária de teste (18/12): trocou "hoje" por "ontem" e o aviso pediu para acertar "ontem"; com a reunião de ontem, ontem está certo */
    var dias = c.sugestao || quando === "hoje" ? "" : diasNoTexto(txt, /^ontem/.test(quando) ? "ontem" : "");
    return !dias ? "" : quando ? " A reunião foi " + quando + ": acerte no texto " + dias + "." : " Se a reunião não foi hoje, acerte no texto: " + dias + ".";
  }
  var avisoDias = avisoDoDia(c.rascunho_texto);
  /* tarefa 14: no celular, a resposta (sugestão e Enviar) aparece sem rolar: só a última mensagem aberta
     (as anteriores num toque) e a caixa de texto um pouco menor */
  var celular = !window.matchMedia("(min-width:900px)").matches;
  /* desde 09/12 19h30 (revisor) vale em toda largura: o Enviar à vista sem rolar em todas as conversas */
  var ocultas = CX.todas !== c.id ? c.mensagens.length - 1 : 0;
  var texto = el("textarea", { id: "resposta", k: "resposta", rows: celular ? "5" : "8", value: c.rascunho_texto || (c.sugestao ? c.sugestao.conteudo.corpo : "") });
  /* usuária de teste (23/12): em tela baixa a caixa fica menor e a sugestão aparecia cortada. Quando não cabe, a linha da origem
     oferece ler o texto inteiro numa folha, sem mexer no tamanho da caixa (o Enviar segue à vista) */
  var verInteiro = botao("Ver inteiro", { "class": "ver-inteiro", k: "conv-ver-inteiro", hidden: true }, function () {
    abrirFolha("Texto da resposta", [el("p", { "class": "pt-texto", k: "conv-texto-inteiro", text: texto.value }),
      el("p", { "class": "nota", text: "Para mudar, feche e escreva na caixa da resposta." })]);
  });
  var cortado = function () { verInteiro.hidden = texto.scrollHeight <= texto.clientHeight + 2; };
  texto.addEventListener("input", function () { requestAnimationFrame(cortado); });
  /* usuária de teste (18/12): acertou as palavras de data e o aviso continuava; ele acompanha o texto */
  if (avisoDias) texto.addEventListener("input", function () {
    var a = avisoDoDia(texto.value), pd = document.querySelector("[data-k=conv-dia]"), pf = document.querySelector("[data-k=conv-falou]");
    if (pd) { pd.textContent = a.trim(); pd.hidden = !a; }
    if (pf && !/^reunião/.test(c.falou_hoje)) pf.textContent = "Você já fez contato hoje (" + c.falou_hoje + "). Confira se o texto ainda vale." + a;
  });
  /* no computador a caixa cresce com o texto: a sugestão aparece inteira, sem rolar dentro dela */
  if (!celular) {
    /* cresce até o limite em que o Enviar ainda cabe na tela; texto maior rola dentro da caixa */
    var crescer = function () {
      /* usuária de teste (27/12): com "auto" a caixa nunca ficava menor que as 8 linhas do rows, e a sugestão curta deixava
         linhas vazias embaixo; medida a partir de zero, ela fica da altura do texto (o mínimo vem do estilo) */
      texto.style.height = "0px";
      var teto = Math.max(72, window.innerHeight - texto.getBoundingClientRect().top - 96);
      texto.style.height = Math.min(texto.scrollHeight + 2, teto) + "px";
      cortado();
    };
    texto.addEventListener("input", crescer);
    requestAnimationFrame(function () {
      crescer();
      if (CX.rolada === c.id) return;
      CX.rolada = c.id;
      /* usuária de teste (24/12): no computador com tela baixa (600 px), o Enviar ficava abaixo da dobra ao abrir a conversa.
         A página sobe o que falta para o Enviar aparecer, sem esconder o começo da última mensagem da cliente */
      var env = document.querySelector("[data-k=enviar]"), ms = document.querySelectorAll(".leitor-conv .msg:not(.minha)"), m = ms[ms.length - 1];
      if (!env) return;
      /* revisor (25/12): a folga conta do fim do topo fixo, como no celular; senão o começo da mensagem some embaixo dele */
      var topo = document.querySelector(".topo"), acima = topo ? Math.max(topo.getBoundingClientRect().bottom, 0) : 0;
      var falta = env.getBoundingClientRect().bottom - window.innerHeight + 16;
      var folga = m ? m.getBoundingClientRect().top - acima - 16 : falta;
      /* usuária de teste (25/12): pelo Abrir a próxima, a página vinha descida da conversa anterior e a mensagem nova ficava
         escondida; aí a página volta até o começo dela */
      var passo = folga < 0 ? folga : Math.min(Math.max(falta, 0), folga);
      if (passo) { window.scrollBy(0, passo); crescer(); }
    });
  } else {
    /* usuária de teste (15/12): a última linha à vista vinha cortada. A caixa mostra o texto inteiro ou, se não couber em 30%
       da tela, só linhas inteiras; o resto rola dentro dela */
    var linhasInteiras = function () {
      texto.style.height = "auto";
      var e = getComputedStyle(texto), linha = parseFloat(e.lineHeight), borda = texto.offsetHeight - texto.clientHeight, alto = parseFloat(e.paddingTop);
      /* revisor (23/12): em tela baixa (abaixo de 720 px) a caixa fica menor, para o pedido da cliente caber acima dela */
      var teto = window.innerHeight * (window.innerHeight < 720 ? .18 : .3), inteiro = texto.scrollHeight + borda;
      /* usuária de teste (24/12): em tela baixa a sugestão mostrava 4 linhas, e a saudação e a linha em branco tomavam duas.
         Pelo menos 5 linhas inteiras, até a borda de baixo (sem meia linha no espaço de baixo: revisor, 26/12); o pedido
         da cliente segue inteiro acima da caixa em 390x667 */
      var linhas = Math.max(5, Math.floor((teto - borda - alto) / linha));
      texto.style.height = (inteiro <= borda + alto + linhas * linha + 1 ? inteiro : borda + alto + linhas * linha) + "px";
      cortado();
    };
    texto.addEventListener("input", linhasInteiras);
    /* revisor e usuária de teste (23/12): em tela baixa, a caixa presa cobria o aviso do painel e o pedido da cliente. Ao abrir
       a conversa, a última mensagem dela sobe até o topo, uma vez por conversa, para ser lida inteira antes de responder */
    requestAnimationFrame(function () {
      linhasInteiras();
      if (CX.rolada === c.id) return;
      CX.rolada = c.id;
      var ms = document.querySelectorAll(".leitor-conv .msg:not(.minha)"), m = ms[ms.length - 1], caixa = texto.closest(".compor-preso");
      var topo = document.querySelector(".topo");
      if (!m || !caixa) return;
      /* usuária de teste (23/12): rola só o que falta para o fim aparecer acima da caixa, sem nunca esconder o começo embaixo
         do topo fixo; se outra rolagem já escondeu o começo, volta até ele.
         Sobra do revisor (25/12): o topo fixo só chega ao alto da tela depois que a página rola; mede de novo e completa a subida uma vez */
      for (var vez = 0; vez < 2; vez++) {
        var acima = topo ? topo.getBoundingClientRect().bottom : 0;
        var r = m.getBoundingClientRect(), falta = r.bottom - caixa.getBoundingClientRect().top + 8, folga = r.top - acima - 8;
        var passo = Math.min(Math.max(falta, 0), folga);
        if (Math.abs(passo) < 1) break;
        window.scrollBy(0, passo);
      }
    });
  }
  var erro = erroCampo();
  /* sobra de 18/12: o texto da proposta mudado à mão fica guardado ao sair da caixa de texto, e ao levar a proposta de novo */
  var guardarTexto = function () {
    var v = texto.value.trim();
    if (c.rascunho_origem !== "proposta" || !v || v === c.rascunho_texto) return Promise.resolve();
    return api("POST", "/api/caixa/" + c.id + "/rascunho", { corpo: v }).then(function () { c.rascunho_texto = v; erro.textContent = ""; },
      function (e) { erro.textContent = e.message; throw e; });
  };
  if (c.rascunho_origem === "proposta") texto.addEventListener("change", function () { guardarTexto().catch(function () {}); });
  var enviar = botao("Enviar", { "class": "bt cheio", k: "enviar" }, function () {
    enviar.disabled = true; erro.textContent = "";
    api("POST", "/api/caixa/" + c.id + "/enviar", { corpo: texto.value }).then(function (r) {
      var nome = (c.cliente && c.cliente.pessoa) || c.de;
      /* o aviso com Desfazer diz de quem é, porque fica na tela quando ela já abriu a próxima conversa (usuária de teste) */
      /* usuária de teste (22/12): o nome no fim, depois do aviso da parte pessoal, parecia ser o que saiu; vai logo depois do Enviado */
      var corte = r.mensagem.indexOf(". ");
      avisar(corte < 0 ? r.mensagem + ": " + nome : r.mensagem.slice(0, corte) + ": " + nome + r.mensagem.slice(corte), true); CX.grupo = "precisa";
      /* 14/12 (usuária de teste, risco): a próxima conversa abria com a resposta pronta e o Enviar no mesmo lugar, e dois
         toques mandavam o e-mail errado. Agora fica a conversa enviada, com o aviso e o botão da próxima, que só abre. */
      CX.enviada = { id: c.id, nome: nome, passo: r.cumprir && c.cliente ? r.cumprir.texto : "" };
      descansarToque();
      if (ESTADO.rota !== "caixa/" + c.id) { location.hash = "#/caixa/" + c.id; return; }
      return atualizar().then(focarEnviada);
    }, function (e) { enviar.disabled = false; erro.textContent = e.message; });
  });
  var cliente = c.cliente
    ? link([icone("clientes", 18), c.cliente.nome], "#/clientes/" + c.cliente.id, { "class": "bt quieto pequeno", k: "conv-ficha" })
    : botao("Ligar ao cliente", { "class": "bt quieto pequeno", k: "ligar-cliente" }, function () { folhaLigarCliente(c); });
  var simul = DEMO || (ESTADO.inicio && ESTADO.inicio.simulado);
  var enviada = CX.enviada && CX.enviada.id === c.id && c.estado !== "precisa";
  var quietos = el("div", { "class": "quietos" }, [
    botao("Criar tarefa", { "class": "bt quieto pequeno", k: "conv-tarefa" }, function () { folhaTarefa("/api/caixa/" + c.id + "/tarefa", c.assunto); }), cliente]);
  var nota = el("p", { "class": "nota sim", text: simul ? "Simulação: o e-mail não sai do computador. Fica gravado na conversa e na ficha." : "Só envia quando você toca em Enviar." });
  return el("section", { "class": "sec leitor-conv", "aria-label": "Conversa" }, [
    el("div", { "class": "conv-cab" }, [el("h2", { "class": "conv-assunto", text: c.assunto }),
      el("div", { "class": "conv-de" }, [el("span", { "class": "conv-email", text: c.para }), chipsConversa(c)])]),
    ocultas > 0 ? botao(ocultas === 1 ? "Ver a mensagem anterior" : "Ver as " + ocultas + " mensagens anteriores", { "class": "bt quieto pequeno", k: "conv-anteriores" }, function () { CX.todas = c.id; pintar(); }) : null,
    el("div", { "class": "msgs" }, c.mensagens.slice(ocultas).map(function (m) {
      return el("article", { "class": "msg" + (m.minha ? " minha" : "") }, [el("div", { "class": "quem" }, [el("span", { "class": "av", "aria-hidden": "true", text: iniciaisConv(m.nome) }), el("b", { text: m.nome }), el("span", { text: m.quando_rotulo })]),
        /* tarefa 19 (revisor, 22/12): a parte pessoal do cliente não fica no painel; ela sabe onde ler tudo. Usuária de teste (23/12):
           as mesmas palavras da marca, em letra de texto, separada do que a cliente escreveu e antes do texto, onde a caixa da
           resposta do celular não cobre */
        m.parte_pessoal ? el("p", { "class": "nota msg-pessoal", k: "msg-pessoal", text: "Aviso do painel: o trecho pessoal descartado não aparece aqui. O e-mail inteiro está no seu Gmail." }) : null,
        el("div", { "class": "corpo", text: m.corpo })]);
    })),
    c.nao_chamar && !enviada ? el("p", { "class": "nota", k: "conv-sem-resposta", text: "Pediu para não ser chamado: sem resposta por aqui." })
      : enviada ? conversaEnviada(c, proxima, celular) : el("div", { "class": "compor" + (celular ? " compor-preso" : "") }, [
      el("h2", { "class": celular ? "so-leitor" : null }, el("label", { "for": "resposta", text: "Resposta" })),
      /* a origem da sugestão sem cortar: no computador, com a base em seguida (quebra a linha se precisar);
         no celular, só a origem e a hora, e a base vai para baixo, junto do aviso, para a resposta e o Enviar seguirem à vista */
      c.sugestao ? el("p", { "class": "origem" + (celular ? "" : " com-fontes") }, [icone("sugestao", 16), el("span", null, ["Sugestão do ", el("b", { text: c.sugestao.origem }), ", às " + c.sugestao.hora + (celular ? "." : ", com base em: " + semQuebra(c.sugestao.fontes.join(", ")) + ".")]), verInteiro])
        : (c.rascunho_texto ? el("p", { "class": "origem quebra" /* sobra de 19/12: em 320 px a frase cortava com reticências */ }, [icone("sugestao", 16), el("span", { k: "conv-rascunho", text: c.rascunho_origem === "proposta" ? (c.rascunho_mao ? "Rascunho da proposta. Sua frase ficou de fora: ponha de volta se quiser." : "Rascunho da proposta. Confira e toque em Enviar.") : "Rascunho do pós-reunião." }), verInteiro]) : null),
      c.falou_hoje && (c.sugestao || c.rascunho_texto) ? el("p", { "class": "falou-hoje", k: "conv-falou", text: "Você já fez contato hoje (" + c.falou_hoje + "). Confira se o texto ainda vale." + (/^reunião/.test(c.falou_hoje) ? "" : avisoDias) })
        : avisoDias ? el("p", { "class": "falou-hoje", k: "conv-dia", text: avisoDias.trim() }) : null,
      /* revisor (19/12): o Enviar mandaria o texto antigo calado */
      c.proposta_mudou ? el("p", { "class": "falou-hoje", k: "conv-prop-mudou", role: "status" }, ["A proposta mudou depois de vir para cá. ",
        link("Leve de novo", "#/proposta/" + c.cliente.id, { k: "conv-prop-levar", on: { click: function (ev) {
          ev.preventDefault(); guardarTexto().then(function () { location.hash = "#/proposta/" + c.cliente.id; }, function () {});
        } } }), " para trocar este texto."]) : null,
      /* usuária de teste (19/12): ela caçava a frase dela no e-mail antigo; volta só o que ela escreveu, num toque */
      c.rascunho_mao ? el("div", { "class": "conv-mao", k: "conv-mao", role: "status" }, [
        el("p", { "class": "falou-hoje", text: "A proposta nova trocou o texto. Você tinha escrito:" }),
        el("p", { "class": "pt-texto", k: "conv-mao-texto", text: c.rascunho_mao }),
        botao("Pôr de volta no texto", { "class": "bt contorno pequeno", k: "conv-mao-por" }, function () {
          var v = texto.value, i = v.indexOf("\n");  /* logo depois do "Oi", como parágrafo próprio */
          texto.value = i < 0 ? v + "\n\n" + c.rascunho_mao : v.slice(0, i) + "\n\n" + c.rascunho_mao + v.slice(i);
          guardarTexto().then(atualizar, function () {});
        })]) : null,
      c.rascunho_anterior ? el("details", { "class": "dobra conv-anterior", k: "conv-anterior" }, [
        el("summary", { text: c.rascunho_mao ? "Ver o texto antigo inteiro" : "Ver o texto que você tinha mudado" }),
        c.rascunho_mao ? null : el("p", { "class": "nota", text: "A proposta nova trocou o texto. O seu ficou aqui para copiar o que quiser." }),
        el("p", { "class": "pt-texto", k: "conv-anterior-texto", text: c.rascunho_anterior })]) : null,
      texto, erro,
      el("div", { "class": "compor-acoes" + (c.pede_orcamento ? " com-proposta" : "") }, [enviar, montarProposta(c), celular ? null : quietos]),
      celular ? null : nota
    ]),
    /* no celular, a resposta fica presa acima da barra de abas (sempre à vista, em qualquer altura de tela);
       Criar tarefa, a ficha e o aviso de simulação vêm logo abaixo, no fim da conversa */
    enviada || c.nao_chamar ? (celular ? el("div", { "class": "compor-depois" }, [quietos]) : el("div", { "class": "compor-acoes" }, [quietos]))
      : celular ? el("div", { "class": "compor-depois" }, [quietos, c.sugestao ? fontesSugestao(c) : null, nota]) : null
  ]);
}
/* decisão do Vini (18/12, 14h29): o cliente pediu orçamento, a proposta começa daqui. Sem cliente ligado, primeiro liga */
function montarProposta(c) {
  if (!c.pede_orcamento) return null;
  return c.cliente ? link([icone("nota", 18), "Montar proposta"], "#/proposta/" + c.cliente.id, { "class": "bt contorno", k: "conv-proposta" })
    : botao([icone("nota", 18), "Montar proposta"], { "class": "bt contorno", k: "conv-proposta" }, function () {
      folhaLigarCliente(c, "Montar proposta: de qual cliente?", function (x) { location.hash = "#/proposta/" + x.id; });
    });
}
function fontesSugestao(c) {
  return el("p", { "class": "nota fontes-sug", text: "A sugestão teve como base: " + semQuebra(c.sugestao.fontes.join(", ")) + "." });
}
/* "e-mail" não quebra no hífen (troca pelo hífen que não quebra linha) */
function semQuebra(t) { return String(t).replace(/-/g, "\u2011"); }
function iniciaisConv(nome) {
  var p = String(nome || "?").replace(/[^A-Za-zÀ-ÿ ]/g, " ").trim().split(/\s+/);
  return ((p[0] || "?").charAt(0) + (p.length > 1 ? p[p.length - 1].charAt(0) : "")).toUpperCase();
}
function folhaLigarCliente(c, titulo, depois) {
  var q = el("input", { type: "search", id: "ligar-q", placeholder: "Nome ou loja", autocomplete: "off" });
  var res = el("ul", { "class": "lista" });
  function buscar() {
    api("GET", "/api/clientes" + qs({ q: q.value })).then(function (r) {
      limpar(res);
      /* usuária de teste (19/12): a busca vazia não dizia nada */
      if (!r.clientes.length) res.appendChild(el("li", { "class": "nota", k: "ligar-vazio", text: "Nenhum cliente com esse nome." + (depois ? " Quem ainda não é cliente entra pelo Bling; até lá, responda por aqui." : "") }));
      r.clientes.slice(0, 8).forEach(function (x) {
        res.appendChild(el("li", null, el("button", { type: "button", "class": "lin", on: { click: function () {
          fecharFolha(); agir("POST", "/api/caixa/" + c.id + "/ligar", { contato_id: x.id }, depois ? function () { depois(x); } : null);
        } } }, [el("div", { "class": "tx" }, [el("div", { "class": "nome", text: x.nome }), el("div", { "class": "b", text: x.pessoa })])])));
      });
    });
  }
  q.addEventListener("input", buscar);
  abrirFolha(titulo || "Ligar ao cliente", [el("p", { "class": "nota", text: "De: " + (c.para || c.de) }), campo("Buscar cliente", q, "ligar-q"), res]);
  buscar();
}
function folhaTarefa(caminho, sugestao, aviso) {
  var titulo = el("input", { type: "text", id: "tarefa-t", maxlength: "140", value: sugestao ? "Responder: " + sugestao : "", k: "tarefa-t" });
  var vence = el("input", { type: "date", id: "tarefa-d", value: dataMais(ESTADO.inicio.data, 1), k: "tarefa-d" });
  var erro = erroCampo();
  var salvar = botao("Salvar tarefa", { "class": "bt cheio", k: "tarefa-salvar" }, function () { enviarFolha(salvar, erro, "POST", caminho, { titulo: titulo.value, vence: vence.value }); });
  abrirFolha("Criar tarefa", [aviso ? el("p", { "class": "nota", k: "tarefa-aviso", text: aviso }) : null, campo("O que fazer", titulo), campo("Para quando", vence), erro, salvar]);
}
TELAS.caixa = function (args) {
  var id = args[0] ? parseInt(args[0], 10) : null;
  var largo = window.matchMedia("(min-width:900px)").matches;
  if (CX.enviada && CX.enviada.id !== id) CX.enviada = null;
  return api("GET", "/api/caixa").then(function (lista) {
    /* no computador, sem conversa escolhida, a primeira do grupo já vem aberta com a resposta pronta */
    if (!id && largo) {
      var g = lista.grupos.filter(function (x) { return x.chave === CX.grupo; })[0] || lista.grupos[0];
      if (g.conversas.length) id = g.conversas[0].id;
    }
    return Promise.all([lista, id ? api("GET", "/api/caixa/" + id) : null]);
  }).then(function (r) {
    /* o passo pode ter mudado na ficha depois da resposta: só pergunta do que ainda vale (revisor, 17/12) */
    var cv = r[1], env = CX.enviada;
    if (!(cv && cv.cliente && env && env.passo)) return r;
    return api("GET", "/api/clientes/" + cv.cliente.id).then(function (f) { if (f.proximo_passo !== env.passo) env.passo = ""; return r; });
  }).then(function (r) {
    var lista = r[0], conv = r[1];
    var enviada = conv && CX.enviada && CX.enviada.id === conv.id;
    if (conv && largo && !enviada) CX.grupo = conv.estado || CX.grupo;
    var n = lista.grupos[0].conversas.length;
    var proxima = conv ? lista.grupos[0].conversas.filter(function (x) { return x.id !== conv.id; })[0] || null : null;
    if (conv && !largo) {
      /* usuária de teste (idade 3, e de novo em 28/12): no celular, ao abrir a conversa a página sobe até a mensagem e o assunto
         sumia atrás do topo. O assunto mora no topo fixo, sempre à vista; o título da conversa fica para o leitor de tela */
      /* revisor (28/12): o "Espera há..." também sumia atrás do topo; os selos da conversa vão junto do assunto */
      return [topo(conv.de, el("div", { "class": "conv-topo" }, [
          el("p", { "class": "sub-topo conv-assunto-topo", k: "conv-assunto-topo", "aria-hidden": "true", text: conv.assunto }), chipsConversa(conv)]),
        { href: "#/caixa", rot: "Caixa" }), el("main", null, telaConversa(conv, proxima))];
    }
    /* o número já está na aba Responder e no menu: o topo diz o que a aba não diz, há quanto tempo espera a mais antiga */
    var antiga = lista.grupos[0].conversas.reduce(function (m, x) { return x.espera_real && (!m || x.espera_real.minutos > m.minutos) ? x.espera_real : m; }, null);
    var cab = topo("Caixa de entrada", el("p", { "class": "sub-topo", text: !n ? "Nada esperando resposta" : antiga ? "A mais antiga " + antiga.rotulo.charAt(0).toLowerCase() + antiga.rotulo.slice(1) : "Responda pela ordem da lista" }));
    if (!largo) return [cab, el("main", null, listaCaixa(lista, null))];
    return [cab, el("main", null, el("div", { "class": "dois-paineis caixa-email" }, [
      el("div", { "class": "lado-lista" }, listaCaixa(lista, conv ? conv.id : null)),
      conv ? telaConversa(conv, proxima) : el("div", { "class": "papel vazio", role: "status" }, [el("b", { text: "Nenhuma conversa aqui" }), "Escolha outro grupo à esquerda."])
    ]))];
  });
};

/* ===================================================================== AGENDA */
var AG = { modo: "dia", inicio: null, agora: null };
/* "Acabou há 55 min, com Marta Lins": só para hoje, a partir da hora da tela */
function acabouHa(e) {
  if (!AG.agora || !e.hoje) return null;
  var m = min(AG.agora) - min(e.fim);
  if (m < 0) return null;
  var t = m < 60 ? m + " min" : Math.floor(m / 60) + " h" + (m % 60 ? " " + (m % 60) + " min" : "");
  return "Acabou há " + t + (e.cliente ? ", com " + e.cliente.pessoa : "");
}
function semanaDe(d) { var x = new Date(d + "T12:00:00"); var dow = (x.getDay() + 6) % 7; return dataMais(d, -dow); }
function linhaEvento(e) {
  var bloco = e.tipo === "bloco";
  /* 09/12 16h (revisor): cada compromisso aparece uma vez só na tela; o selo vai na linha do título */
  var marca = e.registrar ? selo("aviso", "Sem registro") : e.agora ? selo("neutro", "Agora") : (e.prox ? selo("neutro", "Próximo") : null);
  var meta = (e.registrar && acabouHa(e)) || (bloco ? "Tempo reservado" + (e.cliente ? ", " + e.cliente.nome : "") : ([e.cliente ? e.cliente.pessoa : null, e.local].filter(Boolean).join(", ") || "Sem local"));
  var abre = el("button", { type: "button", "class": "abre-ev", k: "ev:" + e.id, on: { click: function () { folhaEvento(e); } } }, [
    el("span", { "class": "tx" }, [el("span", { "class": "t" }, [bloco ? el("span", { "class": "ic-fixo" }, icone("tarefa", 16)) : null, marca, e.titulo]),
      el("span", { "class": "m", text: meta })]), icone("seta", 18)]);
  return el("li", { "class": "ev" + (e.cliente ? " cliente" : "") + (bloco ? " bloco" : "") + (e.passado ? " passado" : "") + (e.registrar ? " falta-reg" : "") + (e.prox ? " prox" : ""), k: "li-ev:" + e.id }, [
    el("div", { "class": "h" }, [e.inicio, el("small", { text: e.fim })]),
    el("div", { "class": "cx" }, el("div", { "class": "corpo-ev" }, [abre,
      e.registrar ? link("Registrar reunião", "#/reunioes/" + e.id, { "class": "bt cheio pequeno reg", k: "registrar:" + e.id }) : null,
      e.registrado ? selo("ok", "Reunião registrada") : null,
      e.convite === "rascunho" ? selo("sim", "Convite não enviado") : null,
      e.prox && e.cliente && !bloco && !e.registrar ? link("Preparar a reunião", "#/reunioes/" + e.id, { "class": "bt quieto pequeno reg", k: "ag-prox-preparar" }) : null]))
  ]);
}
function folhaEvento(e) {
  var data = el("input", { type: "date", id: "ev-data", value: e.data, k: "ev-data" });
  var ini = el("input", { type: "time", id: "ev-ini", value: e.inicio, step: "300", k: "ev-ini" });
  var fim = el("input", { type: "time", id: "ev-fim", value: e.fim, step: "300", k: "ev-fim" });
  var erro = erroCampo();
  var seletores = seletoresCliente(e.cliente ? e.cliente.id : "", e.negocio ? e.negocio.id : "");
  var salvar = botao("Salvar", { "class": "bt cheio", k: "ev-salvar" }, function () {
    enviarFolha(salvar, erro, "POST", "/api/agenda/" + e.id, { data: data.value, inicio: ini.value, fim: fim.value, contato_id: seletores.cliente.value || null, negocio_id: seletores.negocio.value || null });
  });
  abrirFolha(e.titulo, [
    e.passado ? el("p", { "class": "nota", text: "Já passou." }) : null,
    e.registrar ? link("Registrar reunião", "#/reunioes/" + e.id, { "class": "bt cheio", on: { click: fecharFolha } }) : null,
    e.cliente && !e.registrar && e.tipo !== "bloco" ? link(e.passado ? "Abrir a reunião" : "Preparar a reunião", "#/reunioes/" + e.id, { "class": "ligacao", k: "ev-reuniao", on: { click: fecharFolha } }) : null,
    e.cliente ? link("Abrir ficha de " + e.cliente.nome, "#/clientes/" + e.cliente.id, { "class": "ligacao", on: { click: fecharFolha } }) : null,
    el("h3", { "class": "sec-t", text: "Remarcar" }),
    campo("Dia", data), el("div", { "class": "grade-2" }, [campo("Início", ini), campo("Fim", fim)]),
    seletores.no, erro, salvar,
    el("p", { "class": "nota sim", text: notaSimulacao("agenda") })
  ]);
}
function notaSimulacao(tipo) {
  if (DEMO || (ESTADO.inicio && ESTADO.inicio.simulado)) return "Simulação: nada vai para o Google Agenda. Só grava quando você toca em Salvar.";
  return "Só grava quando você toca em Salvar.";
}
/* cliente e negócio para ligar a um evento: listas carregadas do registro */
function seletoresCliente(cid, nid) {
  var cliente = el("select", { id: "sel-cliente", k: "sel-cliente" }, el("option", { value: "", text: "Sem cliente" }));
  var negocio = el("select", { id: "sel-negocio", k: "sel-negocio" }, el("option", { value: "", text: "Sem negócio" }));
  function negocios() {
    limpar(negocio).appendChild(el("option", { value: "", text: "Sem negócio" }));
    if (!cliente.value) return;
    api("GET", "/api/clientes/" + cliente.value).then(function (f) {
      f.negocios.forEach(function (n) { negocio.appendChild(el("option", { value: n.id, text: n.titulo + ", " + n.etapa, selected: String(n.id) === String(nid) ? true : null })); });
    });
  }
  api("GET", "/api/clientes").then(function (r) {
    r.clientes.forEach(function (x) { cliente.appendChild(el("option", { value: x.id, text: x.nome + (x.nome !== x.pessoa ? " (" + x.pessoa + ")" : ""), selected: String(x.id) === String(cid) ? true : null })); });
    negocios();
  });
  cliente.addEventListener("change", function () { nid = ""; negocios(); });
  return { cliente: cliente, negocio: negocio, no: el("div", { "class": "grade-2" }, [campo("Cliente", cliente), campo("Negócio", negocio)]) };
}
function folhaNovoEvento(dia) {
  var titulo = el("input", { type: "text", id: "nv-titulo", maxlength: "120", k: "nv-titulo" });
  var data = el("input", { type: "date", id: "nv-data", value: dia, k: "nv-data" });
  var ini = el("input", { type: "time", id: "nv-ini", value: "10:00", step: "300", k: "nv-ini" });
  var fim = el("input", { type: "time", id: "nv-fim", value: "10:30", step: "300", k: "nv-fim" });
  var local = el("input", { type: "text", id: "nv-local", maxlength: "120", k: "nv-local" });
  var sel = seletoresCliente("", "");
  var erro = erroCampo();
  var salvar = botao("Salvar", { "class": "bt cheio", k: "nv-salvar" }, function () {
    enviarFolha(salvar, erro, "POST", "/api/agenda", { titulo: titulo.value, data: data.value, inicio: ini.value, fim: fim.value, local: local.value, contato_id: sel.cliente.value || null, negocio_id: sel.negocio.value || null }, null, { "título": titulo, local: local });
  });
  abrirFolha("Novo evento", [campo("Título", titulo), campo("Dia", data), el("div", { "class": "grade-2" }, [campo("Início", ini), campo("Fim", fim)]), campo("Local", local), sel.no, erro, salvar,
    el("p", { "class": "nota sim", text: notaSimulacao("agenda") })]);
}
/* Agenda com cara de agenda (tarefa 14, 09/12 11h). Uma lista só, na ordem da hora: no celular é a lista do dia;
   no computador o CSS a coloca numa linha do tempo por hora (cada evento na altura da sua hora).
   O compromisso de agora (ou o próximo) ganha o selo "Agora" ou "Próximo" e um cartão em destaque. */
function ordenarEventos(evs) { return evs.slice().sort(function (a, b) { return a.inicio < b.inicio ? -1 : a.inicio > b.inicio ? 1 : (a.fim < b.fim ? -1 : 1); }); }
function marcarProximo(d) {
  if (!d.hoje) return null;
  var px = d.eventos.filter(function (e) { return e.agora; })[0] || d.eventos.filter(function (e) { return !e.passado; })[0] || null;
  if (px) px.prox = true;
  return px;
}
/* linha do tempo do dia: posição e colunas calculadas aqui; o CSS só desenha no computador.
   09/12 16h (vendedora, 11h17): horas sem compromisso viram uma faixa baixa "Livre", para o dia caber sem rolar.
   Hora com compromisso, ou com o Agora, mantém 1,6 px por minuto. */
var AG_PX = 1.6, AG_LIVRE = 36;
function linhaDoTempo(d, agora) {
  var evs = d.eventos, ini0 = 8 * 60, fim0 = 18 * 60, ag = agora ? min(agora) : -1;
  var vis = evs.map(function (e) {
    var a = min(e.inicio);
    return { e: e, a: a, b: Math.max(min(e.fim), a + 1) }; /* duração real: é ela que dá a altura e os cruzamentos */
  });
  vis.forEach(function (v) { ini0 = Math.min(ini0, Math.floor(v.a / 60) * 60); fim0 = Math.max(fim0, Math.ceil(v.b / 60) * 60); });
  /* trechos: hora cheia (com evento ou Agora) ou faixa livre (horas vazias seguidas) */
  var trechos = [];
  for (var h = ini0; h < fim0; h += 60) {
    var cheia = vis.some(function (v) { return v.a < h + 60 && v.b > h; }) || (d.hoje && ag >= h && ag < h + 60);
    var ult = trechos[trechos.length - 1];
    if (!cheia && ult && ult.livre) ult.b = h + 60;
    else trechos.push({ a: h, b: h + 60, livre: !cheia });
  }
  var y = 0;
  trechos.forEach(function (t) { t.y = y; t.px = t.livre ? AG_LIVRE : (t.b - t.a) * AG_PX; y += t.px; });
  function yDe(m) {
    for (var i = 0; i < trechos.length; i++) { var t = trechos[i]; if (m <= t.b || i === trechos.length - 1) return t.y + (Math.min(Math.max(m, t.a), t.b) - t.a) * t.px / (t.b - t.a); }
    return y;
  }
  /* colunas para eventos que se cruzam: cada grupo que se encosta divide a largura */
  var grupo = [], fimGrupo = -1, cols = [];
  function fechar() { grupo.forEach(function (v) { v.n = cols.length; }); grupo = []; cols = []; }
  vis.forEach(function (v) {
    if (v.a >= fimGrupo) fechar();
    var c = 0; while (c < cols.length && cols[c] > v.a) c++;
    cols[c] = v.b; v.c = c; grupo.push(v); fimGrupo = Math.max(fimGrupo, v.b);
  });
  fechar();
  var lista = el("ol", { "class": "dia-ag ag-linha", "aria-label": "Compromissos de " + d.rotulo + ", em ordem de hora" }, vis.map(function (v) {
    var li = linhaEvento(v.e);
    li.style.setProperty("--y", String(yDe(v.a))); li.style.setProperty("--alt", String(yDe(v.b) - yDe(v.a)));
    li.style.setProperty("--col", String(v.c)); li.style.setProperty("--cols", String(v.n));
    return li;
  }));
  var horas = [], reguas = [];
  trechos.forEach(function (t, i) {
    var s = el("span", { text: hh(t.a) }); s.style.setProperty("--y", String(t.y)); horas.push(s);
    var r = el("div", { "class": "ag-regua" + (t.livre ? " livre" : ""), "data-h": hh(t.a) }, t.livre ? el("span", { text: "Livre das " + hh(t.a) + " às " + hh(t.b) }) : null);
    r.style.setProperty("--y", String(t.y)); r.style.setProperty("--alt", String(t.px)); reguas.push(r);
    if (i === trechos.length - 1) { var f = el("span", { text: hh(t.b) }); f.style.setProperty("--y", String(y)); horas.push(f); }
  });
  var marca = null;
  if (d.hoje && agora && ag >= ini0 && ag <= fim0) {
    marca = el("div", { "class": "ag-agora", "aria-hidden": "true" }, el("span", { text: "Agora " + agora }));
    marca.style.setProperty("--y", String(yDe(ag)));
  }
  var caixa = el("div", { "class": "ag-tempo" }, [el("div", { "class": "ag-horas", "aria-hidden": "true" }, horas),
    el("div", { "class": "ag-reguas", "aria-hidden": "true" }, reguas), lista, marca]);
  caixa.style.setProperty("--h", String(y));
  return caixa;
}
TELAS.agenda = function () {
  var hoje = ESTADO.inicio.data;
  if (!AG.inicio) AG.inicio = hoje;
  var semana = AG.modo === "semana";
  var inicio = semana ? semanaDe(AG.inicio) : AG.inicio;
  return api("GET", "/api/agenda" + qs({ inicio: inicio, dias: semana ? 5 : 1 })).then(function (r) {
    var passo = semana ? 7 : 1;
    var nav = el("div", { "class": "nav-dias" }, [
      el("div", { "class": "segs", role: "group", "aria-label": "Ver" }, [["dia", "Dia"], ["semana", "Semana"]].map(function (m) {
        return el("button", { type: "button", "class": "seg", "aria-pressed": AG.modo === m[0] ? "true" : "false", k: "ag-" + m[0], on: { click: function () { AG.modo = m[0]; pintar(); } } }, m[1]);
      })),
      el("button", { type: "button", "class": "icb", "aria-label": semana ? "Semana anterior" : "Dia anterior", k: "ag-ant", on: { click: function () { AG.inicio = dataMais(AG.inicio, -passo); pintar(); } } }, icone("voltar")),
      el("button", { type: "button", "class": "icb", "aria-label": semana ? "Próxima semana" : "Próximo dia", k: "ag-prox", on: { click: function () { AG.inicio = dataMais(AG.inicio, passo); pintar(); } } }, icone("seta")),
      AG.inicio !== hoje ? el("button", { type: "button", "class": "bt pequeno", k: "ag-hoje", on: { click: function () { AG.inicio = hoje; pintar(); } } }, "Hoje") : null
    ]);
    AG.agora = r.agora || null;
    var dias = r.dias.map(function (d) {
      d.eventos = ordenarEventos(d.eventos);
      d.eventos.forEach(function (e) { e.hoje = !!d.hoje; });
      marcarProximo(d);
      var corpo = !d.eventos.length ? el("p", { "class": "nota", text: "Nada marcado" })
        : semana ? el("ol", { "class": "dia-ag" }, d.eventos.map(linhaEvento)) : linhaDoTempo(d, r.agora);
      return el("section", { "class": "dia-ag", "aria-label": d.rotulo }, [
        el("h2", null, [d.rotulo, d.hoje ? selo("neutro", "Hoje") : null]), corpo
      ]);
    });
    var cab = topo("Agenda", el("div", { "class": "fila" }, [el("p", { "class": "sub-topo", text: semana ? "Semana de " + rotuloDia(inicio) : rotuloDia(inicio) })]));
    var nr = ESTADO.contadores.agenda || 0;
    return [cab, el("main", null, [
      el("div", { "class": "fila" }, [nav, botao("Novo evento", { "class": "bt cheio pequeno", k: "novo-evento" }, function () { folhaNovoEvento(semana ? hoje : AG.inicio); }),
        link([icone("reuniao", 18), "Reuniões", nr ? el("span", { "class": "q-reu", text: nr + " para registrar" }) : null], "#/reunioes", { "class": "bt quieto pequeno", k: "ag-reunioes" })]),
      semana ? el("div", { "class": "semana" }, dias)
        : el("div", { "class": "ag-dia" }, el("div", { "class": "sec" }, dias))
    ])];
  });
};

/* ---- 04-clientes.js ---- */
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

/* ---- 05-funil-pos.js ---- */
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

/* ---- 06-numeros-conexoes.js ---- */
/* ===================================================================== NÚMEROS DO MÊS */
/* 10/12 10h (tarefa 14, passada de usabilidade): etapa sem negócio não ganha barra nem "R$ 0,00, 0 negócios";
   as vazias ficam juntas numa linha. Valor e quantidade na mesma linha do nome no computador. */
function barrasFunil(f) {
  var cheias = f.etapas.filter(function (e) { return e.quantidade > 0; });
  var vazias = f.etapas.filter(function (e) { return !e.quantidade; });
  var maior = Math.max.apply(null, cheias.map(function (e) { return e.valor; }).concat([1]));
  var lista = el("ul", { "class": "barras", "aria-label": "Funil " + (NOME_FUNIL[f.funil] || f.funil) + " em valores" }, cheias.map(function (e) {
    var i = el("i"); i.style.width = (e.valor ? Math.max(1, Math.round(100 * e.valor / maior)) : 0) + "%";
    return el("li", { "class": /Ativo|Comprou|Encerrado/.test(e.nome) ? "fim" : null }, [
      el("span", { "class": "bn", text: e.nome }), el("span", { "class": "trilho", "aria-hidden": "true" }, i),
      el("span", { "class": "bv", text: plural(e.quantidade, "negócio", "negócios") + ", " + reais(e.valor_rotulo) })]);
  }));
  return [cheias.length ? lista : el("p", { "class": "nota", text: "Nenhum negócio neste funil." }),
    vazias.length && cheias.length ? el("p", { "class": "nota sem-neg", text: "Sem negócios: " + vazias.map(function (e) { return e.nome; }).join(", ") + "." }) : null];
}
/* 10/12 15h (sobra da vendedora): a palavra fica sempre ao lado do número ("9 clientes"); sem ela, a Bia hesitava no 9 e no 2 */
function unidadeNum(n) {
  if (!n.unidade) return null;
  return el("small", { text: n.valor === 1 ? n.unidade.replace(/s$/, "") : n.unidade });
}
/* tarefa 6, etapa 5 (14/12): como os três números do placar andaram, por quinzena ou por mês, do mais novo para o mais antigo.
   No celular, cada período vira um bloco com o nome de cada número ao lado do valor. */
/* volta: {cid, k} do item que ela abriu numa lista de Números, para a ficha voltar a Números e o foco voltar ao item */
var NUM = { evo: "quinzenas", tabela: false, funis: false, faltam: false, ret: false, volta: null };
/* usuária de teste (15/12: "4 telas e meia; para a minha pergunta bastava a primeira"): no celular, a tabela e o funil ficam
   a um toque; no computador, abertos como antes */
function aUmToqueNoCelular(chave, rotulo, filhos) {
  if (window.matchMedia("(min-width:900px)").matches) return filhos;
  return el("details", { "class": "dobra mais-num", open: NUM[chave], on: { toggle: function (ev) { NUM[chave] = ev.target.open; } } },
    [el("summary", { k: "num-" + chave }, rotulo), el("div", { "class": "mais-num-c" }, filhos)]);
}
function evolucaoPlacar(e) {
  var cols = [["positivacao", "Compraram"], ["retornos", "Retornos em dia"], ["resposta", "Tempo de resposta"]];
  var linhas = e[NUM.evo] || [];
  return el("section", { "class": "evo", "aria-label": "Como evoluiu", k: "evolucao" }, [
    el("h2", { "class": "sec-t sec-grande", text: "Como evoluiu" }),
    /* usuária de teste (14/12): a resposta pronta de "estou melhor ou pior", no mesmo período, antes da tabela */
    e.resumo ? el("p", { "class": "evo-resumo", k: "evo-resumo", text: e.resumo }) : null,
    aUmToqueNoCelular("tabela", "Ver por quinzena e por mês", [
    /* revisor (14/12): a explicação vem junto da frase, antes da tabela, para o 40% de baixo não parecer queda */
    el("p", { "class": "nota", k: "evo-nota", text: "A tabela mostra cada período inteiro; o primeiro vai até hoje e é mais curto. Compraram: a parte dos clientes ativos no último dia do período." }),
    el("div", { "class": "segs", role: "group", "aria-label": "Ver por" }, [["quinzenas", "Por quinzena"], ["meses", "Por mês"]].map(function (x) {
      return el("button", { type: "button", "class": "seg", "aria-pressed": NUM.evo === x[0] ? "true" : "false", k: "evo-" + x[0],
        on: { click: function () { NUM.evo = x[0]; atualizar(); } } }, x[1]);
    })),
    el("div", { "class": "papel evo-quadro" }, el("table", { "class": "evo-t" }, [
      el("thead", null, el("tr", null, [el("th", { scope: "col", text: "Período" })].concat(cols.map(function (c) { return el("th", { scope: "col", text: c[1] }); })))),
      el("tbody", null, linhas.map(function (l) {
        return el("tr", null, [el("th", { scope: "row", text: l.periodo })].concat(cols.map(function (c) {
          return el("td", { "data-rot": c[1] }, el("span", null, [l[c[0]], c[0] === "positivacao" && l.positivacao_de ? el("small", { text: " (" + l.positivacao_de + ")" }) : null]));
        })));
      }))
    ]))])
  ]);
}
TELAS.numeros = function () {
  return api("GET", "/api/numeros").then(function (r) {
    /* depois do desenho (que põe o foco no título), o foco vai para o cliente que ela abriu antes */
    if (NUM.volta) setTimeout(function () {
      var a = document.querySelector("[data-k='" + NUM.volta.k + "']"); NUM.volta = null;
      if (a) { a.scrollIntoView({ block: "center" }); a.focus({ preventScroll: true }); }
    }, 0);
    return [topo(r.titulo, el("p", { "class": "sub-topo", text: r.periodo })), el("main", null, [
      el("p", { "class": "num-resposta", k: "num-resposta", text: reais(r.resposta) }),
      el("ul", { "class": "nums" }, r.numeros.map(function (n, i) {
        return el("li", { "class": "num" }, [
          el("div", { "class": "v" }, [String(n.valor), unidadeNum(n)]),
          el("h2", { "class": "nm", text: n.nome }), el("p", { "class": "cmp", text: reais(n.comparacao) }),
          /* tarefa 6, etapa 2: a positivação vai junto de Compraram no mês, sem um número a mais na tela */
          n.positivacao ? el("p", { "class": "cmp", k: "positivacao", text: n.positivacao }) : null,
          /* sobra da usuária de teste (13/12): quem está ativo e ainda não comprou no mês, com a ficha a um toque para chamar */
          /* revisor (14/12): ao voltar da ficha, a lista segue aberta e o foco volta à linha de onde ela saiu */
          n.faltam && n.faltam.length ? el("details", { "class": "dobra faltam", open: NUM.faltam, on: { toggle: function (ev) { NUM.faltam = ev.target.open; } } }, [
            el("summary", { k: "faltam" }, "Ainda não compraram no mês: " + plural(n.faltam.length, "cliente", "clientes")),
            el("ul", { "class": "lista faltam-l" }, n.faltam.map(function (c) {
              return el("li", null, link([el("span", { "class": "tx" }, [el("span", { "class": "nome", text: c.nome }), el("span", { "class": "b", text: c.ultimo })]), icone("seta", 18)],
                "#/clientes/" + c.id, { "class": "lin", k: "falta:" + c.id, on: { click: function () { NUM.volta = { cid: c.id, k: "falta:" + c.id }; } } }));
            }))]) : null,
          /* sobra da usuária de teste (13/12): ver quais retornos entraram na conta, e o atrasado que foi feito depois */
          n.itens && n.itens.length ? el("details", { "class": "dobra ret-quais", open: NUM.ret, on: { toggle: function (ev) { NUM.ret = ev.target.open; } } }, [
            el("summary", { k: "ret-quais" }, "Ver quais entraram: " + plural(n.itens.length, "retorno", "retornos")),
            /* usuária de teste (14/12): cada um abre a ficha do cliente, como a lista de quem não comprou */
            el("ul", { "class": "lista ret-l" }, n.itens.map(function (x, j) {
              var corpo = [el("span", { "class": "tx" }, [el("span", { "class": "ret-t", text: x.titulo }),
                el("span", { "class": "ret-d" }, ["Vencia em " + x.data + ". ", x.em_dia ? el("span", { text: x.situacao }) : el("b", { "class": x.situacao === "Atrasado" ? "ret-atraso" : null, text: x.situacao })])]),
                x.contato_id ? icone("seta", 18) : null];
              return el("li", null, x.contato_id ? link(corpo, "#/clientes/" + x.contato_id, { "class": "lin", k: "ret:" + j, on: { click: function () { NUM.volta = { cid: x.contato_id, k: "ret:" + j }; } } }) : el("div", { "class": "lin" }, corpo));
            }))]) : null,
          el("details", { "class": "dobra" }, [el("summary", { k: "como-" + i }, "Como se conta"), el("p", { "class": "nota", text: n.definicao })])
        ]);
      })),
      r.evolucao ? evolucaoPlacar(r.evolucao) : null,
      el("p", { "class": "nota", text: "Os números mostram o que foi medido. Não provam que a rotina causou a mudança." }),
      el("h2", { "class": "sec-t sec-grande", text: "Vendas por etapa" }),
      aUmToqueNoCelular("funis", "Ver o valor em cada etapa do funil", [
      el("div", { "class": "funis-v" }, r.funis.map(function (f) {
        return el("section", { "class": "bloco-f", "aria-label": "Funil " + (NOME_FUNIL[f.funil] || f.funil) }, [
          el("h2", null, [NOME_FUNIL[f.funil] || f.funil, el("span", { "class": "dir", text: "em aberto: " + reais(f.aberto_rotulo) })])].concat(barrasFunil(f)));
      })),
      el("p", { "class": "nota", k: "num-aberto-nota", text: "O em aberto não soma Ativo, Comprou e Encerrado: ali o negócio já terminou." })])
    ])];
  });
};

/* ===================================================================== CONEXÕES */
/* 10/12 11h (tarefa 14, 8b): o cartão diz numa frase o que a conexão traz; o que lê, grava e passa pela IA
   veio para esta folha, junto do passo a passo (nada se perde, nada se repete no cartão) */
function folhaConectar(s) {
  abrirFolha("Como conectar " + s.sistema, [
    el("p", { "class": "simulacao" }, [el("b", { text: "No protótipo, nada é conectado." }), el("span", { text: " Este é o passo a passo que vai valer quando a conexão real existir." })]),
    el("dl", { "class": "dl cnx-dl" }, [el("dt", { text: "Lê" }), el("dd", { text: s.le.join(". ") }), el("dt", { text: "Grava" }), el("dd", { text: s.grava.join(". ") }),
      el("dt", { text: "Passa pela IA" }), el("dd", { text: s.ia })]),
    el("ol", { "class": "opcoes" }, s.passos.map(function (p, i) { return el("li", { "class": "papel vazio" }, [el("b", { text: "Passo " + (i + 1) }), p]); })),
    link("Ler o racional completo das conexões", DEMO ? "../docs/conexoes.md" : "/docs/conexoes.md", { "class": "ligacao", k: "docs-conexoes" })
  ]);
}
TELAS.conexoes = function () {
  return api("GET", "/api/conexoes").then(function (r) {
    return [topo("Conexões", el("p", { "class": "sub-topo", text: "Tudo simulado: nada sai deste computador." })), el("main", null, [
      /* 10/12 15h (sobra da vendedora): uma frase diz se está tudo certo hoje, tirada dos mesmos cartões */
      r.resumo ? el("p", { "class": "cnx-geral" + (r.resumo.ok ? " ok" : ""), role: "status", text: r.resumo.texto }) : null,
      el("p", { "class": "nota cnx-nota" }, ["Cada conexão pode ser trocada pela real, uma de cada vez. ",
        link("Como vai funcionar", DEMO ? "../docs/conexoes.md" : "/docs/conexoes.md", { "class": "ligacao", k: "docs-topo" })]),
      el("ul", { "class": "conexoes" }, r.sistemas.map(function (s) {
        return el("li", { "class": "cnx" }, [
          /* 10/12 15h: sem o selo "Simulado" ao lado de "Funcionando" (confundia); a linha de baixo diz "Funcionando (dados de teste)" */
          el("div", { "class": "cnx-cab" }, [el("h2", { text: s.sistema })]),
          el("p", { "class": "cnx-resumo", text: s.resumo }),
          /* 10/12 14h: em palavras se funciona ("Funcionando" ou o problema) e a hora da última resposta desta conexão */
          s.funciona ? el("p", { "class": "cnx-funciona" + (s.funciona.indexOf("Funcionando") === 0 ? " ok" : ""), text: s.funciona }) : null,
          s.situacao ? el("p", { "class": "nota cnx-situacao", text: s.situacao }) : null,
          /* "Ver como conectar": diz antes do toque que abre o passo a passo, sem conectar nada */
          botao("Ver como conectar", { "class": "bt quieto pequeno", k: "conectar-" + s.chave }, function () { folhaConectar(s); })
        ]);
      })),
      r.sincronizado_em ? el("p", { "class": "nota", text: "Dados atualizados às " + r.sincronizado_em + "." }) : null
    ])];
  });
};

/* ---- 07-reunioes.js ---- */
/* ===================================================================== REUNIÕES E COMBINADOS
   Lista de reuniões, a reunião (transcrição, análise, o que foi decidido ou o preparo), a leitura da conversa com a
   ligação de mão dupla para a sugestão, e os combinados (linha com marca de cumprido, usada em toda parte).
   Nada grava sem o toque da vendedora; a transcrição só entra com a confirmação do consentimento. */
var EST_ICONE = { sem: "transcricao", recebida: "transcricao", analisando: "relogio", sugestao: "sugestao", registrada: "check" };
function seloEstado(est, rotulo) {
  return el("span", { "class": "est est-" + est }, [icone(EST_ICONE[est] || "nota", 16), el("span", { text: rotulo })]);
}
var RE = { leitura: null, volta: null, auto: null };

/* ---------------------------------------------------------------- combinados (linha comum) */
function linhaCombinado(c, comOrigem) {
  var quando = c.tipo === "reuniao" && c.agenda ? "Reunião " + c.agenda.data_rotulo + " às " + c.agenda.inicio + (c.agenda.convite === "rascunho" ? ", convite não enviado" : "")
    : [c.data ? "Até " + c.data_rotulo : "Sem data", c.agenda ? "na agenda " + c.agenda.data_rotulo + " às " + c.agenda.inicio : null].filter(Boolean).join(", ");
  var meta = [quando, comOrigem && c.origem ? c.origem : null].filter(Boolean).join(". ");
  var marca = el("button", { type: "button", "class": "marca" + (c.cumprido ? " sim" : ""), role: "checkbox", "aria-checked": c.cumprido ? "true" : "false",
    "aria-label": (c.cumprido ? "Cumprido: " : "Marcar como cumprido: ") + c.texto, k: "comb:" + c.id,
    on: { click: function () { agir("POST", "/api/combinados/" + c.id, { cumprido: !c.cumprido }); } } }, el("i", null, icone("check", 20)));
  return el("li", { "class": "comb" + (c.cumprido ? " pronto" : "") + (c.atrasado ? " atrasado" : "") }, [
    el("div", { "class": "tx" }, [el("span", { "class": "t", text: c.texto }),
      el("span", { "class": "m" }, [c.atrasado ? el("span", { "class": "atr" }, [icone("alerta", 14), "Atrasado. "]) : null, meta])]),
    marca]);
}
function blocoCombinados(g, titulo, destaque) {
  var nos = g.nos, cli = g.cliente;
  var abertos = nos.abertos.length + cli.abertos.length, feitos = nos.cumpridos.length + cli.cumpridos.length;
  if (!abertos && !feitos) return null;
  function lado(nome, x) {
    if (!x.abertos.length && !x.cumpridos.length) return null;
    return el("div", { "class": "lado-comb" }, [el("h3", { text: nome }),
      x.abertos.length ? el("ul", { "class": "combs" }, x.abertos.map(function (c) { return linhaCombinado(c, true); })) : el("p", { "class": "nota", text: "Nada em aberto." }),
      x.cumpridos.length ? el("details", { "class": "dobra" }, [el("summary", null, "Cumpridos (" + x.cumpridos.length + ")"),
        el("ul", { "class": "combs" }, x.cumpridos.map(function (c) { return linhaCombinado(c, true); }))]) : null]);
  }
  return el("section", { "class": "bloco-f combinados" + (destaque ? " destaque" : ""), "aria-label": titulo }, [
    el("h2", null, [titulo, el("span", { "class": "dir", text: abertos ? plural(abertos, "aberto", "abertos") : "tudo cumprido" })]),
    lado("Nós", nos), lado("Cliente", cli)]);
}

/* ---------------------------------------------------------------- lista */
function linhaReuniaoL(x) {
  return el("li", null, el("a", { "class": "lin", href: "#/reunioes/" + x.id, k: "reu:" + x.id }, [
    el("div", { "class": "tx" }, [
      el("div", { "class": "t1" }, [el("span", { "class": "nome", text: x.cliente ? x.cliente.nome : x.titulo }), el("span", { "class": "q", text: x.data_rotulo + ", " + x.inicio })]),
      tituloQueDiz(x.titulo, x.cliente) ? el("div", { "class": "b", text: x.titulo }) : null,
      el("div", { "class": "chips" }, [x.passado ? seloEstado(x.estado, x.estado_rotulo) : (x.abertos ? el("span", { "class": "est est-sem" }, [icone("tarefa", 16), el("span", { text: plural(x.abertos, "combinado aberto", "combinados abertos") })]) : el("span", { "class": "est est-sem" }, [icone("agenda", 16), el("span", { text: "Preparar" })]))])
    ]), icone("seta", 18)]));
}
/* passada de usabilidade (09/12 20h): o título do evento só aparece quando diz algo além do nome do cliente
   ("Reunião Empório Aurora" embaixo de "Empório Aurora" repetia) */
function tituloQueDiz(titulo, cliente) {
  if (!titulo || !cliente) return !!titulo;
  var resto = titulo.replace(/^reuni[aã]o\s+(com\s+)?/i, "").trim().toLowerCase();
  return !resto || cliente.nome.toLowerCase().indexOf(resto) !== 0;
}
/* lista (passada de usabilidade, 09/12 20h): o que pede ação vem primeiro (Para registrar), depois Próximas, e as já
   registradas no fim. O topo não repete o número do menu. */
function telaListaReunioes() {
  return api("GET", "/api/reunioes").then(function (r) {
    var pend = r.passadas.filter(function (x) { return x.estado !== "registrada"; });
    var feitas = r.passadas.filter(function (x) { return x.estado === "registrada"; });
    var cab = topo("Reuniões", pend.length ? null : el("p", { "class": "sub-topo", text: r.passadas.length ? "Tudo registrado" : "Nenhuma reunião nos últimos 7 dias" }));
    function secao(id, titulo, itens, vazio) {
      if (!itens.length && !vazio) return null;
      return el("section", { "class": "sec", "aria-labelledby": id }, [el("h2", { "class": "sec-t", id: id, text: titulo }),
        itens.length ? el("ul", { "class": "lista" }, itens.map(linhaReuniaoL)) : vazio]);
    }
    return [cab, el("main", { "class": "estreita" }, [
      r.pasta_novos ? el("p", { "class": "aviso-pasta" }, [icone("pasta", 18), el("span", { text: plural(r.pasta_novos, "transcrição nova", "transcrições novas") + " na pasta. Abra a reunião e toque em Adicionar transcrição, ou registre uma conversa que não está na agenda." })]) : null,
      r.pasta_novos ? botao([icone("pasta", 18), "Registrar conversa da pasta"], { "class": "bt quieto", k: "reg-pasta" }, folhaRegistrarPasta) : null,
      secao("t-registrar", "Para registrar", pend, null),
      secao("t-proximas", "Próximas", r.proximas, el("div", { "class": "papel vazio" }, [el("b", { text: "Nada marcado" }), "Reuniões novas aparecem aqui."])),
      secao("t-registradas", "Registradas, últimos 7 dias", feitas, null)
    ])];
  });
}

/* tarefa 16, item 1 da vendedora: reunião que não está na agenda. Ela escolhe o arquivo da pasta e o cliente (sugerido
   pelo nome do arquivo e por quem fala); o painel cria a reunião passada com a data da conversa e segue o fluxo de sempre.
   Toques: Registrar conversa da pasta, arquivo, cliente, consentimento, Guardar e analisar. */
/* usuária de teste, 21/12: "não sei onde fica essa pasta privado no meu computador". O caminho inteiro, para copiar
   e colar na janela de salvar da ferramenta de reunião. */
function ondeFica(p) {
  if (!p.caminho) return null;
  var caminho = el("p", { "class": "caminho", text: p.caminho, k: "caminho" });
  return el("div", { "class": "onde-fica", k: "onde-fica" }, [
    el("p", { "class": "nota", text: "Salve as conversas das reuniões nesta pasta do seu computador:" }),
    caminho,
    botao("Copiar o caminho", { "class": "bt quieto pequeno", k: "copiar-caminho" }, function () { copiar(p.caminho, "o caminho", caminho); })]);
}
function folhaRegistrarPasta() {
  var corpo = el("div", { "class": "sec" });
  function arquivos() {
    api("GET", "/api/reunioes/pasta").then(function (p) {
      limpar(corpo);
      if (!p.arquivos.length) { junta(corpo, [el("div", { "class": "vazio" }, [el("b", { text: "Nenhum arquivo novo" }), "Salve a transcrição na pasta abaixo e volte aqui."]), ondeFica(p)]); return; }
      junta(corpo, [el("p", { "class": "nota", text: "Escolha a conversa. Arquivos novos na pasta:" }), el("div", { "class": "opcoes" }, p.arquivos.map(function (a) {
        return opcao(a.nome, a.formato + ", " + a.tamanho_rotulo, function () { cliente(a.nome); }, { k: "reg-arq:" + a.nome });
      })), ondeFica(p)]);
      var b = corpo.querySelector("button"); if (b) b.focus();
    }, function (e) { avisar(e.message, false); });
  }
  function cabArquivo(cf) {
    return el("p", { "class": "arq-escolhido" }, [icone("pasta", 18), el("span", { text: cf.nome + (cf.data_rotulo ? ", conversa de " + cf.data_rotulo : "") })]);
  }
  function cliente(nome) {
    api("POST", "/api/reunioes/pasta/conferir", { origem: "pasta", nome: nome }).then(function (cf) {
      var busca = el("input", { type: "search", autocomplete: "off", k: "reg-busca", placeholder: "Nome da loja ou da pessoa" });
      var achados = el("div", { "class": "opcoes" });
      var tq = null;
      busca.addEventListener("input", function () {
        clearTimeout(tq);
        tq = setTimeout(function () {
          var q = busca.value.trim();
          if (q.length < 2) { limpar(achados); return; }
          api("GET", "/api/clientes?q=" + encodeURIComponent(q)).then(function (l) {
            junta(limpar(achados), l.clientes.slice(0, 6).map(function (c) {
              return opcao(c.nome, c.pessoa !== c.nome ? c.pessoa : "", function () { conferirCliente(nome, c); }, { k: "reg-cli:" + c.id });
            }));
            if (!l.clientes.length) achados.appendChild(el("p", { "class": "nota", text: "Nenhum cliente com esse nome." }));
          });
        }, 150);
      });
      junta(limpar(corpo), [cabArquivo(cf),
        cf.falantes.length ? el("p", { "class": "nota", text: "Quem fala: " + cf.falantes.join(", ") + "." }) : null,
        el("h3", { text: "De qual cliente é a conversa?" }),
        cf.sugerido ? el("div", { "class": "opcoes" }, [opcao(cf.sugerido.nome, (cf.sugerido.pessoa !== cf.sugerido.nome ? cf.sugerido.pessoa + ". " : "") + "Sugerido pela conversa", function () { conferirCliente(nome, cf.sugerido); }, { k: "reg-sugerido" })]) : null,
        campo(cf.sugerido ? "Ou busque outro cliente" : "Busque o cliente", busca), achados,
        botao("Escolher outro arquivo", { "class": "bt quieto pequeno", k: "reg-voltar" }, arquivos)]);
      var b = corpo.querySelector("[data-k=reg-sugerido]") || busca; b.focus();
    }, function (e) { avisar(e.message, false); });
  }
  function conferirCliente(nome, cli) {
    api("POST", "/api/reunioes/pasta/conferir", { origem: "pasta", nome: nome, cliente_id: cli.id }).then(function (cf) {
      function seguir() {
        junta(limpar(corpo), [cabArquivo(cf), el("p", { "class": "nota", text: "Cliente: " + cli.nome + ". A reunião entra na lista com a data da conversa." })].concat(
          blocoConsentimento(function () { return { origem: "pasta", nome: nome, cliente_id: cli.id }; },
            cf.privacidade,
            function (c) { return api("POST", "/api/reunioes/registrar", c).then(function (x) { return x.id; }); })));
        var b = corpo.querySelector("#tx-ok"); if (b) b.focus();
      }
      if (cf.bate) { seguir(); return; }
      junta(limpar(corpo), [cabArquivo(cf), avisoConversa(cf, arquivos, seguir)]);
      var b = corpo.querySelector("[data-k=aviso-outro]"); if (b) b.focus();
    }, function (e) { avisar(e.message, false); });
  }
  abrirFolha("Registrar conversa da pasta", [el("p", { "class": "nota", text: "Para a conversa que não está na agenda." }), corpo]);
  arquivos();
}

/* ---------------------------------------------------------------- trazer a transcrição */
function paraBase64(buf) {
  var b = new Uint8Array(buf), s = "", passo = 0x8000;
  for (var i = 0; i < b.length; i += passo) s += String.fromCharCode.apply(null, b.subarray(i, i + passo));
  return btoa(s);
}
/* consentimento e os dois botões; salvar(c) grava e devolve a reunião (usado na reunião da agenda e na conversa fora da agenda) */
function blocoConsentimento(montar, privacidade, salvar) {
  var ok = el("input", { type: "checkbox", id: "tx-ok", k: "tx-ok" });
  var erro = erroCampo();
  function pegar() { if (!ok.checked) return null; var c = montar(); if (!c) return null; c.consentimento = true; return c; }
  var tudo = botao("Guardar e analisar", { "class": "bt cheio", k: "tx-guardar-analisar", disabled: true }, function () {
    var c = pegar(); if (!c) return;
    tudo.disabled = true; guardar.disabled = true; erro.textContent = "";
    var eid;
    salvar(c).then(function (id) {
      eid = id; delete MARCAS_POS[id]; /* análise nova, marcas novas (revisor, 12/12 11h16) */ return api("POST", "/api/reunioes/" + id + "/analisar", {});
    }).then(function (x) {
      fecharFolha(); RE.auto = eid;
      avisar("Transcrição guardada. " + x.mensagem, false);
      if (ESTADO.rota !== "reunioes/" + eid) { location.hash = "#/reunioes/" + eid; return null; }
      return atualizar();
    }, function (e) { tudo.disabled = !ok.checked; guardar.disabled = !ok.checked; erro.textContent = e.message; atualizar(); });
  });
  var guardar = botao("Só guardar", { "class": "bt quieto", k: "tx-guardar", disabled: true }, function () {
    var c = pegar(); if (!c) return;
    guardar.disabled = true; tudo.disabled = true; erro.textContent = "";
    salvar(c).then(function (id) {
      fecharFolha(); avisar("Transcrição guardada", true);
      if (ESTADO.rota !== "reunioes/" + id) { location.hash = "#/reunioes/" + id; return null; }
      return atualizar();
    }, function (e) { guardar.disabled = !ok.checked; tudo.disabled = !ok.checked; erro.textContent = e.message; });
  });
  ok.addEventListener("change", function () { guardar.disabled = !ok.checked; tudo.disabled = !ok.checked; });
  return [el("label", { "class": "consente", "for": "tx-ok" }, [ok, el("span", { text: "Os participantes concordaram com a gravação" })]),
    el("p", { "class": "nota", text: "Sem essa confirmação, nada é guardado. A transcrição fica só neste computador." }),
    el("p", { "class": "nota", text: privacidade }),
    erro, el("div", { "class": "tx-botoes" }, [tudo, guardar])];
}
/* tarefa 16, item 7: antes de ligar a conversa, avisa se ela parece ser de outra reunião ou de outro cliente */
function avisoConversa(cf, outro, mesmoAssim) {
  return el("div", { "class": "conf-motivos", role: "alert", k: "aviso-conversa" }, [
    el("b", { text: "Esta conversa parece ser de outra reunião ou de outro cliente." }),
    el("ul", null, cf.motivos.map(function (m) { return el("li", { text: m }); })),
    cf.falantes.length ? el("p", { "class": "nota", text: "Quem fala: " + cf.falantes.join(", ") + "." }) : null,
    botao("Escolher outro arquivo", { "class": "bt cheio", k: "aviso-outro" }, outro),
    botao("Usar mesmo assim", { "class": "bt quieto", k: "aviso-usar" }, mesmoAssim)]);
}
/* meta da tarefa 7: no celular, colando o texto, no máximo 6 toques da lista de reuniões até a reunião registrada:
   reunião, Adicionar transcrição, colar, consentimento, Guardar e analisar (a revisão abre sozinha quando a análise chega), Confirmar tudo */
function folhaAdicionar(r) {
  var corpo = el("div", { "class": "sec" });
  var entrada = el("input", { type: "file", accept: ".vtt,.srt,.txt,.md,.docx", "class": "so-leitor", tabindex: "-1", "aria-hidden": "true", k: "tx-arquivo" });
  function confirmacao(montar) {
    return blocoConsentimento(montar, r.privacidade, function (c) {
      return api("POST", "/api/reunioes/" + r.evento.id + "/transcricao", c).then(function () { return r.evento.id; });
    });
  }
  function passo2(descricao, montar) {
    junta(limpar(corpo), [descricao].concat(confirmacao(montar)));
  }
  /* item 7 da vendedora (tarefa 16): a conferência roda no arquivo antes de ligar a conversa à reunião */
  function conferirAntes(c, descricao, outro) {
    function seguir() { passo2(descricao, function () { return c; }); }
    if (/\.docx$/i.test(c.nome)) { seguir(); return; }
    api("POST", "/api/reunioes/pasta/conferir", Object.assign({ evento_id: r.evento.id }, c)).then(function (cf) {
      if (cf.bate) { seguir(); return; }
      junta(limpar(corpo), [descricao, avisoConversa(cf, outro, seguir)]);
      var b = corpo.querySelector("[data-k=aviso-outro]"); if (b) b.focus();
    }, function (e) { avisar(e.message, false); });
  }
  entrada.addEventListener("change", function () {
    var f = entrada.files && entrada.files[0];
    if (!f) return;
    if (f.size > 1024 * 1024) { avisar("O arquivo passou de 1 MB.", false); return; }
    var leitor = new FileReader();
    leitor.onload = function () {
      var b64 = paraBase64(leitor.result);
      var desc = el("p", { "class": "arq-escolhido" }, [icone("arquivo", 18), el("span", { text: f.name + ", " + Math.max(1, Math.round(f.size / 1024)) + " KB" })]);
      conferirAntes({ origem: "arquivo", nome: f.name, conteudo: b64 }, desc, function () { entrada.value = ""; entrada.click(); });
    };
    leitor.onerror = function () { avisar("Não deu para ler o arquivo.", false); };
    leitor.readAsArrayBuffer(f);
  });
  function pasta() {
    api("GET", "/api/reunioes/pasta").then(function (p) {
      limpar(corpo);
      if (!p.arquivos.length) { junta(corpo, [el("div", { "class": "vazio" }, [el("b", { text: "Nenhum arquivo novo" }), "Salve a transcrição na pasta abaixo e volte aqui."]), ondeFica(p)]); return; }
      junta(corpo, [el("p", { "class": "nota", text: "Arquivos novos na pasta:" }), el("div", { "class": "opcoes" }, p.arquivos.map(function (a) {
        return opcao(a.nome, a.formato + ", " + a.tamanho_rotulo, function () {
          conferirAntes({ origem: "pasta", nome: a.nome }, el("p", { "class": "arq-escolhido" }, [icone("pasta", 18), el("span", { text: a.nome })]), pasta);
        }, { k: "pasta:" + a.nome });
      })), ondeFica(p)]);
      var b = corpo.querySelector("button"); if (b) b.focus();
    }, function (e) { avisar(e.message, false); });
  }
  /* colar é o caminho do celular: o campo já vem aberto */
  var area = el("textarea", { id: "tx-texto", rows: "6", k: "tx-texto", placeholder: "Bia: Bom dia, Marta!\nMarta: Bom dia!" });
  junta(corpo, [campo("Cole aqui a conversa", area)].concat(confirmacao(function () { return { origem: "colado", texto: area.value }; }),
    [el("p", { "class": "nota", text: "Ou traga de um arquivo:" }), el("div", { "class": "opcoes" }, [
      opcao("Escolher arquivo", "vtt, srt, txt, md ou docx", function () { entrada.click(); }, { k: "tx-de-arquivo" }),
      opcao("Da pasta do computador", "e onde salvar", pasta, { k: "tx-de-pasta" })])]));
  abrirFolha("Adicionar transcrição", [el("p", { "class": "nota", text: r.evento.titulo + ", " + r.evento.data_rotulo }), corpo, entrada]);
}
function folhaApagar(r) {
  abrirFolha("Apagar a transcrição", [
    el("p", { text: "Apaga de vez o texto desta reunião neste computador. Não dá para desfazer. O que já foi registrado na ficha continua." }),
    botao("Apagar de vez", { "class": "bt perigo", k: "tx-apagar-sim" }, function () {
      fecharFolha(); agir("POST", "/api/reunioes/" + r.evento.id + "/transcricao/apagar", {});
    })]);
}

/* ---------------------------------------------------------------- a reunião */
function cartaoTranscricao(r, acoes) {
  var t = r.transcricao;
  return el("section", { "class": "bloco-f tx-cartao", "aria-label": "Transcrição" }, [
    el("h2", null, ["Transcrição", el("span", { "class": "dir", text: t.origem_rotulo })]),
    el("div", { "class": "tx-l1" }, [icone("transcricao", 20), el("b", { text: t.nome })]),
    el("p", { "class": "nota", text: [t.duracao_rotulo, plural(t.falantes.length, "falante", "falantes") + (t.falantes.length ? ": " + t.falantes.join(", ") : ""), plural(t.falas, "fala", "falas")].filter(Boolean).join(". ") }),
    el("p", { "class": "consentiu" }, [icone("check", 16), el("span", { text: t.consentimento })]),
    t.descartados ? el("p", { "class": "consentiu", k: "tx-descartados" }, [icone("check", 16), el("span", { text: plural(t.descartados, "trecho pessoal descartado", "trechos pessoais descartados") +
      " (saúde, religião, política e afins). " + (t.descartados === 1 ? "Não fica guardado nem vai" : "Não ficam guardados nem vão") + " para o assistente." })]) : null,
    acoes ? el("div", { "class": "fila" }, acoes) : null
  ]);
}
function lerLink(r) { return link([icone("transcricao", 18), "Ler a conversa"], "#/reunioes/" + r.evento.id + "/leitura", { "class": "bt quieto pequeno", k: "ler", on: { click: function () { RE.volta = null; } } }); }
function apagarBotao(r) { return botao([icone("lixo", 18), "Apagar transcrição"], { "class": "bt quieto pequeno", k: "tx-apagar" }, function () { folhaApagar(r); }); }
var ESPERA = null;
function telaReuniao(id) {
  clearTimeout(ESPERA);
  return api("GET", "/api/reunioes/" + id).then(function (r) {
    var ev = r.evento, est = r.estado;
    var cab = topo(r.cliente ? r.cliente.nome : ev.titulo, el("p", { "class": "sub-topo", text: (tituloQueDiz(ev.titulo, r.cliente) ? ev.titulo + ", " : "") + ev.data_rotulo + ", " + ev.inicio }), { href: "#/reunioes", rot: "Reuniões" });
    var corpo = [];
    if (!ev.passado) {
      /* preparo: o que ficou combinado dos dois lados, em destaque */
      if (ev.convite === "rascunho") corpo.push(el("div", { "class": "papel convite" }, [el("p", null, [el("b", { text: "Convite ainda não enviado. " }), "O evento está na sua agenda; o cliente ainda não recebeu."]),
        botao("Enviar convite para " + (r.cliente ? r.cliente.pessoa.split(" ")[0] : "o cliente"), { "class": "bt cheio", k: "convite" }, function () { agir("POST", "/api/agenda/" + ev.id + "/convite", {}); }),
        el("p", { "class": "nota sim", text: DEMO || (ESTADO.inicio && ESTADO.inicio.simulado) ? "Simulação: nada sai do computador." : "Só envia quando você toca em Enviar." })]));
      var bc = r.abertos ? blocoCombinados(r.abertos, "Combinados com " + (r.cliente ? r.cliente.nome : "o cliente"), true) : null;
      corpo.push(bc || el("div", { "class": "papel vazio" }, [el("b", { text: "Nenhum combinado em aberto" }), "Os combinados das reuniões registradas aparecem aqui."]));
      if (r.cliente) corpo.push(link("Abrir ficha de " + r.cliente.nome, "#/clientes/" + r.cliente.id, { "class": "ligacao", k: "reu-ficha" }));
    } else if (est === "sem") {
      corpo.push(el("div", { "class": "papel vazio passo" }, [seloEstado(est, r.estado_rotulo), el("b", { text: "Traga a transcrição" }),
        "Com ela, o assistente sugere o registro e os combinados. Você confere antes de gravar.",
        el("div", { "class": "fila" }, [botao("Adicionar transcrição", { "class": "bt cheio", k: "tx-adicionar" }, function () { folhaAdicionar(r); }),
          link("Registrar sem transcrição", "#/pos/" + ev.id, { "class": "bt quieto", k: "sem-tx" })])]));
    } else if (est === "recebida") {
      corpo.push(el("div", { "class": "papel vazio passo" }, [seloEstado(est, r.estado_rotulo), el("b", { text: "Pronta para analisar" }),
        el("p", { "class": "privacidade" }, [icone("sugestao", 16), el("span", { text: r.privacidade })]),
        el("div", { "class": "fila" }, [botao("Analisar", { "class": "bt cheio", k: "analisar" }, function () { delete MARCAS_POS[ev.id]; agir("POST", "/api/reunioes/" + ev.id + "/analisar", {}); }),
          link("Registrar sem análise", "#/pos/" + ev.id, { "class": "bt quieto", k: "sem-analise" })])]));
      corpo.push(cartaoTranscricao(r, [lerLink(r), apagarBotao(r)]));
    } else if (est === "analisando") {
      corpo.push(el("div", { "class": "papel vazio passo", role: "status" }, [seloEstado(est, r.estado_rotulo), el("b", { text: "O assistente está lendo a conversa" }),
        el("p", { "class": "privacidade" }, [icone("sugestao", 16), el("span", { text: r.privacidade })]),
        el("span", { "class": "nota", text: "Pedido às " + (r.analise ? r.analise.hora : "") + ". A sugestão aparece aqui quando chegar" + (r.assistente === "simulado" ? " (no simulado, em alguns segundos)." : ".") })]));
      corpo.push(cartaoTranscricao(r, [lerLink(r)]));
      ESPERA = setTimeout(function () { if (ESTADO.rota === "reunioes/" + id && !(FOLHA && FOLHA.open)) atualizar(); }, 1500);
    } else if (est === "sugestao" && RE.auto === id) {
      /* pediu "Guardar e analisar": a revisão abre sozinha quando a análise chega */
      RE.auto = null;
      /* 10/12 17h (vendedora): o aviso "Transcrição guardada. Análise pedida" já cumpriu o papel e, no celular,
         cobria a revisão (o Resumo); some quando a revisão abre */
      var tor = document.getElementById("torrada");
      if (tor && !tor.hidden && /^Transcrição guardada/.test(tor.textContent)) { tor.hidden = true; clearTimeout(TORRADA_T); }
      setTimeout(function () { if (ESTADO.rota === "reunioes/" + id) location.replace("#/pos/" + id); }, 0);
      corpo.push(el("div", { "class": "papel vazio passo", role: "status" }, [seloEstado(est, r.estado_rotulo), el("b", { text: "A sugestão chegou" }),
        link("Revisar e registrar", "#/pos/" + ev.id, { "class": "bt cheio", k: "revisar" })]));
    } else if (est === "sugestao") {
      corpo.push(el("div", { "class": "papel vazio passo" }, [seloEstado(est, r.estado_rotulo), el("b", { text: "A sugestão chegou" }),
        "Confira o resumo, os combinados e as datas. Cada item mostra de onde veio na conversa.",
        el("div", { "class": "fila" }, [link("Revisar e registrar", "#/pos/" + ev.id, { "class": "bt cheio", k: "revisar" }), r.transcricao ? lerLink(r) : null])]));
      if (r.transcricao) corpo.push(cartaoTranscricao(r, [apagarBotao(r)]));
    } else {
      corpo.push(el("div", { "class": "papel vazio passo" }, [seloEstado(est, r.estado_rotulo), el("b", { text: "Reunião registrada" }),
        r.decididos.length ? "Abaixo, o que foi decidido. Marque o que já foi cumprido." : "Ficou tudo na ficha do cliente."]));
      if (r.decididos.length) {
        var g = { nos: { abertos: [], cumpridos: [] }, cliente: { abertos: [], cumpridos: [] } };
        r.decididos.forEach(function (c) { g[c.quem === "Cliente" ? "cliente" : "nos"][c.cumprido ? "cumpridos" : "abertos"].push(c); });
        corpo.push(blocoCombinados(g, "O que foi decidido", false));
      }
      if (r.transcricao) corpo.push(cartaoTranscricao(r, [lerLink(r), apagarBotao(r)]));
    }
    return [cab, el("main", { "class": "estreita" }, corpo)];
  });
}

/* ---------------------------------------------------------------- leitura da conversa */
function semAcentoCar(c) { var x = c.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase(); return x.length === 1 ? x : c.toLowerCase(); }
function normalizado(t) { var s = ""; for (var i = 0; i < t.length; i++) s += semAcentoCar(t.charAt(i)); return s; }
function textoComBusca(no, texto, q) {
  limpar(no);
  if (!q) { no.textContent = texto; return 0; }
  var n = normalizado(texto), i = 0, achou = 0, j;
  while ((j = n.indexOf(q, i)) >= 0) {
    if (j > i) no.appendChild(document.createTextNode(texto.slice(i, j)));
    no.appendChild(el("mark", { text: texto.slice(j, j + q.length) }));
    i = j + q.length; achou++;
  }
  if (i < texto.length) no.appendChild(document.createTextNode(texto.slice(i)));
  return achou;
}
function telaLeitura(id, alvo) {
  return api("GET", "/api/reunioes/" + id + "/transcricao").then(function (r) {
    var largo = window.matchMedia("(min-width:900px)").matches;
    var porFala = {};
    r.itens.forEach(function (it) { it.falas.forEach(function (f) { (porFala[f] = porFala[f] || []).push(it); }); });
    var volta = RE.volta && RE.volta.id === id ? RE.volta : null;
    function irItem(it) {
      var no = document.getElementById("item-" + it.id);
      if (no) { no.scrollIntoView({ block: "center", behavior: semMovimento() ? "auto" : "smooth" }); no.focus({ preventScroll: true }); }
    }
    function irFala(fid) {
      document.querySelectorAll(".fala.alvo").forEach(function (x) { x.classList.remove("alvo"); });
      var no = document.getElementById("fala-" + fid);
      if (!no) return;
      no.classList.add("alvo");
      no.scrollIntoView({ block: "center", behavior: semMovimento() ? "auto" : "smooth" });
      no.focus({ preventScroll: true });
    }
    var textos = [];
    var falas = el("ol", { "class": "falas", "aria-label": "Transcrição" }, r.falas.map(function (f) {
      var its = porFala[f.id] || [];
      var tx = el("p", { "class": "fala-tx", text: f.texto });
      textos.push([tx, f.texto]);
      return el("li", { "class": "fala" + (its.length ? " marcada" : "") + (f.lado ? " " + f.lado : ""), id: "fala-" + f.id, tabindex: "-1", "data-fala": f.id }, [
        el("span", { "class": "hora-f", text: f.inicio ? f.inicio.replace(/^00:/, "") : "" }),
        el("div", { "class": "fala-c" }, [
          f.falante ? el("span", { "class": "quem-f cor" + f.cor, text: f.falante }) : null, tx,
          its.length ? el("div", { "class": "gerou" }, its.map(function (it) {
            var rot = [el("span", { "class": "so-leitor", text: "Gerou: " }), el("b", { text: it.rotulo + ": " }), it.texto];
            return largo ? el("button", { type: "button", "class": "gerou-it", k: "gerou:" + it.id, on: { click: function () { irItem(it); } } }, [icone("sugestao", 14), el("span", null, rot)])
              : el("span", { "class": "gerou-it" }, [icone("sugestao", 14), el("span", null, rot)]);
          })) : null
        ])
      ]);
    }));
    /* busca dentro da transcrição */
    var q = el("input", { type: "search", id: "busca-tx", autocomplete: "off", placeholder: "Buscar na conversa", k: "busca-tx" });
    var conta = el("span", { "class": "conta-busca", "aria-live": "polite" });
    var marcas = [], atual = -1;
    function mostrar(i) {
      if (!marcas.length) { conta.textContent = q.value.trim() ? "Nada encontrado" : ""; return; }
      atual = (i + marcas.length) % marcas.length;
      marcas.forEach(function (m, k) { m.classList.toggle("atual", k === atual); });
      conta.textContent = (atual + 1) + " de " + marcas.length;
      marcas[atual].scrollIntoView({ block: "center", behavior: semMovimento() ? "auto" : "smooth" });
    }
    function buscar() {
      var termo = normalizado(q.value.trim());
      textos.forEach(function (x) { textoComBusca(x[0], x[1], termo.length >= 2 ? termo : ""); });
      marcas = Array.prototype.slice.call(falas.querySelectorAll("mark"));
      atual = -1;
      if (termo.length >= 2) mostrar(0); else conta.textContent = "";
    }
    var tq = null;
    q.addEventListener("input", function () { clearTimeout(tq); tq = setTimeout(buscar, 150); });
    q.addEventListener("keydown", function (ev) { if (ev.key === "Enter") { ev.preventDefault(); clearTimeout(tq); if (!marcas.length) buscar(); else mostrar(atual + (ev.shiftKey ? -1 : 1)); } });
    var barra = el("div", { "class": "barra-busca" }, [
      el("div", { "class": "busca-caixa" }, [el("label", { "for": "busca-tx", "class": "so-leitor", text: "Buscar na conversa" }), icone("busca", 20), q]),
      conta,
      el("button", { type: "button", "class": "icb", "aria-label": "Anterior", k: "busca-ant", on: { click: function () { mostrar(atual - 1); } } }, icone("cima")),
      el("button", { type: "button", "class": "icb", "aria-label": "Próximo", k: "busca-prox", on: { click: function () { mostrar(atual + 1); } } }, icone("baixo")),
      !largo && r.itens.length ? el("button", { type: "button", "class": "bt quieto pequeno", k: "marcados", on: { click: function () {
        abrirFolha("Pontos marcados", [el("div", { "class": "opcoes" }, r.itens.map(function (it) {
          return opcao(it.texto, it.rotulo, function () { fecharFolha(); if (it.falas[0]) irFala(it.falas[0]); }, { k: "salto:" + it.id, disabled: it.falas.length ? null : true });
        }))]);
      } } }, [icone("sugestao", 18), "Marcados"]) : null
    ]);
    /* a busca mora no topo fixo: fica sempre à mão enquanto se lê */
    var cab = topo("Conversa", [el("p", { "class": "sub-topo", text: (r.cliente ? r.cliente.nome + ", " : "") + r.evento.data_rotulo + ", " + r.evento.inicio }), barra],
      volta ? { href: volta.href, rot: volta.rot } : { href: "#/reunioes/" + id, rot: "Reunião" });
    var esq = el("section", { "class": "leitura", "aria-label": "Conversa" }, [
      el("p", { "class": "nota falantes" }, r.falantes.map(function (f, i) { return el("span", null, [i ? ", " : "", el("span", { "class": "quem-f cor" + f.cor, text: f.nome }), f.lado === "nos" ? " (empresa)" : ""]); })),
      falas]);
    var conteudo;
    if (largo) {
      var lista = r.itens.length ? el("ul", { "class": "itens-sug" }, r.itens.map(function (it) {
        return el("li", { id: "item-" + it.id, tabindex: "-1", "class": "item-sug" }, [el("span", { "class": "rot-it", text: it.rotulo }), el("span", { "class": "tx-it", text: it.texto }),
          it.falas.length ? botao([icone("citar", 16), "Ver na conversa"], { "class": "bt quieto pequeno", k: "ver:" + it.id }, function () { irFala(it.falas[0]); })
            : el("span", { "class": "nota", text: "Sem trecho de origem" })]);
      })) : el("div", { "class": "vazio" }, [el("b", { text: "Sem sugestão" }), r.estado === "analisando" ? "A análise ainda não chegou." : "Analise a reunião para ver os itens aqui."]);
      conteudo = el("div", { "class": "leitura-grade" }, [esq, el("aside", { "class": "lado-sug", "aria-label": "Sugestão" }, [el("h2", { text: "Sugestão" }),
        el("p", { "class": "nota", text: "Cada item leva ao trecho da conversa de onde veio." }), lista,
        r.estado === "sugestao" ? link("Revisar e registrar", "#/pos/" + id, { "class": "bt cheio", k: "revisar" }) : null])]);
    } else conteudo = esq;
    if (alvo) setTimeout(function () { irFala(alvo); }, 60);
    return [cab, el("main", { "class": largo ? "" : "estreita" }, conteudo)];
  });
}

TELAS.reunioes = function (args) {
  if (!args[0]) return telaListaReunioes();
  var id = parseInt(args[0], 10);
  if (args[1] === "leitura") return telaLeitura(id, args[2] || null);
  return telaReuniao(id);
};

/* ---------------------------------------------------------------- cobrança: mensagem pronta para o cliente */
function folhaCobranca(kid) {
  api("GET", "/api/combinados/" + kid + "/cobranca").then(function (c) {
    var modo = c.whatsapp ? "whatsapp" : "email";
    var corpo = el("div", { "class": "sec" });
    var segs = el("div", { "class": "segs", role: "group", "aria-label": "Por onde" }, [["whatsapp", "WhatsApp"], ["email", "E-mail"]].map(function (m) {
      return el("button", { type: "button", "class": "seg", "aria-pressed": modo === m[0] ? "true" : "false", k: "cob-" + m[0], disabled: (m[0] === "whatsapp" ? c.whatsapp : !!c.email) ? null : true,
        on: { click: function () { modo = m[0]; segs.querySelectorAll(".seg").forEach(function (b, i) { b.setAttribute("aria-pressed", i === (modo === "whatsapp" ? 0 : 1) ? "true" : "false"); }); desenhar(); } } }, m[1]);
    }));
    function desenhar() {
      limpar(corpo);
      var erro = erroCampo();
      if (modo === "whatsapp") {
        var texto = el("textarea", { id: "cob-texto", rows: "5", k: "cob-texto", value: c.texto });
        var passo2 = el("div", { "class": "sec", hidden: true });
        var abrir = botao([icone("whats", 20), "Abrir no WhatsApp"], { "class": "bt cheio", k: "cob-abrir" }, function () {
          api("POST", "/api/clientes/" + c.cliente.id + "/whatsapp/abrir", { texto: texto.value }).then(function (w) {
            junta(limpar(passo2), [w.simulado ? el("div", { "class": "simulacao", role: "status" }, [el("b", { text: "Simulação: nada foi aberto." }), el("span", { text: "No aparelho, abriria a conversa com " + w.telefone + " com o texto pronto." })]) : null,
              el("p", { text: "Enviou a mensagem?" }),
              el("div", { "class": "grade-2" }, [botao("Mandei", { "class": "bt cheio", k: "cob-mandei" }, function (ev) { enviarFolha(ev.currentTarget, erro, "POST", "/api/clientes/" + c.cliente.id + "/whatsapp", { texto: texto.value, combinado_id: kid }); }),
                botao("Ainda não", { k: "cob-ainda" }, fecharFolha)])]);
            passo2.hidden = false; abrir.hidden = true;
            var m = passo2.querySelector("[data-k=cob-mandei]"); if (m) m.focus();
          }, function (e) { erro.textContent = e.message; });
        });
        junta(corpo, [el("label", { "for": "cob-texto", "class": "so-leitor", text: "Mensagem" }), texto, erro, abrir, passo2]);
      } else {
        var assunto = el("input", { type: "text", id: "cob-assunto", maxlength: "160", value: c.assunto, k: "cob-assunto" });
        var texto2 = el("textarea", { id: "cob-corpo", rows: "7", value: c.corpo, k: "cob-corpo" });
        var enviar = botao("Enviar", { "class": "bt cheio", k: "cob-enviar" }, function () { enviarFolha(enviar, erro, "POST", "/api/clientes/" + c.cliente.id + "/email", { assunto: assunto.value, corpo: texto2.value, combinado_id: kid }); });
        junta(corpo, [el("p", { "class": "nota", text: "Para: " + c.email }), campo("Assunto", assunto), campo("Texto", texto2), erro, enviar]);
      }
    }
    desenhar();
    abrirFolha("Cobrar " + c.cliente.nome, [el("p", { "class": "origem" }, [icone("sugestao", 16), el("span", { text: "Mensagem pronta a partir do combinado. Edite à vontade." })]), segs, corpo,
      botao("Chegou: marcar como cumprido", { "class": "bt quieto", k: "cob-chegou" }, function () { fecharFolha(); agir("POST", "/api/combinados/" + kid, { cumprido: true }); })]);
  }, function (e) { avisar(e.message, false); });
}

/* ---------------------------------------------------------------- relógio da demonstração */
function folhaRelogio() {
  var d = (ESTADO.inicio && ESTADO.inicio.desloc) || 0;
  function mudar(n, rot) { fecharFolha(); api("POST", "/api/relogio", { dias: n }).then(function (r) { avisar(r.mensagem, false); return iniciar(); }, function (e) { avisar(e.message, false); }); }
  abrirFolha("Relógio da demonstração", [el("p", { "class": "nota", text: "Hoje é " + ESTADO.inicio.dia_rotulo + ". Avance o relógio para ver o que aparece nos próximos dias, como as cobranças." }),
    el("div", { "class": "opcoes" }, [
      opcao("Avançar um dia", rotuloDia(dataMais(ESTADO.inicio.data, 1)), function () { mudar(d + 1); }, { k: "relogio-mais" }),
      opcao("Avançar três dias", rotuloDia(dataMais(ESTADO.inicio.data, 3)), function () { mudar(d + 3); }, { k: "relogio-tres" }),
      d ? opcao("Voltar ao começo", "", function () { mudar(0); }, { k: "relogio-zero" }) : null
    ])]);
}

/* ---- 08-bem-estar.js ---- */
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

/* ---- 09-proposta.js ---- */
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
