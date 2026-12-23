/* Roda uma lista de pedidos no backend da demonstração (Node, sem navegador) e imprime as respostas em JSON.
   Uso: node testes/paridade_runner.js pedidos.json. Um pedido ["BASE", email, {campo: valor}] muda a base de clientes. */
"use strict";
var fs = require("fs"), path = require("path");
var raiz = path.join(__dirname, "..");
var agoraFixo = Date.now();
Date.now = function () { return agoraFixo; };  // relógio parado, como no teste Python
// DADOS_FICTICIOS no ambiente: outro arquivo de dados fictícios, para teste com e-mail que chega (tarefa 19)
global.window = { DADOS_FICTICIOS: JSON.parse(fs.readFileSync(process.env.DADOS_FICTICIOS || path.join(raiz, "dados", "ficticios.json"), "utf8")),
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
// opcional (3º argumento): JSON {email: {campo: valor}} que troca campos da base, para testes com frase fictícia
if (process.argv[3]) {
  var extra = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
  Object.keys(extra).forEach(function (e) { Object.assign(window.CRM_BASE[e], extra[e]); });
}
require(path.join(raiz, "web", "demo", "backend-demo.js"));
var pedidos = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
var saida = pedidos.map(function (p) {
  if (p[0] === "BASE") { Object.assign(window.CRM_BASE[p[1]], p[2]); return null; }  // a base de clientes mudou no meio do dia
  // ["ATIVIDADE", corpo, {campo: valor}]: muda a última atividade com esse corpo, como se uma versão antiga a tivesse guardado;
  // a resposta é a atividade depois da troca, lida de novo no fim (tarefa 19, sobra do revisor de 22/12)
  if (p[0] === "ATIVIDADE") {
    var l = window.BackendDemo.estadoParaTeste().t.atividades.filter(function (a) { return a.corpo === p[1]; }), alvo = l[l.length - 1];
    Object.assign(alvo, p[2]); return { dados: alvo };
  }
  return window.BackendDemo.tratarSincrono(p[0], p[1], p[2] || {}); });
process.stdout.write(JSON.stringify(saida));
