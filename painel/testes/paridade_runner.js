/* Roda uma lista de pedidos no backend da demonstração (Node, sem navegador) e imprime as respostas em JSON.
   Uso: node testes/paridade_runner.js pedidos.json */
"use strict";
var fs = require("fs"), path = require("path");
var raiz = path.join(__dirname, "..");
var agoraFixo = Date.now();
Date.now = function () { return agoraFixo; };  // relógio parado, como no teste Python
global.window = { DADOS_FICTICIOS: JSON.parse(fs.readFileSync(path.join(raiz, "dados", "ficticios.json"), "utf8")),
  DESCRICOES_CONEXOES: JSON.parse(fs.readFileSync(path.join(raiz, "conectores", "descricoes.json"), "utf8")), console: console,
  ATRASO_ANALISE: 0 };
require(path.join(raiz, "web", "demo", "backend-demo.js"));
var pedidos = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
var saida = pedidos.map(function (p) { return window.BackendDemo.tratarSincrono(p[0], p[1], p[2] || {}); });
process.stdout.write(JSON.stringify(saida));
