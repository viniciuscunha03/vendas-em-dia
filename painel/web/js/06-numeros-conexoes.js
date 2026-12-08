/* ===================================================================== NÚMEROS DO MÊS */
function barrasFunil(f) {
  var maior = Math.max.apply(null, f.etapas.map(function (e) { return e.valor; }).concat([1]));
  return el("ul", { "class": "barras", "aria-label": "Funil " + (NOME_FUNIL[f.funil] || f.funil) + " em valores" }, f.etapas.map(function (e) {
    var i = el("i"); i.style.width = (e.valor ? Math.max(1, Math.round(100 * e.valor / maior)) : 0) + "%";
    return el("li", { "class": /Ativo|Comprou|Encerrado/.test(e.nome) ? "fim" : null, title: e.nome + ": " + e.valor_rotulo + ", " + plural(e.quantidade, "negócio", "negócios") }, [
      el("span", { "class": "bn", text: e.nome }), el("span", { "class": "trilho", "aria-hidden": "true" }, i),
      el("span", { "class": "bv", text: e.valor_rotulo + ", " + plural(e.quantidade, "negócio", "negócios") })]);
  }));
}
TELAS.numeros = function () {
  return api("GET", "/api/numeros").then(function (r) {
    return [topo(r.titulo, el("p", { "class": "sub-topo", text: r.periodo })), el("main", null, [
      el("ul", { "class": "nums" }, r.numeros.map(function (n, i) {
        return el("li", { "class": "num" }, [
          el("div", { "class": "v" }, [String(n.valor), el("small", { text: n.valor === 1 ? n.unidade.replace(/s$/, "") : n.unidade })]),
          el("h2", { "class": "nm", text: n.nome }), el("p", { "class": "cmp", text: n.comparacao }),
          el("details", { "class": "dobra" }, [el("summary", { k: "como-" + i }, "Como se conta"), el("p", { "class": "nota", text: n.definicao })])
        ]);
      })),
      el("p", { "class": "nota", text: "Os números mostram o que foi medido. Não provam que a rotina causou a mudança." }),
      el("h2", { "class": "sec-t", text: "Funil em valores" })
    ].concat(r.funis.map(function (f) {
      return el("section", { "class": "bloco-f", "aria-label": "Funil " + (NOME_FUNIL[f.funil] || f.funil) }, [
        el("h2", null, [NOME_FUNIL[f.funil] || f.funil, el("span", { "class": "dir", text: "em aberto: " + f.aberto_rotulo })]), barrasFunil(f)]);
    })))];
  });
};

/* ===================================================================== CONEXÕES */
var NOME_ESTADO = { simulado: "Simulado", desligado: "Desligado", conectado: "Conectado" };
function folhaConectar(s) {
  abrirFolha("Conectar " + s.sistema, [
    el("p", { "class": "simulacao" }, [el("b", { text: "No protótipo, nada é conectado." }), el("span", { text: " Este é o passo a passo que vai valer quando a conexão real existir." })]),
    el("ol", { "class": "opcoes" }, s.passos.map(function (p, i) { return el("li", { "class": "papel vazio" }, [el("b", { text: "Passo " + (i + 1) }), p]); })),
    link("Ler o racional completo das conexões", DEMO ? "../docs/conexoes.md" : "/docs/conexoes.md", { "class": "ligacao", k: "docs-conexoes" })
  ]);
}
TELAS.conexoes = function () {
  return api("GET", "/api/conexoes").then(function (r) {
    return [topo("Conexões", el("p", { "class": "sub-topo", text: "Tudo simulado: nada sai deste computador." })), el("main", null, [
      el("p", { "class": "nota" }, ["Cada conexão pode ser trocada pela real, uma de cada vez. ",
        link("Como vai funcionar", DEMO ? "../docs/conexoes.md" : "/docs/conexoes.md", { k: "docs-topo" })]),
      el("ul", { "class": "conexoes" }, r.sistemas.map(function (s) {
        return el("li", { "class": "cnx" }, [
          el("div", { "class": "cnx-cab" }, [el("h2", { text: s.sistema }), el("span", { "class": "estado " + s.estado, text: NOME_ESTADO[s.estado] || s.estado })]),
          el("dl", { "class": "dl" }, [el("dt", { text: "Lê" }), el("dd", { text: s.le.join(". ") }), el("dt", { text: "Grava" }), el("dd", { text: s.grava.join(". ") }),
            el("dt", { text: "Passa pela IA" }), el("dd", { text: s.ia })]),
          botao("Conectar", { "class": "bt quieto pequeno", k: "conectar-" + s.chave }, function () { folhaConectar(s); })
        ]);
      })),
      r.sincronizado_em ? el("p", { "class": "nota", text: "Dados atualizados às " + r.sincronizado_em + "." }) : null
    ])];
  });
};
