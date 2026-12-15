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
