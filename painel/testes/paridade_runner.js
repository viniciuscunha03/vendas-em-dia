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
// base de clientes que simula o CRM (tarefa 15): o mesmo resumo que a demonstração leva embutido
window.CRM_BASE = JSON.parse(require("child_process").execFileSync("python3", ["-c",
  "import json, sys; sys.path.insert(0, sys.argv[1]); from conectores.simulado_crm_planilhas import Adaptador; "
  + "print(json.dumps(Adaptador().resumo_por_email(json.load(sys.stdin))))", raiz],
  { encoding: "utf8", input: JSON.stringify(window.DADOS_FICTICIOS.registro) }));  // antes de completar: marca os novos
window.DADOS_FICTICIOS.registro = JSON.parse(require("child_process").execFileSync("python3", ["-c",
  "import json, sys; sys.path.insert(0, sys.argv[1]); from conectores.simulado_crm_planilhas import Adaptador; "
  + "print(json.dumps(Adaptador().completar_registro(json.load(sys.stdin))))", raiz],
  { encoding: "utf8", input: JSON.stringify(window.DADOS_FICTICIOS.registro) }));
require(path.join(raiz, "web", "demo", "backend-demo.js"));
var pedidos = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
var saida = pedidos.map(function (p) { return window.BackendDemo.tratarSincrono(p[0], p[1], p[2] || {}); });
process.stdout.write(JSON.stringify(saida));
