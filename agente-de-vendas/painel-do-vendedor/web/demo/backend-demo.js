/* Backend da demonstração: o mesmo painel de servidor/nucleo.py, em JavaScript, dentro do navegador.
   Registro em memória (com cópia no localStorage, quando o navegador deixa), conectores simulados, mesmas rotas
   e mesmo formato de resposta do servidor Python. Não faz nenhuma requisição de rede. */
(function () {
  "use strict";
  var CHAVE = "vendas-em-dia:demo:v2";
  var F = window.DADOS_FICTICIOS;
  var CAMPOS_POS = ["resumo", "quer", "objecoes", "combinados", "etapa", "tarefa", "email"];
  var TIPOS_CONTATO = { ligacao: 1, whatsapp: 1, email: 1, reuniao: 1, anotacao: 1 }, NAO_E_CONVERSA = { nota: 1, detrator: 1, problema: 1, resp_nao: 1, resp_depois: 1, anotado: 1 };
  /* tarefa 18, etapa 3 (igual ao servidor): no máximo 3 cobranças sem resposta, cada uma pedindo uma novidade */
  var PEDE_ORCAMENTO = /\b(or[cç]amentos?|or[cç]ar|cota[cç](?:ão|ões)|cotar|pre[cç]os?|tabela nova|quanto (?:custa|sai|fica|ficaria))(?![\wÀ-ÿ])/i;  /* igual ao servidor */
  var AVISO_GUARDADO = ". Na ficha, a cópia guardada ficou sem a parte pessoal: o painel não guarda dado sensível";  /* igual ao servidor */
  var AVISO_EMAIL = ". O e-mail saiu inteiro; a cópia guardada no painel ficou sem a parte pessoal";  /* igual ao servidor */
  function pediuOrcamento(m) { return !!m.pede_orcamento || PEDE_ORCAMENTO.test(m.corpo || ""); }  /* igual ao servidor (pediu_orcamento) */
  var AVISO_PESSOAL = ". Uma parte pessoal saiu do texto: o painel não guarda dado sensível. Confira se o que é de negócio ficou";  /* igual ao servidor */
  var LIMITE_COBRANCAS = 3, COBRANCA_NOVA = { 1: ". Cobrança 2 de 3: ofereça outra opção", 2: ". Cobrança 3 de 3: pergunte se é o momento" }, ESPERAR_PROPOSTA = "Proposta: esperar mais o cliente";
  /* ativo há menos de 60 dias, parado há 60 ou mais (igual ao servidor, pedido_recente) */
  function pedidoRecente(data, dia) { var x = diasEntre(data, dia); return x >= 0 && x < REGRAS.dias_parado; }
  function soTentouHoje(l) { return !!l.length && l[l.length - 1].resultado === "sem_resposta" && !l.some(function (a) { return a.resultado === "respondeu"; }); }
  /* um lugar só para dizer se a atividade é um contato com o cliente (igual ao servidor, e_contato) */
  function eContato(a) { return !!TIPOS_CONTATO[a.tipo] && !!a.feito && !NAO_E_CONVERSA[a.resultado] && a.titulo.indexOf("Etapa:") !== 0; }
  var NOME_TIPO = { anotacao: "Anotação", reuniao: "Reunião", ligacao: "Ligação", email: "E-mail", whatsapp: "WhatsApp", tarefa: "Tarefa" };
  var NOME_ORIGEM = { painel: "Você",  /* usuária de teste (25/12): "Painel" não dizia que foi ela */
    gmail: "Gmail", agenda: "Google Agenda", whatsapp: "WhatsApp", bling: "Bling", ia: "Assistente", hubspot: "HubSpot", mao: "Marcado à mão", crm: "Base de clientes" };
  var GRUPOS_CAIXA = [["precisa", "Precisa de resposta"], ["aguardando", "Aguardando cliente"], ["outros", "Outros"]];
  var DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"];
  var MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
  var MESES_L = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];
  var DOC = /(^|[^\d])(\d{3}\.?\d{3}\.?\d{3}-?\d{2}|\d{2}\.?\d{3}\.?\d{3}\/?\d{4}-?\d{2})(?!\d)/;
  var DESC = window.DESCRICOES_CONEXOES;

  /* ------------------------------------------------------------ utilidades (iguais a servidor/util.py) */
  function Erro(m, s, extra) { this.mensagem = m; this.status = s || 400; this.extra = extra || {}; }
  function limpo(t, max, obrig, nome) {
    t = String(t == null ? "" : t).replace(/\r\n/g, "\n").trim();
    if (obrig && !t) throw new Erro("Preencha o " + nome + ".");
    if (t.length > max) throw new Erro("O " + nome + " passou de " + max + " letras.");
    if (DOC.test(t)) throw new Erro("Tire o CPF ou CNPJ do texto. O painel não guarda documento.");
    return t;
  }
  function dataValida(d, obrig) {
    d = String(d || "").trim();
    if (!d) { if (obrig) throw new Erro("Escolha a data."); return ""; }
    if (!/^\d{4}-\d{2}-\d{2}$/.test(d) || isNaN(utc(d))) throw new Erro("Data inválida.");
    var x = new Date(utc(d)); if (x.toISOString().slice(0, 10) !== d) throw new Erro("Data inválida.");
    return d;
  }
  function horaValida(h) { h = String(h || "").trim(); if (!/^([01]\d|2[0-3]):([0-5]\d)$/.test(h)) throw new Erro("Horário inválido."); return h; }
  function minutos(h) { var p = h.split(":"); return parseInt(p[0], 10) * 60 + parseInt(p[1], 10); }
  function utc(d) { return Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10)); }
  function diasEntre(a, b) { return Math.round((utc(b.slice(0, 10)) - utc(a.slice(0, 10))) / 86400000); }
  function maisDias(d, n) { return new Date(utc(d.slice(0, 10)) + n * 86400000).toISOString().slice(0, 10); }
  function ddmm(d) { return d.slice(8, 10) + "/" + d.slice(5, 7); }
  function ddmmaaaa(d) { return d.slice(8, 10) + "/" + d.slice(5, 7) + "/" + d.slice(0, 4); }
  function rotuloDia(d) { var x = new Date(utc(d.slice(0, 10))); return DIAS[(x.getUTCDay() + 6) % 7] + ", " + x.getUTCDate() + " " + MESES[x.getUTCMonth()]; }
  function rotuloData(d, hoje) { if (!d) return ""; var n = diasEntre(hoje, d); return n === 0 ? "Hoje" : n === 1 ? "Amanhã" : n === -1 ? "Ontem" : ddmm(d); }
  function rotuloQuando(q, hoje) { if (!q) return ""; var n = diasEntre(q.slice(0, 10), hoje); if (n === 0 && q.length >= 16) return q.slice(11, 16); if (n === 1) return "Ontem"; return ddmm(q); }
  function rotuloHa(q, hoje) { if (!q) return "Nunca"; var n = diasEntre(q.slice(0, 10), hoje); return n <= 0 ? "Hoje" : n === 1 ? "Ontem" : "Há " + n + " dias"; }
  function plural(n, um, muitos) { return n + " " + (n === 1 ? um : muitos); }
  function dinheiro(v) {
    v = Math.round((+v || 0) * 100); var neg = v < 0; v = Math.abs(v);
    var int = String(Math.floor(v / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, "."), c = v % 100;
    return (neg ? "-" : "") + "R$ " + int + "," + (c < 10 ? "0" : "") + c;
  }
  /* giro por produto: mesma regra de servidor/giro.py (meses sem compra contam como zero; janela de 365 dias;
     meses de histórico do primeiro pedido na janela até hoje, para cima, entre 1 e 12; giro só com 2 pedidos ou mais) */
  function numeroRotulo(n) { return n === Math.floor(n) ? String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ".") : n.toFixed(1).replace(".", ","); }
  /* texto no jeito brasileiro: "1.000" é mil, "1.000,5" e "2,5" com vírgula decimal; "2.5" sem milhar vale 2,5; o resto fica fora */
  function textoBrasileiro(v) {
    var t = String(v).trim();
    if (/^\d{1,3}(\.\d{3})+(,\d+)?$/.test(t)) t = t.replace(/\./g, "").replace(",", ".");
    else if (/^\d+(,\d+)?$/.test(t)) t = t.replace(",", ".");
    else if (!/^\d+(\.\d+)?$/.test(t)) return 0;
    return +t;
  }
  function quantidadeDoItem(it) {  /* igual a giro._quantidade: item antigo, vazio ou estranho vale 0, sem erro */
    var v = (typeof it === "object" && it) ? it.quantidade : null;
    var q = typeof v === "number" ? v : typeof v === "string" ? textoBrasileiro(v) : 0;
    return isFinite(q) && q > 0 ? q : 0;
  }
  function giroPorProduto(pedidos, h) {
    var jan = pedidos.filter(function (p) { var d = diasEntre(p.data, h); return d >= 0 && d <= 365; }).sort(function (a, b) { return cmp(a.data, b.data); });
    if (!jan.length) return [];
    var meses = Math.min(12, Math.max(1, Math.ceil(diasEntre(jan[0].data, h) / 30.4375))), por = {}, ordem = [];
    jan.forEach(function (p) {
      if (!Array.isArray(p.itens)) return;  /* pedido sem a lista de itens: fica fora, sem erro */
      p.itens.forEach(function (it) {
        /* item antigo só com o nome (texto), sem quantidade, vazia ou não numérica: fica fora da conta, sem erro */
        var q = quantidadeDoItem(it);
        if (!q || !it.produto) return;
        var g = por[it.produto];
        if (!g) { g = por[it.produto] = { produto: it.produto, unidade: it.unidade || "", total: 0, pedidos: 0 }; ordem.push(g); }
        g.total += q; g.pedidos += 1; g.ultima_quantidade = q; g.ultima_data = p.data;
      });
    });
    var s = ordem.map(function (g) {
      var m = g.pedidos >= 2 ? Math.floor(g.total / meses + 0.5) : null;
      return { produto: g.produto, unidade: g.unidade, pedidos: g.pedidos, meses: meses, total_12m: g.total, total_rotulo: numeroRotulo(g.total),
        por_mes: m, por_mes_rotulo: m !== null ? numeroRotulo(m) + " por mês" : "", ultima_quantidade: g.ultima_quantidade,
        ultima_rotulo: numeroRotulo(g.ultima_quantidade), ultima_data: g.ultima_data };
    });
    return s.sort(function (a, b) { return -((a.por_mes !== null ? a.por_mes : -1) - (b.por_mes !== null ? b.por_mes : -1)) || cmp(a.produto, b.produto); });
  }
  function semAcento(t) { return String(t || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase(); }
  function copia(o) { return JSON.parse(JSON.stringify(o)); }
  function cmp(a, b) { return a < b ? -1 : a > b ? 1 : 0; }
  function porChaves() { var ks = arguments; return function (x, y) { for (var i = 0; i < ks.length; i++) { var k = ks[i], d = k[0] === "-" ? -cmp(x[k.slice(1)], y[k.slice(1)]) : cmp(x[k], y[k]); if (d) return d; } return 0; }; }

  /* ------------------------------------------------------------ registro em memória, com diário do Desfazer */
  var TABELAS = ["empresas", "contatos", "negocios", "atividades", "associacoes", "pedidos", "conversas", "mensagens", "eventos", "sugestoes", "plano", "transcricoes", "analises", "combinados", "retornos"];
  var PADROES = {
    empresas: { cidade: "", segmento: "", bling_id: "", hubspot_id: "", criado_em: "" },
    contatos: { cargo: "", email: "", telefone: "", cidade: "", roteiro: "lojistas", etapa: "", proximo_passo: "", proximo_data: "", proximo_desde: "", nao_chamar: 0, bling_id: "", hubspot_id: "", criado_em: "" },
    negocios: { valor: 0, etapa_desde: "", criado_em: "", hubspot_id: "" },
    atividades: { titulo: "", corpo: "", quando: "", vence: "", feito: 1, feito_em: "", origem: "painel", resultado: "", hubspot_id: "", gmail_thread_id: "", google_event_id: "", whatsapp_id: "" },
    associacoes: {}, pedidos: { numero: "", situacao: "", itens: "[]" },
    conversas: { gmail_thread_id: "", assunto: "", categoria: "principal", estado: "precisa", ultima_em: "", outro_nome: "", outro_email: "", rascunho: "", rascunho_dia: "", origem: "", proposta_centavos: 0, proposta_validade: "", proposta_texto: "", rascunho_anterior: "", rascunho_mao: "" },
    mensagens: { externo_id: "", de: "", nome: "", quando: "", corpo: "", minha: 0, pede_orcamento: 0 },
    eventos: { google_event_id: "", titulo: "", local: "", registrado: 0, tipo: "", convite: "" },
    sugestoes: { estado: "nova", gravados: "[]" }, plano: {},
    transcricoes: { nome: "", formato: "", origem: "", recebida_em: "", consentimento: "", falas: "[]", palavras: 0, arquivo: "" },
    analises: { codigo: "", pedido_em: "", estado: "analisando" },
    retornos: { vence: "", passo: "", fechado_em: "" },
    combinados: { negocio_id: null, quem: "Nós", tipo: "tarefa", texto: "", data: "", atividade_id: null, agenda_id: null, cumprido: 0, cumprido_em: "", cobrado_em: "", criado_em: "" }
  };
  var S;  // estado inteiro: {t: {tabela: [linhas]}, seq: {tabela: n}, grupos: [], prefs: {}, sim: {...}}
  var GRUPO = null;

  function novoEstado() {
    S = { t: {}, seq: {}, grupos: [], gseq: 0, prefs: {}, desloc: 0, sincronizado_em: "",
      sim: { gmail: copia(F.gmail.conversas), agenda: copia(F.google_agenda.eventos), seqMsg: 0, seqEv: 0, pasta: copia(F.reunioes_entrada || []), processadas: [], pedidos: {} } };
    TABELAS.forEach(function (t) { S.t[t] = []; S.seq[t] = 0; });
    semDiario(function () {
      var r = F.registro;
      r.empresas.forEach(function (e) { inserir("empresas", e); });
      r.contatos.forEach(function (c) { inserir("contatos", c); });
      r.negocios.forEach(function (n) { inserir("negocios", n); });
      r.atividades.forEach(function (a) { inserir("atividades", a); });
      r.associacoes.forEach(function (a) { inserir("associacoes", { a_tipo: a[0], a_id: a[1], b_tipo: a[2], b_id: a[3] }); });
      (r.combinados || []).forEach(function (k) { inserir("combinados", k); });
    });
  }
  function um(t, id) { var l = S.t[t]; for (var i = 0; i < l.length; i++) if (l[i].id === id) return copia(l[i]); return null; }
  function todos(t, filtro, ordem) { var l = S.t[t].filter(filtro || function () { return true; }).map(copia); l.sort(ordem || porChaves("id")); return l; }
  function achar(t, campos) { var l = S.t[t]; for (var i = 0; i < l.length; i++) { var ok = true; for (var k in campos) if (l[i][k] !== campos[k]) { ok = false; break; } if (ok) return copia(l[i]); } return null; }
  function anotar(t, chave, antes) {
    if (GRUPO === null) throw new Error("Gravação fora de um grupo do diário");
    if (GRUPO === -1) return;
    GRUPO.diario.push({ tabela: t, chave: chave, antes: antes });
  }
  function inserir(t, campos) {
    var o = Object.assign({}, PADROES[t], copia(campos));
    if (t === "atividades" && o.feito && !o.feito_em) o.feito_em = o.quando;  /* tarefa 6, etapa 3 (igual ao servidor) */
    if (o.id == null) { var m = 0; S.t[t].forEach(function (x) { if (x.id > m) m = x.id; }); o.id = m + 1; }  /* como o SQLite: maior id + 1 */
    S.t[t].push(o); anotar(t, o.id, null); return o.id;
  }
  function atualizar(t, id, campos) {
    var l = S.t[t], i, o = null;
    for (i = 0; i < l.length; i++) if (l[i].id === id) { o = l[i]; break; }
    if (!o) throw new Error("não existe " + t + " " + id);
    var mudou = false; for (var k in campos) if (o[k] !== campos[k]) mudou = true;
    if (!mudou) return;
    anotar(t, id, copia(o));
    /* tarefa 6, etapa 3: um lugar só grava quando a tarefa foi feita, para todos os caminhos (igual ao servidor) */
    if (t === "atividades" && "feito" in campos && o.feito !== campos.feito && !("feito_em" in campos)) o.feito_em = campos.feito ? agora() : "";
    Object.assign(o, copia(campos));
  }
  function apagar(t, id) {
    var l = S.t[t];
    for (var i = 0; i < l.length; i++) if (l[i].id === id) {
      anotar(t, id, copia(l[i])); l.splice(i, 1);
      /* o próximo contato ganha o mesmo id: a ligação com o cliente não pode sobrar (igual ao servidor) */
      if (t === "atividades") S.t.associacoes.filter(function (a) { return (a.a_tipo === "atividade" && a.a_id === id) || (a.b_tipo === "atividade" && a.b_id === id); })
        .map(function (a) { return a.id; }).forEach(function (x) { apagar("associacoes", x); });
      return;
    }
  }
  function associados(tipo, id, outro) {
    var rows = S.t.associacoes.filter(function (a) { return (a.a_tipo === tipo && a.a_id === id && a.b_tipo === outro) || (a.b_tipo === tipo && a.b_id === id && a.a_tipo === outro); })
      .map(function (a) { return { i: a.a_tipo === tipo && a.a_id === id && a.b_tipo === outro ? a.b_id : a.a_id, id: a.id }; });
    rows.sort(function (x, y) { return x.id - y.id; });
    var vistos = {}, s = [];
    rows.forEach(function (r) { if (!vistos[r.i]) { vistos[r.i] = 1; s.push(r.i); } });
    return s;
  }
  function primeiro(tipo, id, outro) { var x = associados(tipo, id, outro); return x.length ? x[0] : null; }
  function associar(at, ai, bt, bi) { if (ai == null || bi == null) return; if (associados(at, ai, bt).indexOf(bi) >= 0) return; inserir("associacoes", { a_tipo: at, a_id: ai, b_tipo: bt, b_id: bi }); }
  function desassociar(at, ai, bt) {
    S.t.associacoes.filter(function (a) { return (a.a_tipo === at && a.a_id === ai && a.b_tipo === bt) || (a.b_tipo === at && a.b_id === ai && a.a_tipo === bt); })
      .map(function (a) { return a.id; }).forEach(function (id) { apagar("associacoes", id); });
  }
  function grupo(rotulo, fn) {
    if (GRUPO !== null) return fn();
    var antes = JSON.stringify(S);
    GRUPO = { n: ++S.gseq, rotulo: rotulo, diario: [], desfeito: false };
    try { var r = fn(); S.grupos = S.grupos.filter(function (g) { return !g.desfeito; }).concat([GRUPO]).slice(-60); GRUPO = null; guardar(); return r; }
    catch (e) { GRUPO = null; S = JSON.parse(antes); throw e; }
  }
  function semDiario(fn) { var a = GRUPO; GRUPO = -1; try { return fn(); } finally { GRUPO = a; } }
  function compensar(conector, acao, dados) { if (GRUPO && GRUPO !== -1) GRUPO.diario.push({ tabela: "__conector__", dados: { conector: conector, acao: acao, dados: dados } }); }
  function desfazerRegistro() {
    for (var g = S.grupos.length - 1; g >= 0; g--) {
      var gr = S.grupos[g];
      if (gr.desfeito || !gr.diario.length) continue;
      var comp = [];
      for (var i = gr.diario.length - 1; i >= 0; i--) {
        var d = gr.diario[i];
        if (d.tabela === "__conector__") { comp.push(d.dados); continue; }
        var l = S.t[d.tabela];
        for (var j = 0; j < l.length; j++) if (l[j].id === d.chave) { l.splice(j, 1); break; }
        if (d.antes) l.push(copia(d.antes));
      }
      gr.desfeito = true; gr.diario = [];
      guardar();
      return [gr.rotulo, comp];
    }
    return [null, []];
  }
  /* iguais a servidor/registro.py grupo_que_criou e reverter */
  function grupoQueCriou(t, chave, rotulos) {
    for (var g = S.grupos.length - 1; g >= 0; g--) if (!S.grupos[g].desfeito && S.grupos[g].diario.some(function (d) { return d.tabela === t && d.chave === chave && d.antes === null; }))
      return rotulos.indexOf(S.grupos[g].rotulo) >= 0 ? S.grupos[g].n : null;
    return null;
  }
  function reverter(n) {
    var ficaram = {}, g = S.grupos.filter(function (x) { return x.n === n; })[0], linhas = {}, ordem = [];
    function valor(x) { return x ? JSON.parse(x.valor) : {}; }
    function igual(a, b) { return JSON.stringify(a) === JSON.stringify(b); }
    g.diario.forEach(function (d) { var k = d.tabela + ":" + d.chave; if (d.tabela !== "__conector__" && !linhas[k]) { linhas[k] = d; ordem.push(d); } });
    var depoisDe = [];
    S.grupos.forEach(function (x) { if (x.n > n && !x.desfeito) depoisDe = depoisDe.concat(x.diario); });
    /* a linha que saiu depois pode ter dado o id a outra: essa não é deste grupo (igual ao servidor) */
    ordem.filter(function (d) { return !depoisDe.some(function (y) { return y.tabela === d.tabela && y.chave === d.chave && y.antes === null; }); }).map(function (d) {
      var prox = depoisDe.filter(function (y) { return y.tabela === d.tabela && y.chave === d.chave; })[0];
      return [d.tabela, d.chave, copia(d.antes), prox ? copia(prox.antes) : um(d.tabela, d.chave)];
    }).map(function (m, i) { return [m, m[2] === null && m[0] !== "plano" ? 1 : 0, i]; }).sort(function (a, b) { return a[1] - b[1] || a[2] - b[2]; }).map(function (x) { return x[0]; }).forEach(function (m) {
      var t = m[0], antes = m[2], depois = m[3], ag = um(t, m[1]);
      if (t === "plano") {
        var base = antes || depois, va = valor(antes), vd = valor(depois), vh = valor(ag);
        Object.keys(Object.assign({}, va, vd)).forEach(function (k) { if (!igual(va[k], vd[k]) && igual(vh[k], vd[k])) { delete vh[k]; if (k in va) vh[k] = va[k]; } });
        definirPlano(base.data, base.chave, vh);
      } else if (antes === null) { if (!(t === "retornos" && ag && ficaram["contatos" + ag.contato_id])) apagar(t, m[1]); }
      else if (ag) {
        var campos = Object.keys(antes).filter(function (k) { return antes[k] !== depois[k]; }), volta = {};
        campos.forEach(function (k) { volta[k] = antes[k]; });
        if (campos.every(function (k) { return ag[k] === depois[k]; })) atualizar(t, m[1], volta); else ficaram[t + m[1]] = antes;
      }
    });
    return ficaram;
  }
  function pref(k, p) { return S.prefs[k] != null ? S.prefs[k] : p; }
  function plano(data, chave, p) { var r = achar("plano", { data: data, chave: chave }); return r ? JSON.parse(r.valor) : p; }
  function definirPlano(data, chave, valor) {
    var r = achar("plano", { data: data, chave: chave }), v = JSON.stringify(valor);
    if (r) atualizar("plano", r.id, { valor: v }); else inserir("plano", { data: data, chave: chave, valor: v });
  }

  /* armazenamento: cópia no localStorage, protegida para quando o navegador não deixa */
  var ARM = (function () { try { var a = window.localStorage, t = "__teste__"; a.setItem(t, "1"); a.removeItem(t); return a; } catch (e) { return null; } })();
  function guardar() { if (!ARM) return; try { ARM.setItem(CHAVE, JSON.stringify(S)); } catch (e) {} }
  /* estado guardado por uma versão antiga, sem alguma tabela nova, recomeça do zero em vez de quebrar (erro visto pelo Vini em 21/12) */
  function carregar() {
    if (ARM) { try { var x = JSON.parse(ARM.getItem(CHAVE) || "null"); if (x && x.t && x.sim && x.t.contatos && x.t.contatos.length && TABELAS.every(function (t) { return Array.isArray(x.t[t]); })) { S = x; return true; } } catch (e) {} }
    return false;
  }

  /* ------------------------------------------------------------ conectores simulados (iguais aos de conectores/) */
  var EU = F.vendedor_email;
  var CON = {
    pedidos: { estado: "simulado", sistema: "Bling", listar_pedidos: function (desde) { return copia(F.bling.pedidos.filter(function (p) { return p.data >= desde; })); } },
    email: { estado: "simulado", sistema: "Gmail",
      listar_conversas: function (desde) { return copia(S.sim.gmail.filter(function (c) { return c.mensagens.length && c.mensagens[c.mensagens.length - 1].quando >= desde; })); },
      enviar: function (tid, para, assunto, corpo, quando) {
        var mid = "sim-msg-" + (++S.sim.seqMsg), c = null;
        S.sim.gmail.forEach(function (x) { if (x.thread_id === tid) c = x; });
        if (!c) { tid = tid || "sim-th-" + (++S.sim.seqMsg); c = { thread_id: tid, assunto: assunto, categoria: "principal", mensagens: [] }; S.sim.gmail.push(c); }
        c.mensagens.push({ id: mid, de: EU, nome: "", para: para, quando: quando, corpo: corpo });
        return { id: mid, thread_id: tid };
      },
      desfazer_envio: function (o) { S.sim.gmail.forEach(function (c) { c.mensagens = c.mensagens.filter(function (m) { return m.id !== o.mensagem_id; }); }); } },
    agenda: { estado: "simulado", sistema: "Google Agenda",
      listar_eventos: function (ini, fim) { return copia(S.sim.agenda.filter(function (e) { return e.inicio < fim && e.fim > ini; })); },
      criar_evento: function (ev) { var id = "sim-ev-" + (++S.sim.seqEv); S.sim.agenda.push(Object.assign(copia(ev), { event_id: id })); return id; },
      mudar_evento: function (id, campos) { S.sim.agenda.forEach(function (e) { if (e.event_id === id) Object.assign(e, campos); }); },
      apagar_evento: function (o) { S.sim.agenda = S.sim.agenda.filter(function (e) { return e.event_id !== o.event_id; }); } },
    mensageria: { estado: "simulado", sistema: "WhatsApp Business",
      preparar: function (tel, texto) { return { acao: "abrir_conversa", telefone: tel, texto: texto, simulado: true, endereco: "https://wa.me/55" + String(tel || "").replace(/\D/g, "") + "?text=" + encodeURIComponent(texto || "").replace(/[!'()*]/g, function (c) { return "%" + c.charCodeAt(0).toString(16).toUpperCase(); }) }; } },
    crm_externo: { estado: "simulado", sistema: "HubSpot" },
    /* as pastas de reunião do computador, simuladas: entrada (transcrições novas, privado/reunioes-entrada) e processadas */
    reunioes: { estado: "local", sistema: "Pasta de reuniões",
      listar: function () { return S.sim.pasta.map(function (a) { return { nome: a.nome, tamanho: bytesUtf8(a.conteudo) }; }).sort(porChaves("nome")); },
      ler: function (nome) { var a = S.sim.pasta.filter(function (x) { return x.nome === nome; })[0]; if (!a) throw new Erro("Arquivo não encontrado na pasta.", 404); return new TextEncoder().encode(a.conteudo); },
      /* com conteudo, fica guardada só a versão filtrada (sem frase sensível), igual a servidor/reunioes.py */
      arquivar: function (nome, codigo, conteudo, novoNome) { var a = S.sim.pasta.filter(function (x) { return x.nome === nome; })[0]; S.sim.pasta = S.sim.pasta.filter(function (x) { return x !== a; }); var arq = codigo + "-" + (novoNome || nome); S.sim.processadas.push({ nome: arq, conteudo: conteudo == null ? a.conteudo : conteudo }); return arq; },
      devolver: function (o) { var a = S.sim.processadas.filter(function (x) { return x.nome === o.arquivo; })[0]; if (!a) return; S.sim.processadas = S.sim.processadas.filter(function (x) { return x !== a; }); S.sim.pasta.push({ nome: o.nome, conteudo: a.conteudo }); },
      apagar: function (arq) { S.sim.processadas = S.sim.processadas.filter(function (x) { return x.nome !== arq; }); } }
  };
  /* sugestões simuladas: a análise de reunião chega alguns segundos depois do pedido (window.ATRASO_ANALISE, em segundos) */
  /* pela reunião da agenda (google_event_id) ou, na conversa registrada fora da agenda, pelo nome do arquivo (igual a sugestoes/simulado.py) */
  var ANALISES = {}; (F.analises || []).forEach(function (s) { ANALISES[s.alvo.google_event_id ? "evento:" + s.alvo.google_event_id : "arquivo:" + (s.alvo.arquivo || "")] = s; });
  var SUG = { estado: "simulado", listar: function () { return copia(F.sugestoes); },
    pedir_analise: function (pedido) { S.sim.pedidos[pedido.codigo] = { pedido: copia(pedido), t0: Date.now() }; },
    cancelar_pedido: function (o) { delete S.sim.pedidos[o.codigo]; },
    respostas: function () {
      var atraso = (window.ATRASO_ANALISE == null ? 3 : window.ATRASO_ANALISE) * 1000, saida = [];
      Object.keys(S.sim.pedidos).forEach(function (codigo) {
        var x = S.sim.pedidos[codigo]; if (Date.now() - x.t0 < atraso) return;
        var gid = x.pedido.reuniao.google_event_id, arq = (x.pedido.transcricao || {}).arquivo, s;
        var base = (gid && ANALISES["evento:" + gid]) || (arq && ANALISES["arquivo:" + arq]);
        if (base) s = copia(base);
        else { var neg = x.pedido.reuniao.negocio || {}; s = { tipo: "pos_reuniao", alvo: { tipo: "evento", google_event_id: x.pedido.reuniao.google_event_id }, origem: "Assistente (simulado)", fontes: ["Transcrição da reunião"],
          conteudo: { resumo: "No simulado, só as reuniões de exemplo têm análise. Escreva aqui o resumo.", quer: "", objecoes: "", combinados: [], etapa: neg.etapa || "", tarefa: { titulo: "", data: "" }, email: { assunto: "", corpo: "" } } }; }
        s.criado_em = x.pedido.pedido_em; s.pedido = codigo; saida.push(s);
      });
      return saida;
    } };

  /* ------------------------------------------------------------ relógio: fixo no dia fictício, andando desde que a página abriu */
  var BASE = new Date(F.relogio + ":00Z").getTime(), INICIO = Date.now();
  function agora() { return new Date(BASE + (S && S.desloc ? S.desloc * 86400000 : 0) + Math.floor((Date.now() - INICIO) / 60000) * 60000).toISOString().slice(0, 16); }
  function hoje() { return agora().slice(0, 10); }
  var REGRAS = F.regras, FUNIS = F.funis;
  /* tarefa 10, etapa 5: o horário que ela configurou em Bem-estar; sem configuração, o dos dados fictícios (igual ao servidor) */
  function jornada() { return S.prefs.jornada || F.jornada; }

  /* ------------------------------------------------------------ básicos */
  function contato(cid) { var c = um("contatos", cid); if (!c) throw new Erro("Cliente não encontrado.", 404); return c; }
  function empresaDe(cid) { var e = primeiro("contato", cid, "empresa"); return e ? um("empresas", e) : null; }
  function nomeCliente(c) { var e = empresaDe(c.id); return e ? e.nome : c.nome; }
  function resumoCliente(cid) { if (!cid) return null; var c = um("contatos", cid); return c ? { id: c.id, nome: nomeCliente(c), pessoa: c.nome } : null; }
  function pedidosDe(cid) { return associados("contato", cid, "pedido").map(function (i) { return um("pedidos", i); }).filter(Boolean).sort(porChaves("data")); }
  function ultimoPedido(cid) { var p = pedidosDe(cid); return p.length ? p[p.length - 1] : null; }
  function cobrarPropostaEm(cid, n, dia) {  /* igual a _cobrar_proposta_em: a regra da cobrança num lugar só */
    var dias = diasEntre(n.etapa_desde, dia), val = validadeEnviada(cid), vence = val ? diasEntre(dia, val) : null, cob = cobrancasDaProposta(cid, n.etapa_desde, dia);
    var vencida = vence !== null && vence < 0, perto = vence !== null && vence <= 2 && dias >= 1 && (vencida || cob.ultima < maisDias(val, -2));
    if (diasEntre(cob.ultima || n.etapa_desde, dia) < REGRAS.dias_proposta_aberta && !perto) return null;
    return { val: val, vence: vence, cob: cob, vencida: vencida, perto: perto };
  }
  function esperaDaProposta(c) {  /* igual a _espera_da_proposta (sobra de 19/12) */
    if (naoChamarDe(c) || c.etapa === "Encerrado") return null;
    var h = hoje();
    var n0 = propostaACobrar(c.id), ns = n0 ? [n0] : [];
    for (var i = 0; i < ns.length; i++) {
      if (respondeuDesde(c.id, desdeDaProposta(c.id, ns[i]))) continue;
      var dia = "", k0 = cobrancasDaProposta(c.id, ns[i].etapa_desde, maisDias(h, 1)).ultima === h ? 1 : 0;  /* igual ao servidor */
      var cobrar = null;
      for (var k = k0; k <= 60 && !dia; k++) { cobrar = cobrarPropostaEm(c.id, ns[i], maisDias(h, k)); if (cobrar) dia = maisDias(h, k); }
      var acao = !cobrar ? "" : cobrar.vencida ? "rever" : cobrar.cob.feitas >= LIMITE_COBRANCAS ? "decidir" : "cobrar";  /* igual ao servidor */
      return { cobrar_em: dia, cobrar_rotulo: rotuloData(dia, h), acao: acao };
    }
    return null;
  }
  function propostaACobrar(cid) {  /* igual a _proposta_a_cobrar (sobra do revisor, 20/12): com duas, a mais nova */
    var ns = associados("contato", cid, "negocio").map(function (i) { return um("negocios", i); })
      .filter(function (n) { return n && (n.etapa === "Proposta enviada" || n.etapa === "Oferta enviada"); })
      .sort(function (a, b) { return cmp(a.etapa_desde, b.etapa_desde) || (a.id - b.id); });
    return ns.length ? ns[ns.length - 1] : null;
  }
  function cobradaHoje(a, h) {  /* igual a _cobrada_hoje (revisor, 22/12): a linha em Feito diz qual cobrança foi */
    var n = um("negocios", a.negocio_id);
    if (!n || (n.etapa !== "Proposta enviada" && n.etapa !== "Oferta enviada") || !contatadoHoje(a.contato_id)) return "";
    var f = cobrancasDaProposta(a.contato_id, n.etapa_desde, maisDias(h, 1)).feitas;
    return f > 0 && f <= LIMITE_COBRANCAS ? "Cobrada hoje: cobrança " + f + " de " + LIMITE_COBRANCAS : "";
  }
  function cobrancasDaProposta(cid, desde, h) {  /* igual a _cobrancas_da_proposta */
    var r = { feitas: 0, ultima: "" }, dias = {};
    atividadesDe(cid).forEach(function (a) {
      var dia = a.quando.slice(0, 10);
      if (!(desde < dia && dia < h)) return;
      if (eContato(a) && a.resultado !== "pesquisa") { if (!dias[dia]) r.feitas += 1; dias[dia] = 1; r.ultima = dia; }  /* uma cobrança por dia; o pedido da nota não é cobrança (igual ao servidor) */
      else if (a.titulo === ESPERAR_PROPOSTA) r.ultima = dia;
    });
    return r;
  }
  function validadeEnviada(cid) {  /* igual a _validade_enviada */
    var melhor = "", val = "";
    associados("contato", cid, "conversa").forEach(function (i) {
      var cv = um("conversas", i); if (!cv || cv.origem !== "proposta") return;
      var ms = todos("mensagens", function (m) { return m.conversa_id === cv.id && m.minha; }, porChaves("quando", "id"));
      if (ms.length && ms[ms.length - 1].quando > melhor) { melhor = ms[ms.length - 1].quando; val = cv.proposta_validade; }
    });
    return val;
  }
  function respondeuDesde(cid, desde) { return !!respondeuEm(cid, desde); }  /* igual a respondeu_desde */
  function respondeuEm(cid, desde) { return primeiraResposta(cid, desde)[0]; }  /* igual a respondeu_em */
  function primeiraResposta(cid, desde) {  /* igual a primeira_resposta: [quando, conversa_id ou null] */
    var dia = desde.length <= 10, vezes = [];
    atividadesDe(cid).forEach(function (a) { if (a.resultado === "respondeu" && (dia ? String(a.quando).slice(0, 10) : String(a.quando)) >= desde) vezes.push([String(a.quando), 1, null]); });
    associados("contato", cid, "conversa").forEach(function (i) {
      todos("mensagens", function (m) { return m.conversa_id === i && !m.minha && (dia ? String(m.quando).slice(0, 10) >= desde : String(m.quando) > desde); })
        .forEach(function (m) { vezes.push([String(m.quando), 0, i]); });
    });
    if (!vezes.length) return ["", null];
    vezes.sort(function (a, b) { return a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1] - b[1] || (a[2] || 0) - (b[2] || 0); });
    return [vezes[0][0], vezes[0][2]];
  }
  function rotuloResposta(q, hoje) {  /* igual a rotulo_resposta */
    var n = diasEntre(q.slice(0, 10), hoje), hora = q.length >= 16 ? ",\u00a0" + q.slice(11, 16) : "";
    return n <= 1 ? (n === 0 ? "hoje" : "ontem") + hora : "em\u00a0" + ddmm(q);
  }
  function enviadaEm(cid) {  /* igual a _enviada_em */
    var t = "";
    associados("contato", cid, "conversa").forEach(function (i) {
      var cv = um("conversas", i); if (!cv || cv.origem !== "proposta") return;
      var ms = todos("mensagens", function (m) { return m.conversa_id === cv.id && m.minha; }, porChaves("quando", "id"));
      if (ms.length && ms[0].quando > t) t = ms[0].quando;  /* revisor (21/12): o envio é a primeira mensagem dela, não a última */
    });
    return t;
  }
  function desdeDaProposta(cid, n) { var t = enviadaEm(cid); return t && t.slice(0, 10) === n.etapa_desde ? t : n.etapa_desde; }  /* igual a _desde_da_proposta */
  function atividadesDe(cid) { return associados("contato", cid, "atividade").map(function (i) { return um("atividades", i); }).filter(Boolean).sort(porChaves("quando", "id")); }
  function ultimoContato(cid) { var a = atividadesDe(cid); for (var i = a.length - 1; i >= 0; i--) if (eContato(a[i])) return a[i].quando; return ""; }
  function contatoPorEmail(email) { email = String(email || "").trim().toLowerCase(); if (!email) return null; var l = todos("contatos"); for (var i = 0; i < l.length; i++) if (l[i].email.toLowerCase() === email) return l[i]; return null; }
  function associarAtividade(aid, cid, neg) {
    if (cid) { associar("atividade", aid, "contato", cid); var e = empresaDe(cid); if (e) associar("atividade", aid, "empresa", e.id); }
    if (neg) associar("atividade", aid, "negocio", neg);
  }
  function novaAtividade(tipo, titulo, corpo, cid, neg, o) {
    o = o || {};
    var aid = inserir("atividades", Object.assign({ tipo: tipo, titulo: titulo, corpo: corpo || "", quando: agora(), vence: o.vence || "", feito: o.feito == null ? 1 : o.feito, origem: o.origem || "painel", resultado: o.resultado || "" }, o.externos || {}));
    associarAtividade(aid, cid, neg); return aid;
  }
  function negocioDoContato(cid) { return propostaACobrar(cid) || negocioAberto(cid); }  /* igual a negocio_do_contato */
  function negocioAberto(cid) { var ids = associados("contato", cid, "negocio"); for (var i = 0; i < ids.length; i++) { var n = um("negocios", ids[i]); if (n && n.etapa !== "Encerrado") return n; } return null; }
  function sufixo(tipo) { return CON[tipo].estado === "simulado" ? " (simulação)" : ""; }

  /* ------------------------------------------------------------ sincronização */
  /* 10/12 14h: hora da última vez que cada conexão respondeu (cada uma a sua), igual a servidor/nucleo.py */
  function lido(chave) { if (!S.lidos) S.lidos = {}; S.lidos[chave] = agora(); }
  function sincronizar() {
    var h = hoje();
    semDiario(function () {
      CON.pedidos.listar_pedidos(maisDias(h, -400)).forEach(function (p) {
        var c = p.cliente_bling_id ? achar("contatos", { bling_id: p.cliente_bling_id }) : null;
        var at = achar("pedidos", { bling_id: p.bling_id });
        var campos = { bling_id: p.bling_id, numero: p.numero || "", data: p.data, valor: p.valor, situacao: p.situacao || "", itens: JSON.stringify(p.itens || []) };
        var pid; if (at) { atualizar("pedidos", at.id, campos); pid = at.id; } else pid = inserir("pedidos", campos);
        if (c) associar("pedido", pid, "contato", c.id);
      });
      lido("pedidos");
      CON.email.listar_conversas(maisDias(h, -60)).forEach(sincConversa); limparRegistrosDeEmail(); lido("email");
      CON.agenda.listar_eventos(maisDias(h, -14) + "T00:00", maisDias(h, 28) + "T00:00").forEach(sincEvento); lido("agenda");
      SUG.listar().forEach(guardarSugestao); lido("sugestoes");
    });
    S.sincronizado_em = agora();
    guardar();
  }
  /* iguais a servidor/util.py enderecos, endereco e hora_de_brasilia (Brasília é sempre 3 horas a menos: sem horário de verão desde 2019) */
  function enderecos(t) {
    t = String(t || "").toLowerCase();
    var entre = (t.match(/<[^<>\s]+@[^<>\s]+>/g) || []).map(function (x) { return x.slice(1, -1); });
    return entre.concat(t.replace(/"[^"]*"|<[^<>]*>/g, " ").match(/[^\s<>,;"()]+@[^\s<>,;"()]+/g) || []);
  }
  function endereco(t) { return enderecos(t)[0] || ""; }
  function horaDeBrasilia(q) {
    q = String(q || "").trim();
    if (/^\d{4}/.test(q) && !/(Z|[+-]\d{2}:?\d{2})$/.test(q.slice(10))) return isNaN(new Date(q)) ? "" : q.slice(0, 16);
    var d = new Date(q).getTime();
    return isNaN(d) ? "" : new Date(d - 3 * 3600000).toISOString().slice(0, 16);
  }
  function destino(para) {  /* igual a servidor/nucleo.py _destino */
    var l = enderecos(para).filter(function (e) { return e !== EU; });
    return l.filter(function (e) { var c = contatoPorEmail(e); return c && naoChamarDe(c); })[0] || l[0] || "";
  }
  /* igual ao servidor (_limpar_registros_de_email): o registro na ficha guardado inteiro antes da etapa 4 perde a parte pessoal */
  function limparRegistrosDeEmail() {
    todos("atividades", function (a) { return a.origem === "gmail" && a.corpo; }).forEach(function (a) {
      var l = SENSIVEL.texto(a.corpo); if (l[1]) atualizar("atividades", a.id, { corpo: l[0] });
    });
  }
  function sincConversa(t) {
    var conv = achar("conversas", { gmail_thread_id: t.thread_id }), msgs = t.mensagens.map(function (m) { return Object.assign({}, m, { de: endereco(m.de), quando: horaDeBrasilia(m.quando) || agora() }); });
    var outro = null; msgs.forEach(function (m) { if (!outro && m.de !== EU) outro = m; });
    var outroEmail = outro ? outro.de : destino(msgs.length ? msgs[0].para : "");
    if (!conv) {
      var id = inserir("conversas", { gmail_thread_id: t.thread_id, assunto: SENSIVEL.tirarDocumentos(t.assunto)[0], categoria: t.categoria || "principal", estado: "", outro_nome: outro ? outro.nome || "" : "", outro_email: outroEmail });
      conv = um("conversas", id);
      var c = contatoPorEmail(outroEmail); if (c) associar("conversa", id, "contato", c.id);
    }
    var novas = 0;
    msgs.forEach(function (m) {  /* tarefa 19, igual ao servidor: a cópia sem a parte pessoal; o orçamento visto no texto inteiro */
      var copia = { corpo: SENSIVEL.texto(m.corpo)[0], pede_orcamento: PEDE_ORCAMENTO.test(m.corpo || "") ? 1 : 0 };
      var ja = achar("mensagens", { externo_id: m.id });
      if (ja) { if (ja.corpo !== copia.corpo && SENSIVEL.tem(ja.corpo)) atualizar("mensagens", ja.id, copia); return; }
      novas++;
      inserir("mensagens", Object.assign(copia, { conversa_id: conv.id, externo_id: m.id, de: m.de, nome: m.nome || "", quando: m.quando, minha: m.de === EU ? 1 : 0 }));
    });
    if (novas) {
      var ult = msgs[msgs.length - 1];
      var estado = conv.categoria !== "principal" ? "outros" : (ult.de === EU ? "aguardando" : "precisa");
      atualizar("conversas", conv.id, { estado: estado, ultima_em: ult.quando });
    }
  }
  function copiaDoEvento(titulo, local) {  /* igual a copia_do_evento (tarefa 19, etapa 5) */
    var t = SENSIVEL.texto(titulo), l = SENSIVEL.texto(local);
    return [t[1] && t[0] === SENSIVEL.MARCA ? "Compromisso pessoal" : t[0], l[1] && l[0] === SENSIVEL.MARCA ? "" : l[0]];
  }
  function sincEvento(e) {
    var ev = achar("eventos", { google_event_id: e.event_id });
    var cp = copiaDoEvento(e.titulo, e.local || "");
    var campos = { google_event_id: e.event_id, titulo: cp[0], inicio: e.inicio, fim: e.fim, local: cp[1] };
    if (ev) { atualizar("eventos", ev.id, campos); return; }
    var id = inserir("eventos", campos);
    var ps = e.participantes || [];
    for (var i = 0; i < ps.length; i++) {
      var c = contatoPorEmail(ps[i]);
      if (c) { associar("evento", id, "contato", c.id); var n = negocioAberto(c.id); if (n) associar("evento", id, "negocio", n.id); break; }
    }
  }
  function guardarSugestao(s) {
    var a = s.alvo, ta = a.tipo || "", aid = null, x;
    if (ta === "evento") { x = achar("eventos", { google_event_id: a.google_event_id || "" }); aid = x ? x.id : null; }
    else if (ta === "conversa") { x = achar("conversas", { gmail_thread_id: a.gmail_thread_id || "" }); aid = x ? x.id : null; }
    else if (ta === "contato") { x = contatoPorEmail(a.email || ""); aid = x ? x.id : null; }
    else if (ta === "dia") aid = parseInt(String(a.data || "0").replace(/-/g, ""), 10) || 0;
    if (aid == null) return;
    var chave = s.tipo + ":" + ta + ":" + aid;
    if (achar("sugestoes", { chave: chave })) return;
    inserir("sugestoes", { chave: chave, tipo: s.tipo, alvo_tipo: ta, alvo_id: aid, origem: s.origem || "Assistente", fontes: JSON.stringify(s.fontes || []), criado_em: s.criado_em || "", conteudo: JSON.stringify(s.conteudo), estado: "nova", gravados: "[]" });
  }
  function sugestao(tipo, ta, aid) {
    var s = achar("sugestoes", { chave: tipo + ":" + ta + ":" + aid });
    if (!s) return null;
    return { id: s.id, estado: s.estado, origem: s.origem, fontes: JSON.parse(s.fontes), criado_em: s.criado_em, hora: s.criado_em.slice(11, 16), conteudo: JSON.parse(s.conteudo), gravados: JSON.parse(s.gravados) };
  }

  /* ------------------------------------------------------------ Hoje */
  function eventoCliente(ev) { return primeiro("evento", ev.id, "contato"); }
  function eventosDoDia(d) { return todos("eventos", function (e) { return e.inicio.slice(0, 10) === d; }, porChaves("inicio", "id")); }
  function eventosHojeCom(cid, d) { return eventosDoDia(d).filter(function (e) { return associados("evento", e.id, "contato").indexOf(cid) >= 0; }); }
  function planoHoje() {
    var h = hoje(), ag = agora(), ini = minutos(jornada().inicio), fim = minutos(jornada().fim), blocos = [], usados = {}, avisos = [];
    var marcados = plano(h, "estados", {});
    function item(id, titulo, motivo, prio, dur, acao, selo, msg) { return { id: id, titulo: titulo, motivo: motivo, prioridade: prio, duracao: dur, acao: acao, selo: selo || "", mensagem: !!msg, estado: "pendente" }; }
    function bloco(id, cat, titulo, pede, itens, tipo, fim_, unico) { if (itens.length) blocos.push({ id: id, tipo: tipo || "sugestao", categoria: cat, titulo: titulo, pede: pede, fim: fim_ == null ? null : fim_, unico: !!unico, itens: itens }); }
    eventosDoDia(h).forEach(function (ev) {
      var cid = eventoCliente(ev), a = minutos(ev.inicio.slice(11, 16)), b = minutos(ev.fim.slice(11, 16)), cli = resumoCliente(cid);
      var motivo = ((cli ? cli.pessoa + ", " : "") + (ev.local || "")).trim().replace(/^[, ]+|[, ]+$/g, "");
      bloco("ev-" + ev.id, cid ? "reuniao" : "interno", ev.titulo, a, [item("ev-" + ev.id, ev.titulo, motivo, "hoje", b - a, { tipo: "evento", evento_id: ev.id, contato_id: cid })], "fixo", b, true);
      if (cid && ev.fim <= ag)
        bloco("pos-" + ev.id, "pos_reuniao", "Registrar reunião", b, [item("pos-" + ev.id, "Registrar reunião", cli.nome, "hoje", 10, { tipo: "pos", evento_id: ev.id, contato_id: cid })], null, null, true);
      else if (cid && ev.inicio > ag)
        bloco("prep-" + ev.id, "preparar_reuniao", "Preparar reunião das " + ev.inicio.slice(11, 16), a - 30, [item("prep-" + ev.id, "Preparar reunião das " + ev.inicio.slice(11, 16), cli.nome, "hoje", 15, { tipo: "preparar", evento_id: ev.id, contato_id: cid })], null, null, true);
    });
    todos("eventos", function (e) { return !e.registrado && e.fim < h + "T00:00" && e.tipo !== "bloco"; }, porChaves("inicio", "id")).forEach(function (ev) {
      var cid = eventoCliente(ev);
      if (cid && diasEntre(ev.inicio, h) <= 7) {
        var cli = resumoCliente(cid);
        bloco("pos-" + ev.id, "pos_reuniao", "Registrar reunião", ini, [item("pos-" + ev.id, "Registrar reunião", cli.nome + ", " + dm(ev.inicio), "hoje", 10, { tipo: "pos", evento_id: ev.id, contato_id: cid })], null, null, true);
      }
    });
    /* o motivo do problema de quem pediu para não ser chamado, com o ponto antes do aviso (igual ao servidor, sem_contato) */
    function semContato(t) { t = t.replace(/\s+$/, ""); return t + (!t || /[.!?]$/.test(t) ? "" : ".") + " Pediu para não ser chamado: resolver sem contato."; }
    /* tarefa 11, etapa 1: problema aberto vira item, com prazo de 2 dias úteis (igual ao servidor) */
    var its = [];
    todos("atividades", function (a) { return (a.resultado === "problema" || a.resultado === "detrator") && (!a.feito || marcados["p-" + a.id]); }, porChaves("quando", "id")).forEach(function (a) {
      var cid = primeiro("atividade", a.id, "contato");
      if (a.resultado === "detrator" && cid && naoChamarDe(um("contatos", cid))) return; /* nunca Ligar para quem pediu (igual ao servidor) */
      var cli = resumoCliente(cid);
      var prazo = situacaoPrazo(a);
      var nomeCli = cli ? cli.nome : "cliente"; /* etapa 2: nota de 0 a 6 é ligar para o cliente (igual ao servidor) */
      its.push(item("p-" + a.id, a.resultado === "detrator" ? "Ligar para " + nomeCli + ": " + a.titulo.toLowerCase() : "Resolver o problema de " + nomeCli, cid && naoChamarDe(um("contatos", cid)) ? semContato(a.corpo || a.titulo) : (a.corpo || a.titulo), prazo.urgente ? "urgente" : "hoje", 15,
        { tipo: "problema", atividade_id: a.id, contato_id: cid },
        prazo.prazo_rotulo, a.resultado === "problema" && !!cid && !naoChamarDe(um("contatos", cid))));  /* igual ao servidor: a mensagem pronta do problema */
    });
    bloco("b-problemas", "problema", "Problemas abertos", ini, its);
    its = []; var deComb = tarefasDeCombinado(), esperaMao = [];
    todos("atividades", function (t) { return t.tipo === "tarefa" && t.vence !== "" && t.vence <= h && (!t.feito || marcados["t-" + t.id]); }, porChaves("vence", "id")).forEach(function (t) {
      var cid = primeiro("atividade", t.id, "contato"), atraso = diasEntre(t.vence, h), cli = resumoCliente(cid), k = deComb[t.id];
      var evk = k && k.evento_id ? um("eventos", k.evento_id) : (t.google_event_id ? achar("eventos", { google_event_id: t.google_event_id }) : null);
      its.push(item("t-" + t.id, t.titulo, evk ? origemReuniao(evk) : (cli ? cli.nome : "Tarefa"), atraso > 0 ? "urgente" : "hoje", 10, { tipo: "tarefa", atividade_id: t.id, contato_id: cid }, atraso > 0 ? plural(atraso, "dia de atraso", "dias de atraso") : ""));
      if (t.origem === "mao" && t.resultado === "espera") {
        if (atraso <= 0 && !t.feito) its[its.length - 1].selo = ESPERA.esperaAproximada(t.quando, agora()).rotulo; /* tarefa 10, etapa 7 */
        esperaMao.push([t.quando, its.pop()]); /* fica na fila de quem espera resposta, também feito ou atrasado (igual ao servidor) */
      }
    });
    bloco("b-tarefas", "tarefa", "Tarefas", ini, its);
    its = [];
    todos("combinados", function (k) { return k.quem === "Cliente" && !k.cumprido && k.data !== "" && k.data < h; }, porChaves("data", "id")).forEach(function (k) {
      var c = k.contato_id ? um("contatos", k.contato_id) : null; if (!c || naoChamarDe(c)) return;
      var evk = k.evento_id ? um("eventos", k.evento_id) : null, atraso = diasEntre(k.data, h);
      its.push(item("k-" + k.id, "Cobrar " + nomeCliente(c) + ": " + k.texto.charAt(0).toLowerCase() + k.texto.slice(1), "Era até " + dm(k.data) + ". " + (evk ? origemReuniao(evk) : ""), "hoje", 5,
        { tipo: "cobranca", combinado_id: k.id, contato_id: c.id }, plural(atraso, "dia de atraso", "dias de atraso"), true));
      usados[c.id] = 1;
    });
    bloco("b-cobrar", "cobranca", "Cobrar clientes", ini + 15, its);
    // próximo passo de cada cliente: o do registro, ou o da base de clientes quando o registro não tem
    var contatos = todos("contatos", function (c) { return !naoChamarDe(c) && c.etapa !== "Encerrado"; }).map(function (c) {
      var x = Object.assign({}, c), pr = proximoDoCliente(c); x.proximo_passo = pr[0]; x.proximo_data = pr[1]; return x;
    }).sort(porChaves("proximo_data", "id"));
    var livres = {}; contatos.forEach(function (c) { livres[c.id] = c; }); /* nem quem pediu para não ser chamado, nem encerrado */
    its = []; var emailAtrasado = [], desdeDe = {};
    todos("conversas", function (c) { return c.estado === "precisa" || (c.estado === "aguardando" && c.ultima_em.slice(0, 10) === h); }, porChaves("-ultima_em", "id")).forEach(function (cv) {
      var cid = primeiro("conversa", cv.id, "contato"), cli = resumoCliente(cid), c = livres[cid]; /* de quem não pode ser chamado, só o e-mail, sem o retorno (igual ao servidor) */
      var pr = c ? [c.proximo_passo, c.proximo_data] : ["", ""], pdata = pr[1];
      var atraso = pdata && pdata < h && !usados[cid] ? diasEntre(pdata, h) : 0, nome = cli ? cli.nome : (cv.outro_nome || cv.outro_email);
      /* retorno atrasado com e-mail esperando: fica em Retornos atrasados (mesma conta do Início) */
      /* a linha do retorno atrasado diz também há quanto tempo o e-mail espera, como na Caixa (igual ao servidor) */
      var d_ = atraso && cv.estado === "precisa" ? ESPERA.daConversa(todos("mensagens", function (m) { return m.conversa_id === cv.id; }, porChaves("quando", "id"))).desde : null;
      var emailTxt = d_ ? ". E-mail " + ESPERA.esperaReal(d_, agora()).rotulo.replace("Espera há ", "esperando há ") + ": " : ". E-mail: ";
      if (atraso) emailAtrasado.push([pdata, item("m-" + cv.id, nome, soRascunho(cv) ? faltaMandar(cv) + ". " + motivoAtraso(pdata, pr[0]) : motivoAtraso(pdata, pr[0]) + emailTxt + cv.assunto, "urgente", 5, { tipo: "email", conversa_id: cv.id, contato_id: cid }, plural(atraso, "dia de atraso", "dias de atraso"))]);
      else {
        its.push(item("m-" + cv.id, nome, soRascunho(cv) ? faltaMandar(cv) : cv.assunto, "hoje", 5, { tipo: "email", conversa_id: cv.id, contato_id: cid }, ""));
        if (cv.estado === "precisa") {
          var desde = ESPERA.daConversa(todos("mensagens", function (m) { return m.conversa_id === cv.id; }, porChaves("quando", "id"))).desde;
          desdeDe[its[its.length - 1].id] = desde;
          if (desde) {
            its[its.length - 1].selo = ESPERA.esperaReal(desde, agora()).rotulo; /* a linha diz há quanto tempo espera (igual ao servidor) */
            if (S.prefs.jornada) { var hh_ = ESPERA.comHorario(its[its.length - 1].selo, ESPERA.minutosExpediente(desde, agora(), jornada())); if (hh_) its[its.length - 1].selo += ", " + hh_; } /* etapa 8 */
          }
        }
      }
      if (cid && (atraso || !soRascunho(cv))) usados[cid] = 1;  /* o rascunho dela não é o cliente esperando (igual ao servidor) */
    });
    esperaMao.forEach(function (x) { its.push(x[1]); desdeDe[x[1].id] = x[0]; });
    /* tarefa 10, etapa 6: só depois que ela configura o horário, quem espera além do limite vira urgente (igual ao servidor) */
    if (S.prefs.jornada) its.forEach(function (x) { if (desdeDe[x.id] && ESPERA.atrasada(desdeDe[x.id], agora(), jornada())) x.prioridade = "urgente"; });
    /* tarefa 10, etapa 4: quem espera há mais tempo vem primeiro, como na Caixa (igual ao servidor; sort estável) */
    its = its.map(function (x, i) { return [x, i]; }).sort(function (a, b) {
      var da = desdeDe[a[0].id], db = desdeDe[b[0].id];
      return ((da == null) - (db == null)) || cmp(da || "", db || "") || ((a[0].acao.conversa_id || 0) - (b[0].acao.conversa_id || 0)) || (a[1] - b[1]); /* desempate como a Caixa */
    }).map(function (x) { return x[0]; });
    bloco("b-emails", "email", esperaMao.length ? "Responder clientes" : "Responder e-mails", ini + 30, its);
    /* retornos atrasados, do mais atrasado para o menos (a mesma ordem de Início e Clientes; igual ao servidor) */
    its = emailAtrasado;
    contatos.forEach(function (c) {
      if (c.proximo_data && c.proximo_data < h && !usados[c.id]) {
        var atraso = diasEntre(c.proximo_data, h); usados[c.id] = 1;
        its.push([c.proximo_data, item("c-" + c.id, nomeCliente(c), motivoAtraso(c.proximo_data, c.proximo_passo), "urgente", 5, { tipo: "contato", contato_id: c.id }, plural(atraso, "dia de atraso", "dias de atraso"), true)]);
      }
    });
    its.sort(function (a, b) { return cmp(a[0], b[0]) || cmp(semAcento(a[1].titulo), semAcento(b[1].titulo)); });
    bloco("b-atrasados", "retorno_vencido", "Retornos atrasados", ini, its.map(function (x) { return x[1]; }));
    its = [];
    contatos.forEach(function (c) {
      if (c.proximo_data === h && !usados[c.id]) {
        var evs = eventosHojeCom(c.id, h).filter(function (e) { return e.tipo !== "bloco"; });
        if (evs.length && (problemaAberto(c.id) || evs.some(function (e) { return e.fim > ag; }) || tarefaIgual(c.id, c.proximo_passo, h))) return;  /* igual ao servidor */
        usados[c.id] = 1;
        its.push(item("c-" + c.id, nomeCliente(c), c.proximo_passo || "Retorno de hoje", "hoje", 10, { tipo: "contato", contato_id: c.id }, "", true));
      }
    });
    /* o que tem prazo de horas vem primeiro (igual ao servidor) */
    its = its.map(function (x, i) { return [x, i]; }).sort(function (a, b) { return ((a[0].motivo.indexOf(PRAZO_CURTO) >= 0 ? 0 : 1) - (b[0].motivo.indexOf(PRAZO_CURTO) >= 0 ? 0 : 1)) || (a[1] - b[1]); }).map(function (x) { return x[0]; });
    bloco("b-retorno-hoje", "retorno_hoje", "Retornos de hoje", ini + 60, its);
    its = [];
    todos("negocios", function (n) { return n.etapa === "Proposta enviada" || n.etapa === "Oferta enviada"; }, porChaves("etapa_desde", "id")).forEach(function (n) {
      var dias = diasEntre(n.etapa_desde, h), cid = primeiro("negocio", n.id, "contato");
      var c = livres[cid]; /* só quem pode ser chamado (igual ao servidor) */
      if (!c || respondeuDesde(cid, desdeDaProposta(cid, n))) return;  /* tarefa 18, etapa 3 */
      if (propostaACobrar(cid).id !== n.id) return;  /* igual ao servidor: com duas propostas, só a mais nova */
      /* igual ao servidor: 7 dias da proposta ou da última cobrança, uma vez perto de vencer, no máximo 3 cobranças */
      var cobrar = cobrarPropostaEm(cid, n, h);
      if (!cobrar) return;
      var val = cobrar.val, vence = cobrar.vence, cob = cobrar.cob, vencida = cobrar.vencida, perto = cobrar.perto;
      if (vencida) {
        its.push(item("v-" + n.id, nomeCliente(c), "Proposta venceu em " + ddmm(val) + ": reveja antes de cobrar", "hoje", 5, { tipo: "rever_proposta", contato_id: cid, negocio_id: n.id }));
        usados[cid] = 1;
        return;
      }
      if (cob.feitas >= LIMITE_COBRANCAS) {
        its.push(item("v-" + n.id, nomeCliente(c), "Encerrar a proposta? " + cob.feitas + " cobranças sem resposta", "hoje", 3, { tipo: "decidir_proposta", contato_id: cid, negocio_id: n.id }));
        usados[cid] = 1;
        return;
      }
      var motivo = (perto ? "Proposta de " + dinheiro(n.valor) + " vence " + (vence === 0 ? "hoje" : "em " + ddmm(val)) + ", sem resposta" : "Proposta sem resposta há " + dias + " dias") + (COBRANCA_NOVA[cob.feitas] || "");
      if (perto) {  /* igual ao servidor: linha própria, urgente no último dia */
        its.push(item("v-" + n.id, nomeCliente(c), motivo, vence === 0 ? "urgente" : "hoje", 10, { tipo: "contato", contato_id: cid, negocio_id: n.id, so_proposta: true }, "", true));
        usados[cid] = 1;
        return;
      }
      if (usados[cid]) {  /* igual ao servidor: na frente do motivo do item de contato ou e-mail; sem ele, linha própria */
        var alvo = null;
        blocos.some(function (b) { return b.itens.some(function (it) { if (it.acao.contato_id === cid && (it.acao.tipo === "contato" || it.acao.tipo === "email")) { alvo = it; return true; } return false; }); });
        if (alvo) { if (alvo.motivo.indexOf("Proposta ") !== 0) alvo.motivo = motivo + ". " + alvo.motivo; if (alvo.acao.tipo === "contato") alvo.acao.negocio_id = n.id; return; }
      }
      {
        usados[cid] = 1;
        its.push(item("c-" + cid, nomeCliente(c), motivo, "hoje", 10, { tipo: "contato", contato_id: cid, negocio_id: n.id, so_proposta: true }, "", true));
      }
    });
    bloco("b-propostas", "proposta_aberta", "Propostas em aberto", minutos("15:00"), its);
    /* tarefa 11, etapa 6: pedir a nota poucos dias depois do pedido atendido (igual ao servidor) */
    its = [];
    contatos.forEach(function (c) {
      var p = ultimoPedido(c.id);
      if (usados[c.id] || !p || p.situacao !== "Atendido") return;
      var dias = diasEntre(p.data, h);
      if (dias >= PEDIR_NOTA_DE && dias <= PEDIR_NOTA_ATE && (pesquisaNota(c.id).pode || notaPedidaHoje(c.id, h)))  /* pedida hoje: fica como feita (igual ao servidor) */
        its.push(item("n-" + c.id, nomeCliente(c), "Pedido atendido há " + dias + " dias", "se_der_tempo", 3, { tipo: "pedir_nota", contato_id: c.id }));
    });
    bloco("b-nota", "pedir_nota", "Pedir a nota", minutos("16:00"), its);
    var parados = [];
    contatos.forEach(function (c) {
      if (usados[c.id] || (c.proximo_data && c.proximo_data >= h)) return;
      var p = ultimoPedido(c.id); if (!p) return;
      var dias = diasEntre(p.data, h), ult = ultimoContato(c.id);
      if (!pedidoRecente(p.data, h) && (!ult || diasEntre(ult, h) >= REGRAS.intervalo_contatos)) {
        var total = 0; pedidosDe(c.id).forEach(function (x) { if (diasEntre(x.data, h) <= 365) total += Math.round(x.valor * 100); }); total = total / 100;
        parados.push([-total, c.id, c, dias]);
      }
    });
    parados.sort(function (a, b) { return (a[0] - b[0]) || (a[1] - b[1]); });
    function par(prio) { return function (x) { return item("c-" + x[2].id, nomeCliente(x[2]), "Sem pedido há " + x[3] + " dias", prio, 6, { tipo: "contato", contato_id: x[2].id }, "", true); }; }
    bloco("b-parados-1", "cliente_parado", "Clientes parados", minutos("11:15"), parados.slice(0, 5).map(par("hoje")));
    bloco("b-parados-2", "cliente_parado", "Clientes parados, segunda rodada", minutos("15:30"), parados.slice(5, 8).map(par("se_der_tempo")));
    if (parados.length > 8) avisos.push({ titulo: plural(parados.length - 8, "cliente parado ficou", "clientes parados ficaram") + " para outro dia", detalhe: "O limite do dia é de 8 clientes parados. Os outros aparecem nos próximos dias." });
    bloco("b-fechar", "fechar_dia", "Fechar o dia", fim - 30, [item("fechar", "Fechar o dia", "Ver o que você resolveu hoje", "hoje", 15, { tipo: "fechar" })], null, null, true);
    /* o que ela já resolveu hoje e sairia da lista porque o próximo passo mudou (igual a servidor/nucleo.py) */
    var noPlano = {}, feitos = plano(h, "feitos", {});
    blocos.forEach(function (b) { b.itens.forEach(function (it) { noPlano[it.id] = 1; }); });
    Object.keys(feitos).sort().forEach(function (iid) {
      if (noPlano[iid] || !(marcados[iid] || estadoDerivado(feitos[iid].item, h, ag) === "feito")) return;
      var g = feitos[iid], b = blocos.filter(function (x) { return x.id === g.bloco.id; })[0];
      if (!b) { b = Object.assign({}, g.bloco, { itens: [] }); blocos.push(b); }
      b.itens.push(marcados[iid] === "pendente" ? itemQueVoltou(g.item) : Object.assign({}, g.item));
    });
    blocos.forEach(function (b) { b.itens.forEach(function (it) { it.estado = marcados[it.id] || estadoDerivado(it, h, ag); it.vence_hoje = venceHoje(it.acao, h);
      if (it.acao.tipo === "email") { it.contatado_hoje = contatadoHoje(it.acao.contato_id);
        it.rascunho = soRascunho(um("conversas", it.acao.conversa_id)); it.segue = it.acao.contato_id && it.estado === "feito" ? passoVencido(it.acao.contato_id) : ""; }
      if (it.acao.tipo === "contato") it.como = it.estado === "feito" || it.estado === "sem_resposta" ? comoFoi(it.acao.contato_id, b.id, h) : "";
      if (it.acao.tipo === "contato" && (it.estado === "feito" || it.estado === "sem_resposta") && it.acao.negocio_id) it.motivo = cobradaHoje(it.acao, h) || it.motivo; }); });
    var pri = sugestao("prioridades", "dia", parseInt(h.replace(/-/g, ""), 10));
    return { data: h, agora: ag.slice(11, 16), dia_rotulo: rotuloDia(h), jornada: jornada(), blocos: blocos,
      estado: { ref: plano(h, "ref", null), pede: plano(h, "pede", {}), mov: plano(h, "mov", {}), fechado: plano(h, "fechado", null) },
      avisos: avisos, contatos: contatosDoDia(blocos), prioridades: pri ? { itens: pri.conteudo.itens, origem: pri.origem, hora: pri.hora } : null };
  }
  /* iguais a servidor/nucleo.py _item_que_voltou e _contatos_do_dia */
  function passoVencido(cid) { var pr = proximoDoCliente(um("contatos", cid)); return pr[1] && pr[1] <= hoje() ? pr[0] : ""; }  /* igual a _passo_vencido */
  function venceHoje(acao, h) {  /* igual a _vence_hoje */
    if (acao.tipo === "tarefa") { var a = um("atividades", acao.atividade_id); return !!a && a.vence === h; }
    var c = (acao.tipo === "contato" || acao.tipo === "email") && acao.contato_id ? um("contatos", acao.contato_id) : null;
    return !!c && !naoChamarDe(c) && c.etapa !== "Encerrado" && proximoDoCliente(c)[1] === h;
  }
  function itemQueVoltou(it) {
    var pr = it.acao.tipo === "contato" ? proximoDoCliente(um("contatos", it.acao.contato_id)) : ["", ""];
    if (!pr[0]) return Object.assign({}, it);
    return Object.assign({}, it, { motivo: "Próximo passo" + (pr[1] ? " para " + ddmm(pr[1]) : "") + ": " + pr[0], prioridade: "hoje", selo: "" });
  }
  function contatosDoDia(blocos) {
    var h = hoje(), dia = {}, contados = {}, outros = [], semPasso = [];
    todos("atividades", function (a) { return String(a.quando).slice(0, 10) === h; }, porChaves("quando", "id")).forEach(function (a) {
      var cid = primeiro("atividade", a.id, "contato");
      if (cid && eContato(a)) (dia[cid] = dia[cid] || []).push(a);
    });
    blocos.forEach(function (b) { b.itens.forEach(function (it) { if (it.acao.tipo === "contato" || (it.estado === "feito" && /^(email|pos|cobranca|pedir_nota)$/.test(it.acao.tipo))) contados[it.acao.contato_id] = 1; }); });
    Object.keys(dia).map(Number).sort(function (a, b) { return a - b; }).forEach(function (cid) {
      var c = um("contatos", cid), nome = nomeCliente(c), pr = proximoDoCliente(c);
      if (!contados[cid]) outros.push({ id: cid, nome: nome, como: soTentouHoje(dia[cid]) ? "tentou" : "contato" });
      if (naoChamarDe(c) || c.etapa === "Encerrado" || pr[1] || proximaReuniao(cid)
        || atividadesDe(cid).some(function (a) { return a.tipo === "tarefa" && !a.feito && a.vence; })) return;
      var s = passoSeguinte(c);
      semPasso.push({ id: cid, nome: nome, passo: pr[0] || (s ? s.passo : ""), data: s ? s.data : "", sem_data: !!pr[0] });
    });
    var naLista = {};  /* o retorno de hoje que não está na lista (igual ao servidor) */
    blocos.forEach(function (b) { b.itens.forEach(function (i) { if (i.acao.tipo === "contato" || (i.acao.tipo === "email" && (!i.rascunho || b.id === "b-atrasados"))) naLista[i.acao.contato_id] = 1; }); });
    var retornos = todos("contatos", null, porChaves("id")).filter(function (c) {
      var pr = proximoDoCliente(c), d = pr[1]; return d && d <= h && !naLista[c.id] && c.etapa !== "Encerrado" && !naoChamarDe(c) && !tarefaIgual(c.id, pr[0], d);
    }).map(function (c) { return { id: c.id, nome: nomeCliente(c), passo: proximoDoCliente(c)[0] || "Retorno de hoje", vence_hoje: proximoDoCliente(c)[1] === h }; });
    return { outros: outros, sem_passo: semPasso, retornos: retornos };
  }
  function notaPedidaHoje(cid, h) { return atividadesDe(cid).some(function (a) { return a.resultado === "pesquisa" && String(a.quando).slice(0, 10) === h; }); }
  /* igual a servidor/nucleo.py _como_foi */
  function comoFoi(cid, bloco, h) {
    var ult = atividadesDe(cid).filter(function (a) { return eContato(a) && String(a.quando).slice(0, 10) === h; });
    var data = proximoDoCliente(um("contatos", cid))[1];
    if (soTentouHoje(ult)) return data && data <= h ? "tentou" : "remarcou";
    if (data && data <= h) return "segue";
    return bloco === "b-atrasados" || bloco === "b-retorno-hoje" ? "retorno" : "contato";
  }
  function itensDoDia() {
    var o = {};
    planoHoje().blocos.forEach(function (b) { b.itens.forEach(function (it) { var bl = Object.assign({}, b); delete bl.itens; o[it.id] = { bloco: bl, item: it }; }); });
    return o;
  }
  /* igual a servidor/nucleo.py _feito_fica_no_dia: o que estava na lista e foi feito por outra tela continua nela, como feito */
  function feitoFicaNoDia(fazer, retorno, sem) {
    var antes = itensDoDia();
    fazer();
    var h = hoje(), ag = agora(), depois = itensDoDia(), novos = {}, marcados = plano(h, "estados", {}), fora = {}, feitosR = plano(h, "retornos_feitos", {});
    fora[sem || ""] = 1;
    Object.keys(feitosR).forEach(function (k) { if (feitosR[k].tarefa) fora["t-" + feitosR[k].tarefa] = 1; });  /* um toque, um feito */
    if (retorno && !antes["c-" + retorno[0]]) {
      var cid = retorno[0], bl = retorno[2] < h ? ["b-atrasados", "retorno_vencido", "Retornos atrasados"] : ["b-retorno-hoje", "retorno_hoje", "Retornos de hoje"];
      antes["c-" + cid] = { bloco: { id: bl[0], tipo: "sugestao", categoria: bl[1], titulo: bl[2], pede: minutos(jornada().inicio), fim: null, unico: false },
        item: { id: "c-" + cid, titulo: nomeCliente(um("contatos", cid)), motivo: retorno[1], prioridade: "hoje", duracao: 5, acao: { tipo: "contato", contato_id: cid }, selo: "", mensagem: true, estado: "pendente" } };
    }
    Object.keys(antes).forEach(function (iid) { if (!depois[iid] && !fora[iid] && !(iid.slice(0, 2) === "c-" && marcados[iid] === "pendente") && (marcados[iid] === "feito" || estadoDerivado(antes[iid].item, h, ag) === "feito")) novos[iid] = antes[iid]; });
    if (Object.keys(novos).length) definirPlano(h, "feitos", Object.assign({}, plano(h, "feitos", {}), novos));
  }
  function estadoDerivado(it, h, ag) {
    var a = it.acao, t = a.tipo, x;
    if (t === "pedir_nota") return notaPedidaHoje(a.contato_id, h) ? "feito" : "pendente";
    if (t === "evento") { x = um("eventos", a.evento_id); return x && x.fim <= ag ? "feito" : "pendente"; }
    if (t === "pos") {
      x = um("eventos", a.evento_id);
      if (x && x.registrado) return "feito";
      // 11/12: a conversa registrada hoje fora da agenda já é o registro da reunião (feita, não tarefa nova)
      var tr = x && x.local === "Fora da agenda" ? achar("transcricoes", { evento_id: x.id }) : null;
      return tr && tr.recebida_em.slice(0, 10) === h ? "feito" : "pendente";
    }
    if (t === "email") { x = um("conversas", a.conversa_id); return x && x.estado !== "precisa" ? "feito" : "pendente"; }
    if (t === "tarefa") { x = um("atividades", a.atividade_id); return x && x.feito ? "feito" : "pendente"; }
    if (t === "cobranca") { x = um("combinados", a.combinado_id); return x && (x.cumprido || x.cobrado_em.slice(0, 10) === h) ? "feito" : "pendente"; }
    if (t === "problema") { x = um("atividades", a.atividade_id); return x && x.feito ? "feito" : "pendente"; }
    if (t === "decidir_proposta" || t === "rever_proposta" || t === "contato" && a.negocio_id) {  /* igual ao servidor: a proposta resolvida hoje conta */
      x = um("negocios", a.negocio_id);
      if (x && x.etapa !== "Proposta enviada" && x.etapa !== "Oferta enviada" && x.etapa_desde === h) return "feito";
      if (t !== "contato") return "pendente";
      if (a.so_proposta && x && (x.etapa === "Proposta enviada" || x.etapa === "Oferta enviada")) return cobrancasDaProposta(a.contato_id, x.etapa_desde, maisDias(h, 1)).feitas > cobrancasDaProposta(a.contato_id, x.etapa_desde, h).feitas ? "feito" : "pendente";  /* revisor (22/12 e 23/12: Esperar mais não conta), igual ao servidor */
    }
    if (t === "contato") { x = ultimoContato(a.contato_id); return x && x.slice(0, 10) === h && !soAReuniao(a.contato_id, h) ? "feito" : "pendente"; }
    return "pendente";
  }
  function soAReuniao(cid, h) {  /* igual a _so_a_reuniao */
    return !!passoVencido(cid) && !atividadesDe(cid).some(function (a) { return eContato(a) && String(a.quando).slice(0, 10) === h && (!!a.resultado || /^(email|whatsapp|ligacao)$/.test(a.tipo)); });
  }
  function mudarPlano(c) {
    var h = hoje(), p = planoHoje(), itens = {};
    p.blocos.forEach(function (b) { b.itens.forEach(function (it) { itens[it.id] = it; }); });
    var rotulo = String(c.rotulo || "Mudança no dia").slice(0, 80);
    if (c.inicial) { if (plano(h, "ref", null) == null) semDiario(function () { definirPlano(h, "ref", parseInt(c.ref, 10) || 0); }); guardar(); return { ok: true }; }
    var avisos = [], cumprir = null, canal = c.canal || "";
    ANOTAVEL = null;
    if (canal !== "" && canal !== "ligacao") throw new Erro("Ação desconhecida.");  /* igual ao servidor (usuária de teste, 21/12) */
    grupo(rotulo, function () { feitoFicaNoDia(function () {
      var ests = c.estados || {};
      if (Object.keys(ests).length) {
        var atual = plano(h, "estados", {});
        Object.keys(ests).forEach(function (iid) {
          var e = ests[iid];
          if (["pendente", "feito", "sem_resposta", "amanha"].indexOf(e) < 0 || !itens[iid]) throw new Erro("Ação desconhecida.");
          if ((e === "feito" || e === "sem_resposta") && itens[iid].acao.tipo === "pedir_nota") throw new Erro("O pedido da nota só conta quando você toca em Mandei.");  /* igual ao servidor */
          if ((e === "feito" || e === "sem_resposta") && itens[iid].acao.tipo === "rever_proposta" || e === "sem_resposta" && itens[iid].acao.tipo === "decidir_proposta") throw new Erro("Esta proposta não é para cobrar: reveja ou decida antes.");  /* igual ao servidor */
          atual[iid] = e;
          if (itens[iid].acao.tipo === "contato" && e === "pendente" && voltarContato(itens[iid].acao.contato_id)) delete atual[iid];
          var extra = efeitoDoEstado(itens[iid], e, canal) || "";
          var a = itens[iid].acao;
          if (a.tipo === "problema" && e === "feito" && a.contato_id) { var falta = faltaFechar(a.contato_id); cumprir = falta ? Object.assign({}, falta, { cliente: nomeCliente(um("contatos", a.contato_id)) }) : null; }
          if (a.tipo === "tarefa" && e === "feito") cumprir = passoDaTarefa(a.atividade_id) || cumprir;
          if (extra && avisos.indexOf(extra) < 0) { avisos.push(extra); rotulo += extra; }  /* vários problemas do mesmo cliente, um lembrete só (igual ao servidor) */
        });
        definirPlano(h, "estados", atual);
      }
      ["pede", "mov"].forEach(function (k) {
        if (c[k] && Object.keys(c[k]).length) { var at = plano(h, k, {}); Object.keys(c[k]).forEach(function (b) { at[String(b)] = parseInt(c[k][b], 10); }); definirPlano(h, k, at); }
      });
      if ("ref" in c) definirPlano(h, "ref", c.ref != null ? parseInt(c.ref, 10) : null);
      if ("fechado" in c) definirPlano(h, "fechado", c.fechado);
    }); });
    var r = { ok: true, mensagem: rotulo, desfazer: true };
    if (ANOTAVEL && Object.keys(c.estados || {}).length === 1) r.anotar = ANOTAVEL;  /* igual ao servidor (usuária de teste, 21/12) */
    if (cumprir) r.cumprir = cumprir;
    return r;
  }
  var ANOTAVEL = null;
  function anotarConversa(aid, b) {  /* igual a anotar_conversa */
    var a = um("atividades", aid);
    if (!a || a.resultado !== "respondeu" || a.corpo.indexOf("Marcado em Tarefas") !== 0 || String(a.quando).slice(0, 10) !== hoje()) throw new Erro("Esse registro não pode mais ser anotado. Use Registrar contato na ficha.", 409);
    var lt = SENSIVEL.texto(limpo(b.texto, 1000, true, "texto")), texto = lt[0];
    if (!texto.trim()) throw new Erro("Preencha o texto.");
    grupo("Conversa anotada", function () { atualizar("atividades", aid, { corpo: texto + "\n\n" + a.corpo }); });
    var r = { ok: true, mensagem: "Conversa anotada na ficha" + (lt[1] ? AVISO_PESSOAL : ""), desfazer: true };
    var marcar = retornoAnotado(primeiro("atividade", aid, "contato"), texto);
    if (marcar) r.marcar = marcar;
    return r;
  }
  function retornoAnotado(cid, texto) {  /* igual a nucleo._retorno_anotado (usuária de teste, 22/12) */
    var c = cid ? um("contatos", cid) : null, h = hoje(), fr = texto.split(PROMESSAS.SEPARA);
    if (!c || naoChamarDe(c)) return null;
    for (var i = 0; i < fr.length; i++) {
      var f = fr[i].trim(), n = semAcento(f);
      if (!f || f.indexOf(SENSIVEL.MARCA) >= 0 || n.indexOf("passad") >= 0) continue;  /* revisor (23/12) */
      var d = PROMESSAS.prazo(n, h);
      if (d && d > h && d <= maisDias(h, 60)) return { contato_id: cid, passo: f.slice(0, 140), data: d, troca: proximoDoCliente(c)[0],
        data_rotulo: ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"][(new Date(d + "T12:00:00Z").getUTCDay() + 6) % 7] + ", " + ddmm(d) };
    }
    return null;
  }
  /* igual a servidor/nucleo.py _ligacao_da_nota: marcar que ligou registra a ligação de hoje; voltar à lista a tira */
  function ligacaoDaNota(at, cid, motivo, feita) {
    var titulo = "Ligação sobre a " + at.titulo.toLowerCase(), h = hoje();
    var ja = atividadesDe(cid).filter(function (x) { return x.tipo === "ligacao" && x.titulo === titulo && x.corpo.indexOf("Marcado em Tarefas") === 0 && String(x.quando).slice(0, 10) === h; });
    if (feita && !ja.length) novaAtividade("ligacao", titulo, "Marcado em Tarefas: " + motivo, cid, primeiro("atividade", at.id, "negocio"));
    if (!feita) ja.forEach(function (x) { apagar("atividades", x.id); });
  }
  /* iguais a servidor/nucleo.py _cumprir_retorno, _voltar_contato e _contato_novo */
  function cumprirRetorno(cid) {
    var h = hoje(), c = um("contatos", cid), ant = proximoDoCliente(c);
    if (!ant[1] || ant[1] > h) return "";
    var igual = tarefaIgual(cid, ant[0], ant[1]);
    guardarRetorno(c, ant[1], igual);
    mudarProximoDoCliente(cid, "", "");
    if (igual) { atualizar("atividades", igual.id, { feito: 1 }); tarefaMudou(igual.id, true); }
    return ". Retorno de " + ddmm(ant[1]) + " cumprido: " + (ant[0] || "sem descrição").replace(/[.\s]+$/, "") + ". Sem próximo passo marcado";
  }
  function guardarRetorno(c, data, igual) {
    var saiu = plano(hoje(), "retornos_feitos", {});
    saiu[String(c.id)] = { vence: data, tarefa: igual ? igual.id : null, era: { proximo_passo: c.proximo_passo, proximo_data: c.proximo_data, proximo_desde: c.proximo_desde } };
    definirPlano(hoje(), "retornos_feitos", saiu);
  }
  function voltarContato(cid) {
    var h = hoje(), saiu = plano(h, "retornos_feitos", {}), volta = saiu[String(cid)];
    atividadesDe(cid).filter(function (a) { return (a.tipo === "anotacao" || a.tipo === "ligacao" && (a.titulo === "Respondeu" || a.titulo === "Sem resposta")) && a.corpo.indexOf("Marcado em Tarefas") === 0 && String(a.quando).slice(0, 10) === h; })
      .forEach(function (a) { apagar("atividades", a.id); });
    var c = um("contatos", cid);
    if (!volta || c.proximo_passo || c.proximo_data) return false;
    delete saiu[String(cid)]; definirPlano(h, "retornos_feitos", saiu);
    todos("retornos", function (r) { return r.contato_id === cid && r.vence === volta.vence && r.fechado_em.slice(0, 10) === h; }).forEach(function (r) { apagar("retornos", r.id); });
    atualizar("contatos", cid, volta.era);
    /* com o retorno de volta, a lista já mostra o cliente: a cópia do feito sai (igual ao servidor) */
    var feitos = plano(h, "feitos", {}); if (feitos["c-" + cid]) { delete feitos["c-" + cid]; definirPlano(h, "feitos", feitos); }
    if (volta.tarefa) { atualizar("atividades", volta.tarefa, { feito: 0 }); tarefaMudou(volta.tarefa, false); }
    return !contatadoHoje(cid);
  }
  function reuniaoDoRascunho(cv, h) {  /* igual a reuniao_do_rascunho */
    var dia = cv.rascunho ? cv.rascunho_dia || "" : "";
    if (!dia) return "";
    var n = diasEntre(dia, h);
    return n <= 0 ? "hoje" : (n === 1 ? "ontem, " : "em ") + ddmm(dia);
  }
  function faltaMandar(cv) { return "Falta você mandar o e-mail: " + cv.assunto; }  /* igual a falta_mandar */
  function soRascunho(cv) {  /* igual a _so_rascunho */
    var ms = todos("mensagens", function (m) { return m.conversa_id === cv.id; }, porChaves("quando", "id"));
    return !!cv.rascunho && (!ms.length || !!ms[ms.length - 1].minha);
  }
  function contatadoHoje(cid) { return !!cid && ultimoContato(cid).slice(0, 10) === hoje(); }
  function contatoNovo(cid) {
    var m = plano(hoje(), "estados", {});
    if ((m["c-" + cid] || "feito") !== "feito") { delete m["c-" + cid]; definirPlano(hoje(), "estados", m); }
  }
  function efeitoDoEstado(it, e, canal) {
    var a = it.acao;
    if (a.tipo === "contato" && (e === "feito" || e === "sem_resposta")) {
      var aid = novaAtividade(canal || "anotacao", e === "feito" ? "Respondeu" : "Sem resposta", "Marcado em Tarefas: " + it.motivo, a.contato_id, a.negocio_id, { resultado: e === "feito" ? "respondeu" : "sem_resposta" });
      if (e === "feito") ANOTAVEL = aid;
      if (e === "feito") return cumprirRetorno(a.contato_id);
      /* igual a _quando_tentar_de_novo: parado volta depois do intervalo; o resto, amanhã */
      return it.motivo.indexOf("Sem pedido há") === 0 ? ". Pode voltar para Tarefas a partir de " + ddmm(maisDias(hoje(), REGRAS.intervalo_contatos)) + ", para tentar de novo"
        : ". Fica em Tarefas amanhã, para tentar de novo";
    }
    if (a.tipo === "decidir_proposta" && e === "feito") {  /* igual ao servidor: Esperar mais volta a lembrar em 7 dias */
      novaAtividade("anotacao", ESPERAR_PROPOSTA, "Marcado em Tarefas: " + it.motivo, a.contato_id, a.negocio_id, { resultado: "anotado" });
      return ". A proposta volta a aparecer em " + REGRAS.dias_proposta_aberta + " dias";
    }
    if (a.tipo === "contato" && e === "pendente" && contatadoHoje(a.contato_id)) return ". O contato de hoje continua na ficha: se foi engano, tire na linha do tempo";
    if (a.tipo === "tarefa") { atualizar("atividades", a.atividade_id, { feito: e === "feito" ? 1 : 0 }); tarefaMudou(a.atividade_id, e === "feito"); }
    if (a.tipo === "cobranca") atualizar("combinados", a.combinado_id, { cobrado_em: e === "feito" ? agora() : "" });
    if (a.tipo === "problema") { atualizar("atividades", a.atividade_id, { feito: e === "feito" ? 1 : 0 }); /* Resolvido no dia vale como na ficha (igual ao servidor) */
      var at = um("atividades", a.atividade_id);
      if (at && at.resultado === "detrator") ligacaoDaNota(at, a.contato_id, it.motivo, e === "feito");
      return e === "feito" ? aindaAberto(a.atividade_id) : ""; }
    return "";
  }
  /* Tarefas: a mesma conta do cartão do Início e da tela Tarefas (urgentes, para hoje e se der tempo, sem o Fechar o dia) */
  function contadores() {
    var p = planoHoje(), pend = 0, h = hoje();
    p.blocos.forEach(function (b) { if (b.tipo === "sugestao") b.itens.forEach(function (it) { if (it.estado === "pendente" && it.acao.tipo !== "fechar") pend++; }); });
    return {
      hoje: pend,
      caixa: todos("conversas", function (c) { return c.estado === "precisa"; }).length,
      /* 11/12: um número só para a Agenda, o mesmo da lista Para registrar de Reuniões */
      agenda: todos("eventos", function (e) { return !e.registrado; }).filter(function (e) { return eReuniao(e) && jaAconteceu(e) && diasEntre(e.inicio, h) <= 7; }).length,
      clientes: todos("contatos", function (c) { if (naoChamarDe(c) || c.etapa === "Encerrado") return false; var d = proximoDoCliente(c)[1]; return d !== "" && d < h; }).length,
      funil: todos("negocios", function (n) { return ["Ativo", "Comprou", "Encerrado"].indexOf(n.etapa) < 0; }).filter(function (n) { return diasEntre(n.etapa_desde, h) >= REGRAS.dias_sem_movimento; }).length
    };
  }
  function inicio() {
    return { empresa: F.empresa, vendedor: F.vendedor, data: hoje(), agora: agora().slice(11, 16), dia_rotulo: rotuloDia(hoje()), demo: true, simulado: true,
      relogio_simulado: true, desloc: S.desloc || 0,
      prefs: { dicas: pref("dicas", 0), tema: pref("tema", "auto") }, contadores: contadores(), armazena: !!ARM };
  }
  function preferencias(c) {
    if ("dicas" in c) S.prefs.dicas = Math.max(0, Math.min(3, parseInt(c.dicas, 10) || 0));
    if ("tema" in c) { if (["auto", "claro", "escuro"].indexOf(c.tema) < 0) throw new Erro("Tema inválido."); S.prefs.tema = c.tema; }
    guardar(); return { ok: true };
  }

  /* ------------------------------------------------------------ Bem-estar (só da vendedora; igual a servidor/nucleo.py)
     Guarda só se a dica do dia está ligada e a data da última conversa marcada. Nenhum dado de saúde. */
  var DICAS_DIA = [
    "Comece pelo cliente que mais espera. O resto fica mais leve.",
    "Antes de ligar, anote uma pergunta só. A conversa rende mais.",
    "Fale mais devagar no telefone. O cliente entende e confia.",
    "Beba água entre uma ligação e outra.",
    "A cada hora, levante e ande um pouco.",
    "Ouça até o fim antes de responder a uma objeção.",
    "Feche o dia anotando o primeiro passo de amanhã.",
    "Desconto não é a única saída: pergunte o que pesa para o cliente.",
    "Respire fundo três vezes antes de uma ligação difícil.",
    "No almoço, deixe o celular de lado por alguns minutos."
  ];
  var DIAS_CONVERSA = 15;
  var INTERVALO_PESQUISA_DIAS = 90; /* igual a servidor/nucleo.py: pedido da nota uma vez a cada três meses */
  function bemEstar() {
    var h = hoje(), ligada = !!pref("dica_dia", true), n = diasEntre("1970-01-01", h);
    var ultima = pref("conversa_em", ""), dias = ultima ? diasEntre(ultima, h) : null;
    var lembrar = dias === null || dias >= DIAS_CONVERSA;
    return { jornada: jornada(), horario_configurado: !!S.prefs.jornada, limite_atraso_h: ESPERA.LIMITE_ATRASO_H, dia: diaCabe(), dica: { ligada: ligada, texto: ligada ? DICAS_DIA[((n % DICAS_DIA.length) + DICAS_DIA.length) % DICAS_DIA.length] : "" },
      conversa: { lembrar: lembrar, faltam: lembrar ? 0 : DIAS_CONVERSA - dias } };
  }
  /* o que falta cabe de agora até o fim do dia? (igual a _dia_cabe em servidor/nucleo.py) */
  function diaCabe() {
    var p = planoHoje(), ini = minutos(jornada().inicio), fim = minutos(jornada().fim), comeco = Math.max(minutos(p.agora), ini), ocupado = [], pend = [];
    if (jornada().almoco) ocupado.push([minutos(jornada().almoco.inicio), minutos(jornada().almoco.fim)]);
    p.blocos.forEach(function (b) {
      b.itens.forEach(function (it) {
        if (b.tipo === "fixo") { if (it.estado === "pendente" && b.fim != null) ocupado.push([b.pede, b.fim]); }
        else if (it.estado === "pendente" && it.acao.tipo !== "fechar") pend.push(it);
      });
    });
    var livre = 0, cursor = comeco;
    ocupado.map(function (o) { return [Math.max(o[0], comeco), Math.min(o[1], fim)]; })
      .sort(function (x, y) { return (x[0] - y[0]) || (x[1] - y[1]); })
      .forEach(function (o) { if (o[1] <= o[0]) return; if (o[0] > cursor) livre += o[0] - cursor; cursor = Math.max(cursor, o[1]); });
    livre += Math.max(0, fim - cursor);
    var precisa = 0; pend.forEach(function (it) { precisa += it.duracao; });
    var ordem = { se_der_tempo: 0, hoje: 1 }, adiar = [], sobra = precisa - livre;
    pend.map(function (it, i) { return [ordem[it.prioridade], i, it]; }).filter(function (x) { return x[0] != null; })
      .sort(function (x, y) { return (x[0] - y[0]) || (x[1] - y[1]); })
      .forEach(function (x) { if (sobra <= 0) return; adiar.push({ id: x[2].id, titulo: x[2].titulo }); sobra -= x[2].duracao; });
    return { cabe: precisa <= livre, precisa: precisa, livre: livre, itens: pend.length,
      urgentes: pend.filter(function (it) { return it.prioridade === "urgente"; }).length, adiar: adiar };
  }
  function mudarBemEstar(c) {
    var ks = Object.keys(c);
    if (!ks.length || ks.some(function (k) { return k !== "dica" && k !== "conversa" && k !== "jornada"; })) throw new Erro("Pedido inválido.");
    if ("jornada" in c) {
      var j = ESPERA.validarJornada(c.jornada);
      if (typeof j === "string") throw new Erro(j);
      S.prefs.jornada = j; guardar();
      return { ok: true, mensagem: "Horário salvo: das " + j.inicio + " às " + j.fim };
    }
    if ("dica" in c) S.prefs.dica_dia = !!c.dica;
    if ("conversa" in c) { if (c.conversa !== "feito") throw new Erro("Pedido inválido."); S.prefs.conversa_em = hoje(); }
    guardar();
    return { ok: true, mensagem: "dica" in c ? (c.dica ? "Dica do dia ligada" : "Dica do dia desligada") : "Combinado. Lembro de novo em " + DIAS_CONVERSA + " dias." };
  }

  /* ------------------------------------------------------------ Caixa */
  function resumoConversa(cv) {
    var h = hoje(), cid = primeiro("conversa", cv.id, "contato"), cli = resumoCliente(cid);
    var msgs = todos("mensagens", function (m) { return m.conversa_id === cv.id; }, porChaves("quando", "id"));
    var ult = msgs.length ? msgs[msgs.length - 1] : null;
    var trecho = (ult ? ult.corpo : "").replace(/\n/g, " ");
    var soRasc = soRascunho(cv);
    if (soRasc) { ult = null; trecho = cv.rascunho.replace(/\n/g, " "); }  /* igual ao servidor (usuária de teste, 18/12) */
    var r = { id: cv.id, assunto: cv.assunto, de: cli ? cli.nome : (cv.outro_nome || cv.outro_email), cliente: cli, trecho: ((ult && ult.minha ? "Você: " : "") + trecho).slice(0, 110),
      quando: cv.ultima_em, quando_rotulo: rotuloQuando(cv.ultima_em, h), rascunho: !!cv.rascunho, estado: cv.estado };
    if (soRasc && cv.rascunho_dia) r.quando_rotulo = cv.rascunho_dia === h ? "Hoje" : rotuloQuando(cv.rascunho_dia, h);  /* igual ao servidor */
    if (cv.estado === "precisa") {  /* tarefa 10: quanto tempo espera, só em horas de expediente */
      var dc = ESPERA.daConversa(msgs);
      r.espera = dc.seguidas ? ESPERA.espera(dc.desde, agora(), jornada()) : null;  /* sem mensagem do cliente (só rascunho meu): sem espera */
      r.espera_real = dc.seguidas ? ESPERA.esperaReal(dc.desde, agora()) : null;  /* tarefa 14: o que a tela mostra */
      r.seguidas = dc.seguidas;
      if (dc.seguidas && S.prefs.jornada) { /* tarefa 10, etapas 6 e 8: só com o horário confirmado por ela (igual ao servidor) */
        r.espera_horario = ESPERA.comHorario(r.espera_real.rotulo, r.espera.minutos);
        r.atrasada = ESPERA.atrasada(dc.desde, agora(), jornada());
      }
    }
    return r;
  }
  function caixa() {
    return { grupos: GRUPOS_CAIXA.map(function (g) {
      var lista = todos("conversas", function (c) { return c.estado === g[0]; }, porChaves("-ultima_em", "id")).map(resumoConversa);
      if (g[0] === "precisa") lista.sort(function (a, b) { var da = a.espera ? a.espera.desde : "", db = b.espera ? b.espera.desde : ""; return ((a.espera === null) - (b.espera === null)) || (da < db ? -1 : da > db ? 1 : 0) || (a.id - b.id); });  /* quem espera há mais tempo vem primeiro */
      return { chave: g[0], titulo: g[1], conversas: lista };
    }) };
  }
  function conversa(id) {
    var cv = um("conversas", id); if (!cv) throw new Erro("Conversa não encontrada.", 404);
    var h = hoje(), r = resumoConversa(cv);
    r.mensagens = todos("mensagens", function (m) { return m.conversa_id === cv.id; }, porChaves("quando", "id")).map(function (m) {
      return { id: m.id, minha: !!m.minha, nome: m.minha ? "Você" : (m.nome || m.de), quando_rotulo: m.quando ? rotuloQuando(m.quando, h) : "Agora", corpo: m.corpo,
        parte_pessoal: !m.minha && ((m.corpo || "").indexOf(SENSIVEL.MARCA) >= 0 || (m.corpo || "").indexOf(SENSIVEL.MARCA_DOCUMENTO) >= 0) };  /* igual ao servidor */
    });
    r.para = cv.outro_email;
    var s = sugestao("resposta_email", "conversa", cv.id);
    r.sugestao = s && s.estado === "nova" && cv.estado === "precisa" ? s : null;
    r.rascunho_texto = cv.rascunho;
    r.rascunho_reuniao = reuniaoDoRascunho(cv, h);
    r.rascunho_origem = cv.origem === "proposta" ? "proposta" : (cv.rascunho ? "reuniao" : "");
    r.rascunho_anterior = cv.origem === "proposta" && cv.rascunho ? (cv.rascunho_anterior || "") : "";  /* igual ao servidor */
    var mao = r.rascunho_anterior ? (cv.rascunho_mao || "") : "";
    r.rascunho_mao = mao.split("\n").filter(function (x) { return x && cv.rascunho.indexOf(x) < 0; }).join("\n");  /* uma por uma */
    r.nao_chamar = !!semRespostaPossivel(cv);
    r.falou_hoje = falouDepoisDoEmail(cv);
    var deles = todos("mensagens", function (m) { return m.conversa_id === cv.id && !m.minha; }, porChaves("quando", "id"));  /* igual ao servidor */
    var cliP = primeiro("conversa", cv.id, "contato"), rascP = cliP && cv.origem === "proposta" && cv.rascunho ? pref("proposta:" + cliP, null) : null;  /* igual ao servidor */
    r.proposta_mudou = !!(rascP && rascP.mudou_depois);
    r.pede_orcamento = deles.length > 0 && cv.estado === "precisa" && cv.origem !== "proposta" && !r.nao_chamar && pediuOrcamento(deles[deles.length - 1]);
    return r;
  }
  function falouDepoisDoEmail(cv) {  /* igual ao servidor, _falou_depois_do_email */
    var cid = primeiro("conversa", cv.id, "contato"), msgs = todos("mensagens", function (m) { return m.conversa_id === cv.id; }, porChaves("quando", "id"));
    if (cv.estado !== "precisa" || !cid || !msgs.length) return "";
    var l = atividadesDe(cid).filter(function (a) { return eContato(a) && a.resultado !== "sem_resposta" && a.quando.slice(0, 10) === hoje() && a.quando >= msgs[msgs.length - 1].quando; }), u = l[l.length - 1];
    return u ? NOME_TIPO[u.tipo].toLowerCase() + ", às " + u.quando.slice(11, 16) : "";
  }
  /* quem pediu para não ser chamado só recebe resposta ao que escreveu (igual ao servidor, _sem_resposta_possivel) */
  function semRespostaPossivel(cv) {
    var msgs = todos("mensagens", function (m) { return m.conversa_id === cv.id; }, porChaves("quando", "id"));
    if (cv.categoria === "principal" && msgs.length && !msgs[msgs.length - 1].minha && endereco(msgs[msgs.length - 1].de) === endereco(cv.outro_email)) return null;
    var cli = primeiro("conversa", cv.id, "contato");
    return [cli ? um("contatos", cli) : null, contatoPorEmail(cv.outro_email)].filter(function (c) { return c && naoChamarDe(c); })[0] || null;
  }
  function enviarResposta(id, c) {
    var cv = um("conversas", id); if (!cv) throw new Erro("Conversa não encontrada.", 404);
    var texto = limpo(c.corpo, 5000, true, "texto do e-mail"), cli = primeiro("conversa", cv.id, "contato");
    var lt = SENSIVEL.texto(texto), guardado = lt[0];  /* tarefa 19, igual ao servidor: o e-mail sai inteiro; a cópia guardada, não */
    var trava = semRespostaPossivel(cv);
    if (trava) exigirPodeChamar(trava);
    if (!endereco(cv.outro_email)) throw new Erro("Esta conversa está sem endereço de e-mail.");
    exigirEmailNovo([cv], guardado, texto);
    var troca = "";
    grupo("E-mail enviado", function () {
      var env = CON.email.enviar(cv.gmail_thread_id, cv.outro_email, "Re: " + cv.assunto, texto, agora());
      compensar("email", "desfazer_envio", { mensagem_id: env.id });
      guardarMarca(inserir("mensagens", { conversa_id: cv.id, externo_id: env.id, de: EU, nome: F.vendedor, quando: agora(), corpo: guardado, minha: 1 }), cv.id, texto);
      atualizar("conversas", cv.id, { estado: "aguardando", ultima_em: agora(), rascunho: "", gmail_thread_id: cv.gmail_thread_id || env.thread_id });
      novaAtividade("email", "E-mail: " + cv.assunto, guardado, cli, null, { origem: "gmail", externos: { gmail_thread_id: env.thread_id } });
      var s = achar("sugestoes", { chave: "resposta_email:conversa:" + cv.id }); if (s) atualizar("sugestoes", s.id, { estado: "confirmada" });
      if (cv.origem === "proposta" && cli) { troca = propostaSubstituida(cli); propostaEnviada(cli, cv.proposta_centavos, cv.id); }
    });
    var r = { ok: true, mensagem: "E-mail enviado (simulação)" + (troca ? ". A proposta nova ficou no lugar da que estava em aberto: " + troca : "") + (lt[1] ? AVISO_EMAIL : ""), desfazer: true }, passo = cli && cv.origem !== "proposta" ? passoVencido(cli) : "";
    return passo ? Object.assign(r, { cumprir: { passo: true, texto: passo } }) : r;
  }
  function ligarConversa(id, c) {
    var cv = um("conversas", id); if (!cv) throw new Erro("Conversa não encontrada.", 404);
    var ct = contato(parseInt(c.contato_id || 0, 10));
    grupo("Conversa ligada ao cliente", function () { desassociar("conversa", cv.id, "contato"); associar("conversa", cv.id, "contato", ct.id); });
    return { ok: true, mensagem: "Ligada a " + nomeCliente(ct), desfazer: true };
  }
  function criarTarefa(cid, c, rotulo) {
    var titulo = semPessoal(limpo(c.titulo, 140, true, "nome da tarefa"), "nome da tarefa"), vence = dataValida(c.vence, true);
    grupo(rotulo, function () { var n = cid ? negocioAberto(cid) : null; novaAtividade("tarefa", titulo, "", cid, n ? n.id : null, { vence: vence, feito: 0 }); });
    return { ok: true, mensagem: rotulo + " para " + rotuloData(vence, hoje()).toLowerCase(), desfazer: true };
  }

  /* ------------------------------------------------------------ Agenda */
  function agenda(ini, dias) {
    ini = dataValida(ini) || hoje(); dias = Math.max(1, Math.min(7, parseInt(dias || 1, 10) || 1));
    var ag = agora(), saida = [];
    for (var k = 0; k < dias; k++) {
      var d = maisDias(ini, k);
      saida.push({ data: d, rotulo: rotuloDia(d), hoje: d === hoje(), eventos: eventosDoDia(d).map(function (ev) {
        var cid = eventoCliente(ev), nid = primeiro("evento", ev.id, "negocio"), n = nid ? um("negocios", nid) : null, passado = ev.fim <= ag;
        return { id: ev.id, titulo: ev.titulo, data: d, inicio: ev.inicio.slice(11, 16), fim: ev.fim.slice(11, 16), local: ev.local, cliente: resumoCliente(cid),
          negocio: n ? { id: n.id, titulo: n.titulo } : null, passado: passado, agora: ev.inicio <= ag && ag < ev.fim, registrar: !!(cid && passado && !ev.registrado), registrado: !!ev.registrado,
          tipo: ev.tipo, convite: ev.convite };
      }) });
    }
    return { inicio: ini, hoje: hoje(), agora: ag.slice(11, 16), dias: saida };
  }
  function camposEvento(c, exigir) {
    var data = dataValida(c.data, true), a = horaValida(c.inicio), b = horaValida(c.fim);
    if (minutos(b) <= minutos(a)) throw new Erro("O fim precisa ser depois do início.");
    var o = { inicio: data + "T" + a, fim: data + "T" + b };
    if (exigir || "titulo" in c) o.titulo = semPessoal(limpo(c.titulo, 120, true, "título"), "título");  /* tarefa 19, etapa 5 */
    if ("local" in c) o.local = semPessoal(limpo(c.local, 120, false, "local"), "local");
    return o;
  }
  function criarEvento(c) {
    var campos = camposEvento(c, true), cid = c.contato_id ? parseInt(c.contato_id, 10) : null, nid = c.negocio_id ? parseInt(c.negocio_id, 10) : null, eid;
    if (cid) contato(cid);
    grupo("Evento criado", function () {
      var ct = cid ? um("contatos", cid) : null;
      var gid = CON.agenda.criar_evento(Object.assign({}, campos, { participantes: ct && ct.email && !naoChamarDe(ct) ? [ct.email] : [] }));
      compensar("agenda", "apagar_evento", { event_id: gid });
      eid = inserir("eventos", Object.assign({}, campos, { google_event_id: gid, registrado: 0, local: campos.local || "" }));
      associar("evento", eid, "contato", cid); associar("evento", eid, "negocio", nid);
    });
    return { ok: true, mensagem: "Evento salvo" + sufixo("agenda"), desfazer: true, id: eid };
  }
  function mudarEvento(id, c) {
    var ev = um("eventos", id); if (!ev) throw new Erro("Evento não encontrado.", 404);
    var campos = camposEvento(c, false);
    grupo("Evento remarcado", function () {
      var antes = {}; Object.keys(campos).forEach(function (k) { antes[k] = ev[k]; });
      CON.agenda.mudar_evento(ev.google_event_id, campos);
      compensar("agenda", "mudar_evento", { event_id: ev.google_event_id, campos: antes });
      atualizar("eventos", id, campos);
      if ("contato_id" in c) { desassociar("evento", id, "contato"); if (c.contato_id) associar("evento", id, "contato", contato(parseInt(c.contato_id, 10)).id); }
      if ("negocio_id" in c) { desassociar("evento", id, "negocio"); if (c.negocio_id && um("negocios", parseInt(c.negocio_id, 10))) associar("evento", id, "negocio", parseInt(c.negocio_id, 10)); }
    });
    return { ok: true, mensagem: "Evento salvo" + sufixo("agenda"), desfazer: true };
  }

  /* ------------------------------------------------------------ Clientes */
  /* pediu para não ser chamado, no registro ou na base de clientes (igual a servidor/nucleo.py, nao_chamar) */
  function naoChamarDe(c) { var b = (window.CRM_BASE || {})[(c.email || "").toLowerCase()]; return !!c.nao_chamar || !!(b && b.nao_chamar); }
  /* a trava num lugar só: todo caminho que leva a um contato passa por aqui (igual ao servidor, exigir_pode_chamar) */
  function exigirPodeChamar(c) { if (naoChamarDe(c)) throw new Erro("Este cliente pediu para não ser chamado."); }
  /* próximo passo do cliente: primeiro o registro; se vazio, a base de clientes. Encerrado e não chamar não ganham nada
     da base (igual a servidor/nucleo.py, proximo_do_cliente). Usado em Clientes, Tarefas e Início. */
  function proximoDoCliente(c) {
    if (naoChamarDe(c) || c.etapa === "Encerrado") return [c.proximo_passo, c.proximo_data];
    var b = (window.CRM_BASE || {})[(c.email || "").toLowerCase()];
    /* a base vale quando o registro está vazio ou ainda igual ao de exemplo (a vendedora não mudou no painel) */
    var s = ((F.registro || {}).contatos || []).filter(function (x) { return x.id === c.id; })[0];
    var igualExemplo = s && (s.proximo_passo || "") === c.proximo_passo && (s.proximo_data || "") === c.proximo_data;
    /* 15/12: e só enquanto ela não mudou no painel (proximo_desde), senão o retorno feito voltava da base */
    if (b && b.proximo_data && !c.proximo_desde && (!c.proximo_data || igualExemplo)) return [b.proximo_passo, b.proximo_data];
    return [c.proximo_passo, c.proximo_data];
  }
  var PRAZO_CURTO = " horas";
  /* motivo do retorno atrasado: a data combinada e o que foi combinado (igual a servidor/nucleo.py, motivo_atraso) */
  function motivoAtraso(data, passo) { return "Retorno combinado para " + ddmm(data) + (passo ? ": " + passo : ""); }
  function linhaCliente(c) {
    var h = hoje(), ult = ultimoContato(c.id), pr = proximoDoCliente(c), passo = pr[0], data = pr[1];
    var base = (window.CRM_BASE || {})[(c.email || "").toLowerCase()];
    var naoChamar = naoChamarDe(c);
    if (base && !naoChamar && c.etapa !== "Encerrado") {
      // a base de clientes completa o que o registro ainda não tem: contato mais recente
      var antes = base.contatos.filter(function (d) { return d <= h; });
      if (antes.length && antes[antes.length - 1] > (ult || "")) ult = antes[antes.length - 1];
    }
    var atrasado = !!(data && data < h);
    var prox = atrasado ? "Atrasado " + plural(diasEntre(data, h), "dia", "dias") : rotuloData(data, h);
    return { id: c.id, nome: nomeCliente(c), pessoa: c.nome, roteiro: c.roteiro, etapa: c.etapa, proximo_passo: passo, proximo_data: data, proximo_rotulo: prox,
      retorno_motivo: atrasado ? motivoAtraso(data, passo) : "", atrasado: atrasado, ultimo_contato: ult, ultimo_rotulo: rotuloHa(ult, h),
      ultimo_dia: ult ? ddmm(ult) : "", /* 11/12 (vendedora, 10h08): a ficha diz a data do último contato, da mesma conta da lista */
      encerrado: c.etapa === "Encerrado" || naoChamar, nao_chamar: naoChamar,
      novo: !!(base && base.novo),
      espera_proposta: esperaDaProposta(c), passo_sugerido: passoSeguinte(c) };  /* sobra de 20/12, igual ao servidor */  /* sobra de 19/12, igual ao servidor (com passo marcado também, revisor 20/12) */
  }
  function clientes(q) {
    q = semAcento(q).trim();
    var l = [];
    todos("contatos").forEach(function (c) {
      var x = linhaCliente(c);
      /* igual ao servidor: a busca também olha o segundo contato levado à ficha (sobra da tarefa 16, o Pietro) */
      if (q && semAcento([x.nome, x.pessoa, c.email].join(" ")).indexOf(q) < 0) {
        var outros = outrosContatos(atividadesDe(c.id), c.telefone).map(function (o) { return o.texto; }).filter(function (t) { return semAcento(t).indexOf(q) >= 0; });
        if (!outros.length) return;
        x = Object.assign({}, x, { achado: outros[0] });
      }
      l.push(x);
    });
    l.sort(function (a, b) { return (a.encerrado - b.encerrado) || ((a.atrasado ? 0 : 1) - (b.atrasado ? 0 : 1)) || cmp(a.proximo_data || (a.espera_proposta || {}).cobrar_em || "9999", b.proximo_data || (b.espera_proposta || {}).cobrar_em || "9999") || cmp(semAcento(a.nome), semAcento(b.nome)); });
    return { clientes: l, total: l.length };
  }
  /* 11/12 (vendedora, 10h08): o contato da base que a lista usa como último contato aparece também na linha do tempo
     da ficha (igual a servidor/nucleo.py, _contatos_da_base). Só até hoje, sem repetir o dia que o registro já tem. */
  function contatosDaBase(c, linha) {
    var base = (window.CRM_BASE || {})[(c.email || "").toLowerCase()];
    if (!base || naoChamarDe(c) || c.etapa === "Encerrado") return [];
    /* o que ela grava no painel não esconde o contato da base do mesmo dia; só a reunião registrada esconde a reunião (igual ao servidor) */
    var h = hoje(), dias = {}, diasReuniao = {}, saida = [], semente = {};
    ((F.registro || {}).atividades || []).forEach(function (a) { semente[a.id] = true; });
    /* igual ao servidor (revisor, 21/12): o dia da atividade, não o da linha (o problema resolvido muda de dia nela) */
    atividadesDe(c.id).forEach(function (a) { if (semente[a.id]) dias[String(a.quando).slice(0, 10)] = true; });
    linha.forEach(function (x) { if (x.tipo === "reuniao") diasReuniao[String(x.quando).slice(0, 10)] = true; });
    (base.registros || []).forEach(function (r, i) {
      var reuniao = r.tipo === "reuniao";
      if (r.data > h || dias[r.data] || (reuniao && diasReuniao[r.data])) return;
      saida.push({ id: "b" + c.id + "-" + i, tipo: reuniao ? "reuniao" : "contato", tipo_rotulo: reuniao ? "Reunião" : "Contato", corpo: "",
        titulo: SENSIVEL.texto(r.resumo)[0], /* revisor, 11/12 às 10h: a frase da base passa pelo filtro de dado sensível (tarefa 8), igual ao servidor */
        quando: r.data + "T00:00", quando_rotulo: rotuloData(r.data, h), origem: "crm", origem_rotulo: NOME_ORIGEM.crm, feito: true, vence: "", vence_rotulo: "" });
    });
    return saida;
  }
  /* igual ao servidor (_resultado_no_titulo): o contato registrado só com o tipo no título diz o resultado */
  function resultadoNoTitulo(a, titulo) {
    if (titulo !== NOME_TIPO[a.tipo] || ["ligacao", "whatsapp", "email"].indexOf(a.tipo) < 0) return "";
    if (a.resultado === "respondeu") return ", respondeu";
    return a.resultado === "sem_resposta" && a.tipo === "ligacao" ? ", sem resposta" : "";
  }
  function ficha(cid) {
    var c = contato(cid), h = hoje(), l = linhaCliente(c), e = empresaDe(cid);
    var negs = [];
    associados("contato", cid, "negocio").forEach(function (nid) { var n = um("negocios", nid); if (n && n.etapa !== "Encerrado") negs.push({ id: n.id, titulo: n.titulo, valor: n.valor, valor_rotulo: dinheiro(n.valor), etapa: n.etapa, funil: n.funil, dias_na_etapa: diasEntre(n.etapa_desde, h) }); });
    var ps = pedidosDe(cid), ano = ps.filter(function (p) { return diasEntre(p.data, h) <= 365; }), total = 0;
    ano.forEach(function (p) { total += Math.round(p.valor * 100); }); total = total / 100;  /* soma em centavos, igual ao servidor */
    var linha = atividadesDe(cid).reverse().map(function (a) {
      /* igual ao servidor: resolvido em outro dia, a linha fica no dia em que resolveu e diz quando o problema abriu */
      var titulo = a.resultado === "problema" && a.feito ? "Problema resolvido" : a.titulo, quando = a.quando, fe = (a.feito_em || "").slice(0, 10);
      if (titulo === "Problema resolvido" && fe && fe !== (a.quando || "").slice(0, 10)) { titulo = "Problema resolvido, aberto em " + ddmm(a.quando); quando = a.feito_em; }
      titulo += resultadoNoTitulo(a, titulo);
      return { id: a.id, tipo: a.tipo, tipo_rotulo: NOME_TIPO[a.tipo] || a.tipo, titulo: titulo, corpo: a.corpo, quando: quando, quando_rotulo: quando ? rotuloData(quando.slice(0, 10), h) : "",
        origem: a.origem, origem_rotulo: NOME_ORIGEM[a.origem] || a.origem, feito: !!a.feito, vence: a.vence, vence_rotulo: rotuloData(a.vence, h) };
    });
    ps.slice(-3).reverse().forEach(function (p) {
      linha.push({ id: "p" + p.id, tipo: "pedido", tipo_rotulo: "Pedido", titulo: "Pedido " + p.numero, corpo: dinheiro(p.valor), quando: p.data + "T00:00", quando_rotulo: ddmm(p.data), origem: "bling", origem_rotulo: "Bling", feito: true, vence: "", vence_rotulo: "" });
    });
    var engano = contatoParaTirar(cid);
    linha.forEach(function (x) { x.tirar = !!engano && x.id === engano.a.id; });
    linha = linha.concat(contatosDaBase(c, linha));
    linha = linha.map(function (x, i) { return [x, i]; }).sort(function (a, b) { return -cmp(a[0].quando, b[0].quando) || (a[1] - b[1]); }).map(function (x) { return x[0]; });
    var deComb = tarefasDeCombinado();
    var esp = esperaDe(cid);
    var tarefas = linha.filter(function (x) { return x.tipo === "tarefa" && !x.feito && !deComb[x.id] && !(esp && x.id === esp.tarefa_id); });
    var ult = ps.length ? ps[ps.length - 1] : null;
    if (l.espera_proposta && l.espera_proposta.cobrar_em === hoje()) {  /* igual ao servidor: em que parte de Tarefas está a cobrança */
      var dia = itensDoDia(), bl = null;
      Object.keys(dia).forEach(function (k) { var x = dia[k]; if (!bl && x.item.acao.contato_id === cid && x.item.motivo.indexOf("Proposta") >= 0) bl = x.bloco; });
      l = Object.assign({}, l, { espera_proposta: Object.assign({}, l.espera_proposta, { onde: bl ? bl.titulo : "", onde_bloco: bl ? bl.id : "" }) });
    }
    return Object.assign(l, { proposta: propostaDaFicha(cid), cargo: c.cargo, email: c.email, telefone: c.telefone, cidade: c.cidade, empresa: e ? { id: e.id, nome: e.nome } : null, negocios: negs,
      pedidos: { total_12m: total, total_rotulo: dinheiro(total), quantidade: ano.length,
        ultimo: ult ? { data: ult.data, data_rotulo: ddmmaaaa(ult.data), valor_rotulo: dinheiro(ult.valor), dias: diasEntre(ult.data, h), itens: JSON.parse(ult.itens) } : null,
        giro: giroPorProduto(ps.map(function (p) { return { data: p.data, itens: JSON.parse(p.itens) }; }), h),
        lista: ps.slice().reverse().map(function (p) { return { numero: p.numero, data_rotulo: ddmmaaaa(p.data), valor_rotulo: dinheiro(p.valor), situacao: p.situacao, itens: JSON.parse(p.itens) }; }) },
      linha: linha.filter(function (x) { return !(x.tipo === "tarefa" && !x.feito); }), tarefas: tarefas, combinados: combinadosDoCliente(cid), proxima_reuniao: proximaReuniao(cid),
      ultimo_combinado: ultimoCombinado(cid), combinados_vencendo: combinadosVencendo(cid), problema_aberto: problemaAberto(cid), combinado_junto: problemaAberto(cid) ? faltaCumprir(cid) : null, passo_seguinte: passoSeguinte(c), nota_baixa: notaBaixaAberta(cid), contou: oQueContou(c, linha),
      conversas: associados("contato", cid, "conversa").map(function (i) { return { id: i, assunto: um("conversas", i).assunto }; }),
      whatsapp: !!c.telefone && !l.nao_chamar, espera: esp,
      pode_ligar: !!c.telefone && !l.nao_chamar, pode_email: !!c.email && !l.nao_chamar,
      pedir_nota: (function (p) { return { pode: p.pode, motivo: p.motivo }; })(pesquisaNota(cid)),
      outros_contatos: outrosContatos(linha, c.telefone) });
  }
  /* igual a outros_contatos do servidor: dado novo com telefone vira segundo contato no alto da ficha */
  function outrosContatos(linha, principal) {
    var saida = [], vistos = {}; vistos[principal] = true;
    linha.forEach(function (x) {
      var m = x.tipo === "anotacao" && x.titulo === "Dado novo da ficha" ? /,?\s*(\(\d{2}\) \d{4,5}-\d{4})/.exec(x.corpo || "") : null;
      if (m && !vistos[m[1]]) { vistos[m[1]] = true; saida.push({ texto: (x.corpo.slice(0, m.index) + x.corpo.slice(m.index + m[0].length)).trim(), telefone: m[1] }); }
    });
    return saida;
  }
  /* sem próximo passo marcado, o seguinte que já estava na base de clientes (igual a servidor/nucleo.py, passo_seguinte) */
  function passoSeguinte(c) {
    var p = proximoDoCliente(c);
    if (p[0] || p[1] || naoChamarDe(c) || c.etapa === "Encerrado") return null;
    var base = (window.CRM_BASE || {})[(c.email || "").toLowerCase()] || {}, feitos = todos("retornos", function (r) { return r.contato_id === c.id; }).map(function (r) { return r.passo; });
    todos("plano", function (r) { return r.chave === "passos_marcados"; }).forEach(function (r) { feitos = feitos.concat(JSON.parse(r.valor)[c.id] || []); });
    var x = (base.seguintes || []).filter(function (s) { return s.quem === F.vendedor && s.data >= hoje() && feitos.indexOf(s.passo) < 0 && !SENSIVEL.tem(s.passo); })[0];
    return x ? { passo: x.passo, data: x.data, data_rotulo: ddmm(x.data) } : null;
  }
  /* tarefa 12, etapa 5: o que a pessoa contou, para o Antes de ligar (igual a servidor/nucleo.py, o_que_contou) */
  function oQueContou(c, linha) {  /* só o lado pessoal confirmado pela vendedora (decisão de 08/12) */
    if (naoChamarDe(c)) return { itens: [], mais: 0 };
    var saida = [];
    linha.forEach(function (x) { var t = x.corpo; if (x.tipo === "anotacao" && (x.titulo === "Lado pessoal" || x.titulo === "Lembrete (não é tarefa)") && t && !SENSIVEL.texto(t)[1] && saida.indexOf(t) < 0) saida.push(t); });
    var comData = function (t) { return /\b\d{2}\/\d{2}\b/.test(t) ? 0 : 1; }; /* o que tem data vem primeiro */
    saida = saida.map(function (t, i) { return [t, i]; }).sort(function (a, b) { return (comData(a[0]) - comData(b[0])) || (a[1] - b[1]); }).map(function (x) { return x[0]; });
    return { itens: saida.slice(0, 4), mais: Math.max(0, saida.length - 4) };
  }
  /* tarefa 9: "Cliente escreveu" e "Respondeu?" (igual a servidor/nucleo.py, espera_de) */
  var CANAIS_ESCREVEU = { whatsapp: "WhatsApp", ligacao: "ligação", email: "e-mail" };
  function esperaAberta(cid) {
    var a = atividadesDe(cid).reverse();
    for (var i = 0; i < a.length; i++) if (a[i].tipo === "tarefa" && a[i].origem === "mao" && a[i].resultado === "espera" && !a[i].feito) return a[i];
    return null;
  }
  function esperaDe(cid) {
    var t = esperaAberta(cid); if (!t) return null;
    var h = hoje(), depois = atividadesDe(cid).filter(function (a) { return a.id > t.id; });
    var envios = depois.filter(function (a) { return a.resultado === "enviada" || ((a.tipo === "whatsapp" || a.tipo === "email") && a.origem !== "mao"); });
    var resps = depois.filter(function (a) { return a.origem === "mao" && (a.resultado === "resp_nao" || a.resultado === "resp_depois"); });
    var ue = envios.length ? envios[envios.length - 1] : null, ur = resps.length ? resps[resps.length - 1] : null;
    var prom = ue ? PROMESSAS.achar(ue.corpo, ue.quando.slice(0, 10)) : null;
    if (ue && !prom) depois.forEach(function (a) {  /* igual ao servidor (revisor, 23/12): vale o combinado que a promessa pessoal criou */
      if (a.tipo === "tarefa" && a.origem === "whatsapp" && a.quando === ue.quando && (a.corpo || "").indexOf("Promessa no WhatsApp") === 0 && / o que prometeu no WhatsApp$/.test(a.titulo))
        prom = { frase: "o que prometeu no WhatsApp", prazo: a.vence };
    });
    var pergunta = !!ue && !prom && t.vence <= h && (!ur || ue.id > ur.id || ur.resultado === "resp_depois");
    return { tarefa_id: t.id, desde: t.quando, desde_rotulo: ddmm(t.quando) + " às " + t.quando.slice(11, 16), hoje: t.quando.slice(0, 10) === h, hora: t.quando.slice(11, 16),
      pergunta: pergunta, promessa: prom ? prom.frase : "", promessa_prazo: prom ? ddmm(prom.prazo) : "" };
  }
  function clienteEscreveu(cid, b) {
    var c = contato(cid), canal = CANAIS_ESCREVEU[b.canal] ? b.canal : "whatsapp", p = c.nome.split(/\s+/)[0];
    if (esperaAberta(cid)) return { ok: true, mensagem: "Já está marcado que " + p + " espera resposta", desfazer: false };
    grupo("Cliente escreveu", function () {
      var n = negocioAberto(cid);
      novaAtividade("tarefa", "Responder a " + c.nome, "Cliente escreveu (" + CANAIS_ESCREVEU[canal] + "). Espera marcada por você às " + agora().slice(11, 16) + ".", cid, n ? n.id : null,
        { origem: "mao", vence: hoje(), feito: 0, resultado: "espera" });
    });
    return { ok: true, mensagem: "Marcado: " + p + " espera resposta", desfazer: true };
  }
  /* tarefa 11, etapa 2: nota que o cliente deu; de 0 a 6 vira item com prazo de 2 dias úteis (igual a nota_do_cliente) */
  function notaDoCliente(cid, b) {
    var c = contato(cid);
    var n = b.nota;
    if (typeof n !== "number" || n % 1 !== 0 || n < 0 || n > 10) throw new Erro("Escolha a nota de 0 a 10.");
    var nc = naoChamarDe(c), motivo = SENSIVEL.texto(limpo(b.motivo, 500, false, "motivo"))[0], baixa = n <= 6 && !nc; /* quem pediu para não ser chamado não ganha Ligar */
    grupo("Nota registrada", function () {
      var neg = negocioAberto(cid);
      novaAtividade("anotacao", "Nota " + n + " de 10", motivo, cid, neg ? neg.id : null, { origem: "mao", feito: baixa ? 0 : 1, resultado: baixa ? "detrator" : "nota" });
    });
    return { ok: true, desfazer: true, mensagem: "Nota " + n + " registrada" + (baixa ? ": ligar até " + ddmm(ESPERA.prazoProblema(agora())) : nc && n <= 6 ? ". Pediu para não ser chamado: fica só no histórico" : "") };
  }
  /* sobra da tarefa 11: a reclamação registrada na ficha vira problema aberto (igual ao servidor, problema_do_cliente) */
  function problemaDoCliente(cid, b) {
    contato(cid);
    var texto = SENSIVEL.texto(limpo(b.texto, 500, true, "texto da reclamação"))[0];
    grupo("Problema registrado", function () {
      var neg = negocioAberto(cid);
      novaAtividade("anotacao", "Problema aberto", texto, cid, neg ? neg.id : null, { origem: "mao", feito: 0, resultado: "problema" });
    });
    return { ok: true, desfazer: true, mensagem: "Problema registrado: resolver até " + ddmm(ESPERA.prazoProblema(agora())) };
  }
  /* tarefa 11, etapas 3 e 4: pedido da nota, travado como no servidor (igual a pesquisa_nota e pesquisa_mandei) */
  var PEDIR_NOTA_DE = 3, PEDIR_NOTA_ATE = 7; /* igual a servidor/nucleo.py */
  /* porcentagem inteira com o meio para cima (igual a servidor/util.py, porcentagem) */
  function porcentagem(parte, total) { return total ? Math.floor((200 * parte + total) / (2 * total)) : 0; }
  function pesquisaNota(cid) {
    var c = contato(cid), p = c.nome.split(/\s+/)[0], motivo = "";
    if (naoChamarDe(c)) motivo = "Pediu para não ser chamado.";
    else if (!c.telefone) motivo = "Sem WhatsApp na ficha.";
    else if (problemaAberto(cid)) motivo = "Resolva antes o problema aberto.";
    else {
      var l = atividadesDe(cid), h = hoje();
      for (var i = l.length - 1; i >= 0; i--) {
        var a = l[i], d = a.quando.slice(0, 10);
        if (a.resultado === "detrator" && !a.feito) { motivo = "A nota baixa de " + ddmm(d) + " ainda espera sua ligação."; break; }
        if (["pesquisa", "nota", "detrator"].indexOf(a.resultado) >= 0 && diasEntre(d, h) < INTERVALO_PESQUISA_DIAS) {
          motivo = "Você " + (a.resultado === "pesquisa" ? "pediu" : "registrou") + " a nota em " + ddmm(d) + ". A próxima, a partir de " + ddmm(maisDias(d, INTERVALO_PESQUISA_DIAS)) + ".";
          break;
        }
      }
    }
    var texto = "Oi, " + p + "! " + F.vendedor + ", da " + F.empresa + ". Duas perguntas rápidas: de 0 a 10, qual a chance de você nos recomendar a um amigo ou colega? E qual o principal motivo da sua nota?";
    return { pode: !motivo, motivo: motivo, texto: motivo ? "" : texto };
  }
  function pesquisaMandei(cid, b) {
    var c = contato(cid), pq = pesquisaNota(cid);
    if (!pq.pode) throw new Erro(pq.motivo, 409);
    var lt = SENSIVEL.texto(limpo(b.texto, 1500, true, "texto da mensagem")), texto = lt[0];  /* igual ao servidor (tarefa 19) */
    grupo("Pedido da nota registrado", function () {
      var n = negocioDoContato(cid);
      novaAtividade("whatsapp", "Pedido da nota no WhatsApp", texto, cid, n ? n.id : null, { origem: "whatsapp", resultado: "pesquisa" });
    });
    return { ok: true, desfazer: true, mensagem: "Pedido da nota registrado. Quando " + c.nome.split(/\s+/)[0] + " responder, registre a nota" + (lt[1] ? AVISO_GUARDADO : "") + "." };
  }
  function clienteRespondeu(cid, b) {
    var c = contato(cid), r = b.resposta, msg = "";
    if (["sim", "nao", "depois"].indexOf(r) < 0) throw new Erro("Escolha Sim, Não ou Depois.");
    var esp = esperaDe(cid); if (!esp) throw new Erro("Ninguém esperando resposta deste cliente.");
    if (r === "sim" && esp.promessa) throw new Erro("Promessa não é resposta: \"" + esp.promessa + "\" virou combinado até " + esp.promessa_prazo + ".");
    var p = c.nome.split(/\s+/)[0];
    grupo("Respondeu?", function () {
      if (r === "sim") {
        atualizar("atividades", esp.tarefa_id, { feito: 1 });
        novaAtividade("anotacao", "Respondido", "Você marcou que respondeu o que " + p + " pediu.", cid, null, { origem: "mao", resultado: "resp_sim" });
        msg = "Respondido. " + p + " sai da espera";
      } else if (r === "nao") {
        novaAtividade("anotacao", "Ainda sem resposta", "Você marcou que " + p + " continua esperando.", cid, null, { origem: "mao", resultado: "resp_nao" });
        msg = p + " continua esperando";
      } else {
        var am = maisDias(hoje(), 1);
        atualizar("atividades", esp.tarefa_id, { vence: am });
        novaAtividade("anotacao", "Responder depois", "Pergunto de novo em " + ddmm(am) + ".", cid, null, { origem: "mao", resultado: "resp_depois" });
        msg = "Pergunto de novo amanhã";
      }
    });
    return { ok: true, mensagem: msg, desfazer: true };
  }
  function registrarContato(cid, b) {
    var c = contato(cid);
    var tipo = b.tipo; if (["ligacao", "whatsapp", "email", "reuniao", "anotacao"].indexOf(tipo) < 0) throw new Erro("Escolha como foi o contato.");
    var lt = SENSIVEL.texto(limpo(b.texto, 2000, false, "texto")), texto = lt[0], pessoal = lt[1];  /* igual ao servidor (revisor, 22/12) */
    var passo = semPessoal(limpo(b.proximo_passo, 140, false, "próximo passo"), "próximo passo"), data = dataValida(b.proximo_data);
    /* Só anotar não é conversa: fica como Anotação (igual ao servidor) */
    var res = (b.resultado === "sem_resposta" || b.resultado === "respondeu") && tipo !== "anotacao" ? b.resultado : "anotado", notas = [], feito = res === "anotado" ? "Anotado na ficha" : "Contato registrado";
    if (res === "anotado") tipo = "anotacao";
    /* igual ao servidor: quem respondeu cumpre o retorno que já tinha vencido; fica só o que ela escrever de novo */
    var ant = proximoDoCliente(c), vencido = !!ant[1] && ant[1] <= hoje() && (!data || (passo === ant[0] && data === ant[1]));
    var cumpriu = vencido && res === "respondeu", novo = passo !== ant[0] ? passo : "";
    if (data && !passo && ant[1] && ant[1] <= hoje() && res === "respondeu") throw new Erro("Escreva o próximo passo dessa data.");
    var igual = cumpriu ? tarefaIgual(cid, ant[0], ant[1]) : null;
    grupo(feito, function () { feitoFicaNoDia(function () {
      if (res !== "anotado") contatoNovo(cid);
      var n = negocioDoContato(cid);
      novaAtividade(tipo, NOME_TIPO[tipo], texto, cid, n ? n.id : null, { resultado: res });
      if (cumpriu) fecharPasso(cid, novo, igual);
      else if (passo || data) mudarProximoDoCliente(cid, passo || ant[0], data || (vencido ? ant[1] : ""));
      /* igual ao servidor: registrar a ligação feita resolve o "Ligar" da nota baixa */
      notas = tipo === "ligacao" && res === "respondeu" ? atividadesDe(cid).filter(function (a) { return a.resultado === "detrator" && !a.feito; }) : [];
      notas.forEach(function (a) { atualizar("atividades", a.id, { feito: 1 }); });
    }, cumpriu && !naoChamarDe(c) ? [cid, motivoAtraso(ant[1], ant[0]), ant[1]] : null, igual ? "c-" + cid : ""); });
    var sobreRetorno = cumpriu ? ". Retorno de " + ddmm(ant[1]) + " feito" + (novo ? "" : ", sem próximo passo marcado")
      : vencido ? ". O retorno de " + ddmm(ant[1]) + " continua" : "";
    /* usuária de teste (14/12, igual ao servidor): outro contato com a nota baixa esperando diz que a ligação continua esperando */
    var livre = !naoChamarDe(um("contatos", cid));
    var espera = !notas.length && livre && atividadesDe(cid).some(function (a) { return a.resultado === "detrator" && !a.feito; });
    /* igual a _volta_parado: o parado sem resposta diz quando volta para Tarefas */
    if (!cumpriu && !vencido && res === "sem_resposta" && livre && !(passo || data)) {
      var ret = proximoDoCliente(um("contatos", cid))[1], up = ultimoPedido(cid);  /* o retorno da base também conta */
      if (!(ret && ret >= hoje()) && up && !pedidoRecente(up.data, hoje()))
        sobreRetorno = ". Pode voltar para Tarefas a partir de " + ddmm(maisDias(hoje(), REGRAS.intervalo_contatos)) + ", para tentar de novo";
    }
    var r = { ok: true, mensagem: feito + sobreRetorno + (notas.length && livre ? ". A ligação da nota baixa saiu de Tarefas" + aindaAberto(notas[0].id) : espera ? ". A ligação da nota baixa continua esperando" : "") + (pessoal ? AVISO_PESSOAL : ""), desfazer: true };
    var falta = res === "respondeu" ? faltaCumprir(cid) : null;
    if (falta) r.cumprir = falta;
    return r;
  }
  /* contato registrado por engano (iguais a servidor/nucleo.py _contato_para_tirar e tirar_contato) */
  var ROTULOS_REGISTRAR = ["Contato registrado", "Anotado na ficha"];
  function contatoParaTirar(cid) {
    var l = atividadesDe(cid);
    for (var i = l.length - 1; i >= 0; i--) {
      var g = l[i].quando.slice(0, 10) === hoje() ? grupoQueCriou("atividades", l[i].id, ROTULOS_REGISTRAR) : null;
      if (g) return { a: l[i], g: g };
    }
    return null;
  }
  function tirarContato(cid) {
    contato(cid);
    var x = contatoParaTirar(cid), velho = ["", ""];
    if (!x) throw new Erro("Nenhum contato registrado hoje nesta ficha.", 409);
    var antes = proximoDoCliente(um("contatos", cid));
    grupo("Contato tirado", function () {
      var era = reverter(x.g)["contatos" + cid]; if (!era) return;
      var volta = { proximo_passo: era.proximo_passo, proximo_data: era.proximo_data, proximo_desde: era.proximo_desde };
      velho = proximoDoCliente(Object.assign(um("contatos", cid), volta));
      if (!velho[0] || antes[0] || antes[1]) return;
      atualizar("contatos", cid, volta);  /* sem passo nenhum agora, o que o engano tirou volta (igual ao servidor) */
      todos("retornos", function (r) { return r.contato_id === cid && r.vence === velho[1] && r.passo === velho[0] && r.fechado_em.slice(0, 10) === hoje(); }).forEach(function (r) { apagar("retornos", r.id); });
    });
    var passo = proximoDoCliente(um("contatos", cid)), mudou = passo[0] !== antes[0] || passo[1] !== antes[1];
    return { ok: true, desfazer: true, mensagem: (x.a.resultado === "anotado" ? "Anotação tirada" : "Contato tirado")
      + (mudou && passo[0] ? ". Voltou o próximo passo: " + passo[0] : velho[0] && (velho[0] !== passo[0] || velho[1] !== passo[1]) ? ". O próximo passo de agora continua. O de antes era: " + velho[0] + (velho[1] ? ", " + ddmm(velho[1]) : "") : "") };
  }
  function concluirTarefa(id, b) {
    var a = um("atividades", id); if (!a || a.tipo !== "tarefa") throw new Erro("Tarefa não encontrada.", 404);
    grupo("Tarefa feita", function () { feitoFicaNoDia(function () { atualizar("atividades", id, { feito: b.feito === false ? 0 : 1 }); tarefaMudou(id, b.feito !== false); }); });
    var cumprir = b.feito !== false ? passoDaTarefa(id) : null;
    return Object.assign({ ok: true, mensagem: "Tarefa feita", desfazer: true }, cumprir ? { cumprir: cumprir } : {});
  }
  function passoDaTarefa(id) {  /* igual a _passo_da_tarefa */
    function limpa(t) { return semAcento(t).replace(/^[ .]+|[ .]+$/g, ""); }
    var cid = primeiro("atividade", id, "contato"), p = cid ? passoVencido(cid) : "";
    return p && limpa(p) === limpa(um("atividades", id).titulo) ? { passo: true, texto: p, cid: cid, cliente: nomeCliente(um("contatos", cid)) } : null;
  }
  function emailNovo(cid, b) {
    var c = contato(cid); if (!c.email) throw new Erro("Este cliente não tem e-mail no registro.");
    exigirPodeChamar(c);
    var assunto = limpo(b.assunto, 160, true, "assunto"), texto = limpo(b.corpo, 5000, true, "texto do e-mail");
    var lt = SENSIVEL.texto(texto), guardado = lt[0];  /* tarefa 19, igual ao servidor */
    exigirEmailNovo(todos("conversas", function (v) { return v.outro_email.toLowerCase() === c.email.toLowerCase() && v.assunto === assunto; }), guardado, texto);
    grupo("E-mail enviado", function () { feitoFicaNoDia(function () {
      contatoNovo(cid);
      var env = CON.email.enviar("", c.email, assunto, texto, agora());
      compensar("email", "desfazer_envio", { mensagem_id: env.id });
      var cv = inserir("conversas", { gmail_thread_id: env.thread_id, assunto: assunto, categoria: "principal", estado: "aguardando", ultima_em: agora(), outro_nome: c.nome, outro_email: c.email, rascunho: "" });
      associar("conversa", cv, "contato", cid);
      guardarMarca(inserir("mensagens", { conversa_id: cv, externo_id: env.id, de: EU, nome: F.vendedor, quando: agora(), corpo: guardado, minha: 1 }), cv, texto);
      novaAtividade("email", "E-mail: " + assunto, guardado, cid, null, { origem: "gmail", externos: { gmail_thread_id: env.thread_id } });
      marcarCobrado(b.combinado_id);
    }); });
    return comPasso(cid, { ok: true, mensagem: "E-mail enviado" + sufixo("email") + (lt[1] ? AVISO_EMAIL : ""), desfazer: true });
  }
  /* o mesmo texto, no mesmo dia e assunto, não sai duas vezes seguidas (igual ao servidor, _exigir_email_novo; aqui o envio nunca falha) */
  /* tarefa 19, etapa 7, como no servidor: a marca do texto inteiro de cada e-mail enviado, só na memória, nunca guardada.
     Aqui é uma marca simples, sem segredo (auditor, 24/12): a demonstração só tem dados fictícios */
  var MARCA_ENVIADO = {};
  function guardarMarca(mid, cvid, texto) {  /* igual a _guardar_marca: chave da linha, da conversa e do minuto; só as de hoje */
    Object.keys(MARCA_ENVIADO).forEach(function (k) { if (k.split("|")[2].slice(0, 10) !== hoje()) delete MARCA_ENVIADO[k]; });
    MARCA_ENVIADO[mid + "|" + cvid + "|" + um("mensagens", mid).quando] = marcaTexto(texto);  /* o minuto da mensagem gravada (auditor, 24/12) */
  }
  function marcaTexto(t) { var h = 5381; for (var i = 0; i < t.length; i++) h = ((h * 33) ^ t.charCodeAt(i)) >>> 0; return t.length + ":" + h; }
  function exigirEmailNovo(conversas, texto, inteiro) {
    conversas.forEach(function (cv) {
      todos("mensagens", function (m) { return m.conversa_id === cv.id; }, porChaves("quando", "id")).slice(-1).forEach(function (m) {
        var antes = MARCA_ENVIADO[m.id + "|" + m.conversa_id + "|" + m.quando];
        if (m.minha && m.corpo === texto && m.quando.slice(0, 10) === hoje() && inteiro != null && antes && antes !== marcaTexto(inteiro)) return;
        if (m.minha && m.corpo === texto && m.quando.slice(0, 10) === hoje()) throw new Erro("Este e-mail já foi enviado hoje às " + m.quando.slice(11, 16) + ". Para mandar outro, mude o texto.", 409);
      });
    });
  }
  /* enviada a mensagem, a ficha pergunta se o próximo passo está feito (igual ao servidor, _com_passo) */
  function comPasso(cid, r) {
    var passo = proximoDoCliente(um("contatos", cid))[0];
    if (passo) r.cumprir = { passo: true, texto: passo };
    return r;
  }
  function mudarProximo(cid, b) {
    var c = contato(cid), passo = semPessoal(limpo(b.proximo_passo, 140, false, "próximo passo"), "próximo passo"), data = dataValida(b.proximo_data);
    if (b.feito === true) {
      if (b.de && b.de !== proximoDoCliente(c)[0]) throw new Erro("O próximo passo mudou. Confira na ficha.", 409);  /* igual ao servidor */
      return proximoFeito(c, passo, passo ? data : "");
    }
    grupo("Próximo passo salvo", function () { feitoFicaNoDia(function () { mudarProximoDoCliente(cid, passo, data); }); });
    return { ok: true, mensagem: "Próximo passo salvo", desfazer: true };
  }
  function proximoFeito(c, novo, novaData) {
    var pr = proximoDoCliente(c); if (!pr[0]) throw new Erro("Este cliente não tem próximo passo para marcar como feito.");
    var igual = tarefaIgual(c.id, pr[0], pr[1]), venceu = !!pr[1] && pr[1] <= hoje();
    grupo("Próximo passo feito", function () { feitoFicaNoDia(function () { contatoNovo(c.id); fecharPasso(c.id, novo, igual, novaData); },
      venceu && !naoChamarDe(c) ? [c.id, motivoAtraso(pr[1], pr[0]), pr[1]] : null, igual ? "c-" + c.id : ""); });
    var falta = faltaCumprir(c.id);
    return { cumprir: falta || undefined, ok: true, mensagem: "Próximo passo feito" + (novo ? ". Agora: " + novo : "") + (novo && problemaAberto(c.id) ? ". O problema aberto continua na ficha" : ""), desfazer: true };
  }
  function fecharPasso(cid, novo, igual, novaData) {  /* igual a _fechar_passo */
    var c = um("contatos", cid), data = proximoDoCliente(c)[1];
    if (data && data <= hoje() && !igual) guardarRetorno(c, data, null);
    mudarProximoDoCliente(cid, novo, novaData || "");
    if (igual) { atualizar("atividades", igual.id, { feito: 1 }); tarefaMudou(igual.id, true); }
  }
  function whatsapp(cid) {
    var c = contato(cid); exigirPodeChamar(c);
    var s = sugestao("rascunho_whatsapp", "contato", cid), passo = proximoDoCliente(c)[0];
    if (s) return { passo: passo, telefone: c.telefone, texto: s.conteudo.texto, origem: s.origem, fontes: s.fontes, hora: s.hora };
    var p = c.nome.split(" ")[0], e = empresaDe(cid), hist = mensagemPelaHistoria(cid, p);
    if (hist) return { passo: passo, telefone: c.telefone, texto: hist.texto, origem: "Modelo de mensagem", fontes: hist.fontes, hora: "" };
    if (e) return { passo: passo, telefone: c.telefone, texto: "Oi, " + p + "! " + F.vendedor + ", da " + F.empresa + ". Faz um tempo que a gente não se fala e lembrei de vocês. Posso te mandar a tabela atual?", origem: "Modelo de mensagem", fontes: ["Modelo L1, variação B"], hora: "" };
    return { passo: passo, telefone: c.telefone, texto: "Oi, " + p + "! Aqui é a " + F.vendedor + ", da " + F.empresa + ". Passando para saber se posso te ajudar com alguma coisa. Quer ver o que chegou de novo?", origem: "Modelo de mensagem", fontes: ["Modelo C4"], hora: "" };
  }
  var ORDINAL = ["primeira", "segunda", "terceira"], DIA_DA_SEMANA = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"];
  function nomeCobranca(n) { return n <= LIMITE_COBRANCAS ? ORDINAL[n - 1] + " cobrança" : "cobrança a mais (as " + LIMITE_COBRANCAS + " já foram feitas)"; }  /* igual a nome_cobranca */
  function quandoVale(val, h) {  /* igual a quando_vale */
    var falta = diasEntre(h, val);
    if (falta === 0) return "hoje";
    if (falta === 1) return "amanhã, " + ddmm(val);
    if (falta <= 6) return DIA_DA_SEMANA[(new Date(utc(val)).getUTCDay() + 6) % 7] + ", " + ddmm(val);
    return ddmm(val);
  }
  function qualCobranca(cid) {  /* igual a _qual_cobranca */
    var h = hoje(), n0 = propostaACobrar(cid), negs = n0 ? [n0] : [];
    for (var k = 0; k < negs.length; k++) {
      var n = negs[k];
      if (n.etapa_desde < h && !respondeuDesde(cid, desdeDaProposta(cid, n))) {
        var feitas = cobrancasDaProposta(cid, n.etapa_desde, maisDias(h, 1)).feitas;
        return (feitas <= LIMITE_COBRANCAS ? ": cobrança " + feitas + " de " + LIMITE_COBRANCAS + " da proposta" : ": cobrança a mais, as " + LIMITE_COBRANCAS + " já foram feitas") + seNaoResponder(cid);  /* igual ao servidor */
      }
    }
    return "";
  }
  function seNaoResponder(cid) {  /* igual a _se_nao_responder (sobra da usuária de teste, 20/12) */
    var e = esperaDaProposta(um("contatos", cid));
    if (!e || !e.acao) return "";
    var r = e.cobrar_rotulo, q = r === "Hoje" ? "hoje" : r === "Amanhã" ? "amanhã" : "em " + r;
    var faz = { cobrar: "lembra de cobrar " + q, decidir: "pergunta " + q + " se encerra", rever: "pede " + q + " para rever a proposta vencida" }[e.acao];
    return ". Sem resposta, não precisa marcar: Tarefas " + faz;
  }
  function mensagemPelaHistoria(cid, primeiro) {  /* igual a nucleo._mensagem_pela_historia (tarefa 18, etapa 7) */
    var oi = "Oi, " + primeiro + "! " + F.vendedor + ", da " + F.empresa + ". ", pr = problemaAberto(cid);
    if (pr) {  /* igual ao servidor: o pedido do Bling mais recente até o dia do problema (sobra de 19/12) */
      var ped = pedidosDe(cid).filter(function (x) { return x.data < String(pr.desde).slice(0, 10); }), ult = ped[ped.length - 1];  /* revisor (20/12): o do mesmo dia, não */
      var fontes = ["Problema aberto " + pr.quando_rotulo + ": " + String(pr.texto).replace(/\.+$/, "")];
      if (ult) fontes.push("Pedido mais recente antes do dia do problema, no Bling: " + ult.numero + ", de " + ddmm(ult.data));
      return { texto: oi + "Desculpa pelo problema com " + (ult ? "o pedido " + ult.numero + ", de " + ddmm(ult.data) : "o seu pedido") + ". Quero resolver isso com você: pode falar agora?", fontes: fontes };
    }
    var n0 = propostaACobrar(cid), negs = n0 ? [n0] : [];  /* igual ao servidor (revisor, 21/12): a mesma que Tarefas cobra */
    for (var k = 0; k < negs.length; k++) {
      var n = negs[k];
      if (!respondeuDesde(cid, desdeDaProposta(cid, n))) {
        var val = validadeEnviada(cid), vale = val && val >= hoje() ? " A proposta vale até " + quandoVale(val, hoje()) + "." : "";
        var feitas = cobrancasDaProposta(cid, n.etapa_desde, hoje()).feitas;  /* igual ao servidor: a terceira não repete a segunda */
        var oferta = !feitas ? "se ajudar, ajusto quantidade, prazo ou frete." : feitas === 1 ? "quer que eu monte uma opção com outra quantidade ou outro prazo?" : "se não for o momento, me avisa que eu deixo para mais adiante, sem problema.";
        /* igual ao servidor (usuária de teste, 20/12): da segunda em diante, sem se apresentar de novo; a base diz qual cobrança */
        if (n.etapa_desde >= hoje() && String(enviadaEm(cid)).slice(0, 10) !== hoje()) return null;  /* igual ao servidor: movida à mão, sem e-mail */
        if (n.etapa_desde >= hoje()) return { texto: oi + "Te mandei a proposta por e-mail hoje: qualquer dúvida, me chama por aqui.", fontes: ["Proposta de " + ddmm(n.etapa_desde) + ", enviada hoje"] };  /* igual ao servidor */
        return { texto: feitas ? "Oi, " + primeiro + "! Sobre a proposta de " + ddmm(n.etapa_desde) + ": " + oferta + vale
            : oi + "Sobre a proposta de " + dinheiro(n.valor) + " de " + ddmm(n.etapa_desde) + ": " + oferta + vale,
          fontes: ["Proposta de " + ddmm(n.etapa_desde) + ", " + nomeCobranca(feitas + 1)] };
      }
    }
    return null;
  }
  function whatsappAbrir(cid, b) {
    var c = contato(cid); exigirPodeChamar(c);
    if (b.pesquisa === true) { var pq = pesquisaNota(cid); if (!pq.pode) throw new Erro(pq.motivo, 409); } /* igual ao servidor */
    var r = CON.mensageria.preparar(c.telefone, limpo(b.texto, 1500, true, "texto da mensagem"));
    lido("mensageria");   /* o WhatsApp não lê nada: guarda a última conversa aberta */
    return r;
  }
  function whatsappMandei(cid, b) {
    var c = contato(cid); exigirPodeChamar(c);
    var inteiro = limpo(b.texto, 1500, true, "texto da mensagem"), lt = SENSIVEL.texto(inteiro), texto = lt[0], prom = null;  /* igual ao servidor (tarefa 19) */
    grupo("WhatsApp registrado", function () { feitoFicaNoDia(function () {
      contatoNovo(cid);
      var n = negocioDoContato(cid);
      novaAtividade("whatsapp", "Mensagem no WhatsApp", texto, cid, n ? n.id : null, { origem: "whatsapp", resultado: "enviada" });
      if (c.etapa === "Parado") atualizar("contatos", cid, { etapa: c.roteiro === "lojistas" ? "Em retomada" : "Em reativação" });
      var s = achar("sugestoes", { chave: "rascunho_whatsapp:contato:" + cid }); if (s) atualizar("sugestoes", s.id, { estado: "confirmada" });
      marcarCobrado(b.combinado_id);
      prom = PROMESSAS.achar(inteiro, hoje());  /* no texto inteiro; com parte pessoal na frase, o combinado não a guarda (tarefa 19, etapa 7) */
      if (prom) {
        var tc = ("Retornar a " + c.nome.split(/\s+/)[0] + ": " + (SENSIVEL.texto(prom.frase)[1] || SENSIVEL.texto(inteiro.slice(0, Math.max(0, inteiro.indexOf(prom.frase))))[1] ? "o que prometeu no WhatsApp" : prom.frase)).slice(0, 200), nid = n ? n.id : null;
        var aid = novaAtividade("tarefa", tc, "Promessa no WhatsApp" + (prom.vago ? ", prazo posto pelo painel" : ""), cid, nid, { vence: prom.prazo, feito: 0, origem: "whatsapp" });
        inserir("combinados", { evento_id: null, contato_id: cid, negocio_id: nid, quem: "Nós", tipo: "tarefa", texto: tc, data: prom.prazo, atividade_id: aid, cumprido: 0, criado_em: agora() });
      }
    }); });
    return comPasso(cid, { ok: true, mensagem: "Mensagem registrada" + qualCobranca(cid) + (prom ? ". Promessa virou combinado até " + ddmm(prom.prazo) : "") + (lt[1] ? AVISO_GUARDADO : ""), desfazer: true });
  }

  /* ------------------------------------------------------------ Funil */
  function funil(nome) {
    if (!FUNIS[nome]) nome = "lojistas";
    var h = hoje(), aberto = 0;
    var etapas = FUNIS[nome].map(function (et) {
      var negs = todos("negocios", function (n) { return n.funil === nome && n.etapa === et; }, porChaves("etapa_desde", "id")).map(function (n) {
        var cid = primeiro("negocio", n.id, "contato"), dias = diasEntre(n.etapa_desde, h);
        return { id: n.id, titulo: n.titulo, valor: n.valor, valor_rotulo: dinheiro(n.valor), cliente: resumoCliente(cid), dias_na_etapa: dias,
          parado: ["Ativo", "Comprou", "Encerrado"].indexOf(et) < 0 && dias >= REGRAS.dias_sem_movimento, proximo: proximoCombinado(n.id),
          proposta: ["Novo contato", "Em conversa", "Em atendimento"].indexOf(et) >= 0 && !!cid && !naoChamarDe(um("contatos", cid)) };  /* igual ao servidor */
      });
      var v = 0; negs.forEach(function (n) { v += n.valor; });
      if (["Ativo", "Comprou", "Encerrado"].indexOf(et) < 0) aberto += v;
      return { nome: et, valor: v, valor_rotulo: dinheiro(v), quantidade: negs.length, negocios: negs };
    });
    return { funil: nome, funis: Object.keys(FUNIS), etapas: etapas, aberto_rotulo: dinheiro(aberto) };
  }
  function mudarEtapa(n, etapa) {
    var antes = n.etapa;
    atualizar("negocios", n.id, { etapa: etapa, etapa_desde: hoje() });
    var cid = primeiro("negocio", n.id, "contato");
    var aid = inserir("atividades", { tipo: "anotacao", titulo: "Etapa: " + etapa, corpo: n.titulo + ": de " + antes + " para " + etapa + ".", quando: agora(), vence: "", feito: 1, origem: "painel", resultado: "" });
    associarAtividade(aid, cid, n.id);
  }
  function moverNegocio(id, b) {
    var n = um("negocios", id); if (!n) throw new Erro("Negócio não encontrado.", 404);
    if (FUNIS[n.funil].indexOf(b.etapa) < 0) throw new Erro("Etapa desconhecida.");
    if (b.etapa === n.etapa) return { ok: true, mensagem: "Já está em " + b.etapa, desfazer: false };
    grupo("Negócio movido", function () { feitoFicaNoDia(function () { mudarEtapa(n, b.etapa); }); });  /* igual ao servidor: conta no Feito */
    return { ok: true, mensagem: "Movido para " + b.etapa, desfazer: true };
  }
  var MOTIVOS_RECUSA = ["Preço", "Prazo de entrega", "Comprou de outro", "Não precisa agora", "Sem resposta"];
  function resultadoDaProposta(id, c) {  /* igual a nucleo.resultado_da_proposta (tarefa 18, etapa 6) */
    var n = um("negocios", id); if (!n) throw new Erro("Negócio não encontrado.", 404);
    if (n.etapa !== "Proposta enviada" && n.etapa !== "Oferta enviada") throw new Erro("Este negócio não está com proposta enviada.", 409);
    c = c && typeof c === "object" ? c : {};
    var cid = primeiro("negocio", n.id, "contato"), valor, etapa, titulo, msg;
    if (c.resultado === "aceita") {
      valor = String(c.valor == null ? "" : c.valor).trim() ? propCentavos(c.valor) : Math.round(n.valor * 100);
      if (!valor) throw new Erro("Ponha o valor final da venda.");
      var proposto = Math.round(n.valor * 100) || (cid ? ultimaPropostaCentavos(cid) : 0);  /* igual ao servidor: um zero a mais estragava os números; valor zero usa a última proposta */
      if (proposto && valor > 3 * proposto) throw new Erro("O valor final passa de 3 vezes o da proposta (" + propRotulo(proposto) + "): confira.");
      etapa = n.funil === "consumidor" ? "Comprou" : "Ativo"; titulo = "Proposta aceita: " + propRotulo(valor); msg = "Proposta aceita, " + propRotulo(valor);
    } else if (c.resultado === "recusada") {
      if (MOTIVOS_RECUSA.indexOf(c.motivo) < 0) throw new Erro("Escolha o motivo.");
      valor = null; etapa = "Encerrado"; titulo = msg = "Proposta recusada: " + c.motivo.toLowerCase();
    } else throw new Erro("Diga se a proposta foi aceita ou recusada.");
    var c0 = cid ? um("contatos", cid) : null;
    grupo(msg, function () { feitoFicaNoDia(function () {
      if (valor !== null) atualizar("negocios", n.id, { valor: valor / 100 });
      mudarEtapa(um("negocios", n.id), etapa);
      novaAtividade("anotacao", titulo, "", cid, n.id);
      if (c0) clienteDepoisDaProposta(um("contatos", cid), etapa);
    }); });
    return { ok: true, mensagem: msg, desfazer: true };
  }
  function passoSoDaProposta(passo) { passo = passo || ""; return /proposta|or[cç]amento|tabela/i.test(passo) && !/\s(?:e|depois|dps|então|entao|aí|ai)\s|;|,|\+|(?<!\d)\/|\/(?!\d)/i.test(passo); }  /* igual a passo_so_da_proposta */
  function passoDaCobranca(passo) { return /^\s*(cobrar|acompanhar)(?![\wÀ-ú]).*(^|[^\wÀ-ú])proposta($|[^\wÀ-ú])/i.test(passo || "") && passoSoDaProposta(passo); }  /* igual a passo_da_cobranca (revisor, 24/12) */
  function ultimaPropostaCentavos(cid) {  /* igual a _ultima_proposta_centavos */
    var quando = "", valor = 0;
    associados("contato", cid, "conversa").forEach(function (i) {
      var cv = um("conversas", i); if (!cv || cv.origem !== "proposta") return;
      var ms = todos("mensagens", function (m) { return m.conversa_id === cv.id && m.minha; }, porChaves("quando", "id"));
      if (ms.length && ms[ms.length - 1].quando > quando) { quando = ms[ms.length - 1].quando; valor = cv.proposta_centavos || 0; }
    });
    return valor;
  }
  function clienteDepoisDaProposta(c, etapa) {  /* igual a nucleo._cliente_depois_da_proposta */
    if (etapa !== "Encerrado") atualizar("contatos", c.id, { etapa: etapa });
    else if (c.etapa === "Proposta enviada" || c.etapa === "Oferta enviada") atualizar("contatos", c.id, { etapa: pedidosDe(c.id).length ? "Parado" : "Em conversa" });
    if (passoSoDaProposta(proximoDoCliente(um("contatos", c.id))[0])) {
      mudarProximoDoCliente(c.id, "", "");
    }
  }

  /* ------------------------------------------------------------ Pós-reunião */
  function pos(id) {
    receberAnalises();
    var ev = um("eventos", id); if (!ev) throw new Erro("Reunião não encontrada.", 404);
    var cid = eventoCliente(ev), nid = primeiro("evento", id, "negocio"), n = nid ? um("negocios", nid) : (cid ? negocioAberto(cid) : null);
    var s = sugestao("pos_reuniao", "evento", id); if (s && s.estado === "descartada") s = null;
    var t = transcricaoDe(id), falas = t ? JSON.parse(t.falas) : [], conf = conferencia(ev, cid, s, falas);
    if (s) {
      var c = s.conteudo;
      c.combinados = prepararCombinados(c, falas);
      var it = {}; itensComTrecho(c, falas).forEach(function (x) { it[x.chave] = x.falas; });
      ["quer", "objecoes"].forEach(function (campo) {
        if (Array.isArray(c[campo + "_itens"])) c[campo + "_itens"] = c[campo + "_itens"].map(function (x, i) { return [x, i]; }).filter(function (p) { return p[0] && typeof p[0] === "object"; })
          .map(function (p) { return { texto: String(p[0].texto == null ? "" : p[0].texto), falas: it[campo + ":" + p[1]] || [] }; });
      });
      if (c.tarefa && typeof c.tarefa === "object" && !Array.isArray(c.tarefa)) c.tarefa = { titulo: String(c.tarefa.titulo == null ? "" : c.tarefa.titulo), data: String(c.tarefa.data || ""), falas: it["tarefa:0"] || [] };
    }
    return { ficha: fichaDaAnalise(s ? s.conteudo : null, cid ? um("contatos", cid) : null, n), transcricao_origem: t ? t.origem : "",
      evento: { id: ev.id, titulo: ev.titulo, data_rotulo: rotuloDia(ev.inicio), inicio: ev.inicio.slice(11, 16), fim: ev.fim.slice(11, 16), local: ev.local, registrado: !!ev.registrado, passado: jaAconteceu(ev) },
      cliente: resumoCliente(cid), nao_chamar: !!cid && naoChamarDe(um("contatos", cid)), negocio: n ? { id: n.id, titulo: n.titulo, etapa: n.etapa, funil: n.funil } : null, etapas: n ? FUNIS[n.funil] : [], campos: CAMPOS_POS, sugestao: s,
      transcricao: !!t, proposta_livre: primeiroLivre(maisDias(hoje(), 7), 45), criados: todos("combinados", function (k) { return k.evento_id === id; }, porChaves("id")).map(combT), conferencia: conf, proximo_passo: cid ? proximoDoCliente(um("contatos", cid))[0] : "", rascunho_id: rascunhoDoCliente(cid) };
  }
  /* igual a _editado_por_ela (usuária de teste, 24/12): o que ela corrigiu entra como dela, do Painel, e não do Assistente */
  function editadoPorEla(s, q, texto) {
    function semMarca(t) { return t.split(SENSIVEL.MARCA).join(" ").split(/\s+/).join(" ").trim(); }  /* a parte pessoal tirada não conta */
    return semMarca(SENSIVEL.texto(String(s.conteudo[q] || "").trim())[0]) !== semMarca(texto);
  }
  function posConfirmar(id, b) {
    var d = pos(id), ev = um("eventos", id), cid = d.cliente ? d.cliente.id : null, n = d.negocio, campos = b.campos || {}, pessoalPos = 0, pessoalCampos = [];
    var quais = (b.quais || []).filter(function (q) { return CAMPOS_POS.indexOf(q) >= 0; });
    if (!quais.length) throw new Erro("Nada para confirmar.");
    if (d.conferencia && !d.conferencia.bate && quais.length > 1) throw new Erro("A análise não bate com a conversa colada. Confira e confirme campo por campo.");
    if (d.conferencia && !d.conferencia.bate && quais.indexOf("email") >= 0) throw new Erro("Rascunho de e-mail desligado: " + d.conferencia.motivos[0]);
    var s = d.sugestao, ja = {}; (s ? s.gravados : []).forEach(function (q) { ja[q] = 1; });
    quais = quais.filter(function (q) { return !ja[q]; });
    if (!quais.length) return { ok: true, mensagem: "Já estava gravado", desfazer: false };
    /* quem pediu para não ser chamado: sem próximo passo na ficha e sem rascunho de e-mail (igual ao servidor) */
    var livre = !cid || !naoChamarDe(um("contatos", cid)), semRascunho = !livre && quais.indexOf("email") >= 0;
    if (semRascunho) {
      quais = quais.filter(function (q) { return q !== "email"; });
      if (!quais.length) exigirPodeChamar(um("contatos", cid));
    }
    var h = hoje(), origem = s ? "ia" : "painel", nid = n ? n.id : null, cr = { tarefas: 0, eventos: 0, cobrancas: [] }, levado = null, cumprir = null;
    grupo("Reunião registrada", function () { feitoFicaNoDia(function () {  /* a reunião de outro dia também conta no Feito (igual ao servidor) */
      quais.forEach(function (q) {
        var v = campos[q];
        if (q === "resumo" || q === "quer" || q === "objecoes") {
          var texto = limpo(v, 3000, true, { resumo: "resumo", quer: "o que o cliente quer", objecoes: "objeções" }[q]);
          var lp = SENSIVEL.texto(texto); texto = lp[0]; pessoalPos += lp[1];  /* tarefa 19, etapa 6 */
          if (lp[1]) pessoalCampos.push({ resumo: "Resumo", quer: "O que o cliente quer", objecoes: "Objeções" }[q]);  /* igual ao servidor (usuária de teste, 23/12) */
          novaAtividade(q === "resumo" ? "reuniao" : "anotacao", { resumo: ev.titulo, quer: "O que o cliente quer", objecoes: "Objeções" }[q], texto, cid, nid, { origem: s && !editadoPorEla(s, q, texto) ? "ia" : "painel", externos: { google_event_id: ev.google_event_id, quando: ev.inicio.slice(0, 16) } });  /* com a data da reunião (igual ao servidor) */
        } else if (q === "combinados") {
          if (!Array.isArray(v)) throw new Erro("Combinados inválidos.");
          var c2 = criarCombinados(ev, cid, nid, v, !!s);
          cr.tarefas += c2.tarefas; cr.eventos += c2.eventos; cr.cobrancas = cr.cobrancas.concat(c2.cobrancas);
        } else if (q === "etapa") {
          if (!n) throw new Erro("Esta reunião não tem negócio ligado.");
          if (FUNIS[n.funil].indexOf(v) < 0) throw new Erro("Etapa desconhecida.");
          var neg = um("negocios", n.id); if (neg.etapa !== v) mudarEtapa(neg, v);
        } else if (q === "tarefa") {
          v = v || {};
          var tt = limpo(v.titulo, 140, true, "próxima tarefa"), td = dataValida(v.data, true);
          if (SENSIVEL.texto(tt)[1]) throw new Erro("Tire a parte pessoal da próxima tarefa: o painel não guarda dado sensível.");  /* tarefa 19, etapa 6 */
          var igual = tarefaIgual(cid, tt, td);
          if (igual) tt = igual.titulo;
          else { novaAtividade("tarefa", tt, "", cid, nid, { vence: td, feito: 0, origem: origem, externos: { google_event_id: ev.google_event_id } }); cr.tarefas++; cr.proxima = { titulo: tt, data: td }; }
          var pendente = cid && livre ? passoNaoResolvido(cid, tt, d.ficha) : "";
          if (pendente) cumprir = { passo: true, texto: pendente, depois: { passo: tt, data: td } };
          else if (cid && livre) mudarProximoDoCliente(cid, tt, td);
        } else if (q === "email") {
          v = v || {};
          var as = limpo(v.assunto, 160, true, "assunto"), co = limpo(v.corpo, 5000, true, "texto do e-mail");
          guardarRascunho(cid, as, co, ev.inicio.slice(0, 10));
        }
        ja[q] = 1;
      });
      var todosG = CAMPOS_POS.every(function (q) { return ja[q]; });
      if (s) atualizar("sugestoes", s.id, { gravados: JSON.stringify(Object.keys(ja).sort()), estado: todosG ? "confirmada" : "nova" });
      if (todosG || b.encerrar) atualizar("eventos", id, { registrado: 1 });
      /* igual ao servidor: o Confirmar tudo leva junto o que está marcado no bloco da ficha, no mesmo passo do Desfazer */
      var fm = b.ficha && typeof b.ficha === "object" && !Array.isArray(b.ficha) ? b.ficha : null;
      var marcou = !!fm && (fm.etapa === true || ["dados", "pessoal", "lembretes"].some(function (x) { return Array.isArray(fm[x]) && fm[x].length; }));
      if (b.encerrar === true && marcou && d.ficha && cid && s && !ja.ficha) {
        levado = posParaFicha(id, fm); ja.ficha = 1;
      }
    }); });
    var frase = fraseCriado(cr), msg = (quais.length > 1 ? "Reunião registrada" : "Campo gravado") + (frase ? ": " + frase : "");
    if (levado && levado.entrou.length) msg += ". " + levado.mensagem;
    if (pessoalPos) msg += AVISO_PESSOAL;
    if (semRascunho) msg += ". Sem rascunho de e-mail: pediu para não ser chamado";
    if (cumprir && !b.encerrar) msg += ". O próximo passo da ficha continua: " + cumprir.texto;
    var r = { ok: true, mensagem: msg, desfazer: true, gravados: Object.keys(ja).sort(),
      criado: Object.assign({ tarefas: cr.tarefas, eventos: cr.eventos, cobrancas: cr.cobrancas, frase: frase }, cr.proxima ? { proxima: cr.proxima } : {}), ficha_entrou: levado ? levado.entrou : [], pessoal: !!pessoalPos, pessoal_campos: pessoalCampos };
    if (cumprir) r.cumprir = cumprir;
    return r;
  }
  /* o passo que a análise não deu como tratado continua na ficha (igual ao servidor, _passo_que_a_reuniao_nao_resolveu) */
  function passoNaoResolvido(cid, novo, ficha) {
    var passo = proximoDoCliente(um("contatos", cid))[0], ta = ficha && ficha.tarefa_antiga;
    var tratadas = ta ? [ta].concat(ta.outras).map(function (t) { return t.titulo; }) : [];
    var a = Object.keys(palavrasPrincipais(passo)).sort().join(" "), igual = passo === novo || (!!a && a === Object.keys(palavrasPrincipais(novo)).sort().join(" "));
    return passo && !igual && tratadas.indexOf(passo) < 0 ? passo : "";
  }
  /* tarefa 16 (rodada das 4h de 11/12): leva para a ficha o que a vendedora deixou marcado; igual a servidor/nucleo.py pos_para_ficha */
  function posParaFicha(id, b) {
    var d = pos(id), f = d.ficha, cid = d.cliente ? d.cliente.id : null, s = d.sugestao;
    if (!f || !cid || !s) throw new Erro("Não há nada para levar à ficha.");
    var ja = {}; s.gravados.forEach(function (q) { ja[q] = 1; });
    if (ja.ficha) return { ok: true, mensagem: "Já estava na ficha", desfazer: false, cliente_id: cid, entrou: [] };
    if (b.dispensar === true) {  /* não quero levar (igual ao servidor) */
      ja.ficha = 1;
      grupo("Nada levado para a ficha", function () { atualizar("sugestoes", s.id, { gravados: JSON.stringify(Object.keys(ja).sort()) }); });
      return { ok: true, mensagem: "Certo. Na ficha fica só o registro da reunião", desfazer: true, cliente_id: cid, entrou: [] };
    }
    if (d.conferencia && !d.conferencia.bate) throw new Erro("A análise não bate com a conversa. Confira antes de levar para a ficha.");
    function marcados(nome, lista) {
      var v = b[nome]; if (!Array.isArray(v)) return [];
      var u = {}; v.forEach(function (i) { if (typeof i === "number" && i % 1 === 0 && i >= 0 && i < lista.length) u[i] = 1; });
      return Object.keys(u).map(Number).sort(function (a, c) { return a - c; }).map(function (i) { return lista[i]; });
    }
    var ev = um("eventos", id), nid = d.negocio ? d.negocio.id : null, quando = ev.inicio.slice(0, 16), entrou = [], marcadosN = { etapa: false, pessoal: 0, lembretes: 0, dados: 0 }, extras = [];
    /* rodada das 5h de 11/12: o registro da reunião é um passo próprio; o Desfazer volta só o que foi levado à ficha */
    if (!ja.resumo) {
      var resumo = String(s.conteudo.resumo || "").trim();
      if (resumo && !SENSIVEL.tem(resumo)) {
        grupo("Reunião registrada na linha do tempo", function () {
          novaAtividade("reuniao", ev.titulo, resumo, cid, nid, { origem: "ia", externos: { quando: quando, google_event_id: ev.google_event_id } });
          ja.resumo = 1;
          atualizar("sugestoes", s.id, { gravados: JSON.stringify(Object.keys(ja).sort()) });
        });
        entrou.push("Registro da reunião na linha do tempo"); extras.push("o registro da reunião");
      }
    }
    grupo("Levado para a ficha", function () {
      if (b.etapa === true && f.etapa) { atualizar("contatos", cid, { etapa: f.etapa.sugerida }); entrou.push("Etapa: " + f.etapa.sugerida); marcadosN.etapa = true; }
      /* marcar na revisão e tocar em Levar para a ficha já é o sim dela: o lado pessoal entra confirmado (igual ao servidor) */
      [["Dado novo da ficha", "dados"], ["Lado pessoal", "pessoal"], ["Lembrete (não é tarefa)", "lembretes"]].forEach(function (p) {
        marcados(p[1], f[p[1]]).forEach(function (texto) {
          if (SENSIVEL.tem(texto)) return; /* dado sensível continua descartado */
          novaAtividade("anotacao", p[0], texto, cid, nid, { origem: "ia", externos: { quando: quando } });
          entrou.push(p[0] + ": " + texto); marcadosN[p[1]]++;
        });
      });
      /* a ficha não manda mais fazer o que a conversa já resolveu (visita marcada): o próximo passo vira a tarefa da análise */
      var prox = proximoDaAnalise(cid, f, s, ja);
      if (prox) { mudarProximoDoCliente(cid, prox[0], prox[1]); entrou.push("Próximo passo: " + prox[0]); extras.push("o próximo passo"); }
      /* sessão das 10h de 14/12: o que virou de cada tarefa que já estava aberta fica na linha do tempo (igual ao servidor) */
      var antigas = textosTarefasAntigas(f.tarefa_antiga).filter(function (x) { return !SENSIVEL.tem(x); });
      antigas.slice().reverse().forEach(function (texto) {  /* de trás para a frente: a linha do tempo fica na ordem da revisão */
        novaAtividade("anotacao", TITULO_TAREFA_ANTIGA, texto, cid, nid, { origem: "ia", externos: { quando: quando } });
      });
      antigas.forEach(function (texto) { entrou.push(TITULO_TAREFA_ANTIGA + ": " + texto); });
      if (antigas.length) extras.push(antigas.length === 1 ? "o que virou da tarefa de antes da conversa" : "o que virou das " + antigas.length + " tarefas de antes da conversa");
      ja.ficha = 1;
      atualizar("sugestoes", s.id, { gravados: JSON.stringify(Object.keys(ja).sort()) });
    });
    return { ok: true, mensagem: mensagemLevado(marcadosN, extras), desfazer: true, cliente_id: cid, entrou: entrou };
  }
  /* igual a servidor/nucleo.py textos_tarefas_antigas: "Título. O que virou dela", uma por tarefa que já estava aberta */
  var TITULO_TAREFA_ANTIGA = "Tarefa de antes da conversa";
  function textosTarefasAntigas(ta) {
    if (!ta) return [];
    return [ta].concat(ta.outras || []).filter(function (t) { return t.titulo.trim(); })
      .map(function (t) { return t.nota.trim() ? (t.titulo + ". " + t.nota).trim() : t.titulo.trim(); });
  }
  /* igual a servidor/nucleo.py mensagem_levado: o número é só o que ela marcou; registro e próximo passo vêm pelo nome */
  function mensagemLevado(m, extras) {  /* por tipo: "a etapa, 2 do lado pessoal e 1 lembrete" (igual ao servidor) */
    var partes = (m.etapa ? ["a etapa"] : []).concat(m.dados ? [m.dados === 1 ? "1 dado novo" : m.dados + " dados novos"] : [], m.pessoal ? [m.pessoal + " do lado pessoal"] : [],
      m.lembretes ? [m.lembretes === 1 ? "1 lembrete" : m.lembretes + " lembretes"] : [], extras);
    if (!partes.length) return "Levado para a ficha: nenhum item marcado";
    return "Levado para a ficha: " + (partes.length === 1 ? partes[0] : partes.slice(0, -1).join(", ") + " e " + partes[partes.length - 1]);
  }
  /* igual a servidor/nucleo.py pessoal_confirmar: o lado pessoal "a confirmar" vira confirmado ou sai da ficha */
  function pessoalConfirmar(aid, b) {
    var a = um("atividades", aid);
    if (!a || a.tipo !== "anotacao" || a.titulo !== "Lado pessoal, a confirmar") throw new Erro("Não há lado pessoal a confirmar aqui.", 404);
    if (b.confirmar === true) {
      grupo("Lado pessoal confirmado", function () { atualizar("atividades", aid, { titulo: "Lado pessoal" }); });
      return { ok: true, mensagem: "Confirmado na ficha", desfazer: true };
    }
    if (b.confirmar === false) {
      grupo("Lado pessoal tirado da ficha", function () { apagar("atividades", aid); });
      return { ok: true, mensagem: "Tirado da ficha", desfazer: true };
    }
    throw new Erro("Diga se confirma ou não.");
  }
  /* igual a servidor/nucleo.py _proximo_da_analise */
  function proximoDaAnalise(cid, f, s, ja) {
    var ta = f.tarefa_antiga, t = s.conteudo.tarefa;
    if (!ta || ja.tarefa || !t || typeof t !== "object" || Array.isArray(t)) return null;
    var titulo = String(t.titulo || "").trim().slice(0, 140), data;
    try { data = dataValida(t.data, false); } catch (e) { return null; }
    if (!titulo || !data || SENSIVEL.tem(titulo)) return null;
    var c = um("contatos", cid);
    return proximoDoCliente(c)[0] === ta.titulo && !naoChamarDe(c) ? [titulo, data] : null;
  }
  function conversaPrincipal(cid) {
    var conv = null;
    (cid ? associados("contato", cid, "conversa") : []).forEach(function (i) { var c = um("conversas", i); if (c && c.categoria === "principal" && c.origem !== "proposta" && (!conv || c.ultima_em > conv.ultima_em)) conv = c; });
    return conv;
  }
  function rascunhoDoCliente(cid) { var conv = conversaPrincipal(cid); return conv && conv.rascunho ? conv.id : null; }  /* igual a _rascunho_do_cliente */
  function guardarRascunho(cid, assunto, texto, dia) {
    var conv = conversaPrincipal(cid);
    if (conv) { atualizar("conversas", conv.id, { rascunho: texto, estado: "precisa", rascunho_dia: dia || "" }); return conv.id; }
    var c = cid ? um("contatos", cid) : null;
    var id = inserir("conversas", { gmail_thread_id: "", assunto: assunto, categoria: "principal", estado: "precisa", ultima_em: agora(), outro_nome: c ? c.nome : "", outro_email: c ? c.email : "", rascunho: texto, rascunho_dia: dia || "" });
    if (cid) associar("conversa", id, "contato", cid);
    return id;
  }
  function posDescartar(id) {
    var s = pos(id).sugestao; if (!s) throw new Erro("Não há sugestão para descartar.");
    grupo("Sugestão descartada", function () { atualizar("sugestoes", s.id, { estado: "descartada" }); });
    return { ok: true, mensagem: "Sugestão descartada. Nada foi gravado", desfazer: true };
  }
  function posConcluir(id) {
    if (!um("eventos", id)) throw new Erro("Reunião não encontrada.", 404);
    grupo("Reunião marcada como registrada", function () { feitoFicaNoDia(function () { atualizar("eventos", id, { registrado: 1 }); }); });
    return { ok: true, mensagem: "Reunião marcada como registrada", desfazer: true };
  }

  /* ------------------------------------------------------------ Números */
  /* tarefa 6, etapa 3: [feitos até a data, que venceram] entre ini e ate (regra explicada no servidor, retornos_em_dia) */
  function retornosEmDia(tarefas, clientes, ini, ate, detalhe) {
    var itens = tarefas.filter(function (t) { return t.resultado !== "espera" && !(t.feito && !t.feito_em); })
      .map(function (t) { var f = t.feito ? t.feito_em.slice(0, 10) : ""; return [t.vence, f, "", t.rotulo || t.titulo || "", f, t.contato_id || null, false]; });
    clientes.forEach(function (c) {
      var saiu = c[2] && c[2] <= ate ? c[2] : "", dia = saiu && saiu < c[0] ? saiu : c[0], tem = c[1].indexOf(dia) >= 0;
      var depois = c[1].filter(function (d) { return d > dia && d <= ate; }).sort();
      itens.push([c[0], tem ? dia : "", saiu, c[3] || "", tem ? "" : (depois[0] || ""), c.length > 4 ? c[4] : null, (c[5] || []).indexOf(tem ? dia : depois[0]) >= 0]);
    });
    var emDia = 0, venceram = 0, lista = [];
    itens.forEach(function (x) {
      if (!(ini <= x[0] && x[0] <= ate)) return;
      var feita = !!x[1] && x[1] <= x[0];
      if (feita || (x[2] && x[2] > x[0]) || (!x[2] && x[0] < ate)) {
        venceram++; if (feita) emDia++;
        lista.push({ titulo: x[3], data: ddmm(x[0]), situacao: feita ? (x[6] ? "Em dia: tentou, sem resposta" : "Em dia") : (x[4] && x[4] <= ate ? (x[6] ? "Tentou" : "Feito") + " em " + ddmm(x[4]) + ", depois do dia: não conta como em dia" : "Atrasado"), em_dia: feita, contato_id: x[5], v: x[0] });
      }
    });
    /* com detalhe, a lista dos que contaram (igual ao servidor) */
    if (detalhe) return lista.sort(function (a, b) { return a.v < b.v ? -1 : a.v > b.v ? 1 : (a.titulo < b.titulo ? -1 : a.titulo > b.titulo ? 1 : 0); })
      .map(function (x) { return { titulo: x.titulo, data: x.data, situacao: x.situacao, em_dia: x.em_dia, contato_id: x.contato_id }; });
    return [emDia, venceram];
  }
  /* um lugar só para trocar o próximo passo: o retorno que sai da ficha fica guardado (igual ao servidor) */
  function mudarProximoDoCliente(cid, passo, data) {
    var c = um("contatos", cid), ant = proximoDoCliente(c);
    if (passo || data) exigirPodeChamar(c);  /* tirar o próximo passo sempre pode */
    var corrigida = c.proximo_desde.slice(0, 10) === hoje();  /* marcada e trocada no mesmo dia: correção (igual ao servidor) */
    if (ant[1] && ant[1] !== data && !corrigida && retornoConta(c) && !tarefaDoRetorno(cid, ant[0], ant[1]))
      inserir("retornos", { contato_id: cid, vence: ant[1], passo: ant[0], fechado_em: agora() });
    var mudou = { proximo_passo: passo, proximo_data: data };
    if (data !== ant[1]) mudou.proximo_desde = agora();
    atualizar("contatos", cid, mudou);
    if (passo) { var pm = plano(hoje(), "passos_marcados", {}); pm[cid] = (pm[cid] || []).concat([passo]); definirPlano(hoje(), "passos_marcados", pm); }
  }
  function retornoConta(c) { return !naoChamarDe(c) && c.etapa !== "Encerrado"; }
  function tarefaDoRetorno(cid, passo, data) { return atividadesDe(cid).some(function (a) { return a.tipo === "tarefa" && a.vence === data && a.titulo === passo; }); }
  /* [data do retorno, datas dos contatos, dia em que saiu da ficha ou ""] (igual ao servidor) */
  function retornosDeClientes() {
    var datas = {};
    function contatosDe(cid) {
      if (!datas[cid]) {  /* [datas dos contatos, as datas em que ela só tentou] (igual ao servidor) */
        var dias = {}; atividadesDe(cid).filter(eContato).forEach(function (a) { var d = a.quando.slice(0, 10); (dias[d] = dias[d] || []).push(a); });
        datas[cid] = [Object.keys(dias), Object.keys(dias).filter(function (d) { return soTentouHoje(dias[d]); })];
      }
      return datas[cid];
    }
    function rotulo(cid, passo) { var c = um("contatos", cid); return (c ? nomeCliente(c) : "Cliente") + (passo ? ": " + passo : ""); }
    var saida = todos("retornos").map(function (r) { var d = contatosDe(r.contato_id); return [r.vence, d[0], r.fechado_em.slice(0, 10), rotulo(r.contato_id, r.passo), r.contato_id, d[1]]; });
    todos("contatos").forEach(function (c) {
      var pr = proximoDoCliente(c);
      if (pr[1] && retornoConta(c) && !tarefaDoRetorno(c.id, pr[0], pr[1])) saida.push([pr[1], contatosDe(c.id)[0], "", rotulo(c.id, pr[0]), c.id, contatosDe(c.id)[1]]);
    });
    return saida;
  }
  function textoRetornos(r, ant, periodoAnt) {
    var frase = r[1] ? "Feitos no prazo: " + porcentagem(r[0], r[1]) + "% dos que venceram até hoje." : "Nenhum retorno venceu neste mês ainda.";
    return frase + " " + periodoAnt + ": " + (ant[1] ? porcentagem(ant[0], ant[1]) + "%." : "nenhum venceu.");
  }
  /* tarefa 6, etapa 5: os períodos da evolução, do mais novo para o mais antigo (igual ao servidor, periodos_evolucao) */
  function periodosEvolucao(h) {
    function fimDoMes(d) { return maisDias(maisDias(d.slice(0, 8) + "28", 4).slice(0, 8) + "01", -1); }
    function nomeMes(d) { return MESES_L[+d.slice(5, 7) - 1]; }
    var quinzenas = [], meses = [], d = h, i, ini, fim;
    for (i = 0; i < 4; i++) {
      ini = d.slice(0, 8) + (d.slice(8, 10) <= "15" ? "01" : "16");
      fim = ini.slice(8, 10) === "01" ? d.slice(0, 8) + "15" : fimDoMes(d); if (fim > h) fim = h;
      var inteira = fim === (ini.slice(8, 10) === "01" ? ini.slice(0, 8) + "15" : fimDoMes(ini));
      quinzenas.push([(ini === fim ? String(+ini.slice(8, 10)) : (+ini.slice(8, 10)) + " a " + (+fim.slice(8, 10))) + " de " + nomeMes(ini) + (inteira ? "" : ", até hoje"), ini, fim]);
      d = maisDias(ini, -1);
    }
    d = h;
    for (i = 0; i < 3; i++) {
      ini = d.slice(0, 8) + "01"; fim = fimDoMes(d); var fimMes = fim; if (fim > h) fim = h;
      var nm = nomeMes(ini);
      meses.push([nm.charAt(0).toUpperCase() + nm.slice(1) + (fim === h && fim !== fimMes ? ", até dia " + (+fim.slice(8, 10)) : ""), ini, fim]);
      d = maisDias(ini, -1);
    }
    return { quinzenas: quinzenas, meses: meses };
  }
  /* tarefa 6, etapa 6: o mês até hoje contra o mesmo período do mês passado, em uma frase (igual ao servidor, frase_placar) */
  function frasePlacar(pos, posA, resp, respA, ret, retA, periodoAnt) {
    function veredito(a, b, menorMelhor) { return a === b ? "igual" : ((a < b) === !!menorMelhor ? "melhor" : "pior"); }
    var p = [], a, b;
    if (pos[1] && posA[1]) p.push("compraram " + pos[0] + " de " + pos[1] + " clientes ativos (" + porcentagem(pos[0], pos[1]) + "%), contra " + posA[0] + " de " + posA[1] + " (" + porcentagem(posA[0], posA[1]) + "%)");
    else p.push("clientes que compraram, sem dado para comparar");
    if (resp.length && respA.length) { a = ESPERA.mediana(resp); b = ESPERA.mediana(respA); var ra = ESPERA.rotuloTempo(a), rb = ESPERA.rotuloTempo(b); p.push("tempo de resposta " + (ra === rb ? "igual" : veredito(a, b, true)) + " (" + ra + " contra " + rb + ")"); }
    else p.push("tempo de resposta sem dado para comparar");
    if (ret[1] && retA[1]) p.push(retornosNoPrazo(ret[0], ret[1]) + ", contra " + retA[0] + " de " + retA[1]);
    else p.push("retornos no prazo sem dado para comparar");
    return "Comparado com " + periodoAnt + ": " + p.join("; ") + ".";
  }
  function retornosNoPrazo(feitos, venceram) {  /* igual ao servidor, retornos_no_prazo */
    if (venceram === 1) return feitos ? "o único retorno foi feito no prazo" : "o único retorno não foi feito no prazo";
    if (!feitos) return "nenhum dos " + venceram + " retornos foi feito no prazo";
    return feitos === venceram ? "os " + venceram + " retornos foram feitos no prazo" : feitos + " de " + venceram + " retornos no prazo";
  }
  /* usuária de teste (15/12): a primeira linha de Números responde se o mês está melhor ou pior (igual ao servidor, resposta_do_mes) */
  function respostaDoMes(vend, vendAnt, ma, faltam) {
    var d = Math.round(vend * 100) - Math.round(vendAnt * 100);
    var f = d ? "Você vendeu " + dinheiro(Math.abs(d) / 100) + " a " + (d > 0 ? "mais" : "menos") + " que nos mesmos dias de " + ma + "." : "Você vendeu o mesmo que nos mesmos dias de " + ma + ".";
    return f + (faltam ? " " + plural(faltam, "cliente ativo", "clientes ativos") + " ainda não " + (faltam === 1 ? "comprou" : "compraram") + " neste mês." : "");
  }
  function numeros() {
    var h = hoje(), mi = h.slice(0, 8) + "01", af = maisDias(mi, -1), ai = af.slice(0, 8) + "01";
    var mes = MESES_L[+h.slice(5, 7) - 1], ma = MESES_L[+af.slice(5, 7) - 1];
    /* mesmo período do mês anterior: do dia 1 até o mesmo dia de hoje (ou o último dia, se o mês for mais curto) */
    var aa = ai.slice(0, 8) + h.slice(8, 10); if (aa > af) aa = af;
    var periodoAnt = aa.slice(8, 10) === "01" ? "1 de " + ma : "1 a " + (+aa.slice(8, 10)) + " de " + ma;
    var peds = todos("pedidos"), dono = {};
    peds.forEach(function (p) { dono[p.id] = primeiro("pedido", p.id, "contato"); });
    function conjunto(f) { var s = {}; peds.forEach(function (p) { if (dono[p.id] && f(p)) s[dono[p.id]] = 1; }); return Object.keys(s).length; }
    function ativos(d) { return conjunto(function (p) { return pedidoRecente(p.data, d); }); }
    function compraram(a, b) { return conjunto(function (p) { return a <= p.data && p.data <= b; }); }
    function contatosN(a, b) { return todos("atividades", eContato).filter(function (x) { var d = x.quando.slice(0, 10); return a <= d && d <= b && x.origem !== "bling"; }).length; }
    function vendido(a, b) { var s = 0; peds.forEach(function (p) { if (a <= p.data && p.data <= b) s += p.valor; }); return s; }
    /* 10/12 14h (sobra da vendedora): o valor vendido em reais vem primeiro, contra o MESMO período do mês anterior */
    var vend = vendido(mi, h), vendAnt = vendido(ai, aa);
    /* 10/12 14h (sobra da vendedora): a diferença em reais vem pronta, em centavos inteiros, igual ao servidor */
    function difVendido(agora, antes) {
      var d = (Math.round(agora * 100) - Math.round(antes * 100)) / 100;
      if (d === 0) return "Igual ao mesmo período.";
      return dinheiro(Math.abs(d)) + " " + (d > 0 ? "a mais" : "a menos") + ".";
    }
    /* 10/12 15h (sobra da vendedora): "Clientes ativos" no mesmo dia do mês anterior; a palavra vai junto do número */
    /* 10/12 16h (sobra da vendedora): quantidade diz "a mais" ou "a menos", igual ao servidor */
    function difQtd(a, b) { return a === b ? " Igual." : " " + Math.abs(a - b) + " a " + (a > b ? "mais" : "menos") + "."; }
    /* tarefa 6, etapa 2: positivação, a parte dos clientes ativos que comprou no mês (igual ao servidor) */
    var at = ativos(h), atA = ativos(aa), cp = compraram(mi, h), cpA = compraram(ai, aa);
    var positivacao = cp + " de " + at + " clientes ativos (" + porcentagem(cp, at) + "%). " + periodoAnt + ": " + cpA + " de " + atA + " (" + porcentagem(cpA, atA) + "%).";
    /* quem está ativo e ainda não comprou no mês, para chamar pela ficha (igual ao servidor) */
    var ultimo = {};
    peds.forEach(function (p) { var d = dono[p.id]; if (d && p.data <= h && p.data > (ultimo[d] || "")) ultimo[d] = p.data; });
    var faltam = Object.keys(ultimo).map(Number).sort(function (a, b) { return ultimo[a] < ultimo[b] ? -1 : ultimo[a] > ultimo[b] ? 1 : a - b; })
      .map(function (cid) { var c = um("contatos", cid), d = ultimo[cid];
        return d < mi && pedidoRecente(d, h) && c && !naoChamarDe(c) && c.etapa !== "Encerrado" ? { id: cid, nome: nomeCliente(c), ultimo: "Último pedido há " + plural(diasEntre(d, h), "dia", "dias") } : null; })
      .filter(Boolean);
    var convs = {}, principais = {};  /* só conversas de cliente, como a Caixa (igual ao servidor) */
    todos("conversas", function (cv) { return cv.categoria === "principal"; }).forEach(function (cv) { principais[cv.id] = 1; });
    todos("mensagens", null, porChaves("quando", "id")).forEach(function (m) { if (principais[m.conversa_id]) (convs[m.conversa_id] = convs[m.conversa_id] || []).push(m); });
    function respostas(a, b) { var r = []; Object.keys(convs).forEach(function (k) { r = r.concat(ESPERA.temposDeResposta(convs[k], a, b, jornada())); }); return r; }
    var resp = respostas(mi, h), respA = respostas(ai, aa);
    /* a tarefa diz de quem é e abre a ficha (igual ao servidor) */
    var tarefas = todos("atividades", function (x) { return x.tipo === "tarefa"; }).map(function (t) {
      var cid = primeiro("atividade", t.id, "contato"), c = cid ? um("contatos", cid) : null;
      return Object.assign({}, t, { rotulo: c ? nomeCliente(c) + ": " + t.titulo : t.titulo, contato_id: cid || null });
    }), clientesR = retornosDeClientes();
    var ret = retornosEmDia(tarefas, clientesR, mi, h), retA = retornosEmDia(tarefas, clientesR, ai, aa), retLista = retornosEmDia(tarefas, clientesR, mi, h, true);
    /* tarefa 6, etapa 5: evolução dos três números do placar (igual ao servidor) */
    function linhaEvolucao(x) {
      var at = ativos(x[2]), cp = compraram(x[1], x[2]), rt = retornosEmDia(tarefas, clientesR, x[1], x[2]), rs = respostas(x[1], x[2]);
      return { periodo: x[0], positivacao: at ? porcentagem(cp, at) + "%" : "Sem dado", positivacao_de: at ? cp + " de " + at : "",
        retornos: rt[1] ? rt[0] + " de " + rt[1] : "Nenhum venceu", resposta: rs.length ? ESPERA.rotuloTempo(ESPERA.mediana(rs)) : "Nenhuma mensagem" };
    }
    var pe = periodosEvolucao(h), evolucao = { quinzenas: pe.quinzenas.map(linhaEvolucao), meses: pe.meses.map(linhaEvolucao),
      resumo: frasePlacar([cp, at], [cpA, atA], resp, respA, ret, retA, periodoAnt) };
    var nums = [
      { nome: "Vendido no mês", valor: dinheiro(vend), unidade: "", comparacao: periodoAnt + ": " + dinheiro(vendAnt) + ". " + difVendido(vend, vendAnt), definicao: "Soma dos valores dos pedidos de 01/" + h.slice(5, 7) + " até hoje." },
      { nome: "Clientes ativos", valor: ativos(h), unidade: "clientes", comparacao: "Em " + (+aa.slice(8, 10)) + " de " + ma + ": " + plural(ativos(aa), "cliente", "clientes") + "." + difQtd(ativos(h), ativos(aa)), definicao: "Clientes diferentes com pelo menos um pedido nos últimos " + REGRAS.dias_parado + " dias, contados até hoje." },
      { nome: "Compraram no mês", valor: compraram(mi, h), unidade: "clientes", comparacao: periodoAnt + ": " + plural(compraram(ai, aa), "cliente", "clientes") + "." + difQtd(compraram(mi, h), compraram(ai, aa)), definicao: "Clientes diferentes com pelo menos um pedido de 01/" + h.slice(5, 7) + " até hoje. A porcentagem é a parte dos clientes ativos que comprou no mês; a do mês passado usa os clientes ativos em " + (+aa.slice(8, 10)) + " de " + ma + ".", positivacao: positivacao, faltam: faltam },
      { nome: "Contatos registrados", valor: contatosN(mi, h), unidade: "contatos", comparacao: periodoAnt + ": " + plural(contatosN(ai, aa), "contato", "contatos") + "." + difQtd(contatosN(mi, h), contatosN(ai, aa)), definicao: "Ligações, mensagens, e-mails e reuniões gravados no painel neste mês, também as tentativas. Só anotar não conta." },
      /* tarefa 6, etapa 4: tempo de resposta em horas de expediente, o do meio (igual ao servidor) */
      { nome: "Tempo de resposta", valor: resp.length ? ESPERA.rotuloTempo(ESPERA.mediana(resp)) : "Nenhuma mensagem", unidade: "",
        comparacao: (resp.length ? "Conta " + plural(resp.length, "resposta", "respostas") + ", só no seu horário de trabalho." : "Nenhuma resposta neste mês ainda.") + " " + periodoAnt + ": " + (respA.length ? ESPERA.rotuloTempo(ESPERA.mediana(respA)) + "." : "nenhuma resposta."),
        definicao: "Da primeira mensagem do cliente até a sua resposta, contando só o seu horário de trabalho (Bem-estar), por isso pode ser menor que a espera da Caixa, que conta as horas corridas. Vale o tempo do meio: metade das suas respostas do mês saiu mais rápido. Entram as respostas de 01/" + h.slice(5, 7) + " até hoje, só nos e-mails de clientes da Caixa de entrada. O WhatsApp fica de fora: o painel não lê as mensagens, e a espera que você marca à mão não tem a hora exata." },
      /* usuária de teste (13/12): o número diz "a de b" (igual ao servidor) */
      { nome: "Retornos em dia", valor: ret[1] ? ret[0] + " de " + ret[1] : "Nenhum", unidade: "", comparacao: textoRetornos(ret, retA, periodoAnt), itens: retLista,
        definicao: "Tarefas e retornos dos clientes com data de 01/" + h.slice(5, 7) + " até hoje. O retorno do cliente conta como feito quando você registra um contato com ele no dia combinado; a tarefa, quando é marcada feita até a data. Os de hoje só contam depois de feitos. Mensagens esperando resposta ficam de fora: vão no tempo de resposta. Tentar contato sem resposta também conta; Só anotar, não. Feito depois da data conta como atrasado. Os atrasados estão em Tarefas, em Retornos atrasados e em Tarefas avulsas." }];
    /* quem falta comprar vem logo depois do vendido (igual ao servidor) */
    nums.splice(1, 0, nums.splice(nums.map(function (n) { return n.nome; }).indexOf("Compraram no mês"), 1)[0]);
    return { resposta: respostaDoMes(vend, vendAnt, ma, faltam.length), titulo: "Números de " + mes, periodo: "De " + ddmmaaaa(mi) + " a " + ddmmaaaa(h) + ". Compara com " + periodoAnt + ".", numeros: nums, evolucao: evolucao, vendido_rotulo: dinheiro(vend), vendido_ant_rotulo: dinheiro(vendAnt),
      funis: Object.keys(FUNIS).map(function (nome) { var f = funil(nome); return { funil: nome, aberto_rotulo: f.aberto_rotulo, etapas: f.etapas.map(function (e) { return { nome: e.nome, valor: e.valor, valor_rotulo: e.valor_rotulo, quantidade: e.quantidade }; }) }; }) };
  }
  function conexoes() {
    var s = ["pedidos", "email", "agenda", "mensageria", "crm_externo"].map(function (k) { var d = DESC[k]; return { chave: k, sistema: d.sistema, resumo: d.resumo, estado: CON[k].estado, le: d.le, grava: d.grava, ia: d.ia, passos: d.passos }; });
    var d = DESC.sugestoes; s.push({ chave: "sugestoes", sistema: d.sistema, resumo: d.resumo, estado: SUG.estado, le: d.le, grava: d.grava, ia: d.ia, passos: d.passos });
    /* 10/12 14h (vendedora, 12h): cada cartão diz em palavras se funciona e a hora da SUA última resposta */
    s.forEach(function (x) { var r = situacaoConexao(x.chave, x.estado); x.funciona = r[0]; x.situacao = r[1]; });
    return { sistemas: s, resumo: resumoConexoes(s), sincronizado_em: (S.sincronizado_em || "").slice(11, 16), docs: "docs/conexoes.md" };
  }
  /* 10/12 15h (sobra da vendedora): uma frase no topo diz se está tudo certo hoje, tirada dos mesmos cartões */
  function resumoConexoes(s) {
    function juntar(n) { return n.length === 1 ? n[0] : n.slice(0, -1).join(", ") + " e " + n[n.length - 1]; }
    var at = s.filter(function (x) { return x.funciona === "Desligada" || x.funciona === "Ainda não respondeu"; });
    if (at.length) return { ok: false, texto: at.length + " " + (at.length === 1 ? "conexão precisa" : "conexões precisam") + " de atenção: " +
      juntar(at.map(function (x) { return x.sistema + " (" + x.funciona.toLowerCase() + ")"; })) + "." };
    /* 10/12 17h (vendedora, parada desde as 15h): sem "HubSpot ainda não é usado", que confundia; a conexão que não é usada fica só no cartão dela */
    return { ok: true, texto: "Tudo funcionando hoje." };
  }
  /* 10/12 15h: sem o selo "Simulado" ao lado de "Funcionando"; a palavra diz as duas coisas uma vez só */
  function situacaoConexao(chave, estado) {
    var l = (S.lidos || {})[chave] || "", quando = l ? (l.slice(0, 10) === hoje() ? "hoje, " : ddmm(l.slice(0, 10)) + ", ") + l.slice(11, 16) : "";
    var funcionando = estado === "simulado" ? "Funcionando (dados de teste)" : "Funcionando";
    if (estado === "desligado") return ["Desligada", "Não lê nada."];
    if (chave === "crm_externo") return ["Ainda não usada", "Não lê nem grava nada por enquanto."];
    if (chave === "mensageria") return [funcionando, quando ? "Última conversa aberta: " + quando : "Ainda nenhuma conversa aberta."];
    if (!quando) return ["Ainda não respondeu", "Ainda sem leitura."];
    return [funcionando, "Última leitura: " + quando];
  }
  function temPartePessoal(c) {  /* igual a nucleo.tem_parte_pessoal: só sim ou não, nada é guardado */
    var t = c.texto;
    if (typeof t !== "string" || t.length > 10000) throw new Erro("Texto inválido.");
    return { pessoal: !!t.trim() && SENSIVEL.texto(t)[1] > 0 };
  }
  function busca(q) {
    q = semAcento(q).trim();
    if (q.length < 2) return { clientes: [], empresas: [], emails: [] };
    var cl = [], em = [], ml = [];
    todos("contatos").forEach(function (c) { if (semAcento(c.nome + " " + c.email).indexOf(q) >= 0) cl.push({ id: c.id, nome: c.nome, detalhe: empresaDe(c.id) ? nomeCliente(c) : c.email }); });
    todos("empresas").forEach(function (e) { if (semAcento(e.nome).indexOf(q) >= 0) em.push({ id: e.id, nome: e.nome, contato_id: primeiro("empresa", e.id, "contato"), detalhe: e.cidade }); });
    todos("conversas", null, porChaves("-ultima_em", "id")).forEach(function (cv) { if (semAcento(cv.assunto + " " + cv.outro_nome + " " + cv.outro_email).indexOf(q) >= 0) ml.push({ id: cv.id, nome: cv.assunto, detalhe: cv.outro_nome || cv.outro_email }); });
    return { clientes: cl.slice(0, 6), empresas: em.slice(0, 6), emails: ml.slice(0, 6) };
  }
  function desfazer() {
    var r = desfazerRegistro();
    if (!r[0]) return { ok: false, mensagem: "Nada para desfazer" };
    r[1].forEach(function (c) { var alvo = c.conector === "sugestoes" ? SUG : CON[c.conector]; if (alvo && alvo[c.acao]) { if (c.acao === "mudar_evento") alvo.mudar_evento(c.dados.event_id, c.dados.campos); else alvo[c.acao](c.dados); } });
    guardar();
    return { ok: true, mensagem: "Desfeito: " + r[0] };
  }

  /* ------------------------------------------------------------ transcrição (igual a servidor/transcricao.py) */
  var TR = (function () {
    var EXT = ["vtt", "srt", "txt", "md", "docx"], LIMITE = 1024 * 1024, LIMITE_FALAS = 4000;
    var R_LEG = /^\s*((?:\d{1,2}:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?)\s*-->\s*((?:\d{1,2}:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?)/;
    var R_TAG = /<[^>]+>/g, R_VOZ = /<v(?:\.[^\s>]+)*\s+([^>]+)>/;
    var NOME = "[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9 .'()\\-_/&]{0,39}?", HORA = "(?:\\d{1,2}:)?\\d{1,2}:\\d{2}";
    var R_FAL = new RegExp("^(" + NOME + ")\\s*:\\s+(\\S.*)$"), R_FAL_SO = new RegExp("^(" + NOME + ")\\s*:\\s*$");
    var R_HF = new RegExp("^[\\[(]?(" + HORA + ")[\\])]?\\s*[-]?\\s*(" + NOME + ")\\s*:\\s*(.*)$");
    var R_FH = new RegExp("^(" + NOME + ")\\s+[\\[(]?(" + HORA + ")[\\])]?\\s*$");
    var R_HT = new RegExp("^[\\[(](" + HORA + ")[\\])]\\s*(\\S.*)$");
    var NAO = { http: 1, https: 1, obs: 1, nota: 1, atencao: 1, "atenção": 1, ps: 1, assunto: 1, data: 1, local: 1, "transcrição": 1, transcricao: 1 };
    var DOCG = /(^|[^\d])(\d{3}\.?\d{3}\.?\d{3}-?\d{2}|\d{2}\.?\d{3}\.?\d{3}\/?\d{4}-?\d{2})(?!\d)/g;
    function segundos(t) { var p = String(t).trim().split(/[.,]/)[0].split(":").map(function (x) { return parseInt(x, 10); }); while (p.length < 3) p.unshift(0); p = p.slice(-3); return p[0] * 3600 + p[1] * 60 + p[2]; }
    function fmt(s) { if (s == null) return ""; s = Math.floor(s); function d(n) { return (n < 10 ? "0" : "") + n; } return d(Math.floor(s / 3600)) + ":" + d(Math.floor((s % 3600) / 60)) + ":" + d(s % 60); }
    function pareceFalante(n) { n = n.trim(); if (!n || n.split(/\s+/).length > 5) return false; if (NAO[n.toLowerCase()]) return false; return ".!?,;".indexOf(n.charAt(n.length - 1)) < 0; }
    function limpar(t) { return t.replace(R_TAG, "").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&nbsp;/g, " ").replace(/\s+/g, " ").trim(); }
    function separar(t) { var m = R_FAL.exec(t); if (m && pareceFalante(m[1])) return [m[1].trim(), m[2].trim()]; return [null, t]; }
    function juntar(tr) {
      var s = [];
      tr.forEach(function (t) {
        if (!t.texto) return;
        if (s.length && s[s.length - 1].falante === t.falante && (t.falante !== null || s[s.length - 1].texto.split(/\s+/).length < 60)) { s[s.length - 1].texto = (s[s.length - 1].texto + " " + t.texto).trim(); return; }
        s.push({ inicio: t.inicio, falante: t.falante, texto: t.texto });
      });
      return s;
    }
    function legenda(texto) {
      var L = texto.replace(/\r\n/g, "\n").replace(/\r/g, "\n").split("\n"), tr = [], i = 0, n = L.length, ultimo = null;
      while (i < n) {
        var m = R_LEG.exec(L[i]);
        if (!m) { i++; continue; }
        var inicio = segundos(m[1]); i++;
        var corpo = [];
        while (i < n && L[i].trim() && !R_LEG.test(L[i])) { corpo.push(L[i]); i++; }
        if (corpo.length && i < n && R_LEG.test(L[i]) && /^\d+$/.test(corpo[corpo.length - 1].trim())) corpo.pop();
        var bruto = corpo.map(function (c) { return c.trim(); }).join(" "), falante = null, voz = R_VOZ.exec(bruto);
        if (voz) falante = voz[1].trim();
        var lp = limpar(bruto);
        if (lp.indexOf(">>") === 0) { lp = lp.replace(/^[> ]+/, "").trim(); ultimo = null; }
        if (falante === null) { var sp = separar(lp); falante = sp[0]; lp = sp[1]; }
        if (lp.indexOf("- ") === 0) lp = lp.slice(2).trim();
        if (falante === null) falante = ultimo; else ultimo = falante;
        if (lp) tr.push({ inicio: inicio, falante: falante, texto: lp });
      }
      var sr = [];
      tr.forEach(function (t) { if (sr.length && sr[sr.length - 1].texto === t.texto && sr[sr.length - 1].falante === t.falante) return; sr.push(t); });
      return juntar(sr);
    }
    function tirarMd(l) {
      return l.replace(/^\s{0,3}#{1,6}\s+/, "").replace(/^\s{0,3}>\s?/, "").replace(/^\s{0,3}[-*+]\s+/, "").replace(/(\*\*|__)(.+?)\1/g, "$2")
        .replace(/(?<![\p{L}\p{N}_])[*_](.+?)[*_](?![\p{L}\p{N}_])/gu, "$1").replace(/`/g, "");
    }
    function texto(t, md) {
      var L = t.replace(/\r\n/g, "\n").replace(/\r/g, "\n").split("\n"), tr = [], atual = null, m;
      function fechar() { if (atual && atual.texto) tr.push(atual); atual = null; }
      L.forEach(function (bruta) {
        var l = limpar(md ? tirarMd(bruta) : bruta);
        if (!l) { if (atual && atual.falante === null && atual.inicio === null) fechar(); return; }
        if (md && /^[-=*_]{3,}$/.test(l)) return;
        m = R_HF.exec(l); if (m && pareceFalante(m[2])) { fechar(); atual = { inicio: segundos(m[1]), falante: m[2].trim(), texto: m[3].trim() }; return; }
        m = R_FH.exec(l); if (m && pareceFalante(m[1])) { fechar(); atual = { inicio: segundos(m[2]), falante: m[1].trim(), texto: "" }; return; }
        m = R_HT.exec(l); if (m) { fechar(); var sp = separar(m[2].trim()); atual = { inicio: segundos(m[1]), falante: sp[0], texto: sp[1] }; return; }
        m = R_FAL.exec(l); if (m && pareceFalante(m[1])) { fechar(); atual = { inicio: null, falante: m[1].trim(), texto: m[2].trim() }; return; }
        m = R_FAL_SO.exec(l); if (m && pareceFalante(m[1])) { fechar(); atual = { inicio: null, falante: m[1].trim(), texto: "" }; return; }
        if (atual === null) atual = { inicio: null, falante: null, texto: l }; else atual.texto = (atual.texto + " " + l).trim();
      });
      fechar();
      var s = [];
      tr.forEach(function (t) { if (s.length && t.falante && s[s.length - 1].falante === t.falante) s[s.length - 1].texto += " " + t.texto; else s.push(t); });
      return s;
    }
    function formatoDe(nome) {
      var ext = nome.indexOf(".") >= 0 ? nome.split(".").pop().toLowerCase() : "";
      if (EXT.indexOf(ext) < 0) {
        var dica = ["mp3", "mp4", "m4a", "wav", "ogg", "webm", "mov"].indexOf(ext) >= 0 ? " Este arquivo é áudio ou vídeo: o painel lê só o texto da transcrição." : (ext === "pdf" ? " Para PDF, copie o texto e use Colar o texto." : "");
        throw new Erro("Este tipo de arquivo não dá para ler. Use vtt, srt, txt, md ou docx." + dica);
      }
      return ext;
    }
    function bruto(t, formato) {
      if (!t.trim()) throw new Erro("A transcrição está vazia.");
      t = t.replace(DOCG, "$1[documento omitido]");
      var primeira = t.replace(/^[﻿ \t\r\n]+/, "").slice(0, 10).toUpperCase();
      var blocos = t.split(/\r\n|\r|\n/).slice(0, 400).some(function (l) { return R_LEG.test(l); });
      var tr = (formato === "vtt" || formato === "srt" || primeira.indexOf("WEBVTT") === 0 || (formato === "txt" && blocos)) ? legenda(t) : texto(t, formato === "md");
      if (!tr.length) throw new Erro("Não achei nenhuma fala na transcrição.");
      if (tr.length > LIMITE_FALAS) throw new Erro("A transcrição é longa demais para o painel.");
      return tr.map(function (x, i) { return { id: "f" + (i + 1), inicio: x.inicio != null ? fmt(x.inicio) : "", falante: x.falante || "", texto: x.texto }; });
    }
    function decodificar(b) {
      if (b.length >= 2 && ((b[0] === 0xff && b[1] === 0xfe) || (b[0] === 0xfe && b[1] === 0xff))) return new TextDecoder(b[0] === 0xff ? "utf-16le" : "utf-16be").decode(b.subarray(2));
      try { return new TextDecoder("utf-8", { fatal: true }).decode(b); } catch (e) { return new TextDecoder("windows-1252").decode(b); }
    }
    function deBase64(s) {
      s = String(s || "");
      if (!/^[A-Za-z0-9+/]*={0,2}$/.test(s) || s.length % 4) throw new Erro("Não deu para ler o arquivo.");
      var bin = atob(s), b = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) b[i] = bin.charCodeAt(i);
      return b;
    }
    function arquivo(nome, b, textoDocx) {
      if (b.length > LIMITE) throw new Erro("O arquivo passou de 1 MB.");
      var f = formatoDe(nome);
      if (f === "docx" && typeof textoDocx !== "string") throw new Erro("Não deu para ler este arquivo do Word. Abra no Word, salve como texto (.txt) e tente de novo.");
      return [f, bruto(f === "docx" ? textoDocx : decodificar(b), f)];
    }
    /* .docx sem biblioteca: lê o zip, descompacta word/document.xml e tira os parágrafos */
    function entidades(t) { return t.replace(/&(#x[0-9a-f]+|#\d+|amp|lt|gt|quot|apos);/gi, function (m, e) { var l = e.toLowerCase(); return l === "amp" ? "&" : l === "lt" ? "<" : l === "gt" ? ">" : l === "quot" ? "\"" : l === "apos" ? "'" : String.fromCodePoint(l.charAt(1) === "x" ? parseInt(l.slice(2), 16) : parseInt(l.slice(1), 10)); }); }
    function paragrafos(xml) {
      var linhas = [], rp = /<(?:\w+:)?p(?=[\s>\/])[^>]*?(?:\/>|>([\s\S]*?)<\/(?:\w+:)?p>)/g, m;
      while ((m = rp.exec(xml))) {
        var dentro = m[1] || "", partes = [], rt = /<(?:\w+:)?(t|br|cr|tab)(?=[\s>\/])[^>]*?(?:\/>|>([\s\S]*?)<\/(?:\w+:)?t>)/g, x;
        while ((x = rt.exec(dentro))) { if (x[1] === "t") partes.push(entidades(x[2] || "")); else if (x[1] === "tab") partes.push(" "); else partes.push("\n"); }
        linhas.push(partes.join(""));
      }
      return linhas.join("\n");
    }
    function lerDocx(b) {
      var erro = new Erro("Não deu para ler este arquivo do Word. Abra no Word, salve como texto (.txt) e tente de novo.");
      var v = new DataView(b.buffer, b.byteOffset, b.byteLength), fim = -1;
      for (var i = b.length - 22; i >= Math.max(0, b.length - 66000); i--) if (v.getUint32(i, true) === 0x06054b50) { fim = i; break; }
      if (fim < 0) return Promise.reject(erro);
      var n = v.getUint16(fim + 10, true), p = v.getUint32(fim + 16, true);
      for (var k = 0; k < n && p + 46 <= b.length; k++) {
        if (v.getUint32(p, true) !== 0x02014b50) break;
        var met = v.getUint16(p + 10, true), tam = v.getUint32(p + 20, true), nl = v.getUint16(p + 28, true), el = v.getUint16(p + 30, true), cl = v.getUint16(p + 32, true), loc = v.getUint32(p + 42, true);
        var nome = new TextDecoder().decode(b.subarray(p + 46, p + 46 + nl));
        if (nome === "word/document.xml") {
          var ini = loc + 30 + v.getUint16(loc + 26, true) + v.getUint16(loc + 28, true), dados = b.subarray(ini, ini + tam);
          if (met === 0) return Promise.resolve(paragrafos(new TextDecoder().decode(dados)));
          if (met !== 8 || typeof DecompressionStream === "undefined") return Promise.reject(erro);
          var ds = new Blob([dados]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
          return new Response(ds).arrayBuffer().then(function (ab) { if (ab.byteLength > 8 * LIMITE) throw erro; return paragrafos(new TextDecoder().decode(new Uint8Array(ab))); }, function () { throw erro; });
        }
        p += 46 + nl + el + cl;
      }
      return Promise.reject(erro);
    }
    function duracao(f) { var m = 0; f.forEach(function (x) { if (x.inicio) m = Math.max(m, segundos(x.inicio)); }); return m; }
    function falantes(f) { var s = []; f.forEach(function (x) { if (x.falante && s.indexOf(x.falante) < 0) s.push(x.falante); }); return s; }
    function resolver(falas, t) {
      if (!t || typeof t !== "object" || Array.isArray(t)) return [];
      var ids = {}; falas.forEach(function (f) { ids[f.id] = 1; });
      if (typeof t.fala === "string") return ids[t.fala] ? [t.fala] : [];
      if (Array.isArray(t.falas)) return t.falas.filter(function (x) { return typeof x === "string" && ids[x]; }).slice(0, 20);
      var a, b;
      try { a = segundos(String(t.inicio == null ? "" : t.inicio)); b = segundos(String(t.fim || (t.inicio == null ? "" : t.inicio))); } catch (e) { return []; }
      if (isNaN(a) || isNaN(b)) return [];
      var ch = falas.filter(function (f) { return f.inicio; }), s = [];
      ch.forEach(function (f, i) { var ini = segundos(f.inicio), prox = i + 1 < ch.length ? segundos(ch[i + 1].inicio) : ini + 3600; if (ini <= b && prox > a) s.push(f.id); });
      return s.slice(0, 20);
    }
    return { EXT: EXT, LIMITE: LIMITE, bruto: bruto, arquivo: arquivo, deBase64: deBase64, lerDocx: lerDocx, duracao: duracao, falantes: falantes, resolver: resolver, formatoDe: formatoDe };
  })();

  /* tarefa 10: espera em horas de expediente; a noite, o almoço e o fim de semana não contam (igual a servidor/espera.py) */
  var ESPERA = (function () {
    function mn(hhmm) { return +hhmm.slice(0, 2) * 60 + +hhmm.slice(3, 5); }
    function janelas(j) {
      var ini = mn(j.inicio), fim = mn(j.fim), a = j.almoco || {};
      if (a.inicio && a.fim) return [[ini, Math.min(fim, mn(a.inicio))], [Math.max(ini, mn(a.fim)), fim]];
      return [[ini, fim]];
    }
    function ms(q) { return Date.UTC(+q.slice(0, 4), +q.slice(5, 7) - 1, +q.slice(8, 10), +q.slice(11, 13), +q.slice(14, 16)); }
    function minutosExpediente(desde, ate, j) {
      var a = ms(desde), b = ms(ate);
      if (b <= a) return 0;
      var js = janelas(j), total = 0, DIA = 86400000;
      var da = Math.floor(a / DIA) * DIA, db = Math.floor(b / DIA) * DIA;
      for (var dia = da; dia <= b; dia += DIA) {
        var sem = new Date(dia).getUTCDay();
        if (sem === 0 || sem === 6) continue;
        var de = dia === da ? (a - dia) / 60000 : 0, at = dia === db ? (b - dia) / 60000 : 1440;
        js.forEach(function (w) { total += Math.max(0, Math.min(w[1], at) - Math.max(w[0], de)); });
      }
      return total;
    }
    /* igual a servidor/espera.py validar_jornada: devolve o horário arrumado ou a frase do problema */
    function validarJornada(j) {
      function hora(v) { var s = String(v == null ? "" : v).trim(); return /^\d{2}:\d{2}$/.test(s) && +s.slice(0, 2) <= 23 && +s.slice(3) <= 59 ? s : null; }
      if (!j || typeof j !== "object" || Array.isArray(j)) return "Horário inválido.";
      var ini = hora(j.inicio), fim = hora(j.fim);
      if (!ini) return "Escreva o começo no formato 08:30.";
      if (!fim) return "Escreva o fim no formato 08:30.";
      if (mn(fim) - mn(ini) < 60) return "O fim tem que ser pelo menos 1 hora depois do começo.";
      var novo = { inicio: ini, fim: fim }, a = j.almoco;
      if (a) {
        if (typeof a !== "object" || Array.isArray(a)) return "Horário inválido.";
        var ai = hora(a.inicio), af = hora(a.fim);
        if (!ai) return "Escreva o começo do almoço no formato 08:30.";
        if (!af) return "Escreva o fim do almoço no formato 08:30.";
        if (!(mn(ini) < mn(ai) && mn(ai) < mn(af) && mn(af) < mn(fim))) return "O almoço tem que começar e acabar dentro do horário de trabalho.";
        novo.almoco = { inicio: ai, fim: af };
      }
      return novo;
    }
    var LIMITE_ATRASO_H = 4, PRAZO_PROBLEMA_DIAS = 2; /* igual a servidor/espera.py */
    function prazoProblema(desde) {  /* igual a prazo_problema */
      var dia = desde.slice(0, 10);
      for (var n = 0; n < PRAZO_PROBLEMA_DIAS; n++) dia = PROMESSAS.diaUtilSeguinte(dia);
      return dia;
    }
    function rotuloHorario(m) { return (m < 60 ? m + " min" : Math.floor(m / 60) + " h") + " do seu horário"; }
    function comHorario(rel, m) { var h = rotuloHorario(m); return rel.replace("Espera há ", "") + " do seu horário" === h ? "" : h; } /* igual a com_horario */
    function atrasada(desde, ag, j) { return minutosExpediente(desde, ag, j) >= LIMITE_ATRASO_H * 60; }
    function rotulo(m) { return m < 60 ? "esperando há " + m + " min" : "esperando há " + Math.floor(m / 60) + " h"; }
    function espera(desde, ag, j) { var m = minutosExpediente(desde, ag, j); return { desde: desde, minutos: m, rotulo: rotulo(m) }; }
    function daConversa(msgs) {
      var um_ = -1;
      msgs.forEach(function (m, i) { if (m.minha) um_ = i; });
      var dele = msgs.slice(um_ + 1).filter(function (m) { return !m.minha; });
      return { desde: dele.length ? dele[0].quando : null, seguidas: dele.length };
    }
    /* tarefa 14: tempo de relógio desde a mensagem sem resposta, o que a tela mostra (igual a servidor/espera.py) */
    function minutosReais(desde, ag) { return Math.max(0, Math.floor((ms(ag) - ms(desde)) / 60000)); }
    function rotuloReal(m) {
      if (m < 60) return "Espera há " + m + " min";
      if (m < 1440) return "Espera há " + Math.floor(m / 60) + " h";
      var d = Math.floor(m / 1440); return "Espera há " + d + (d === 1 ? " dia" : " dias");
    }
    function esperaReal(desde, ag) { var m = minutosReais(desde, ag); return { minutos: m, rotulo: rotuloReal(m) }; }
    /* tarefa 10, etapa 7: espera marcada à mão não tem a hora exata da mensagem (igual a servidor/espera.py) */
    function esperaAproximada(desde, ag) { var r = esperaReal(desde, ag); return { minutos: r.minutos, rotulo: r.minutos < 60 ? "Espera há menos de 1 h" : r.rotulo.replace("Espera há ", "Espera há cerca de ") }; }
    /* tarefa 6, etapa 4: tempo de resposta (igual a servidor/espera.py: tempos_de_resposta, mediana, rotulo_tempo) */
    function temposDeResposta(msgs, ini, ate, j) {
      var saida = [], desde = null;
      msgs.forEach(function (m) {
        if (!m.minha) { desde = desde || m.quando; return; }
        if (desde) { var d = m.quando.slice(0, 10); if (ini <= d && d <= ate) saida.push(minutosExpediente(desde, m.quando, j)); desde = null; }
      });
      return saida;
    }
    function mediana(v) {
      v = v.slice().sort(function (a, b) { return a - b; });
      if (!v.length) return null;
      var meio = Math.floor(v.length / 2);
      return v.length % 2 ? v[meio] : Math.floor((v[meio - 1] + v[meio]) / 2);
    }
    function rotuloTempo(m) { return m < 60 ? m + " min" : Math.floor((m + 30) / 60) + " h"; }
    return { temposDeResposta: temposDeResposta, mediana: mediana, rotuloTempo: rotuloTempo, minutosExpediente: minutosExpediente, validarJornada: validarJornada, atrasada: atrasada, rotuloHorario: rotuloHorario, comHorario: comHorario, prazoProblema: prazoProblema, LIMITE_ATRASO_H: LIMITE_ATRASO_H, rotulo: rotulo, espera: espera, daConversa: daConversa, minutosReais: minutosReais, rotuloReal: rotuloReal, esperaReal: esperaReal, esperaAproximada: esperaAproximada };
  })();
  /* tarefa 9: promessa vaga vira combinado com prazo (igual a servidor/promessas.py) */
  var PROMESSAS = (function () {
    var PROM = /(?<![a-z])(te retorno|lhe retorno|retorno pra voce|retorno para voce|ja te retorno|vou verificar|vou ver com|vou ver isso|vou ver e|vou checar|vou confirmar|estamos verificando|estou verificando|to verificando|vou conferir|te aviso|te dou retorno)(?![a-z])/;
    var DIAS = ["segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo"];
    var RDIA = /(?<![a-z])(ate|na|no|para|pra)\s+(?:a\s+|o\s+)?(segunda|terca|quarta|quinta|sexta|sabado|domingo)(?![a-z])/;
    var RDATA = /(?<!\d)(\d{1,2})\/(\d{1,2})(?:\/(\d{4}))?(?!\d)/;
    var SEPARA = /(?<=[.!?])\s+|\n+/;
    function sa(t) { return String(t || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase(); }
    function ms(d) { return Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10)); }
    function iso(x) { return new Date(x).toISOString().slice(0, 10); }
    function mais(d, n) { return iso(ms(d) + n * 86400000); }
    function semana(d) { return (new Date(ms(d)).getUTCDay() + 6) % 7; }  /* segunda = 0, como no Python */
    function diaUtilSeguinte(h) { var d = mais(h, 1); while (semana(d) >= 5) d = mais(d, 1); return d; }
    function data(a, m, d) { var x = new Date(Date.UTC(a, m - 1, d)); return x.getUTCFullYear() === a && x.getUTCMonth() === m - 1 && x.getUTCDate() === d ? iso(x.getTime()) : ""; }
    function prazo(f, h) {
      var m = RDATA.exec(f);
      if (m) {
        var dia = +m[1], mes = +m[2], ano = m[3] ? +m[3] : +h.slice(0, 4), d = data(ano, mes, dia);
        if (d && !m[3] && d < h) d = data(ano + 1, mes, dia);
        if (d) return d;
      }
      m = RDIA.exec(f);
      if (m) { var n = ((DIAS.indexOf(m[2]) - semana(h)) % 7 + 7) % 7 || 7; return mais(h, n); }
      if (/(?<![a-z])amanha(?![a-z])/.test(f)) return mais(h, 1);
      if (/(?<![a-z])(hoje|ainda hoje)(?![a-z])/.test(f)) return h;
      return "";
    }
    function achar(texto, h) {
      var fr = String(texto == null ? "" : texto).split(SEPARA);
      for (var i = 0; i < fr.length; i++) {
        var n = sa(fr[i]);
        if (PROM.test(n)) { var p = prazo(n, h); return { frase: fr[i].trim(), prazo: p || diaUtilSeguinte(h), vago: !p }; }
      }
      return null;
    }
    return { achar: achar, diaUtilSeguinte: diaUtilSeguinte, prazo: prazo, SEPARA: SEPARA };
  })();
  /* ------------------------------------------------------------ filtro de dado pessoal sensível (igual a servidor/sensivel.py)
     saúde, religião, política, vida sexual, origem racial: a frase não é guardada nem vai para a IA; o que volta da IA é conferido de novo */
  var SENSIVEL = (function () {
    var MARCA = "[trecho pessoal descartado]";
    var TERMOS = ["saude", "doenca*", "doente*", "adoec*", "medico", "medicos", "meu medico", "minha medica", "a medica mandou", "consulta medica", "medicament*", "tomando remedio*", "tomo remedio*", "tomar remedio*", "tomou remedio*", "remedio para pressao", "remedio pra pressao", "remedio de pressao", "remedio controlado", "remedios controlados", "remedio para dormir", "remedio pra dormir", "fui ao hospital", "fui no hospital", "fui pro hospital", "foi ao hospital", "foi pro hospital", "foi para o hospital", "estou no hospital", "esta no hospital", "ta no hospital", "to no hospital", "levando ela no hospital", "levando ele no hospital", "levar ela no hospital", "levar ele no hospital", "hospitaliz*", "internad*", "internacao", "esta na uti", "ta na uti", "foi pra uti", "foi para a uti", "saiu da uti", "pronto socorro", "pronto-socorro", "cirurgi*", "operei", "fiz uma operacao", "vou fazer uma operacao", "vai fazer uma operacao", "operacao no joelho", "quimio*", "radioterapia", "dialise", "hemodialise", "cancer", "tumor*", "metastase", "leucemia", "oncolog*", "fiz exame*", "fiz um exame", "fiz uns exames", "fazer exame*", "tirar sangue", "tirei sangue", "tirou sangue", "tira sangue", "tiro sangue", "tiraram sangue", "tirando sangue", "tirado sangue", "doar sangue", "doei sangue", "doou sangue", "doando sangue", "doador de sangue", "doadora de sangue", "tomo sangue", "toma sangue", "tomei sangue", "tomou sangue", "tomar sangue", "tomando sangue", "sangramento*", "hemorrag*", "transfus*", "hemograma*", "gastrite*", "ulcera*", "exame de sangue", "exames de sangue", "de sangue", "urina", "de fezes", "exame do coracao", "exames do coracao", "resultado do exame", "resultado dos exames", "exame medico", "exames medicos", "diagnostic*", "tratamento medico", "tratamento de saude", "em tratamento", "problema no coracao", "problema de coracao", "problemas no coracao", "problemas de coracao", "cardiac*", "cardiolog*", "infarto", "enfarte", "avc", "derrame", "pressao alta", "pressao baixa", "hipertens*", "diabet*", "insulina", "colesterol", "depressao", "depressiv*", "ansiedade", "psiquiatr*", "psicolog*", "terapia", "antidepressiv*", "rivotril", "clonazepam", "fluoxetina", "sertralina", "enxaqueca*", "lupus", "burnout", "dengue", "alcoolatra*", "alcoolismo", "dependente quimic*", "autis*", "tdah", "alzheimer", "parkinson", "demencia", "hiv", "aids", "covid", "gravida", "gravidez", "gestante", "aborto", "deficiencia", "deficiente", "cadeirante", "fisioterapia", "sindrome", "convalesc*", "atestado", "licenca medica", "licenca saude", "licenca por saude", "asma", "asmatic*", "bronquite", "pneumonia", "calmante*", "ansiolitic*", "tarja preta", "dias no hospital", "dia no hospital", "semana no hospital", "semanas no hospital", "noite no hospital", "noites no hospital", "fiquei no hospital", "passei no hospital", "ortopedist*", "neurologist*", "dermatologist*", "ginecologist*", "endocrinologist*", "reumatologist*", "urologist*", "gastroenterologist*", "nefrologist*", "otorrino*", "pneumologist*", "pelo inss", "auxilio doenca", "auxilio-doenca", "afastada pelo medico", "afastado pelo medico", "me recuperando", "recuperando em casa", "religia*", "religio*", "vou a igreja", "vou na igreja", "vou pra igreja", "fui a igreja", "fui na igreja", "ir a igreja", "ir na igreja", "ir pra igreja", "frequento a igreja", "minha igreja", "sou da igreja", "membro da igreja", "vou a missa", "vou na missa", "fui a missa", "fui na missa", "ir a missa", "ir na missa", "ir pra missa", "culto", "cultos", "terreiro", "umbanda", "candomble", "evangelic*", "catolic*", "espirita*", "budista*", "judeu", "judia", "judaic*", "muculman*", "islam*", "ateu", "ateia", "meu pastor", "minha pastora", "rezar", "rezo", "rezando", "oracao", "biblia", "sou crente", "somos crentes", "e crente", "macumba", "assembleia de deus", "testemunha de jeova", "testemunhas de jeova", "adventista*", "ramada", "ramadan", "congregacao crista", "sou crista", "sou cristao", "somos cristaos", "somos cristas", "e crista", "e cristao", "sao cristaos", "cristianismo", "politico", "politicos", "politica partidaria", "posicao politica", "politica dele", "politica dela", "partido politico", "eleicao presidencial", "eleicoes presidenciais", "eleicao para prefeito", "eleicao para presidente", "eleicao municipal", "eleicoes municipais", "eleitor*", "vou votar em", "vou votar no", "vou votar nele", "vou votar nela", "vamos votar nele", "vamos votar nela", "voto nele", "voto nela", "vota nele", "vota nela", "votamos nele", "votamos nela", "votamos em", "votarei*", "votaremos nele", "votaremos nela", "votaram nele", "votaram nela", "deu pt", "segundo turno", "voto no", "voto em", "votei", "votou", "vota no", "vota em", "petista*", "bolsonar*", "lulista*", "o lula", "do lula", "no lula", "pro lula", "ao lula", "esquerdista*", "direitista*", "de esquerda", "de direita", "comunista*", "fascista*", "esse governo", "odeio o governo", "contra o governo", "sou filiad*", "do pt", "ao pt", "no pt", "pro pt", "psol", "do pl", "ao pl", "no pl", "pro pl", "mdb", "psdb", "pdt", "pcdob", "faco campanha", "fazendo campanha", "campanha politica", "meu candidato", "minha candidata", "nosso candidato", "candidato a prefeito", "candidato a presidente", "sindicaliz*", "filiado ao sindicato", "filiada ao sindicato", "sou do sindicato", "membro do sindicato", "socio do sindicato", "socia do sindicato", "orientacao sexual", "homossexua*", "heterossexua*", "bissexua*", "gay", "gays", "lesbica*", "transexua*", "transgener*", "vida sexual", "identidade de genero", "nao binari*", "sou trans", "somos trans", "ele e trans", "ela e trans", "mulher trans", "mulheres trans", "homem trans", "homens trans", "pessoa trans", "pessoas trans", "menina trans", "menino trans", "filho trans", "filha trans", "racial", "racismo", "etnia", "etnic*", "indigena*", "quilombola*", "ele e negro", "ela e negra", "sou negro", "sou negra", "ele e pardo", "ela e parda", "sou pardo", "sou parda", "descendente de", "descendentes de", "descendencia", "genetic*", "biometri*"];
    var EXCECOES = ["(?<![a-z0-9])(e )(crente)(?= que (?!nem(?![a-z0-9])|so(?![a-z0-9])|vai pr[oa] (?:o )?(?:ceu|paraiso)|vai para o (?:ceu|paraiso)|deus|jesus))", "(?<![a-z0-9])()(exames?)(?= (?:no|do|na|da|nos|dos|nas|das) (?:lote|estoque|mercadoria|produto)s?(?![a-z0-9]))", "(?<![a-z0-9])((?:bairro|vila|jardim|parque|hotel|rua|avenida|pousada) )(ramada)(?![a-z0-9])", "(?<![a-z0-9])((?:colegio|escola|instituto|faculdade|universidade|hospital|clinica|igreja) )(adventistas?)(?![a-z0-9])", "(?<![a-z0-9])()(pt)(?= (?:d[oa]|n[oa]) (?:caminhao|carro|moto|veiculo|van|onibus|caminhonete|furgao|kombi|utilitario|trator)(?![a-z0-9]))", "(?<![a-z0-9])(deu )(pt)(?=(?![a-z0-9])[^.!?\\n]*(?<![a-z0-9])(?:caminhao|carro|moto|veiculo|van|onibus|caminhonete|furgao|kombi|utilitario|trator)(?![a-z0-9]))", "((?<![a-z0-9])(?:caminhao|carro|moto|veiculo|van|onibus|caminhonete|furgao|kombi|utilitario|trator)(?![a-z0-9])[^.!?\\n]*?(?<![a-z0-9])deu )(pt)(?![a-z0-9])", "(?<![a-z0-9])((?:vou votar|vamos votar|votar|voto|vota|votamos) )(no|na|nos|nas|em)(?= (?:o |a |os |as )?(?:modelo|sabor|tamanho|cor|kit|bolo|produto|caixa|doce|recheio|embalagem|opcao|azul|verde|vermelh|rosa|amarel|preto|preta)(?![a-z0-9]))", "^( *)(saude)(?= *(?:!|$))", "(?<![a-z0-9])(gorduras? )(trans)(?![a-z0-9])", "(?<![a-z0-9])(?<!cha )(de )(sangue)(?= de dragao(?![a-z0-9]))", "(?<![a-z0-9])(deu )(pt)(?=\\?+ +nao(?![a-z0-9]),? *(?:(?:ja|so|que|foi) )?(?:(?:deu|ta|esta|saiu|chegou|ficou|funcionou) )?(?:tudo )?(?:certo|certinho|bem|ok|beleza|inteir[oa]s?) *(?:[.!?]|$))"];  /* cada uma: grupo 1 fica, grupo 2 vira espaço */
    function esc(t) { return t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }
    function padrao(l, g) { return new RegExp("(?<![a-z0-9])(?:" + l.map(function (t) { return t.slice(-1) === "*" ? esc(t.slice(0, -1)) : esc(t) + "(?![a-z0-9])"; }).join("|") + ")", g); }
    var PADROES = ["(?<![a-z0-9])(?:fui|foi|fomos|vou|vai|ir|levei|levo|levar|levou|levamos|levando) (?:[a-z]+ ){0,2}(?:no|na|ao|a|pro|pra|para o|para a) (?:[a-z]+ ){0,2}[a-z]*(?:logista|iatra|dentista|oculista|ologo|ologa)s?(?![a-z0-9])", "(?<![a-z0-9])consultas? (?:com|no|na|do|da) (?:[a-z]+ ){0,2}[a-z]*(?:logista|iatra|dentista|oculista|ologo|ologa)s?(?![a-z0-9])", "(?<![a-z0-9])(?:(?:mae|pai|filh[oa]|espos[oa]|marido|avo|irma|irmao|sogr[oa]|ti[oa]|net[oa]|sobrinh[oa]|prim[oa]|namorad[oa]|noiv[oa]|cunhad[oa]|genro|nora)s?|(?:bebe|crianca)s? del[ea]s?) (?:(?!(?:(?:entreg|vend|trabalh|enfermeir|plantao|plantonist|fornec|compr|caix|pedid|encomend|produt|kit|bolo|doce|lembranc|cest|diretor|recepcionist|secretari|residente|lanchonet|cantin|cozinh|faxin|gerent|funcionari|fisioterapeut|tecnic)[a-z]*|medic[oa]s?)(?![a-z0-9]))[a-z]+ ){0,5}(?:no|na|pro|pra|ao|a|num|numa|para o|para a|em um|em uma) (?:hospital|uti|cti|upa|emergencia|santa casa|pronto atendimento)(?![a-z0-9])(?! (?:para |pra )?(?:entreg|lev|vend|busc)[a-z]*(?![a-z])(?! (?:o |os |a |as |um |uns )?(?:exame|resultado|remedio|receita)))", "(?<![a-z0-9])(?:(?:mae|pai|filh[oa]|espos[oa]|marido|avo|irma|irmao|sogr[oa]|ti[oa]|net[oa]|sobrinh[oa]|prim[oa]|namorad[oa]|noiv[oa]|cunhad[oa]|genro|nora)s?|(?:bebe|crianca)s? del[ea]s?) (?:[a-z]+ ){0,5}(?:atendid|socorrid|medicad|operad|levad|internad|passou mal|passando mal|febre|machuc|infart|caiu|desmai|acident)[a-z]* (?:[a-z]+ ){0,5}(?:no|na|pro|pra|ao|a|num|numa|para o|para a|em um|em uma) (?:hospital|uti|cti|upa|emergencia|santa casa|pronto atendimento)(?![a-z0-9])", "(?<![a-z0-9])(?:(?:mae|pai|filh[oa]|espos[oa]|marido|avo|irma|irmao|sogr[oa]|ti[oa]|net[oa]|sobrinh[oa]|prim[oa]|namorad[oa]|noiv[oa]|cunhad[oa]|genro|nora)s?|(?:bebe|crianca)s? del[ea]s?) (?:[a-z]+ ){0,5}(?:alta|saiu|saindo|voltou|volta) d[oa] (?:hospital|uti|cti|upa|emergencia|santa casa|pronto atendimento)(?![a-z0-9])"];  /* consulta com especialista: igual a sensivel.PADROES */
    var RE_PAD = PADROES.map(function (p) { return new RegExp(p); });
    var RE = padrao(TERMOS), RE_EXC = EXCECOES.map(function (e) { return new RegExp(e, "g"); });
    var SEPARA = /([.!?]+\s+|\n+)/;
    function apagar(n) { RE_EXC.forEach(function (r) { n = n.replace(r, function (x, a, b) { return a + " ".repeat(b.length); }); }); return n; }
    function tem(t, seg) {  /* seg: separador e próxima frase, só para a exceção ver a resposta de "Deu PT?" */
      var n = apagar(semAcento(t));
      if (typeof seg === "string" && seg) n = apagar(n + semAcento(seg)).slice(0, n.length);
      return RE.test(n) || RE_PAD.some(function (r) { return r.test(n); });
    }
    /* tarefa 19, etapa 9: CPF e CNPJ viram a marca, com o resto da frase (igual a tirar_documentos) */
    var MARCA_DOCUMENTO = "[documento descartado]";
    var DOCUMENTO = /(?<!\d)\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)|(?<!\d)\d{2}\.\d{3}\.\d{3}\/\d{4}-\d{2}(?!\d)|(?<!\d)\d{14}(?!\d)/g;
    function tirarDocumentos(t) {
      var n = 0;
      t = String(t == null ? "" : t).replace(/(\b(?:cpf|cnpj)\b\D{0,15})(\d[\d.\-\/ ]{9,}\d)/gi, function (x, a) { n++; return a + MARCA_DOCUMENTO; });  /* revisor (23/12) */
      t = t.replace(DOCUMENTO, function () { n++; return MARCA_DOCUMENTO; });
      t = t.replace(/(?<!\d)\d{11}(?!\d)/g, function (d) { if (!pareceCpf(d)) return d; n++; return MARCA_DOCUMENTO; });
      return [t, n];
    }
    function pareceCpf(d) {  /* igual a sensivel.parece_cpf */
      if (d.length !== 11 || /^(\d)\1+$/.test(d)) return false;
      for (var n = 9; n <= 10; n++) {
        var soma = 0;
        for (var i = 0; i < n; i++) soma += parseInt(d[i], 10) * (n + 1 - i);
        if ((soma * 10 % 11) % 10 !== parseInt(d[n], 10)) return false;
      }
      return true;
    }
    function texto(t, marca) {
      var td = tirarDocumentos(t), docs = td[1];
      t = td[0];
      var p = t.split(SEPARA), saida = [], n = 0, resposta = false;  /* pergunta sensível leva junto a resposta, na mesma linha */
      for (var i = 0; i < p.length; i += 2) {
        var fr = p[i], sep = i + 1 < p.length ? p[i + 1] : "";
        if (resposta || tem(fr, sep + (i + 2 < p.length ? p[i + 2] : ""))) { resposta = sep.charAt(0) === "?" && sep.indexOf("\n") < 0; n++; if (marca !== false) saida.push(MARCA + sep); else if (sep.indexOf("\n") >= 0 && saida.length && saida[saida.length - 1].slice(-1) !== "\n") saida.push("\n"); }
        else { resposta = false; saida.push(fr + sep); }
      }
      return [n ? saida.join("").trim() : t, n + docs];
    }
    function falas(l) { var tot = 0; return [l.map(function (f) { var r = texto(f.texto); tot += r[1]; return r[1] ? Object.assign({}, f, { texto: r[0] }) : f; }), tot]; }
    function marcas(l) { return l.reduce(function (a, f) { return a + String(f.texto || "").split(MARCA).length - 1; }, 0); }
    function fundo(o) { if (Array.isArray(o)) return o.some(fundo); if (o && typeof o === "object") return Object.keys(o).some(function (k) { return fundo(o[k]); }); return typeof o === "string" && tem(o); }
    function conteudo(o) {
      var tot = 0, r;
      if (Array.isArray(o)) {
        var l = [];
        o.forEach(function (x) { if ((x && typeof x === "object" && fundo(x)) || (typeof x === "string" && tem(x))) { tot++; return; } r = conteudo(x); tot += r[1]; l.push(r[0]); });
        return [l, tot];
      }
      if (o && typeof o === "object") { var d = {}; Object.keys(o).forEach(function (k) { r = conteudo(o[k]); d[k] = r[0]; tot += r[1]; }); return [d, tot]; }
      if (typeof o === "string") return texto(o, false);
      return [o, 0];
    }
    return { MARCA: MARCA, MARCA_DOCUMENTO: MARCA_DOCUMENTO, pareceCpf: pareceCpf, tirarDocumentos: tirarDocumentos, TERMOS: TERMOS, tem: tem, texto: texto, falas: falas, marcas: marcas, conteudo: conteudo };
  })();

  /* ------------------------------------------------------------ reuniões e combinados (igual a servidor/reunioes.py) */
  var ESTADOS = { sem: "Sem transcrição", recebida: "Transcrição recebida", analisando: "Analisando", sugestao: "Sugestão pronta", registrada: "Registrada" };
  var ORIGENS = { arquivo: "Arquivo escolhido", colado: "Texto colado", pasta: "Pasta de reuniões" };
  var PRIVACIDADE = "Para analisar, o texto da transcrição é lido pelo assistente de IA. Antes, o painel tira o nome, o telefone e o e-mail do cliente que reconhecer. Apelido, endereço e outros nomes da conversa passam por ele.";
  var TIPOS_NOS = ["tarefa", "bloco", "reuniao"];
  var NOME_TIPO_COMB = { tarefa: "Tarefa", bloco: "Tarefa e tempo na agenda", reuniao: "Próxima reunião", aguardando: "Aguardando o cliente" };
  function dm(d) { return parseInt(d.slice(8, 10), 10) + "/" + parseInt(d.slice(5, 7), 10); }
  function hhm(m) { m = Math.max(0, Math.floor(m)); return (m < 600 ? "0" : "") + Math.floor(m / 60) + ":" + (m % 60 < 10 ? "0" : "") + (m % 60); }
  function bytesUtf8(t) { return new TextEncoder().encode(t).length; }
  function transcricaoDe(eid) { return achar("transcricoes", { evento_id: eid }); }
  function analiseDe(eid) { var a = todos("analises", function (x) { return x.evento_id === eid; }, porChaves("-id")); return a.length ? a[0] : null; }
  function eReuniao(ev) { return (ev.tipo || "") !== "bloco" && !!eventoCliente(ev); }
  function origemReuniao(ev) { return ev.titulo + ", " + dm(ev.inicio); }
  function estadoReuniao(ev) {
    if (ev.registrado) return "registrada";
    var a = analiseDe(ev.id); if (a && a.estado === "analisando") return "analisando";
    var s = achar("sugestoes", { chave: "pos_reuniao:evento:" + ev.id }); if (s && s.estado === "nova") return "sugestao";
    if (transcricaoDe(ev.id)) return "recebida";
    return "sem";
  }
  function combT(c) {
    var h = hoje(), cumprido = !!c.cumprido;
    if (c.atividade_id) { var at = um("atividades", c.atividade_id); cumprido = !!(at && at.feito); }
    var ev = c.evento_id ? um("eventos", c.evento_id) : null, ag = c.agenda_id ? um("eventos", c.agenda_id) : null;
    if (c.tipo === "reuniao" && ag && ag.fim <= agora()) cumprido = true;
    return { id: c.id, quem: c.quem, tipo: c.tipo, tipo_rotulo: NOME_TIPO_COMB[c.tipo] || "", texto: c.texto, data: c.data, data_rotulo: c.data ? dm(c.data) : "",
      cumprido: cumprido, atrasado: !!(!cumprido && c.data && c.data < h), origem: ev ? origemReuniao(ev) : "", evento_id: c.evento_id,
      agenda: ag ? { id: ag.id, data_rotulo: dm(ag.inicio), inicio: ag.inicio.slice(11, 16), convite: ag.convite } : null };
  }
  function combinadosDoCliente(cid) {
    var l = todos("combinados", function (c) { return c.contato_id === cid; }, porChaves("data", "id")).map(combT), g = {};
    ["Nós", "Cliente"].forEach(function (lado) {
      var d = l.filter(function (c) { return c.quem === lado; });
      g[lado === "Nós" ? "nos" : "cliente"] = { abertos: d.filter(function (c) { return !c.cumprido; }), cumpridos: d.filter(function (c) { return c.cumprido; }) };
    });
    return g;
  }
  // tarefa 12: o último combinado ainda aberto (o mais recente) e o problema aberto, iguais a servidor/reunioes.py
  function ultimoCombinado(cid) {
    var ab = todos("combinados", function (c) { return c.contato_id === cid; }, porChaves("id")).map(combT).filter(function (k) { return !k.cumprido; });
    if (!ab.length) return null;
    var k = ab[ab.length - 1];
    var prazo = k.data ? ", até " + k.data_rotulo + (k.atrasado ? ", atrasado" : "") : ", sem prazo";
    return { id: k.id, texto: k.texto, quem: k.quem, prazo: k.data, atrasado: k.atrasado, quando_rotulo: (k.quem === "Nós" ? "Você deve" : "Cliente deve") + prazo };
  }
  /* igual a servidor/reunioes.py combinados_vencendo */
  function combinadosVencendo(cid) {
    var h = hoje();
    return todos("combinados", function (c) { return c.contato_id === cid; }, porChaves("data", "id")).map(combT)
      .filter(function (k) { return k.atrasado || (!k.cumprido && k.data === h && k.tipo !== "reuniao"); })
      .sort(function (a, b) { return (a.quem === "Cliente") - (b.quem === "Cliente"); })
      .map(function (k) {
        return { id: k.id, texto: k.texto, quem: k.quem, data: k.data, atrasado: k.atrasado,
          quando_rotulo: (k.quem === "Nós" ? "Você deve" : "Cliente deve") + (k.atrasado ? ", era até " + k.data_rotulo : ", até hoje") };
      });
  }
  function situacaoPrazo(a) {  /* igual a servidor/reunioes.py situacao_prazo */
    var prazo = ESPERA.prazoProblema(a.quando), h = hoje(), dia = prazo === h ? "hoje" : ddmm(prazo);
    return { prazo: dia, passou: prazo < h, prazo_rotulo: prazo < h ? "Passou do prazo, era até " + dia : (a.resultado === "detrator" ? "Ligar" : "Resolver") + " até " + dia, urgente: prazo <= h };
  }
  function problemaAberto(cid) {
    var l = atividadesDe(cid);
    for (var i = l.length - 1; i >= 0; i--) {
      var a = l[i];
      if (a.resultado === "problema" && !a.feito) { var d = a.quando.slice(0, 10); return Object.assign(situacaoPrazo(a), { id: a.id, texto: a.corpo || a.titulo, desde: d, quando_rotulo: "desde " + ddmm(d) }); }
    }
    return null;
  }
  /* igual a servidor/reunioes.py nota_baixa_aberta: a nota baixa que espera a ligação, em Por que falar hoje */
  function notaBaixaAberta(cid) {
    if (naoChamarDe(contato(cid))) return null;
    var l = atividadesDe(cid);
    for (var i = l.length - 1; i >= 0; i--) {
      var a = l[i];
      if (a.resultado === "detrator" && !a.feito) {
        return Object.assign(situacaoPrazo(a), { id: a.id, nota: a.titulo.toLowerCase(), texto: "Ligar sobre a " + a.titulo.toLowerCase() + " que deu em " + ddmm(a.quando.slice(0, 10)), motivo: a.corpo });
      }
    }
    return null;
  }
  function proximaReuniao(cid) {
    var ag = agora(), l = todos("eventos", function (e) { return e.fim > ag && e.tipo !== "bloco"; }, porChaves("inicio", "id"));
    for (var i = 0; i < l.length; i++) if (associados("evento", l[i].id, "contato").indexOf(cid) >= 0) return { id: l[i].id, titulo: l[i].titulo, data_rotulo: rotuloDia(l[i].inicio), inicio: l[i].inicio.slice(11, 16), convite: l[i].convite };
    return null;
  }
  function proximoCombinado(nid) {
    var l = todos("combinados", function (c) { return c.negocio_id === nid; }, porChaves("data", "id"));
    for (var i = 0; i < l.length; i++) { var x = combT(l[i]); if (!x.cumprido) return (x.quem === "Cliente" ? "Aguardando: " : "") + x.texto + (x.data ? ", até " + x.data_rotulo : ""); }
    return "";
  }
  /* igual a servidor/reunioes.py tarefa_igual: a próxima tarefa que repete um combinado não vira outra */
  function tarefaIgual(cid, titulo, data) {
    function limpa(t) { return semAcento(t).replace(/^[ .]+|[ .]+$/g, ""); }
    return (cid ? atividadesDe(cid) : []).filter(function (a) { return a.tipo === "tarefa" && !a.feito && a.vence === data && limpa(a.titulo) === limpa(titulo); })[0] || null;
  }
  function tarefasDeCombinado() { var o = {}; todos("combinados", function (c) { return c.atividade_id != null; }).forEach(function (c) { o[c.atividade_id] = c; }); return o; }
  function receberAnalises() {
    if (GRUPO !== null) return;
    var abertos = {}; todos("analises", function (a) { return a.estado === "analisando"; }).forEach(function (a) { abertos[a.codigo] = a; });
    if (!Object.keys(abertos).length) return;
    var respostas = SUG.respostas(); lido("sugestoes");
    respostas.forEach(function (s) {
      var a = abertos[s.pedido]; if (!a) return;
      var conteudo = SENSIVEL.conteudo(s.conteudo)[0];  // segunda conferência: o que volta da IA
      semDiario(function () {
        var chave = "pos_reuniao:evento:" + a.evento_id;
        var campos = { origem: s.origem || "Assistente", fontes: JSON.stringify(s.fontes || []), criado_em: s.criado_em || "", conteudo: JSON.stringify(conteudo), estado: "nova" };
        var at = achar("sugestoes", { chave: chave });
        if (at) atualizar("sugestoes", at.id, campos);
        else inserir("sugestoes", Object.assign({}, campos, { chave: chave, tipo: "pos_reuniao", alvo_tipo: "evento", alvo_id: a.evento_id, gravados: "[]" }));
        atualizar("analises", a.id, { estado: "pronta" });
      });
      guardar();
    });
  }
  function linhaReuniao(ev) {
    var cid = eventoCliente(ev), est = estadoReuniao(ev);
    var ab = cid ? todos("combinados", function (c) { return c.contato_id === cid; }).filter(function (c) { return !combT(c).cumprido; }).length : 0;
    return { id: ev.id, titulo: ev.titulo, data: ev.inicio.slice(0, 10), data_rotulo: rotuloDia(ev.inicio), inicio: ev.inicio.slice(11, 16), fim: ev.fim.slice(11, 16),
      cliente: resumoCliente(cid), passado: jaAconteceu(ev), estado: est, estado_rotulo: ESTADOS[est], abertos: ab };
  }
  function reunioes() {
    receberAnalises();
    var ag = agora(), h = hoje();
    var evs = todos("eventos", null, porChaves("inicio", "id")).filter(eReuniao);
    var passadas = evs.filter(function (e) { return jaAconteceu(e) && diasEntre(e.inicio, h) <= 7; }).map(linhaReuniao).reverse();
    var proximas = evs.filter(function (e) { return !jaAconteceu(e) && diasEntre(h, e.inicio) <= 14; }).map(linhaReuniao);
    return { passadas: passadas, proximas: proximas, pasta_novos: CON.reunioes.listar().length };
  }
  function resumoTranscricao(t) {
    var f = JSON.parse(t.falas), d = TR.duracao(f);
    return { id: t.id, nome: t.nome, formato: t.formato, origem: t.origem, origem_rotulo: ORIGENS[t.origem] || "", recebida_rotulo: rotuloQuando(t.recebida_em, hoje()),
      falas: f.length, palavras: t.palavras, descartados: SENSIVEL.marcas(f), duracao_rotulo: d ? Math.max(1, Math.floor(d / 60 + 0.5)) + " min" : "", falantes: TR.falantes(f), consentimento: t.consentimento };
  }
  function reuniao(eid) {
    receberAnalises();
    var ev = um("eventos", eid); if (!ev || !eReuniao(ev)) throw new Erro("Reunião não encontrada.", 404);
    var cid = eventoCliente(ev), nid = primeiro("evento", eid, "negocio"), n = nid ? um("negocios", nid) : null, t = transcricaoDe(eid), a = analiseDe(eid), est = estadoReuniao(ev);
    var dec = todos("combinados", function (c) { return c.evento_id === eid; }, porChaves("-quem", "data", "id")).map(combT);
    return { evento: { id: ev.id, titulo: ev.titulo, data_rotulo: rotuloDia(ev.inicio), inicio: ev.inicio.slice(11, 16), fim: ev.fim.slice(11, 16), local: ev.local, passado: jaAconteceu(ev), convite: ev.convite },
      cliente: resumoCliente(cid), negocio: n ? { id: n.id, titulo: n.titulo, etapa: n.etapa } : null, estado: est, estado_rotulo: ESTADOS[est],
      transcricao: t ? resumoTranscricao(t) : null, analise: a ? { hora: a.pedido_em.slice(11, 16), estado: a.estado } : null,
      privacidade: PRIVACIDADE, assistente: SUG.estado, decididos: dec, abertos: cid ? combinadosDoCliente(cid) : null };
  }
  function pastaArquivos() {
    return { pasta: "privado/reunioes-entrada", caminho: "/Users/bia/vendas-em-dia/agente-de-vendas/painel-do-vendedor/privado/reunioes-entrada", arquivos: CON.reunioes.listar().map(function (a) { return { nome: a.nome, formato: a.nome.split(".").pop().toLowerCase(), tamanho_rotulo: Math.max(1, Math.floor(a.tamanho / 1024 + 0.5)) + " KB" }; }), hoje: hoje() };
  }
  function textoDasFalas(falas) {  /* "[00:01:10] Marta: ..." uma por linha, igual a servidor/reunioes.py */
    return falas.map(function (f) { return (f.inicio ? "[" + f.inicio + "] " : "") + (f.falante ? f.falante + ": " : "") + f.texto + "\n"; }).join("");
  }
  function adicionarTranscricao(eid, c) {
    var ev = um("eventos", eid); if (!ev || !eReuniao(ev)) throw new Erro("Reunião não encontrada.", 404);
    if (!jaAconteceu(ev)) throw new Erro("A reunião ainda não aconteceu.");
    if (c.consentimento !== true) throw new Erro("Confirme que os participantes concordaram com a gravação. Sem isso, a transcrição não é guardada.");
    if (transcricaoDe(eid)) throw new Erro("Esta reunião já tem transcrição. Apague a atual para trocar.");
    var origem = c.origem, nome = limpo(c.nome || "", 120, false, "nome do arquivo"), r;
    if (origem === "colado") { var tx = String(c.texto || ""); if (tx.length > TR.LIMITE) throw new Erro("O texto passou do tamanho que o painel guarda."); r = ["txt", TR.bruto(tx, "txt")]; nome = "Texto colado"; }
    else if (origem === "arquivo") r = TR.arquivo(nome || "arquivo.txt", TR.deBase64(c.conteudo), c._texto_docx);
    else if (origem === "pasta") r = TR.arquivo(nome, CON.reunioes.ler(nome));
    else throw new Erro("Escolha de onde vem a transcrição.");
    var limpas = SENSIVEL.falas(r[1]), falas = limpas[0], descartadas = limpas[1], cid = eventoCliente(ev), q = agora(), palavras = 0;  // a frase sensível não é guardada
    falas.forEach(function (f) { palavras += f.texto.split(/\s+/).filter(Boolean).length; });
    grupo("Transcrição adicionada", function () {
      var tid = inserir("transcricoes", { evento_id: eid, contato_id: cid, nome: nome, formato: r[0], origem: origem, recebida_em: q,
        consentimento: "Os participantes concordaram com a gravação. Confirmado por " + F.vendedor + " em " + ddmm(q) + " às " + q.slice(11, 16) + ".",
        falas: JSON.stringify(falas), palavras: palavras, arquivo: "" });
      if (origem === "pasta") {  /* com frase sensível, o arquivo guardado (e o que o Desfazer devolve) é só a versão filtrada, em texto */
        var novo = descartadas ? nome.replace(/\.[^.]*$/, "") + ".txt" : nome;
        var arq = CON.reunioes.arquivar(nome, "T" + tid, descartadas ? textoDasFalas(falas) : null, novo);
        atualizar("transcricoes", tid, { arquivo: arq }); compensar("reunioes", "devolver", { arquivo: arq, nome: novo });
      }
    });
    return { ok: true, mensagem: "Transcrição guardada", desfazer: true };
  }
  function apagarDeVez(t, id) {
    S.t[t] = S.t[t].filter(function (x) { return x.id !== id; });
    S.grupos.forEach(function (g) { if (g.diario.some(function (d) { return d.tabela === t && d.chave === id; })) g.diario = []; });
  }
  function apagarTranscricao(eid) {
    var t = transcricaoDe(eid); if (!t) throw new Erro("Esta reunião não tem transcrição.", 404);
    todos("analises", function (a) { return a.evento_id === eid; }).forEach(function (a) { SUG.cancelar_pedido({ codigo: a.codigo }); });
    var s = achar("sugestoes", { chave: "pos_reuniao:evento:" + eid });
    if (s && s.estado === "nova" && JSON.parse(s.gravados).length === 0) apagarDeVez("sugestoes", s.id);
    CON.reunioes.apagar(t.arquivo);
    apagarDeVez("transcricoes", t.id);
    S.t.analises.forEach(function (a) { if (a.evento_id === eid && a.estado === "analisando") a.estado = "apagada"; });
    guardar();
    return { ok: true, mensagem: "Transcrição apagada", desfazer: false };
  }
  function lado(f) { if (!f) return ""; return semAcento(f).split(/\s+/)[0] === semAcento(F.vendedor).split(/\s+/)[0] ? "nos" : "cliente"; }
  function itensComTrecho(c, falas) {
    var itens = [];
    function junta(tipo, rot, texto, trecho, chave) { itens.push({ id: "i" + (itens.length + 1), tipo: tipo, rotulo: rot, texto: texto, falas: falas.length ? TR.resolver(falas, trecho) : [], chave: chave }); }
    (Array.isArray(c.combinados) ? c.combinados : []).forEach(function (k, i) { if (k && typeof k === "object") junta("combinado", "Combinado, " + (k.quem === "Cliente" ? "Cliente" : "Nós"), String(k.texto == null ? "" : k.texto), k.trecho, "combinados:" + i); });
    (Array.isArray(c.quer_itens) ? c.quer_itens : []).forEach(function (x, i) { if (x && typeof x === "object") junta("pedido", "Pedido do cliente", String(x.texto == null ? "" : x.texto), x.trecho, "quer:" + i); });
    (Array.isArray(c.objecoes_itens) ? c.objecoes_itens : []).forEach(function (x, i) { if (x && typeof x === "object") junta("objecao", "Objeção", String(x.texto == null ? "" : x.texto), x.trecho, "objecoes:" + i); });
    var tf = c.tarefa && typeof c.tarefa === "object" ? c.tarefa : {};
    if (tf.trecho) junta("data", "Próxima tarefa, até " + (tf.data ? dm(tf.data) : "sem data"), String(tf.titulo == null ? "" : tf.titulo), tf.trecho, "tarefa:0");
    return itens;
  }
  /* confere se a análise é desta conversa: data, falantes e trechos (igual a servidor/reunioes.py) */
  var RE_DATA = /\b(\d{1,2})\/(\d{1,2})\/(\d{4})\b|\b(\d{4}-\d{2}-\d{2})\b/;
  var RE_HORA_NOME = /\s*[\[(]\s*\d{1,2}\s*[h:]\s*\d{0,2}(?::\d{2})?\s*[\])]\s*$/i;
  var LIGA_NOME = ["da", "de", "do", "das", "dos", "e", "di", "du", "van", "von"];
  function eMaiuscula(c) { return !!c && c !== c.toLowerCase() && c === c.toUpperCase(); }
  function eMinuscula(c) { return !!c && c !== c.toUpperCase() && c === c.toLowerCase(); }
  /* "Reunião de fim de ano" não é gente: começa com maiúscula e tem palavra minúscula que não liga nome */
  function pareceTitulo(nome) {
    var p = nome.split(/\s+/).filter(Boolean);
    return p.length > 1 && eMaiuscula(p[0].charAt(0)) && p.slice(1).some(function (w) { return eMinuscula(w.charAt(0)) && LIGA_NOME.indexOf(w.toLowerCase()) < 0; });
  }
  /* ------------------------------------------------------------ tarefa 16: conversa da pasta, conferida e fora da agenda (igual a servidor/reunioes.py) */
  function nomesFalantes(falas) {
    var fal = [];
    TR.falantes(falas).forEach(function (x) { var n = x.replace(RE_HORA_NOME, "").trim() || x; if (fal.indexOf(n) < 0 && !pareceTitulo(n)) fal.push(n); });
    return fal;
  }
  function cabecalho(falas) {
    var saida = [];
    for (var i = 0; i < falas.length; i++) { var f = falas[i]; if (f.falante && !pareceTitulo(f.falante.replace(RE_HORA_NOME, "").trim() || f.falante)) break; saida.push(f); }
    return saida;
  }
  function dataDaConversa(falas, nome) {
    var cab = cabecalho(falas);
    for (var i = 0; i < cab.length; i++) {
      var m = RE_DATA.exec(cab[i].texto);
      if (m) return m[1] ? m[3] + "-" + ("0" + parseInt(m[2], 10)).slice(-2) + "-" + ("0" + parseInt(m[1], 10)).slice(-2) : m[4];
    }
    var n = /(\d{4})-(\d{2})-(\d{2})/.exec(nome || "");
    return n ? n[1] + "-" + n[2] + "-" + n[3] : "";
  }
  function horaDaConversa(falas) {
    var cab = cabecalho(falas);
    for (var i = 0; i < cab.length; i++) {
      var m = /\b([01]?\d|2[0-3])\s*(?:h|:)\s*([0-5]\d)?\b/i.exec(cab[i].texto.replace(new RegExp(RE_DATA.source, "g"), ""));
      if (m) return ("0" + parseInt(m[1], 10)).slice(-2) + ":" + (m[2] || "00");
    }
    return "";
  }
  /* passou, ou é conversa gravada registrada fora da agenda (já aconteceu), igual ao servidor */
  function jaAconteceu(ev) { return ev.fim <= agora() || ev.local === "Fora da agenda"; }
  function tituloDaConversa(falas) {
    var cab = cabecalho(falas);
    for (var i = 0; i < cab.length; i++) {
      var t = cab[i].texto.replace(/^\s*transcri[cç][aã]o\s*:\s*/i, "").replace(new RegExp(RE_DATA.source, "g"), "").replace(/^[\s,.\-]+|[\s,.\-]+$/g, "");
      if (t) return t.slice(0, 80);
    }
    return "";
  }
  function nomeSimples(t) { return " " + (semAcento(t).match(/[a-z0-9]+/g) || []).join(" ") + " "; }
  function lojaAparece(loja, texto) {
    if (!loja) return false;
    var n = nomeSimples(loja), t = nomeSimples(texto), nn = n.trim(), resto = nn.indexOf(" ") >= 0 ? " " + nn.slice(nn.indexOf(" ") + 1) + " " : "";
    return t.indexOf(n) >= 0 || (resto.trim().length >= 5 && t.indexOf(resto) >= 0);
  }
  function lerConversa(c) {
    var origem = c.origem || "pasta", nome = limpo(c.nome || "", 120, false, "nome do arquivo"), r;
    if (origem === "pasta") r = TR.arquivo(nome, CON.reunioes.ler(nome));
    else if (origem === "arquivo") r = TR.arquivo(nome || "arquivo.txt", TR.deBase64(c.conteudo), c._texto_docx);
    else throw new Erro("Escolha de onde vem a transcrição.");
    return [nome, SENSIVEL.falas(r[1])[0]];
  }
  function conversaDoCliente(cid, falas, nome) {
    var c = contato(cid), pessoa = semAcento(c.nome).split(/\s+/).filter(Boolean);
    if (pessoa.length && nomesFalantes(falas).some(function (x) { var p = semAcento(x).split(/\s+/).filter(Boolean); return p.length && p[0] === pessoa[0]; })) return true;
    var e = empresaDe(cid), texto = nome.replace(/[-_]/g, " ") + " " + falas.map(function (f) { return f.texto; }).join(" ");
    return !!e && lojaAparece(e.nome, texto);
  }
  function clienteDaConversa(falas, nome) {
    var fal = nomesFalantes(falas).map(function (x) { return nomeSimples(x).trim(); });
    var texto = nome.replace(/[-_]/g, " ") + " " + cabecalho(falas).map(function (f) { return f.texto; }).join(" ");
    var melhor = null, nota = 0;
    todos("contatos").forEach(function (c) {
      var e = empresaDe(c.id), n = (fal.indexOf(nomeSimples(c.nome).trim()) >= 0 ? 3 : 0) + (e && lojaAparece(e.nome, texto) ? 2 : 0);
      if (n > nota) { melhor = c.id; nota = n; }
    });
    return melhor ? resumoCliente(melhor) : null;
  }
  function conferirConversa(c) {
    var lido = lerConversa(c), nome = lido[0], falas = lido[1], data = dataDaConversa(falas, nome), ev = null, cid = c.cliente_id ? parseInt(c.cliente_id, 10) : null, motivos = [];
    if (c.evento_id) { ev = um("eventos", parseInt(c.evento_id, 10)); if (!ev || !eReuniao(ev)) throw new Erro("Reunião não encontrada.", 404); cid = eventoCliente(ev); }
    if (ev && data && data !== ev.inicio.slice(0, 10)) motivos.push("A conversa é de " + ddmmaaaa(data) + " e a reunião é de " + ddmmaaaa(ev.inicio.slice(0, 10)) + ".");
    if (cid && !conversaDoCliente(cid, falas, nome)) {
      var r = resumoCliente(cid);
      motivos.push(r.nome !== r.pessoa ? r.pessoa + " não fala na conversa e o nome " + r.nome + " não aparece." : r.pessoa + " não fala na conversa.");
    }
    return { nome: nome, data: data, data_rotulo: data ? ddmmaaaa(data) : "", falantes: nomesFalantes(falas), sugerido: clienteDaConversa(falas, nome), motivos: motivos, bate: !motivos.length, privacidade: PRIVACIDADE };
  }
  function registrarConversa(c) {
    if (c.consentimento !== true) throw new Erro("Confirme que os participantes concordaram com a gravação. Sem isso, a transcrição não é guardada.");
    if (!c.cliente_id) throw new Erro("Escolha o cliente da conversa.");
    var cid = contato(parseInt(c.cliente_id, 10)).id, lido = lerConversa(c), nome = lido[0], falas = lido[1];
    /* 10/12 16h30 (vendedora): a reunião fica com a data e a hora da conversa, mesmo depois de hoje no painel */
    var data = dataDaConversa(falas, nome) || hoje(), hora = horaDaConversa(falas) || (data !== hoje() ? "09:00" : "");
    var dur = Math.max(30, Math.floor(TR.duracao(falas) / 60 + 0.5)), ini, fim;
    function iso(ms) { return new Date(ms).toISOString().slice(0, 16); }
    if (hora) { ini = data + "T" + hora; fim = iso(Date.parse(ini + ":00Z") + dur * 60000); }
    else { fim = agora(); ini = iso(Date.parse(fim + ":00Z") - dur * 60000); }
    var titulo = tituloDaConversa(falas) || "Conversa com " + nomeCliente(contato(cid)), eid;
    grupo("Conversa registrada fora da agenda", function () {
      eid = inserir("eventos", { titulo: titulo, inicio: ini, fim: fim, local: "Fora da agenda", registrado: 0, tipo: "", convite: "" });
      associar("evento", eid, "contato", cid);
      var negs = associados("contato", cid, "negocio").map(function (i) { return um("negocios", i); }).filter(function (n) { return n && n.etapa !== "Encerrado"; });
      if (negs.length) associar("evento", eid, "negocio", negs[0].id);
      adicionarTranscricao(eid, Object.assign({}, c, { origem: c.origem || "pasta" }));
    });
    return { ok: true, mensagem: "Conversa registrada", desfazer: true, id: eid };
  }
  /* tarefa 16, item 4: o que a análise sugere para a ficha (só mostra, não grava); igual ao servidor */
  function fichaDaAnalise(c, co, n) {
    if (!c || typeof c !== "object") return null;
    function textos(l) { return (Array.isArray(l) ? l : []).filter(function (x) { return x && typeof x === "object" && String(x.texto == null ? "" : x.texto).trim(); }).map(function (x) { return String(x.texto); }); }
    var etapa = !n && co && c.etapa && c.etapa !== co.etapa ? { atual: co.etapa, sugerida: String(c.etapa) } : null;
    var ta = c.tarefa_antiga && typeof c.tarefa_antiga === "object" && !Array.isArray(c.tarefa_antiga) ? c.tarefa_antiga : null;
    var f = { etapa: etapa, dados: textos(c.dados_ficha), pessoal: textos(c.pessoal_itens), lembretes: textos(c.lembretes),
      tarefa_antiga: ta ? { titulo: String(ta.titulo == null ? "" : ta.titulo), nota: String(ta.nota == null ? "" : ta.nota),
        outras: (Array.isArray(ta.outras) ? ta.outras : []).filter(function (x) { return x && typeof x === "object" && String(x.titulo == null ? "" : x.titulo).trim(); })
          .map(function (x) { return { titulo: String(x.titulo), nota: String(x.nota == null ? "" : x.nota) }; }) } : null };
    return f.etapa || f.dados.length || f.pessoal.length || f.lembretes.length || f.tarefa_antiga ? f : null;
  }
  function conferencia(ev, cid, s, falas) {
    if (!s || !falas.length) return null;
    var c = s.conteudo, dia = ev.inicio.slice(0, 10), motivos = [], dataConversa = "";
    function dmy(d) { return d.slice(8, 10) + "/" + d.slice(5, 7) + "/" + d.slice(0, 4); }
    for (var i = 0; i < falas.length; i++) {
      var f = falas[i]; /* só o cabeçalho: linhas sem falante ou com título, antes da primeira fala de gente */
      if (f.falante && !pareceTitulo(f.falante.replace(RE_HORA_NOME, "").trim() || f.falante)) break;
      var m = RE_DATA.exec(f.texto);
      if (m) {
        var d = m[1] ? m[3] + "-" + ("0" + parseInt(m[2], 10)).slice(-2) + "-" + ("0" + parseInt(m[1], 10)).slice(-2) : m[4];
        dataConversa = dmy(d);
        if (d !== dia) motivos.push("A conversa colada é de " + dataConversa + " e a reunião é de " + dmy(dia) + ".");
        break;
      }
    }
    var fal = [];  /* só os nomes, sem a hora colada ("Bia (10h05)") e sem repetir */
    TR.falantes(falas).forEach(function (x) { var n = x.replace(RE_HORA_NOME, "").trim() || x; if (fal.indexOf(n) < 0 && !pareceTitulo(n)) fal.push(n); });
    var co = cid ? um("contatos", cid) : null;
    var pessoa = co && co.nome.split(/\s+/).filter(Boolean).length ? co.nome.split(/\s+/).filter(Boolean)[0] : "";
    if (pessoa && fal.length && !fal.some(function (x) { var p = semAcento(x).split(/\s+/).filter(Boolean); return p.length && p[0] === semAcento(pessoa); }))
      motivos.push(pessoa + ", cliente desta reunião, não fala na conversa colada.");
    var porId = {}; falas.forEach(function (f) { porId[f.id] = f; });
    /* prova só vale se a fala tem as palavras principais do item; fala apontada sem relação não conta (igual ao servidor) */
    var itens = itensComTrecho(c, falas);
    itens.forEach(function (x) { x.prova = null; for (var j = 0; j < x.falas.length; j++) { if (porId[x.falas[j]] && falaProvaItem(porId[x.falas[j]].texto, x.texto)) { x.prova = x.falas[j]; break; } } });
    var achados = itens.filter(function (x) { return x.prova; });
    /* conversa colada sem horário e análise que aponta pelo horário: o motivo diz a verdade (igual ao servidor, MOTIVO_SEM_HORA) */
    var semHora = itens.length > 0 && !achados.length && !falas.some(function (f) { return f.inicio; }) && !itens.some(function (x) { return x.falas.length; });
    if (itens.length && !achados.length) motivos.push(semHora ? "A conversa colada não tem os horários: a análise não consegue apontar os trechos. Confira campo por campo." : "Nenhum item da análise aparece na conversa colada.");
    return { exemplo: String(s.origem || "").toLowerCase().indexOf("simulado") >= 0, bate: !motivos.length, motivos: motivos, sem_hora: semHora,
      data_reuniao: rotuloDia(ev.inicio), data_conversa: dataConversa, falantes: fal, itens: itens.length, achados: achados.length,
      trechos: achados.slice(0, 3).map(function (x) { var f = porId[x.prova]; return { rotulo: x.rotulo, texto: x.texto, fala: x.prova, falante: f.falante, trecho: f.texto.slice(0, 160) }; }),
      nao_achei: itens.filter(function (x) { return !x.prova; }).map(function (x) { return { rotulo: x.rotulo, texto: x.texto }; }) };
  }
  var PALAVRAS_FRACAS = {};
  ("a o as os um uma uns umas de do da dos das em no na nos nas por para pra pro com sem que se ao aos e ou mas " +
   "mais menos muito muita bem ate sobre entre como quando onde isso essa esse esta este ela ele elas eles voce voces nos gente " +
   "vai vou ver fazer faz ter tem tinha ficar fica ficou dia dias semana hoje amanha cliente nossa nosso sua seu suas seus").split(" ").forEach(function (w) { PALAVRAS_FRACAS[w] = 1; });
  function palavrasPrincipais(t) {
    var r = {}; (semAcento(t).match(/[a-z0-9]+/g) || []).forEach(function (w) { if ((w.length >= 4 || /^[0-9]+$/.test(w)) && !PALAVRAS_FRACAS[w]) r[/^conta[tc]/.test(w) ? "contat" : w.slice(0, 5)] = 1; });  /* igual a _raiz (revisor, 23/12) */
    return r;
  }
  function falaProvaItem(fala, item) {
    var p = Object.keys(palavrasPrincipais(item)); if (!p.length) return false;
    var f = palavrasPrincipais(fala), n = p.filter(function (w) { return f[w]; }).length;
    return n >= (p.length >= 5 ? 2 : 1);
  }
  function leitura(eid) {
    receberAnalises();
    var ev = um("eventos", eid); if (!ev || !eReuniao(ev)) throw new Erro("Reunião não encontrada.", 404);
    var t = transcricaoDe(eid); if (!t) throw new Erro("Esta reunião ainda não tem transcrição.", 404);
    var falas = JSON.parse(t.falas), cores = {}, lista = [];
    falas.forEach(function (f) {
      if (f.falante && !(f.falante in cores)) {
        var l = lado(f.falante), nc = Object.keys(cores).filter(function (k) { return lado(k) === "cliente"; }).length;
        cores[f.falante] = l === "nos" ? 0 : Math.min(2, 1 + nc);
        lista.push({ nome: f.falante, cor: cores[f.falante], lado: l });
      }
    });
    var s = sugestao("pos_reuniao", "evento", eid);
    return { evento: { id: ev.id, titulo: ev.titulo, data_rotulo: rotuloDia(ev.inicio), inicio: ev.inicio.slice(11, 16) }, cliente: resumoCliente(eventoCliente(ev)),
      transcricao: resumoTranscricao(t), falas: falas.map(function (f) { return Object.assign({}, f, { cor: f.falante in cores ? cores[f.falante] : -1, lado: lado(f.falante) }); }),
      falantes: lista, itens: s && s.estado !== "descartada" ? itensComTrecho(s.conteudo, falas) : [], estado: estadoReuniao(ev) };
  }
  function analisar(eid) {
    var ev = um("eventos", eid); if (!ev || !eReuniao(ev)) throw new Erro("Reunião não encontrada.", 404);
    var t = transcricaoDe(eid); if (!t) throw new Erro("Adicione a transcrição antes de analisar.");
    if (estadoReuniao(ev) === "analisando") return { ok: true, mensagem: "Já está analisando", desfazer: false };
    var q = agora(), codigo = "R" + eid + "-" + q.replace(/[-:]/g, "");
    var n = todos("analises", function (a) { return a.codigo.indexOf(codigo) === 0; }).length; if (n) codigo += "-" + (n + 1);
    var cid = eventoCliente(ev), c = um("contatos", cid), nid = primeiro("evento", eid, "negocio"), neg = nid ? um("negocios", nid) : null, falas = SENSIVEL.falas(JSON.parse(t.falas))[0];  // de novo antes da IA
    var pedido = { formato: "vendas-em-dia/pedido-analise@1", tipo: "analise_reuniao", codigo: codigo, pedido_em: q,
      reuniao: { evento_id: eid, google_event_id: ev.google_event_id, titulo: SENSIVEL.texto(ev.titulo)[0], inicio: ev.inicio, fim: ev.fim,
        cliente: { codigo: "C" + ("000" + cid).slice(-4), nome: nomeCliente(c), pessoa: c.nome }, negocio: neg ? { titulo: neg.titulo, etapa: neg.etapa, etapas: FUNIS[neg.funil] } : null },
      empresa: F.empresa, vendedor: F.vendedor, hoje: hoje(), transcricao: { caminho: "reunioes/analise/" + codigo + ".txt", arquivo: SENSIVEL.texto(t.nome)[0], formato: t.formato, falas: falas.length, consentimento: t.consentimento },
      responder_em: "sugestoes/entrada/" + codigo + ".json" };
    grupo("Análise pedida", function () {
      inserir("analises", { evento_id: eid, codigo: codigo, pedido_em: q, estado: "analisando" });
      SUG.pedir_analise(pedido);
      compensar("sugestoes", "cancelar_pedido", { codigo: codigo });
    });
    return { ok: true, mensagem: "Análise pedida", desfazer: true, codigo: codigo };
  }
  function primeiroLivre(ate, dur) {
    var ag = agora(), ini = minutos(jornada().inicio), fim = minutos(jornada().fim), alm = jornada().almoco ? [minutos(jornada().almoco.inicio), minutos(jornada().almoco.fim)] : null, d = hoje();
    ate = ate && ate >= d ? ate : maisDias(d, 1);
    while (d <= ate) {
      var dia = rotuloDia(d).slice(0, 3);
      if (dia !== "Sáb" && dia !== "Dom") {
        var oc = eventosDoDia(d).map(function (e) { return [minutos(e.inicio.slice(11, 16)), minutos(e.fim.slice(11, 16))]; });
        if (alm) oc.push(alm);
        var t = ini;
        if (d === ag.slice(0, 10)) t = Math.max(t, Math.floor((minutos(ag.slice(11, 16)) + 15 + 29) / 30) * 30);
        for (; t + dur <= fim; t += 30) {
          var tt = t;
          if (oc.every(function (o) { return tt + dur <= o[0] || tt >= o[1]; })) return { data: d, inicio: hhm(t), fim: hhm(t + dur) };
        }
      }
      d = maisDias(d, 1);
    }
    return { data: ate, inicio: jornada().inicio, fim: hhm(ini + dur) };
  }
  function prepararCombinados(c, falas) {
    var s = [];
    (Array.isArray(c.combinados) ? c.combinados : []).forEach(function (k) {
      if (!k || typeof k !== "object") return;
      var quem = k.quem === "Cliente" ? "Cliente" : "Nós";
      var tipo = quem === "Nós" && TIPOS_NOS.indexOf(k.tipo) >= 0 ? k.tipo : (quem === "Cliente" ? "aguardando" : "tarefa");
      var x = { quem: quem, tipo: tipo, texto: String(k.texto == null ? "" : k.texto), data: String(k.data || ""), falas: falas.length ? TR.resolver(falas, k.trecho) : [] };
      if (!x.data && k.pergunta) x.pergunta = String(k.pergunta).slice(0, 200); /* combinado vago: a pergunta para a vendedora escolher a data */
      var dur = parseInt(k.duracao, 10) || (tipo === "reuniao" ? 30 : 45);
      if (tipo === "reuniao" && k.hora && x.data) x.agenda = { data: x.data, inicio: String(k.hora), fim: hhm(minutos(String(k.hora)) + dur) };
      else if (tipo === "bloco" || tipo === "reuniao") x.agenda = primeiroLivre(x.data, dur);
      s.push(x);
    });
    return s;
  }
  function criarCombinados(ev, cid, nid, lista, ia) {
    var cr = { tarefas: 0, eventos: 0, cobrancas: [] }, origem = origemReuniao(ev);
    lista.slice(0, 12).forEach(function (k, i) {
      if (!k || typeof k !== "object" || Array.isArray(k)) throw new Erro("Combinados inválidos.");
      var texto = limpo(k.texto, 200, true, "combinado"), quem = k.quem === "Cliente" ? "Cliente" : "Nós";
      if (SENSIVEL.texto(texto)[1]) throw new Erro("Tire a parte pessoal do combinado " + (i + 1) + ": o painel não guarda dado sensível.");  /* tarefa 19, etapa 6 */
      var tipo = quem === "Nós" && TIPOS_NOS.indexOf(k.tipo) >= 0 ? k.tipo : (quem === "Cliente" ? "aguardando" : "tarefa");
      /* combinado sem data não ganha data inventada (gabarito da Boa Mesa): a vendedora escolhe antes de confirmar */
      var data = dataValida(k.data);
      if (!data && !(tipo === "reuniao" && k.agenda && typeof k.agenda === "object")) throw new Erro("Falta a data do combinado: " + texto + ".");
      data = data || dataValida(k.agenda.data, true);
      var campos = { evento_id: ev.id, contato_id: cid, negocio_id: nid, quem: quem, tipo: tipo, texto: texto, data: data, cumprido: 0, criado_em: agora() };
      if (tipo === "tarefa" || tipo === "bloco") {
        var igual = tarefaIgual(cid, texto, data);
        if (igual && !tarefasDeCombinado()[igual.id]) campos.atividade_id = igual.id;
        else { campos.atividade_id = novaAtividade("tarefa", texto, "Combinado na " + origem, cid, nid, { vence: data, feito: 0, origem: ia ? "ia" : "painel", externos: { google_event_id: ev.google_event_id } }); cr.tarefas++; }
      }
      if (tipo === "bloco" || tipo === "reuniao") {
        var ag = k.agenda && typeof k.agenda === "object" ? k.agenda : {};
        var dia = dataValida(ag.data, true), a = horaValida(ag.inicio), b = horaValida(ag.fim);
        if (minutos(b) <= minutos(a)) throw new Erro("O fim precisa ser depois do início.");
        var evc = { titulo: tipo === "bloco" ? ("Reservado: " + texto).slice(0, 120) : texto.slice(0, 120), inicio: dia + "T" + a, fim: dia + "T" + b, local: tipo === "reuniao" && ev.local !== "Fora da agenda" ? ev.local : "" };  /* 11/12: não herda Fora da agenda (cairia em Para registrar antes da data) */
        var gid = CON.agenda.criar_evento(Object.assign({}, evc, { participantes: [] }));
        compensar("agenda", "apagar_evento", { event_id: gid });
        var agid = inserir("eventos", Object.assign({}, evc, { google_event_id: gid, registrado: 0, tipo: tipo === "bloco" ? "bloco" : "", convite: tipo === "reuniao" && !(cid && naoChamarDe(um("contatos", cid))) ? "rascunho" : "" }));
        if (tipo === "reuniao") { associar("evento", agid, "contato", cid); associar("evento", agid, "negocio", nid); }
        campos.agenda_id = agid; cr.eventos++;
      }
      if (quem === "Cliente" && !(cid && naoChamarDe(um("contatos", cid)))) cr.cobrancas.push(maisDias(data, 1));
      inserir("combinados", campos);
    });
    return cr;
  }
  function fraseCriado(cr) {
    var p = [];
    if (cr.tarefas) p.push(plural(cr.tarefas, "tarefa", "tarefas"));
    if (cr.eventos) p.push(plural(cr.eventos, "evento na agenda", "eventos na agenda"));
    var cob = cr.cobrancas.slice().sort();
    if (cob.length) { var ds = []; cob.forEach(function (x) { var y = dm(x); if (ds.indexOf(y) < 0) ds.push(y); }); ds.sort(); p.push(plural(cob.length, "cobrança", "cobranças") + " em " + ds.join(", ")); }
    return p.join(", ");
  }
  function marcarCombinado(kid, b) {
    var k = um("combinados", kid); if (!k) throw new Erro("Combinado não encontrado.", 404);
    var sim = b.cumprido !== false;
    grupo(sim ? "Combinado cumprido" : "Combinado reaberto", function () { feitoFicaNoDia(function () {
      atualizar("combinados", kid, { cumprido: sim ? 1 : 0, cumprido_em: sim ? agora() : "" });
      if (k.atividade_id) atualizar("atividades", k.atividade_id, { feito: sim ? 1 : 0 });
    }); });
    var r = { ok: true, mensagem: (sim ? "Cumprido: " : "Reaberto: ") + k.texto, desfazer: true };
    var falta = sim && k.contato_id && k.quem !== "Cliente" ? faltaFechar(k.contato_id) : null;
    return falta ? Object.assign(r, { cumprir: Object.assign({}, falta, { cliente: nomeCliente(um("contatos", k.contato_id)) }) }) : r;
  }
  function faltaFechar(cid) { var p = passoVencido(cid); return faltaCumprir(cid) || (p ? { passo: true, texto: p, cid: cid } : null); }  /* igual a falta_fechar */
  // tarefa 12, etapa 12: "Resolvido" no problema aberto, com Desfazer (igual a servidor/reunioes.py)
  function resolverProblema(aid, b) {
    var a = um("atividades", aid); if (!a || a.resultado !== "problema") throw new Erro("Problema não encontrado.", 404);
    var sim = b.resolvido !== false;
    grupo(sim ? "Problema resolvido" : "Problema reaberto", function () { feitoFicaNoDia(function () { atualizar("atividades", aid, { feito: sim ? 1 : 0 }); }); });
    var r = { ok: true, mensagem: sim ? "Problema resolvido" + aindaAberto(aid) : "Problema reaberto", desfazer: true }, cid = primeiro("atividade", aid, "contato");
    if (sim && cid) r.cumprir = cumprirDepoisDoProblema(cid);
    return r;
  }
  /* igual a cumprir_depois_do_problema: a pergunta do combinado leva junto o próximo passo vencido (usuária de teste, 21/12) */
  function cumprirDepoisDoProblema(cid) {
    var k = faltaCumprir(cid), passo = k ? passoVencido(cid) : "";
    if (!(k && passo && passo !== k.texto)) return k;
    var t = tarefaJunto(cid, [k.texto, passo]);  /* usuária de teste (21/12): a tarefa da mesma entrega vai junto */
    return Object.assign({}, k, t ? { passo_junto: passo, tarefa_junto: t } : { passo_junto: passo });
  }
  function tarefaJunto(cid, textos) {  /* igual a tarefa_junto do servidor */
    function limpa(t) { return semAcento(t).replace(/^[ .]+|[ .]+$/g, ""); }
    var deCombinado = {}; todos("combinados", function (k) { return k.contato_id === cid && k.atividade_id; }).forEach(function (k) { deCombinado[k.atividade_id] = 1; });
    var assunto = {}; textos.forEach(function (x) { Object.keys(palavrasPrincipais(x)).forEach(function (w) { assunto[w] = 1; }); });
    var ts = atividadesDe(cid).filter(function (a) { return a.tipo === "tarefa" && !a.feito && !deCombinado[a.id] && a.resultado !== "espera" && a.vence && a.vence <= hoje(); });
    var comuns = ts.length === 1 ? Object.keys(palavrasPrincipais(ts[0].titulo)).filter(function (w) { return assunto[w]; }) : [];
    /* revisor (22/12): uma palavra de toda tarefa de venda, sozinha, não diz o assunto (igual a PALAVRAS_DE_TODA_TAREFA) */
    var deToda = ["pedid", "clien", "retor", "ligar", "manda", "envia", "falar", "contat", "whats", "email", "mensa", "compr"];
    if (ts.length !== 1 || textos.map(limpa).indexOf(limpa(ts[0].titulo)) >= 0 || !(comuns.length >= 2 || comuns.some(function (w) { return deToda.indexOf(w) < 0; }))) return null;
    return { id: ts[0].id, texto: ts[0].titulo };
  }
  /* sobra de 19/12: "Resolvi tudo" fecha o problema, o passo e o combinado num passo só do Desfazer (igual a resolver_junto) */
  function resolverJunto(cid, b) {
    var c = contato(cid), prob = problemaAberto(cid), semProblema = b.problema_id == null;
    if (semProblema ? prob : (!prob || prob.id !== b.problema_id)) throw new Erro("O problema mudou. Confira na ficha.", 409);
    var passo = b.passo || "";
    if (semProblema && !(passo && b.combinado_id)) throw new Erro("Nada para fechar junto. Confira na ficha.", 409);
    if (passo && passo !== proximoDoCliente(c)[0]) throw new Erro("O próximo passo mudou. Confira na ficha.", 409);
    var kid = b.combinado_id, k = kid ? um("combinados", kid) : null;
    if (kid && (!k || k.contato_id !== cid || k.cumprido || (faltaCumprir(cid) || {}).id !== kid)) throw new Erro("O combinado mudou. Confira na ficha.", 409);
    var tid = b.tarefa_id;
    if (tid && !(semProblema && k && (tarefaJunto(cid, [k.texto, passo]) || {}).id === tid)) throw new Erro("A tarefa mudou. Confira na ficha.", 409);
    var feito = semProblema ? [] : ["o problema"];
    var rotulo = semProblema ? (tid ? "Cumpri os três" : tarefaJunto(cid, [k.texto, passo]) ? "Cumpri sem a tarefa" : "Cumpri os dois") : "Resolvi tudo";
    grupo(rotulo, function () {  /* igual ao servidor */
      if (!semProblema) resolverProblema(prob.id, { resolvido: true });
      if (passo) { proximoFeito(c, "", ""); feito.push("o próximo passo"); }
      if (k && !um("combinados", kid).cumprido) marcarCombinado(kid, { cumprido: true });
      if (k) feito.push("o combinado");
      if (tid) { concluirTarefa(tid, { feito: true }); feito.push("a tarefa"); }
    });
    return { ok: true, mensagem: (semProblema ? "Feito: " : "Resolvido: ") + (feito.length === 1 ? feito[0] : feito.slice(0, -1).join(", ") + " e " + feito[feito.length - 1]), desfazer: true };
  }
  /* o único combinado nosso que segue aberto, sem data ou já no prazo: a ficha oferece cumprir junto (igual ao servidor, falta_cumprir) */
  function faltaCumprir(cid) {
    var nos = combinadosDoCliente(cid).nos.abertos;
    return nos.length !== 1 || nos[0].tipo === "reuniao" || nos[0].data > hoje() ? null : { id: nos[0].id, texto: nos[0].texto };
  }
  /* igual a ainda_aberto do servidor: resolvido o problema, lembra o combinado seu que segue aberto */
  function aindaAberto(aid) {
    var cid = primeiro("atividade", aid, "contato"), nos = cid ? combinadosDoCliente(cid).nos.abertos : [];
    if (!nos.length) return "";
    return nos.length === 1 ? ". Ainda aberto: " + nos[0].texto : ". Ainda abertos: " + nos.length + " combinados seus";
  }
  function tarefaMudou(aid, feito) { todos("combinados", function (c) { return c.atividade_id === aid; }).forEach(function (k) { atualizar("combinados", k.id, { cumprido: feito ? 1 : 0, cumprido_em: feito ? agora() : "" }); }); }
  function marcarCobrado(kid) { if (!kid) return; var k = um("combinados", parseInt(kid, 10)); if (k && k.quem === "Cliente") atualizar("combinados", k.id, { cobrado_em: agora() }); }
  function cobranca(kid) {
    var k = um("combinados", kid); if (!k || k.quem !== "Cliente") throw new Erro("Combinado não encontrado.", 404);
    var c = contato(k.contato_id); exigirPodeChamar(c);
    var ev = k.evento_id ? um("eventos", k.evento_id) : null, p = c.nome.split(" ")[0], oque = k.texto.charAt(0).toLowerCase() + k.texto.slice(1);
    var quando = ev ? "Na nossa reunião de " + dm(ev.inicio) : "Na nossa conversa";
    return { combinado_id: kid, cliente: resumoCliente(c.id), telefone: c.telefone, email: c.email, whatsapp: !!c.telefone,
      texto: "Oi, " + p + ", tudo bem? Aqui é a " + F.vendedor + ", da " + F.empresa + ". " + quando + " você ficou de " + oque + " até " + dm(k.data) + ". Consegue me mandar hoje?",
      assunto: "Sobre o combinado de " + (ev ? dm(ev.inicio) : dm(k.data)),
      corpo: "Oi, " + p + ", tudo bem?\n\n" + quando + " você ficou de " + oque + " até " + dm(k.data) + ". Consegue me mandar hoje?\n\nObrigada,\n" + F.vendedor + ", " + F.empresa };
  }
  function enviarConvite(eid) {
    var ev = um("eventos", eid); if (!ev) throw new Erro("Evento não encontrado.", 404);
    var cid = eventoCliente(ev), c = cid ? um("contatos", cid) : null;
    if (!c || !c.email) throw new Erro("Este evento não tem cliente com e-mail.");
    if (ev.convite === "enviado") return { ok: true, mensagem: "O convite já foi enviado", desfazer: false };
    exigirPodeChamar(c);
    if ((ev.titulo + ev.local).indexOf(SENSIVEL.MARCA) >= 0 || (ev.titulo + ev.local).indexOf(SENSIVEL.MARCA_DOCUMENTO) >= 0 || ev.titulo === "Compromisso pessoal") throw new Erro("Este evento tem uma parte pessoal no título ou no local. Tire na sua Agenda antes de convidar o cliente.");  /* igual ao servidor */
    grupo("Convite enviado", function () {
      CON.agenda.mudar_evento(ev.google_event_id, { participantes: [c.email] });
      compensar("agenda", "mudar_evento", { event_id: ev.google_event_id, campos: { participantes: [] } });
      atualizar("eventos", eid, { convite: "enviado" });
    });
    return { ok: true, mensagem: "Convite enviado" + sufixo("agenda"), desfazer: true };
  }
  function mudarRelogio(b) {
    S.desloc = Math.max(0, Math.min(30, parseInt(b.dias, 10) || 0));
    sincronizar();
    return { ok: true, mensagem: "Relógio em " + rotuloDia(hoje()), desfazer: false };
  }

  /* ------------------------------------------------------------ rotas (iguais a servidor/api.py) */

  /* ------------------------------------------------------------ proposta (tarefa 18), igual a servidor/proposta.py */
  var PROP = { MAX_ITENS: 30, MAX_QUANTIDADE: 1000000, MAX_FRETE: 10000000 };
  function propCentavos(v) {  /* igual a proposta.centavos */
    if (typeof v === "boolean") throw new Erro("Valor inválido.");
    var t = String(v == null ? "" : v).trim().replace("R$", "").trim();
    if (t.indexOf(",") >= 0) t = t.replace(/\./g, "").replace(",", ".");
    if (!/^\d{1,12}(\.\d{1,2})?$/.test(t)) throw new Erro("Valor inválido: use reais com até dois centavos, como 25,90.");
    var p = t.split("."); return parseInt(p[0], 10) * 100 + (p[1] ? parseInt((p[1] + "0").slice(0, 2), 10) : 0);
  }
  function propRotulo(c) {  /* igual a proposta.rotulo */
    if (c < 0) throw new Erro("Valor negativo na proposta.");
    var i = Math.floor(c / 100), r = c % 100;
    return "R$ " + String(i).replace(/\B(?=(\d{3})+(?!\d))/g, ".") + "," + (r < 10 ? "0" : "") + r;
  }
  function propTabela() { return (F.bling && F.bling.tabela_de_precos) || { em: "", itens: [] }; }
  function propPorCodigo(tab) { var m = {}; (tab.itens || []).forEach(function (i) { if (i.codigo) m[String(i.codigo)] = i; }); return m; }
  function propSugeridos(cid, tab, h) {  /* igual a proposta.itens_sugeridos */
    var precos = propPorCodigo(tab), vistos = {}, saida = [];
    pedidosDe(cid).slice().sort(function (a, b) { return a.data < b.data ? 1 : a.data > b.data ? -1 : 0; }).filter(function (p) { return diasEntre(p.data, h) <= 365; }).slice(0, 1).forEach(function (p) {  /* igual ao servidor: o último pedido */
      JSON.parse(p.itens || "[]").forEach(function (it) {
        var cod = it && typeof it === "object" ? String(it.codigo || "") : ""; if (!cod || vistos[cod]) return; vistos[cod] = 1;
        var q = Math.round(quantidadeDoItem(it));  /* igual ao servidor: "1.000" é mil; item estranho, nada */
        saida.push({ codigo: cod, produto: (precos[cod] || it).produto || "", quantidade: Math.max(q, 1), sem_preco: !precos[cod] });
      });
    });
    return saida;
  }
  function propQuantidade(v) {
    if (typeof v === "boolean") throw new Erro("Quantidade inválida.");
    var s = String(v == null ? "" : v).trim();
    if (!/^[+-]?\d+$/.test(s)) throw new Erro("Quantidade inválida: use um número inteiro, como 100.");
    var q = parseInt(s, 10);
    if (q < 1 || q > PROP.MAX_QUANTIDADE) throw new Erro("Quantidade inválida: de 1 a 1.000.000.");
    return q;
  }
  function propCalcular(itens, frete, tab, minimo, freteCentavos) {  /* igual a proposta.calcular */
    if (!Array.isArray(itens) || itens.length > PROP.MAX_ITENS) throw new Erro("Itens inválidos: no máximo " + PROP.MAX_ITENS + ".");
    var precos = propPorCodigo(tab), linhas = [], trava = [], vistos = {};
    itens.forEach(function (it) {
      if (!it || typeof it !== "object" || Array.isArray(it)) throw new Erro("Item inválido.");
      var cod = String(it.codigo || "").trim().slice(0, 40);
      if (!cod) throw new Erro("Item sem código.");
      if (vistos[cod]) throw new Erro("O item " + cod + " aparece duas vezes: junte as quantidades.");
      vistos[cod] = 1;
      var q = propQuantidade(it.quantidade), t = precos[cod];
      if (!t) {
        var nome = String(it.produto || cod).slice(0, 80);
        trava.push(nome + " não tem preço na tabela: tire o item ou peça o preço ao dono.");
        linhas.push({ codigo: cod, produto: nome, quantidade: q, unidade: "", preco: null, preco_rotulo: "sem preço", valor: null, valor_rotulo: "" });
        return;
      }
      var pr = t.preco_centavos;
      linhas.push({ codigo: cod, produto: t.produto, quantidade: q, unidade: t.unidade || "", preco: pr, preco_rotulo: propRotulo(pr), valor: q * pr, valor_rotulo: propRotulo(q * pr) });
    });
    if (!linhas.length) trava.push("A proposta não tem nenhum item.");
    var informado = freteCentavos != null || String(frete != null ? frete : "").trim() !== "";  /* igual ao servidor: em branco é a definir */
    var fc = freteCentavos != null ? freteCentavos : propCentavos(informado ? frete : 0);
    if (fc > PROP.MAX_FRETE) throw new Erro("Frete alto demais: confira o valor.");
    var sub = linhas.reduce(function (s, x) { return s + (x.valor == null ? 0 : x.valor); }, 0), avisos = [];
    if (linhas.length && !trava.length && minimo && sub < minimo) avisos.push("Abaixo do pedido mínimo da empresa (" + propRotulo(minimo) + "): faltam " + propRotulo(minimo - sub) + ".");
    return { itens: linhas, subtotal: sub, subtotal_rotulo: propRotulo(sub), frete: fc, frete_informado: informado, frete_rotulo: fc ? propRotulo(fc) : (informado ? "Grátis" : "A definir"), total: sub + fc, total_rotulo: propRotulo(sub + fc),
      tabela_em: tab.em || "", trava: trava, avisos: avisos };
  }
  function propCondicoes(c, h) {  /* igual a proposta.condicoes */
    c = c && typeof c === "object" ? c : {};
    /* usuária de teste (28/12): o erro diz qual das duas datas (igual a proposta._data_do_campo) */
    function doCampo(v, campo) { try { return dataValida(v); } catch (e) { throw new Erro(campo + ": data inválida."); } }
    var chegada = doCampo(c.chegada, "Chega até"), validade = doCampo(c.validade, "Vale até");
    var pagamento = limpo(String(c.pagamento || "").split(/\s+/).filter(Boolean).join(" "), 120, false, "pagamento");
    var semDatas = pagamento.replace(/\d{1,2}\/\d{1,2}\/\d{4}|\d{4}-\d{2}-\d{2}/g, " ");
    if (/@|(^|[^\d])(\d[\s.,()\/-]?){8,}/.test(semDatas) || semDatas.split(/\s+/).some(function (t) { return /^(?=(?:[^0-9]*[0-9]){3})(?=.*[A-Za-z])[A-Za-z0-9-]{8,}$/.test(t) && !t.split("-").every(function (p) { return /^(?:[0-9]*[A-Za-z]*|[A-Za-z]*[0-9]*)$/.test(p); }); }) || chaveEmPedacos(semDatas.split(/\s+/).filter(Boolean))) throw new Erro("Não ponha documento, telefone, e-mail nem chave Pix no pagamento.");
    if (chegada && chegada < h) throw new Erro("A chegada não pode ser antes de hoje.");
    if (validade && validade < h) throw new Erro("A validade não pode ser antes de hoje.");
    if (validade && validade > maisDias(h, 60)) throw new Erro("A validade vai até 60 dias a partir de hoje.");
    return { chegada: chegada, pagamento: pagamento, validade: validade };
  }
  function propFaltam(conta, cond, h) {  /* igual a proposta.faltam */
    var f = conta.trava.slice();
    if (conta.frete_informado === false) f.push("Falta o frete: ponha 0 se for grátis.");
    [["chegada", "a data de chegada"], ["pagamento", "a forma de pagamento"], ["validade", "até quando vale"]].forEach(function (k) { if (!cond[k[0]]) f.push("Falta " + k[1] + "."); });
    if (cond.chegada && cond.chegada < h) f.push("A data de chegada já passou: reveja.");
    if (cond.validade && cond.validade < h) f.push("A proposta venceu em " + ddmmaaaa(cond.validade) + ": reveja os preços e a validade.");
    return f;
  }
  function propAvisarDatas(conta, chegada, validade) {  /* igual a proposta.avisar_datas */
    var limite = maisDias(hoje(), 60);
    if (validade && validade > limite) conta.aviso_datas = "Vale até no máximo " + ddmmaaaa(limite) + " (60 dias a partir de hoje).";
    else conta.aviso_datas = chegada && validade && validade < chegada ? "Vale até " + ddmmaaaa(validade).slice(0, 5) + ", antes da chegada em " + ddmmaaaa(chegada).slice(0, 5) + ": confira as datas." : "";
    return conta;
  }
  function propTexto(pessoa, conta, cond) {  /* igual a proposta.texto */
    var nome = String(pessoa || "").split(/\s+/).filter(Boolean)[0] || "";
    var l = ["Oi" + (nome ? ", " + nome : "") + "! Tudo bem?", "", "Segue a proposta da " + F.empresa + ":"];
    conta.itens.forEach(function (x) { l.push("- " + x.produto + ": " + String(x.quantidade).replace(/\B(?=(\d{3})+(?!\d))/g, ".") + " " + (x.quantidade === 1 ? "unidade" : "unidades") + " a " + x.preco_rotulo + ", " + x.valor_rotulo); });
    l.push("Frete: " + (conta.frete ? conta.frete_rotulo : "grátis"));
    l.push("Total: " + conta.total_rotulo, "", "Chegada: até " + ddmmaaaa(cond.chegada) + ".", "Pagamento: " + cond.pagamento.replace(/\.+$/, "") + ".",
      "Proposta válida até " + ddmmaaaa(cond.validade) + ".", "", F.vendedor + ", " + F.empresa);
    return l.join("\n");
  }
  function negocioDaNovaProposta(cid) {  /* igual a nucleo._negocio_da_nova_proposta */
    var abertos = associados("contato", cid, "negocio").map(function (i) { return um("negocios", i); }).filter(function (n) { return n && ["Encerrado", "Ativo", "Comprou"].indexOf(n.etapa) < 0; });
    return abertos.length ? abertos.slice().sort(porChaves("-etapa_desde", "-id"))[0] : null;
  }
  function propostaSubstituida(cid) {  /* igual a nucleo._proposta_substituida (usuária de teste, 24/12) */
    var n = negocioDaNovaProposta(cid);
    if (!n || (n.etapa !== "Proposta enviada" && n.etapa !== "Oferta enviada")) return "";
    return n.titulo + ", de " + dinheiro(n.valor);
  }
  function propostaEnviada(cid, centavos, conversaId) {  /* igual a nucleo._proposta_enviada */
    var c = um("contatos", cid);
    var funil = FUNIS[c.roteiro] ? c.roteiro : "lojistas", etapa = funil === "consumidor" ? "Oferta enviada" : "Proposta enviada", valor = centavos / 100;
    var n = negocioDaNovaProposta(cid), trocou = !!n && (n.etapa === "Proposta enviada" || n.etapa === "Oferta enviada");
    if (n) {
      atualizar("negocios", n.id, { valor: valor, etapa: etapa, etapa_desde: hoje() });
      var nid = n.id;
    } else {
      nid = inserir("negocios", { titulo: "Proposta de " + ddmm(hoje()), valor: valor, funil: funil, etapa: etapa, etapa_desde: hoje(), criado_em: hoje(), hubspot_id: "" });
      associar("contato", cid, "negocio", nid);
    }
    associar("conversa", conversaId, "negocio", nid);  /* revisor (24/12): o e-mail da proposta fica ligado ao negócio */
    associados("contato", cid, "conversa").forEach(function (i) {  /* igual ao servidor: o pedido de orçamento fica respondido */
      var cv = um("conversas", i); if (!cv || cv.estado !== "precisa" || cv.origem === "proposta") return;
      var deles = todos("mensagens", function (m) { return m.conversa_id === cv.id && !m.minha; }, porChaves("quando", "id"));
      if (deles.length && pediuOrcamento(deles[deles.length - 1])) atualizar("conversas", cv.id, { estado: "aguardando" });
    });
    if (["Parado", "Novo contato", "Em conversa", "Em atendimento"].indexOf(c.etapa) >= 0) atualizar("contatos", cid, { etapa: etapa });  /* igual ao servidor: só quem ainda não comprava */
    var passo = proximoDoCliente(um("contatos", cid))[0] || "";  /* igual ao servidor: o "Enviar a proposta" some */
    if (/^\s*(enviar|mandar)\b.*\b(proposta|tabela|or[cç]amento)/i.test(passo) || (trocou && passoDaCobranca(passo))) mudarProximoDoCliente(cid, "Acompanhar a proposta de " + ddmm(hoje()), maisDias(hoje(), REGRAS.dias_proposta_aberta));
  }
  function propostaDaFicha(cid) {  /* igual a nucleo._proposta_da_ficha */
    var rasc = pref("proposta:" + cid, null), enviada = "", valor = 0;
    associados("contato", cid, "conversa").forEach(function (i) {
      var cv = um("conversas", i); if (!cv || cv.origem !== "proposta") return;
      var ms = todos("mensagens", function (m) { return m.conversa_id === cv.id && m.minha; }, porChaves("quando", "id"));
      if (ms.length && ms[ms.length - 1].quando > enviada) { enviada = ms[ms.length - 1].quando; valor = cv.proposta_centavos; }
    });
    var nova = !!rasc && (!enviada || rasc.salvo_em > enviada || !!rasc.mudou_depois);  /* igual ao servidor */
    var et = atividadesDe(cid).filter(function (a) { return a.titulo.indexOf("Etapa: ") === 0 && enviada && a.quando >= enviada; });  /* igual ao servidor */
    var fim = et.length && et[et.length - 1].titulo === "Etapa: Encerrado" ? et[et.length - 1].quando : "";
    var res = atividadesDe(cid).filter(function (a) { return enviada && a.quando >= enviada && (a.titulo.indexOf("Proposta aceita: ") === 0 || a.titulo.indexOf("Proposta recusada: ") === 0); }), resultado = "";
    if (res.length && et.length) {  /* igual ao servidor: vale enquanto a última mudança de etapa for a do resultado */
      var r = res[res.length - 1], ult = et[et.length - 1].titulo;
      if (r.titulo.indexOf("Proposta aceita: ") === 0 && (ult === "Etapa: Ativo" || ult === "Etapa: Comprou")) resultado = "aceita em " + ddmm(r.quando) + " por " + r.titulo.slice(17);
      else if (r.titulo.indexOf("Proposta recusada: ") === 0 && fim) { resultado = "recusada em " + ddmm(r.quando) + " (" + r.titulo.slice(19) + ")"; fim = ""; }
    }
    return { rascunho: nova ? ddmm(rasc.salvo_em) : "", enviada: enviada ? ddmm(enviada) : "", valor_rotulo: enviada ? propRotulo(valor) : "", encerrada: fim ? ddmm(fim) : "", resultado: resultado };
  }
  function cobradaPrimeiro(linhas) {  /* igual a nucleo._cobrada_primeiro (usuária de teste, 22/12) */
    var novas = {}, saida = [];
    linhas.forEach(function (x) { if (!x._antiga) novas[x.contato_id] = true; });
    linhas.forEach(function (x) {
      if (x._antiga && novas[x.contato_id]) return;
      saida.push(x);
      if (!x._antiga) linhas.forEach(function (y) { if (y._antiga && y.contato_id === x.contato_id) saida.push(y); });
    });
    saida.forEach(function (x) { delete x._antiga; });
    return saida;
  }
  var ETAPAS_DEPOIS_DA_PROPOSTA = ["Ativo", "Comprou", "Encerrado"];
  function enviadaDoNegocio(nid) {  /* igual a _enviada_do_negocio */
    var t = "";
    associados("negocio", nid, "conversa").forEach(function (i) {
      var ms = todos("mensagens", function (m) { return m.conversa_id === i && m.minha; }, porChaves("quando", "id"));
      if (ms.length && ms[0].quando > t) t = ms[0].quando;
    });
    return t;
  }
  function rotuloDoEnvio(cid, n, dias, titulo) {  /* igual a _rotulo_do_envio (usuária de teste, 23/12): reaberta pelo Funil não diz "Enviada" */
    var quando = dias <= 0 ? "hoje" : "em " + ddmm(n.etapa_desde), antes = null, volta = "", saiu = null;
    associados("negocio", n.id, "atividade").forEach(function (i) {
      var a = um("atividades", i), k = a ? (a.corpo || "").lastIndexOf(": de ") : -1;
      if (k < 0) return;
      var de = a.corpo.slice(k + 5).split(" para ")[0];
      if (a.titulo === "Etapa: " + n.etapa && a.quando.slice(0, 10) === n.etapa_desde) { antes = de; volta = a.quando; }
      else if ((de === "Proposta enviada" || de === "Oferta enviada") && ETAPAS_DEPOIS_DA_PROPOSTA.indexOf(a.titulo.slice(7)) >= 0 && (!saiu || a.quando >= saiu.quando)) saiu = a;
    });
    var enviada = enviadaDoNegocio(n.id);
    if (antes === null || enviada >= volta) return "Enviada " + quando;
    if (ETAPAS_DEPOIS_DA_PROPOSTA.indexOf(antes) < 0) return "Marcada como enviada " + quando;
    /* usuária de teste (24/12): a reaberta diz também quando a proposta saiu da primeira vez, se saiu pelo painel */
    var fatos = enviada && titulo !== "Proposta de " + ddmm(enviada) ? [["enviada", ddmm(enviada)]] : [];
    if (saiu && saiu.quando < volta) fatos.push([saiu.titulo === "Etapa: Encerrado" ? "encerrada" : "aceita", ddmm(saiu.quando)]);
    if (fatos.length === 2 && fatos[0][1] === fatos[1][1]) fatos = [[fatos[0][0] + " e " + fatos[1][0], fatos[0][1]]];  /* usuária de teste (25/12) */
    return "Reaberta " + quando + (fatos.length ? " (" + fatos.map(function (f) { return f[0] + " em " + f[1]; }).join(", ") + ")" : "");
  }
  function propostasEmAberto() {  /* igual a nucleo.propostas_em_aberto (tarefa 18, etapa 4) */
    var h = hoje(), livres = {}, terminar = [], respondeu = [], esperando = [];
    todos("contatos", function (c) { return !naoChamarDe(c) && c.etapa !== "Encerrado"; }, porChaves("id")).forEach(function (c) {
      livres[c.id] = c;
      var caixa = null;
      associados("contato", c.id, "conversa").forEach(function (i) { var cv = um("conversas", i); if (cv && cv.origem === "proposta" && cv.rascunho) caixa = cv; });
      if (caixa) terminar.push({ contato_id: c.id, nome: nomeCliente(c), valor_rotulo: propRotulo(caixa.proposta_centavos), situacao: "No e-mail, falta enviar", conversa_id: caixa.id });
      else if (propostaDaFicha(c.id).rascunho) {
        var q = rotuloQuando(pref("proposta:" + c.id, null).salvo_em, h), conta = proposta(c.id).conta;
        terminar.push({ contato_id: c.id, nome: nomeCliente(c), valor_rotulo: conta.itens.length ? conta.total_rotulo : "Sem itens",
          situacao: "Rascunho guardado " + (q.indexOf(":") >= 0 ? "às " + q : q === "Ontem" ? "ontem" : "em " + q), conversa_id: null });
      }
    });
    todos("negocios", function (n) { return n.etapa === "Proposta enviada" || n.etapa === "Oferta enviada"; }, porChaves("etapa_desde", "id")).forEach(function (n) {
      var cid = primeiro("negocio", n.id, "contato");
      if (!livres[cid]) return;
      var cobrada = propostaACobrar(cid), antiga = cobrada.id !== n.id;  /* sobras do revisor (21/12), igual ao servidor */
      var val = antiga ? "" : validadeEnviada(cid), dias = diasEntre(n.etapa_desde, h), situacao, alerta = false, grupo = esperando;
      var mostra = associados("contato", cid, "negocio").filter(function (i) { var x = um("negocios", i); return x && (x.etapa === "Proposta enviada" || x.etapa === "Oferta enviada"); }).length > 1
          && n.titulo !== "Proposta de " + ddmm(n.etapa_desde);  /* igual ao servidor: sem repetir a data */
      var enviada = rotuloDoEnvio(cid, n, dias, mostra ? n.titulo : "");
      if (mostra) enviada = n.titulo + ". " + enviada;  /* usuária de teste (24/12): o nome do negócio diz qual é qual */
      var pr1 = primeiraResposta(cid, desdeDaProposta(cid, n)), resposta = pr1[0];
      if (resposta) { situacao = enviada + ". Respondeu\u00a0" + rotuloResposta(resposta, h); grupo = respondeu; }
      else if (antiga) situacao = enviada + ". Tarefas cobra só a outra, de " + dinheiro(cobrada.valor);
      else if (val && val < h) { situacao = enviada + ". Venceu em " + ddmm(val); alerta = true; }
      else situacao = dias <= 0 ? enviada : enviada + ", sem resposta há " + plural(dias, "dia", "dias");
      if (val && val >= h) situacao += ". Vale até " + ddmm(val);
      grupo.push({ contato_id: cid, negocio_id: n.id, nome: nomeCliente(livres[cid]), valor_rotulo: dinheiro(n.valor), situacao: situacao, alerta: alerta, _antiga: antiga,
        resposta_conversa_id: resposta ? pr1[1] : null });
    });
    respondeu = cobradaPrimeiro(respondeu); esperando = cobradaPrimeiro(esperando);
    var clientes = Object.keys(livres).map(function (k) { var c = livres[k]; return { id: c.id, nome: nomeCliente(c), pessoa: c.nome }; });
    clientes.sort(function (a, b) { var x = a.nome.toLowerCase(), y = b.nome.toLowerCase(); return x < y ? -1 : x > y ? 1 : a.id - b.id; });
    return { terminar: terminar, respondeu: respondeu, esperando: esperando, clientes: clientes };
  }
  /* decisão do Vini (21/12): quem ainda não é cliente recebe proposta, cadastrado no painel (igual a nucleo.cliente_novo) */
  function semPessoal(t, nome) {  /* igual a sem_pessoal (revisor, 22/12) */
    if (t && SENSIVEL.texto(t)[1]) throw new Erro("Tire a parte pessoal do " + nome + ": o painel não guarda dado sensível.");
    return t;
  }
  function soDigitos(t) { return String(t || "").replace(/\D/g, ""); }
  function telefoneValido(t) {
    t = String(t == null ? "" : t).trim();
    if (t && (t.length > 30 || !/^[\d\s()+-]+$/.test(t) || [10, 11].indexOf(soDigitos(t).length) < 0)) throw new Erro("Telefone com DDD, como (00) 90000-0101.");
    if (!/^\(\d{2}\)/.test(t) && pareceCpf(soDigitos(t))) throw new Erro("Este número parece um CPF, e o painel não guarda CPF. Se é telefone, escreva o DDD entre parênteses, como (00) 90000-0101.");  /* igual ao servidor (tarefa 19, etapa 8) */
    return t;
  }
  function pareceCpf(d) { return SENSIVEL.pareceCpf(d); }  /* um lugar só (tarefa 19, etapa 9) */
  function emailValido(t) {
    t = limpo(t, 120, false, "e-mail").toLowerCase();
    if (t && !/^[^@\s<>,;]+@[^@\s<>,;]+\.[^@\s<>,;]+$/.test(t)) throw new Erro("E-mail incompleto, como nome@loja.com.br.");
    return t;
  }
  function jaCadastrado(frase, c) {  /* igual a nucleo._ja_cadastrado */
    if (c && !naoChamarDe(c) && c.etapa !== "Encerrado") return new Erro(frase, 409, { cliente_id: c.id, cliente_nome: nomeCliente(c) });
    return new Erro(frase + " Veja a ficha em Clientes.", 409);
  }
  function clienteNovo(c) {
    var pessoa = limpo(c.pessoa, 80, true, "nome da pessoa"), loja = limpo(c.loja, 80, false, "nome da loja");
    var telefone = telefoneValido(c.telefone), email = emailValido(c.email);
    if (!telefone && !email) throw new Erro("Preencha o telefone ou o e-mail, para mandar a proposta.");
    todos("contatos", null, porChaves("id")).forEach(function (x) {
      if (email && x.email.toLowerCase() === email) throw jaCadastrado("Esse e-mail já é de " + nomeCliente(x) + ".", x);
      if (telefone && soDigitos(x.telefone) === soDigitos(telefone)) throw jaCadastrado("Esse telefone já é de " + nomeCliente(x) + ".", x);
    });
    if (loja) todos("empresas", null, porChaves("id")).forEach(function (e) {
      var cid = primeiro("empresa", e.id, "contato");
      if (semAcento(e.nome).split(/\s+/).filter(Boolean).join(" ") === semAcento(loja).split(/\s+/).filter(Boolean).join(" ")) throw jaCadastrado(e.nome + " já está cadastrada.", cid ? um("contatos", cid) : null);
    });
    var cid = grupo("Cliente cadastrado", function () {
      var id = inserir("contatos", { nome: pessoa, email: email, telefone: telefone, roteiro: loja ? "lojistas" : "consumidor", etapa: "Novo contato", criado_em: agora() });
      if (loja) associar("contato", id, "empresa", inserir("empresas", { nome: loja, segmento: "Loja", criado_em: agora() }));
      return id;
    });
    return { ok: true, id: cid, desfazer: true, mensagem: "Cliente cadastrado: " + (loja || pessoa) };
  }
  function propCliente(cid) { var c = contato(cid); if (naoChamarDe(c)) throw new Erro("Este cliente pediu para não ser chamado: sem proposta.", 409); return c; }
  function proposta(cid) {  /* igual a nucleo.proposta */
    var c = propCliente(cid);
    var tab = propTabela(), rasc = propostaDaFicha(cid).rascunho ? pref("proposta:" + cid, null) : null, itens, frete, cond = { chegada: "", pagamento: "", validade: "" };
    if (rasc) { itens = rasc.itens; frete = rasc.frete; Object.keys(cond).forEach(function (k) { if (rasc.condicoes && rasc.condicoes[k]) cond[k] = rasc.condicoes[k]; }); }
    else { itens = propSugeridos(cid, tab, hoje()); frete = null; }
    var conta = propGiro(cid, propCalcular(itens, null, tab, REGRAS.pedido_minimo_centavos || 0, frete));
    propAvisarDatas(conta, cond.chegada, cond.validade);
    var falta = propFaltam(conta, cond, hoje());
    return { cliente_id: +cid, itens: itens, conta: conta, tabela_em_rotulo: tab.em ? ddmmaaaa(tab.em) : "",
      rascunho: rasc ? { salvo_em_rotulo: rotuloQuando(rasc.salvo_em, hoje()) } : null,
      condicoes: cond, falta: falta, substitui: propostaSubstituida(cid), datas_entre: { min: hoje(), validade_max: maisDias(hoje(), 60) }, texto: falta.length ? "" : propTexto(c.nome, conta, cond),
      produtos: (tab.itens || []).map(function (i) { return { codigo: i.codigo, produto: i.produto, preco_rotulo: propRotulo(i.preco_centavos) }; }) };
  }
  function maiorPorCodigo(pedidos) {  /* igual a giro.maior_por_codigo */
    var m = {};
    pedidos.forEach(function (p) {
      if (!Array.isArray(p.itens)) return;
      p.itens.forEach(function (it) { var cod = it && typeof it === "object" ? String(it.codigo || "") : "", q = quantidadeDoItem(it); if (cod && q > (m[cod] || 0)) m[cod] = q; });
    });
    return m;
  }
  function maiorJaComprado(cid) { return maiorPorCodigo(pedidosDe(cid).map(function (p) { return { itens: JSON.parse(p.itens || "[]") }; })); }
  function propGiro(cid, conta) {  /* igual a nucleo._giro_na_proposta */
    var g = {}; giroPorProduto(pedidosDe(cid).map(function (p) { return { data: p.data, itens: JSON.parse(p.itens) }; }), hoje()).forEach(function (x) { if (x.por_mes) g[x.produto] = x; });
    conta.giro = {};
    var maior = maiorJaComprado(cid);  /* igual ao servidor: o que ela já comprou de uma vez não é surpresa */
    conta.itens.forEach(function (x) { var y = g[x.produto]; if (y && x.quantidade > 3 * y.por_mes && x.quantidade > (maior[x.codigo] || 0)) conta.giro[x.codigo] = numeroRotulo(x.quantidade) + " é " + numeroRotulo(Math.floor(x.quantidade * 10 / y.por_mes) / 10) + " vezes o que o cliente gira: " + y.por_mes_rotulo + ". Se fizer sentido, ofereça menos ou entrega dividida."; });
    return conta;
  }
  function calcularProposta(cid, c) {
    propCliente(cid); c = c && typeof c === "object" ? c : {};
    var conta = propGiro(cid, propCalcular(c.itens || [], c.frete, propTabela(), REGRAS.pedido_minimo_centavos || 0));
    try { return propAvisarDatas(conta, dataValida(c.chegada), dataValida(c.validade)); } catch (e) { if (e instanceof Erro) { conta.aviso_datas = ""; return conta; } throw e; }  /* igual ao servidor */
  }
  function guardarProposta(cid, c) {
    propCliente(cid); c = c && typeof c === "object" ? c : {};
    var conta = propCalcular(c.itens || [], c.frete, propTabela(), REGRAS.pedido_minimo_centavos || 0);
    var cond = propCondicoes(c, hoje());
    var antes = pref("proposta:" + cid, null) || {};
    S.prefs["proposta:" + cid] = { itens: conta.itens.map(function (x) { return { codigo: x.codigo, produto: x.produto, quantidade: x.quantidade }; }), frete: conta.frete_informado ? conta.frete : null, condicoes: cond, salvo_em: agora() };
    if (antes.levado) Object.assign(S.prefs["proposta:" + cid], { levado: true, mudou_depois: true });  /* igual ao servidor */
    return { ok: true, mensagem: "Rascunho da proposta guardado. Nada foi enviado", desfazer: false, conta: propAvisarDatas(propGiro(cid, conta), cond.chegada, cond.validade) };
  }
  function propostaParaEmail(cid) {  /* igual a nucleo.proposta_para_email */
    var c = propCliente(cid), p = proposta(cid);
    if (p.falta.length || !p.rascunho) throw new Erro("A proposta ainda não está pronta: guarde e confira o que falta.");
    if (!c.email) throw new Erro("Este cliente não tem e-mail na ficha.");
    var ja = associados("contato", +cid, "conversa").map(function (i) { return um("conversas", i); }).filter(function (cv) { return cv && cv.origem === "proposta" && cv.rascunho; })[0];
    if (ja) {  /* igual ao servidor: levar de novo troca o texto */
      var aMao = !!ja.proposta_texto && ja.rascunho !== ja.proposta_texto;  /* igual ao servidor: o texto mudado à mão fica guardado */
      grupo("Proposta trocada no e-mail", function () { atualizar("conversas", ja.id, { rascunho: p.texto, proposta_texto: p.texto, rascunho_anterior: aMao ? ja.rascunho : (ja.rascunho_anterior || ""), rascunho_mao: aMao ? frasesAMao(ja.rascunho, ja.proposta_texto) : (ja.rascunho_mao || ""), proposta_centavos: p.conta.total, proposta_validade: p.condicoes.validade }); });
      marcarLevado(cid);
      return { ok: true, mensagem: "Proposta trocada na Caixa. Confira e toque em Enviar", desfazer: true, conversa_id: ja.id };
    }
    var id; grupo("Proposta levada ao e-mail", function () {
      id = inserir("conversas", { gmail_thread_id: "", assunto: "Proposta " + F.empresa, categoria: "principal", estado: "precisa", ultima_em: agora(), outro_nome: c.nome, outro_email: c.email, rascunho: p.texto, proposta_texto: p.texto, rascunho_dia: "", origem: "proposta", proposta_centavos: p.conta.total, proposta_validade: p.condicoes.validade });
      associar("conversa", id, "contato", +cid);
    });
    marcarLevado(cid);
    return { ok: true, mensagem: "Proposta no e-mail, como rascunho. Confira e toque em Enviar", desfazer: true, conversa_id: id };
  }
  function frasesAMao(mao, auto) {  /* igual a proposta.frases_a_mao */
    var linhasAuto = String(auto || "").split("\n").map(function (x) { return x.trim(); }).filter(Boolean), saida = [];
    String(mao || "").split("\n").forEach(function (l) {
      var linha = l.trim(); if (!linha || linhasAuto.some(function (a) { return a.indexOf(linha) >= 0; })) return;
      var extra = linha, frase = false;
      linhasAuto.forEach(function (a) {
        if (a.length < 5) return;
        if (linha.slice(0, a.length) === a && linha.length - a.length < extra.length) { extra = linha.slice(a.length); frase = /[.!?]$/.test(a) && /^[A-ZÀ-Ý]/.test(extra.trim()); }
        if (linha.length >= a.length && linha.slice(linha.length - a.length) === a && linha.length - a.length < extra.length) { extra = linha.slice(0, linha.length - a.length); frase = /[.!?]$/.test(extra.trim()); }
      });
      if (extra !== linha && !frase) return;  /* igual ao servidor: só frase inteira volta */
      if (extra === linha && linhasAuto.some(function (a) {  /* igual a _parecida */
        var p = 0; while (p < Math.min(linha.length, a.length) && linha[p] === a[p]) p++;
        var s = 0; while (s < Math.min(linha.length, a.length) - p && linha[linha.length - 1 - s] === a[a.length - 1 - s]) s++;
        return p + s >= 10;
      })) return;
      extra = extra.trim();
      if (/[A-Za-zÀ-ÿ]/.test(extra) && saida.indexOf(extra) < 0) saida.push(extra);
    });
    return saida.join("\n");
  }
  function chaveEmPedacos(ps) {  /* igual a proposta._chave_em_pedacos */
    var junto = "";
    for (var i = 0; i <= ps.length; i++) {
      var p = i < ps.length ? ps[i] : "";
      if (/^(?=.*[0-9])[0-9A-Fa-f-]+$/.test(p) && (/^[0-9]+[dD]+$/.test(p) || p.replace(/-/g, "").length < 4)) continue;
      if (/^(?=.*[0-9])[0-9A-Fa-f-]+$/.test(p)) { junto += p.replace(/-/g, ""); continue; }
      if (/^[A-Fa-f]{4}$/.test(p) && /[A-Za-z]/.test(junto) && i + 1 < ps.length && /^(?=.*[0-9])[0-9A-Fa-f-]+$/.test(ps[i + 1])) { junto += p; continue; }  /* igual ao servidor: só entre dois pedaços de chave */
      if (junto.length >= 8 && (junto.match(/[0-9]/g) || []).length >= 3 && /[A-Za-z]/.test(junto)) return true;
      junto = "";
    }
    return false;
  }
  function guardarTextoProposta(id, c) {  /* igual a nucleo.guardar_texto_proposta */
    var cv = um("conversas", id); if (!cv) throw new Erro("Conversa não encontrada.", 404);
    if (cv.origem !== "proposta" || !cv.rascunho || cv.estado !== "precisa") throw new Erro("Só o texto da proposta que ainda não saiu fica guardado por aqui.");
    var texto = limpo(c.corpo, 5000, true, "texto do e-mail");
    semDiario(function () { atualizar("conversas", cv.id, { rascunho: texto }); });
    guardar();
    return { ok: true };
  }
  function marcarLevado(cid) { S.prefs["proposta:" + cid] = Object.assign({}, pref("proposta:" + cid, null), { levado: true, mudou_depois: false }); }  /* igual a _marcar_levado */
  function descartarProposta(cid) { contato(cid); S.prefs["proposta:" + cid] = null; return { ok: true, mensagem: "Rascunho da proposta descartado", desfazer: false }; }
  var ROTAS = [
    ["GET", /^\/api\/inicio$/, function (q) { return inicio(); }],
    ["GET", /^\/api\/contadores$/, function () { return contadores(); }],
    ["POST", /^\/api\/preferencias$/, function (q, c) { return preferencias(c); }],
    ["POST", /^\/api\/sincronizar$/, function () { sincronizar(); return { ok: true, mensagem: "Atualizado" }; }],
    ["GET", /^\/api\/bem-estar$/, function () { return bemEstar(); }],
    ["POST", /^\/api\/bem-estar$/, function (q, c) { return mudarBemEstar(c); }],
    ["GET", /^\/api\/hoje$/, function () { return planoHoje(); }],
    ["POST", /^\/api\/hoje$/, function (q, c) { return mudarPlano(c); }],
    ["GET", /^\/api\/caixa$/, function () { return caixa(); }],
    ["GET", /^\/api\/caixa\/(\d+)$/, function (q, c, i) { return conversa(i); }],
    ["POST", /^\/api\/caixa\/(\d+)\/enviar$/, function (q, c, i) { return enviarResposta(i, c); }],
    ["POST", /^\/api\/caixa\/(\d+)\/rascunho$/, function (q, c, i) { return guardarTextoProposta(i, c); }],
    ["POST", /^\/api\/caixa\/(\d+)\/ligar$/, function (q, c, i) { return ligarConversa(i, c); }],
    ["POST", /^\/api\/caixa\/(\d+)\/tarefa$/, function (q, c, i) { var cv = um("conversas", i); if (!cv) throw new Erro("Conversa não encontrada.", 404); return criarTarefa(primeiro("conversa", i, "contato"), c, "Tarefa criada"); }],
    ["GET", /^\/api\/agenda$/, function (q) { return agenda(q.inicio || "", q.dias || "1"); }],
    ["POST", /^\/api\/agenda$/, function (q, c) { return criarEvento(c); }],
    ["POST", /^\/api\/agenda\/(\d+)$/, function (q, c, i) { return mudarEvento(i, c); }],
    ["GET", /^\/api\/clientes$/, function (q) { return clientes(q.q || ""); }],
    ["GET", /^\/api\/clientes\/(\d+)$/, function (q, c, i) { return ficha(i); }],
    ["POST", /^\/api\/clientes\/novo$/, function (q, c) { return clienteNovo(c); }],
    ["POST", /^\/api\/clientes\/(\d+)\/tirar$/, function (q, c, i) { return tirarContato(i); }],
    ["POST", /^\/api\/clientes\/(\d+)\/registrar$/, function (q, c, i) { return registrarContato(i, c); }],
    ["POST", /^\/api\/clientes\/(\d+)\/tarefa$/, function (q, c, i) { contato(i); return criarTarefa(i, c, "Tarefa criada"); }],
    ["POST", /^\/api\/clientes\/(\d+)\/email$/, function (q, c, i) { return emailNovo(i, c); }],
    ["POST", /^\/api\/clientes\/(\d+)\/proximo$/, function (q, c, i) { return mudarProximo(i, c); }],
    ["GET", /^\/api\/clientes\/(\d+)\/whatsapp$/, function (q, c, i) { return whatsapp(i); }],
    ["GET", /^\/api\/propostas$/, function () { return propostasEmAberto(); }],
    ["GET", /^\/api\/clientes\/(\d+)\/proposta$/, function (q, c, i) { return proposta(i); }],
    ["POST", /^\/api\/clientes\/(\d+)\/proposta\/calcular$/, function (q, c, i) { return calcularProposta(i, c); }],
    ["POST", /^\/api\/clientes\/(\d+)\/proposta\/rascunho$/, function (q, c, i) { return guardarProposta(i, c); }],
    ["POST", /^\/api\/clientes\/(\d+)\/proposta\/descartar$/, function (q, c, i) { return descartarProposta(i); }],
    ["POST", /^\/api\/clientes\/(\d+)\/proposta\/email$/, function (q, c, i) { return propostaParaEmail(i); }],
    ["POST", /^\/api\/clientes\/(\d+)\/whatsapp\/abrir$/, function (q, c, i) { return whatsappAbrir(i, c); }],
    ["POST", /^\/api\/clientes\/(\d+)\/whatsapp$/, function (q, c, i) { return whatsappMandei(i, c); }],
    ["POST", /^\/api\/clientes\/(\d+)\/escreveu$/, function (q, c, i) { return clienteEscreveu(i, c); }],
    ["POST", /^\/api\/clientes\/(\d+)\/nota$/, function (q, c, i) { return notaDoCliente(i, c); }],
    ["POST", /^\/api\/clientes\/(\d+)\/problema$/, function (q, c, i) { return problemaDoCliente(i, c); }],
    ["GET", /^\/api\/clientes\/(\d+)\/pesquisa$/, function (q, c, i) { return pesquisaNota(i); }],
    ["POST", /^\/api\/clientes\/(\d+)\/pesquisa$/, function (q, c, i) { return pesquisaMandei(i, c); }],
    ["POST", /^\/api\/clientes\/(\d+)\/respondeu$/, function (q, c, i) { return clienteRespondeu(i, c); }],
    ["POST", /^\/api\/tarefas\/(\d+)$/, function (q, c, i) { return concluirTarefa(i, c); }],
    ["POST", /^\/api\/atividades\/(\d+)\/conversa$/, function (q, c, i) { return anotarConversa(i, c); }],
    ["POST", /^\/api\/atividades\/(\d+)\/pessoal$/, function (q, c, i) { return pessoalConfirmar(i, c); }],
    ["GET", /^\/api\/funil$/, function (q) { return funil(q.funil || "lojistas"); }],
    ["POST", /^\/api\/negocios\/(\d+)\/etapa$/, function (q, c, i) { return moverNegocio(i, c); }],
    ["POST", /^\/api\/negocios\/(\d+)\/proposta$/, function (q, c, i) { return resultadoDaProposta(i, c); }],
    ["GET", /^\/api\/pos\/(\d+)$/, function (q, c, i) { return pos(i); }],
    ["POST", /^\/api\/pos\/(\d+)\/confirmar$/, function (q, c, i) { return posConfirmar(i, c); }],
    ["POST", /^\/api\/pos\/(\d+)\/ficha$/, function (q, c, i) { return posParaFicha(i, c); }],
    ["POST", /^\/api\/pos\/(\d+)\/descartar$/, function (q, c, i) { return posDescartar(i); }],
    ["POST", /^\/api\/pos\/(\d+)\/concluir$/, function (q, c, i) { return posConcluir(i); }],
    ["GET", /^\/api\/reunioes$/, function () { return reunioes(); }],
    ["GET", /^\/api\/reunioes\/pasta$/, function () { return pastaArquivos(); }],
    ["POST", /^\/api\/reunioes\/pasta\/conferir$/, function (q, c) { return conferirConversa(c); }],
    ["POST", /^\/api\/reunioes\/registrar$/, function (q, c) { return registrarConversa(c); }],
    ["GET", /^\/api\/reunioes\/(\d+)$/, function (q, c, i) { return reuniao(i); }],
    ["GET", /^\/api\/reunioes\/(\d+)\/transcricao$/, function (q, c, i) { return leitura(i); }],
    ["POST", /^\/api\/reunioes\/(\d+)\/transcricao$/, function (q, c, i) { return adicionarTranscricao(i, c); }],
    ["POST", /^\/api\/reunioes\/(\d+)\/transcricao\/apagar$/, function (q, c, i) { return apagarTranscricao(i); }],
    ["POST", /^\/api\/reunioes\/(\d+)\/analisar$/, function (q, c, i) { return analisar(i); }],
    ["POST", /^\/api\/combinados\/(\d+)$/, function (q, c, i) { return marcarCombinado(i, c); }],
    ["GET", /^\/api\/combinados\/(\d+)\/cobranca$/, function (q, c, i) { return cobranca(i); }],
    ["POST", /^\/api\/problemas\/(\d+)$/, function (q, c, i) { return resolverProblema(i, c); }],
    ["POST", /^\/api\/clientes\/(\d+)\/resolver-junto$/, function (q, c, i) { return resolverJunto(i, c); }],
    ["POST", /^\/api\/agenda\/(\d+)\/convite$/, function (q, c, i) { return enviarConvite(i); }],
    ["POST", /^\/api\/relogio$/, function (q, c) { return mudarRelogio(c); }],
    ["GET", /^\/api\/numeros$/, function () { return numeros(); }],
    ["GET", /^\/api\/conexoes$/, function () { return conexoes(); }],
    ["GET", /^\/api\/busca$/, function (q) { return busca(q.q || ""); }],
    ["POST", /^\/api\/pessoal$/, function (q, c) { return temPartePessoal(c); }],
    ["POST", /^\/api\/desfazer$/, function () { return desfazer(); }]
  ];
  function tratarSincrono(metodo, caminho, corpo) {
    var partes = String(caminho).split("?"), consulta = {};
    (partes[1] || "").split("&").forEach(function (kv) { if (!kv) return; var p = kv.split("="); consulta[decodeURIComponent(p[0])] = decodeURIComponent((p[1] || "").replace(/\+/g, " ")); });
    corpo = corpo && typeof corpo === "object" && !Array.isArray(corpo) ? corpo : {};
    if (partes[0] === "/api/sessao") return { status: 200, dados: { senha_definida: true, logado: true, csrf: "" } };
    var achou = false;
    for (var i = 0; i < ROTAS.length; i++) {
      var m = ROTAS[i][1].exec(partes[0]);
      if (!m) continue;
      achou = true;
      if (ROTAS[i][0] !== metodo) continue;
      try { return { status: 200, dados: ROTAS[i][2](consulta, copia(corpo), m[1] ? parseInt(m[1], 10) : undefined) }; }
      catch (e) {
        if (e instanceof Erro) return { status: e.status, dados: Object.assign({}, e.extra, { ok: false, erro: e.mensagem }) };
        if (window.console) console.warn("Pedido inválido", e);
        /* revisor (22/12): Recomeçar só ajuda quando a demonstração abriu dados guardados de antes; sem eles, apagaria à toa */
        if (!DO_NAVEGADOR) return { status: 500, dados: { ok: false, erro: "Algo deu errado na demonstração. Tente de novo." } };
        return { status: 500, dados: { ok: false, recomecar: true, erro: "A demonstração não conseguiu abrir os dados guardados neste navegador." } };
      }
    }
    return achou ? { status: 405, dados: { ok: false, erro: "Método não permitido." } } : { status: 404, dados: { ok: false, erro: "Não encontrado." } };
  }

  /* começo: estado guardado ou dados fictícios do zero */
  var DO_NAVEGADOR = carregar();
  if (!DO_NAVEGADOR) { novoEstado(); }
  sincronizar();
  window.BackendDemo = {
    tratar: function (metodo, caminho, corpo) {
      /* o .docx precisa ser descompactado antes (o navegador faz isso de forma assíncrona) */
      if (metodo === "POST" && /^\/api\/reunioes\/\d+\/transcricao$/.test(caminho) && corpo && corpo.origem === "arquivo" && /\.docx$/i.test(String(corpo.nome || ""))) {
        var b;
        try { b = TR.deBase64(corpo.conteudo); if (b.length > TR.LIMITE) throw new Erro("O arquivo passou de 1 MB."); }
        catch (e) { return Promise.resolve({ status: 400, dados: { ok: false, erro: e.mensagem || "Não deu para ler o arquivo." } }); }
        return TR.lerDocx(b).then(function (texto) { return tratarSincrono(metodo, caminho, Object.assign({}, corpo, { _texto_docx: texto })); },
          function (e) { return { status: 400, dados: { ok: false, erro: e.mensagem || "Não deu para ler o arquivo." } }; });
      }
      return Promise.resolve(tratarSincrono(metodo, caminho, corpo));
    },
    tratarSincrono: tratarSincrono,
    recomecar: function () { if (ARM) { try { ARM.removeItem(CHAVE); } catch (e) {} } MARCA_ENVIADO = {}; novoEstado(); sincronizar(); INICIO = Date.now(); DO_NAVEGADOR = false; },
    armazena: !!ARM,
    transcricao: TR,  /* para o teste de paridade da leitura de arquivos */
    giroPorProduto: giroPorProduto,  /* para o teste de paridade do giro (test_giro.py) */
    maiorPorCodigo: maiorPorCodigo,  /* para o teste de paridade (test_proposta.py) */
    retornosEmDia: retornosEmDia,  /* para o teste da regra dos retornos em dia (test_retornos_em_dia.py) */
    temposDeResposta: ESPERA.temposDeResposta, mediana: ESPERA.mediana, rotuloTempo: ESPERA.rotuloTempo,  /* test_tempo_de_resposta.py */
    porcentagem: porcentagem,  /* para o teste do arredondamento (test_positivacao.py) */
    periodosEvolucao: periodosEvolucao,  /* para o teste dos períodos (test_evolucao.py) */
    respostaDoMes: respostaDoMes, frasePlacar: frasePlacar,  /* para o teste da frase (test_evolucao.py) */
    enderecos: enderecos, horaDeBrasilia: horaDeBrasilia  /* test_email_de_fora.py */
  };
})();
