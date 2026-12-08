"""Tarefa 10: "Quem está esperando vem primeiro". A espera conta só horas de expediente; a Caixa ordena por ela."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from urllib.parse import parse_qsl, urlsplit

from testes import apoio
from testes.roteiro import ROTEIRO, com_consulta
from servidor import espera

J = {"inicio": "08:00", "fim": "18:00", "almoco": {"inicio": "12:00", "fim": "13:00"}}

# (desde, até, minutos esperados). 04/12/2026 é sexta; 05 e 06 são sábado e domingo; 07 é segunda.
CASOS = [
    ("2026-12-07T21:00", "2026-12-08T08:30", 30),    # exemplo do revisor: a noite não conta
    ("2026-12-07T09:00", "2026-12-07T09:45", 45),    # mesmo dia
    ("2026-12-07T11:30", "2026-12-07T13:30", 60),    # o almoço não conta
    ("2026-12-07T12:10", "2026-12-07T12:50", 0),     # escreveu e foi lido no almoço
    ("2026-12-04T17:45", "2026-12-07T10:40", 175),   # sexta no fim do dia até segunda: o fim de semana não conta
    ("2026-12-05T09:15", "2026-12-07T08:00", 0),     # sábado até a abertura de segunda
    ("2026-12-07T06:00", "2026-12-07T19:00", 540),   # o dia inteiro de expediente: 9 h
    ("2026-12-07T10:00", "2026-12-07T09:00", 0),     # fim antes do início
    ("2026-12-04T08:00", "2026-12-11T18:00", 3240),  # duas semanas parciais: 6 dias úteis de 9 h
]
ROTULOS = [(0, "chegou agora"), (30, "esperando há 30 min"), (59, "esperando há 59 min"),
           (60, "esperando há 1 h"), (119, "esperando há 1 h"), (175, "esperando há 2 h")]
# Pedido da vendedora (08/12, 18h): de um dia anterior mostra o dia e a hora; de mais de 6 dias, a data.
# (minutos, desde, agora, rótulo). 08/12/2026 é terça.
ROTULOS_DIA = [
    (175, "2026-12-04T17:45", "2026-12-08T10:00", "esperando desde sexta, 17h45"),
    (30, "2026-12-07T21:00", "2026-12-08T08:30", "esperando desde segunda, 21h"),
    (0, "2026-12-05T09:15", "2026-12-07T08:00", "esperando desde sábado, 9h15"),
    (540, "2026-12-02T08:05", "2026-12-08T09:00", "esperando desde quarta, 8h05"),
    (3240, "2026-11-27T10:00", "2026-12-08T09:00", "esperando desde 27/11"),
    (2700, "2026-12-01T10:00", "2026-12-08T09:00", "esperando desde 01/12"),
    (12, "2026-12-08T07:48", "2026-12-08T08:12", "esperando há 12 min"),
    (125, "2026-12-08T08:00", "2026-12-08T10:05", "esperando há 2 h"),
    (0, "2026-12-08T09:00", "2026-12-08T09:00", "chegou agora"),
]


class TestExpediente(unittest.TestCase):
    def test_minutos(self):
        for de, ate, esperado in CASOS:
            self.assertEqual(espera.minutos_expediente(de, ate, J), esperado, (de, ate))

    def test_rotulos(self):
        for m, r in ROTULOS:
            self.assertEqual(espera.rotulo(m), r)

    def test_rotulos_com_dia(self):
        for m, de, ate, r in ROTULOS_DIA:
            self.assertEqual(espera.rotulo(m, de, ate), r, (de, ate))

    def test_espera_usa_rotulo_com_dia(self):
        self.assertEqual(espera.espera("2026-12-04T17:45", "2026-12-07T10:40", J)["rotulo"], "esperando desde sexta, 17h45")
        self.assertEqual(espera.espera("2026-12-07T09:00", "2026-12-07T09:45", J)["rotulo"], "esperando há 45 min")

    def test_seguidas(self):
        msgs = [{"quando": "2026-12-01T10:00", "minha": 0}, {"quando": "2026-12-01T11:00", "minha": 1},
                {"quando": "2026-12-02T09:00", "minha": 0}, {"quando": "2026-12-02T09:05", "minha": 0},
                {"quando": "2026-12-02T09:10", "minha": 0}, {"quando": "2026-12-02T09:20", "minha": 0}]
        self.assertEqual(espera.da_conversa(msgs), ("2026-12-02T09:00", 4))
        self.assertEqual(espera.da_conversa(msgs[:1]), ("2026-12-01T10:00", 1))  # nunca respondi: a primeira de todas
        self.assertEqual(espera.da_conversa(msgs[:2]), (None, 0))
        self.assertEqual(espera.da_conversa([]), (None, 0))


class TestCaixa(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def grupos(self):
        st, r = apoio.chamar(self.p, "GET", "/api/caixa")
        self.assertEqual(st, 200)
        return {g["chave"]: g["conversas"] for g in r["grupos"]}

    def test_precisa_tem_espera_e_vem_ordenado(self):
        precisa = self.grupos()["precisa"]
        self.assertTrue(precisa)
        for c in precisa:
            self.assertEqual(set(c["espera"]), {"desde", "minutos", "rotulo"})
            self.assertGreaterEqual(c["seguidas"], 1)
        chaves = [(-c["espera"]["minutos"], c["id"]) for c in precisa]
        self.assertEqual(chaves, sorted(chaves))
        # quem escreveu sexta às 17h45 espera mais que quem escreveu no domingo à noite (fim de semana não conta)
        sexta = [c for c in precisa if c["espera"]["desde"] == "2026-12-04T17:45"][0]
        self.assertEqual(precisa[0]["id"], sexta["id"])
        self.assertEqual(sexta["espera"]["minutos"], 175)
        self.assertEqual(sexta["espera"]["rotulo"], "esperando desde sexta, 17h45")  # não parece igual a quem escreveu hoje

    def test_outros_grupos_sem_espera(self):
        g = self.grupos()
        for chave in ("aguardando", "outros"):
            for c in g[chave]:
                self.assertNotIn("espera", c)
                self.assertNotIn("seguidas", c)

    def test_mensagens_seguidas_num_item_so(self):
        cv = self.p.reg.todos("conversas", "estado='precisa'", (), "id")[0]
        with self.p.reg.grupo("Teste: cliente escreveu de novo"):
            for h in ("08:20", "08:40", "09:00"):
                self.p.reg.inserir("mensagens", {"conversa_id": cv["id"], "de": "cliente@exemplo.test", "nome": "Cliente",
                                                 "quando": "2026-12-07T" + h, "corpo": "Oi, alguma novidade?", "minha": 0})
        antes = [m for m in self.p.reg.todos("mensagens", "conversa_id=?", (cv["id"],), "quando, id")]
        precisa = self.grupos()["precisa"]
        item = [c for c in precisa if c["id"] == cv["id"]]
        self.assertEqual(len(item), 1)
        ult_minha = max((i for i, m in enumerate(antes) if m["minha"]), default=-1)
        self.assertEqual(item[0]["seguidas"], len([m for m in antes[ult_minha + 1:] if not m["minha"]]))
        self.assertGreaterEqual(item[0]["seguidas"], 4)

    def test_so_rascunho_meu_fica_sem_espera_e_no_fim(self):
        """Furo do revisor: a conversa que virou "Precisa de resposta" só porque guardei um rascunho (a última mensagem
        é minha) não tem espera contada; vai para o fim do grupo."""
        cv = [c for c in self.p.reg.todos("conversas", "estado='aguardando'", (), "id")
              if self.p.reg.todos("mensagens", "conversa_id=?", (c["id"],), "quando, id")[-1]["minha"]][0]
        with self.p.reg.grupo("Teste: rascunho guardado"):
            self.p.reg.atualizar("conversas", cv["id"], {"rascunho": "Oi, tudo bem?", "estado": "precisa"})
        precisa = self.grupos()["precisa"]
        self.assertEqual(precisa[-1]["id"], cv["id"])
        self.assertIsNone(precisa[-1]["espera"])
        self.assertEqual(precisa[-1]["seguidas"], 0)
        self.assertTrue(all(c["espera"] for c in precisa[:-1]))
        st, r = apoio.chamar(self.p, "GET", "/api/caixa/%d" % cv["id"])
        self.assertIsNone(r["espera"])


def passos_ate_rascunho():
    """O roteiro do dia até a Caixa que já tem a conversa com rascunho do registro da reunião."""
    p = apoio.painel()
    for i, passo in enumerate(ROTEIRO):
        u = urlsplit(com_consulta(passo))
        st, o = apoio.chamar(p, passo[0], u.path, passo[2] if len(passo) > 2 else None, dict(parse_qsl(u.query)))
        if passo[1] == "/api/caixa" and any(c["espera"] is None for c in o["grupos"][0]["conversas"]):
            return i + 1, o
    raise AssertionError("o roteiro não chegou a uma conversa só com rascunho")


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeEspera(unittest.TestCase):
    def test_demo_conta_igual(self):
        entrada = {"casos": [[de, ate] for de, ate, _ in CASOS], "rotulos": [m for m, _ in ROTULOS], "jornada": J,
                   "dia": [[m, de, ate] for m, de, ate, _ in ROTULOS_DIA]}
        codigo = ("var fs = require('fs'), js = fs.readFileSync(process.argv[1], 'utf8');"
                  "var ini = js.indexOf('  var ESPERA = '), fim = js.indexOf('})();', ini) + 5;"
                  "eval(js.slice(ini, fim));"
                  "var e = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));"
                  "process.stdout.write(JSON.stringify({"
                  "m: e.casos.map(function (x) { return ESPERA.minutosExpediente(x[0], x[1], e.jornada); }),"
                  "r: e.rotulos.map(function (m) { return ESPERA.rotulo(m); }),"
                  "d: e.dia.map(function (x) { return ESPERA.rotulo(x[0], x[1], x[2]); }),"
                  "s: e.casos.map(function (x) { return ESPERA.espera(x[0], x[1], e.jornada).rotulo; })}));")
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(entrada, f)
        try:
            saida = subprocess.run(["node", "-e", codigo, os.path.join(apoio.RAIZ, "web", "demo", "backend-demo.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)
        self.assertEqual(js["m"], [m for _, _, m in CASOS])
        self.assertEqual(js["r"], [r for _, r in ROTULOS])
        self.assertEqual(js["d"], [r for _, _, _, r in ROTULOS_DIA])
        self.assertEqual(js["s"], [espera.espera(de, ate, J)["rotulo"] for de, ate, _ in CASOS])

    def test_caixa_igual(self):
        p = apoio.painel()
        _, py = apoio.chamar(p, "GET", "/api/caixa")
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump([["GET", "/api/caixa", None]], f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)[0]
        self.assertEqual([(c["id"], c["espera"], c["seguidas"]) for c in js["dados"]["grupos"][0]["conversas"]],
                         [(c["id"], c["espera"], c["seguidas"]) for c in py["grupos"][0]["conversas"]])


    def test_rascunho_igual(self):
        n, py = passos_ate_rascunho()
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump([[x[0], com_consulta(x), x[2] if len(x) > 2 else None] for x in ROTEIRO[:n]], f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)[-1]["dados"]["grupos"][0]["conversas"]
        pyc = py["grupos"][0]["conversas"]
        self.assertEqual([(c["id"], c["espera"], c["seguidas"]) for c in js], [(c["id"], c["espera"], c["seguidas"]) for c in pyc])
        self.assertIsNone(js[-1]["espera"])
        self.assertEqual(js[-1]["seguidas"], 0)


if __name__ == "__main__":
    unittest.main()
