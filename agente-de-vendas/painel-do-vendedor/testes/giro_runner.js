/* Roda o giro da demonstração (Node, sem navegador) para o teste de paridade de test_giro.py.
   Entrada (stdin): {"hoje": "AAAA-MM-DD", "casos": [[pedidos], ...]}. Saída: lista com o giro de cada caso, em JSON. */
"use strict";
var fs = require("fs"), path = require("path");
var raiz = path.join(__dirname, "..");
global.window = { DADOS_FICTICIOS: JSON.parse(fs.readFileSync(path.join(raiz, "dados", "ficticios.json"), "utf8")),
  DESCRICOES_CONEXOES: JSON.parse(fs.readFileSync(path.join(raiz, "conectores", "descricoes.json"), "utf8")), console: console,
  ATRASO_ANALISE: 0 };
require(path.join(raiz, "web", "demo", "backend-demo.js"));
var e = JSON.parse(fs.readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(e.casos.map(function (c) { return window.BackendDemo.giroPorProduto(c, e.hoje); })));
