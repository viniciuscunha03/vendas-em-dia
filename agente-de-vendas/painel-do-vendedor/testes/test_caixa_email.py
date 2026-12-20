"""Tarefa 14, Caixa com cara de e-mail: a linha mostra quem, loja, prévia e hora; "espera resposta" não é só cor;
no computador, lista e conversa na mesma superfície; o Fechar o dia do topo de Tarefas tem cara de botão."""
import json
import os
import shutil
import subprocess
import unittest

from testes import apoio
from servidor import espera

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def ler(*c):
    with open(os.path.join(RAIZ, *c), encoding="utf-8") as f:
        return f.read()


class TestCaixaEmail(unittest.TestCase):
    def setUp(self):
        self.js, self.css, self.app = ler("web", "js", "03-caixa-agenda.js"), ler("web", "estilo.css"), ler("web", "app.js")
        self.linha = self.js[self.js.index("function linhaConversa"):]
        self.linha = self.linha[:self.linha.index("\n}\n")]

    def test_linha_tem_nome_loja_previa_hora(self):
        for trecho in ('"class": "nome"', '"class": "lj"', "c.assunto", "c.trecho", "c.quando_rotulo"):
            self.assertIn(trecho, self.linha)

    def test_espera_resposta_nao_e_so_cor(self):
        self.assertIn('"so-leitor", text: "Espera resposta: "', self.linha)
        self.assertIn(".lin.conv.espera .nome{font-weight:var(--p-forte)}", self.css)

    def test_mantem_alvos_dos_testes_e_acoes(self):
        for k in ('k: "conv:" + c.id', 'k: "enviar"', 'k: "conv-tarefa"', 'k: "ligar-cliente"', 'k: "conv-ficha"', 'k: "resposta"'):
            self.assertIn(k, self.js)

    def test_computador_lista_e_conversa_juntas(self):
        self.assertIn("dois-paineis caixa-email", self.js)
        self.assertIn(".caixa-email{", self.css)

    def test_app_montado_e_demo_tem_a_mudanca(self):
        self.assertIn("caixa-email", self.app)
        self.assertIn("caixa-email", ler("demo", "painel-demo.html"))

    def test_fechar_o_dia_com_cara_de_botao(self):
        hoje = ler("web", "js", "02-hoje.js")
        self.assertIn('"class": "bt contorno pequeno", k: "topo-fechar"', hoje)
        self.assertIn(".bt.contorno{", self.css)


class TestTempoDeEspera(unittest.TestCase):
    """Rodada das 7h de 09/12: a vendedora viu "Esperando há 2 h" em todas, até nas de 04/12. O texto agora é o tempo de
    relógio desde a mensagem do cliente sem resposta, e a lista começa por quem espera há mais tempo."""
    TEXTOS = [(0, "Espera há 0 min"), (59, "Espera há 59 min"), (60, "Espera há 1 h"), (1439, "Espera há 23 h"),
              (1440, "Espera há 1 dia"), (2879, "Espera há 1 dia"), (2880, "Espera há 2 dias"), (4320, "Espera há 3 dias")]

    def test_texto_curto(self):
        for m, t in self.TEXTOS:
            self.assertEqual(espera.rotulo_real(m), t)

    def test_minutos_de_relogio_contam_noite_e_fim_de_semana(self):
        self.assertEqual(espera.minutos_reais("2026-12-04T17:45", "2026-12-07T10:40"), 2 * 1440 + 16 * 60 + 55)
        self.assertEqual(espera.minutos_reais("2026-12-07T10:00", "2026-12-07T09:00"), 0)

    def caixa(self):
        st, r = apoio.chamar(apoio.painel(), "GET", "/api/caixa")
        self.assertEqual(st, 200)
        return {g["chave"]: g["conversas"] for g in r["grupos"]}

    def test_cada_conversa_tem_o_seu_tempo(self):
        precisa = self.caixa()["precisa"]  # relógio dos testes: segunda, 07/12, 10h40
        por_desde = {c["espera"]["desde"]: c["espera_real"]["rotulo"] for c in precisa}
        self.assertEqual(por_desde["2026-12-04T17:45"], "Espera há 2 dias")
        self.assertEqual(por_desde["2026-12-05T09:15"], "Espera há 2 dias")
        self.assertEqual(por_desde["2026-12-06T19:02"], "Espera há 15 h")
        self.assertEqual(por_desde["2026-12-07T08:05"], "Espera há 2 h")
        self.assertGreater(len(set(c["espera_real"]["minutos"] for c in precisa)), 1)

    def test_comeca_por_quem_espera_ha_mais_tempo(self):
        precisa = self.caixa()["precisa"]
        minutos = [c["espera_real"]["minutos"] for c in precisa if c["espera_real"]]
        self.assertEqual(minutos, sorted(minutos, reverse=True))
        self.assertEqual(precisa[0]["espera"]["desde"], "2026-12-04T17:45")

    def test_quem_nao_espera_nao_mostra_tempo_e_vai_para_o_fim(self):
        p = apoio.painel()
        cv = [c for c in p.reg.todos("conversas", "estado='aguardando'", (), "id")
              if p.reg.todos("mensagens", "conversa_id=?", (c["id"],), "quando, id")[-1]["minha"]][0]
        with p.reg.grupo("Teste: rascunho guardado"):
            p.reg.atualizar("conversas", cv["id"], {"rascunho": "Oi, tudo bem?", "estado": "precisa"})
        st, r = apoio.chamar(p, "GET", "/api/caixa")
        precisa = r["grupos"][0]["conversas"]
        self.assertEqual(precisa[-1]["id"], cv["id"])
        self.assertIsNone(precisa[-1]["espera_real"])
        for g in r["grupos"][1:]:
            for c in g["conversas"]:
                self.assertNotIn("espera_real", c)

    def test_tela_usa_o_tempo_de_relogio(self):
        js = ler("web", "js", "03-caixa-agenda.js")
        # o relógio continua a base; desde 12/12 (tarefa 10, etapa 8) o tempo do horário dela vem junto, quando confirmado
        self.assertIn('c.espera_real ? c.espera_real.rotulo + (c.espera_horario ? ", " + c.espera_horario : "") : null', js)
        self.assertNotIn("Esperando há", js)
        self.assertIn('cv.espera_real ? cv.espera_real.rotulo.replace("Espera há ", "há ")', ler("web", "js", "02a-inicio.js"))
        self.assertIn("rotuloReal", ler("demo", "painel-demo.html"))

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demo_escreve_igual(self):
        codigo = ("var fs = require('fs'), js = fs.readFileSync(process.argv[1], 'utf8');"
                  "var ini = js.indexOf('  var ESPERA = '), fim = js.indexOf('})();', ini) + 5; eval(js.slice(ini, fim));"
                  "process.stdout.write(JSON.stringify([%s].map(ESPERA.rotuloReal)));" % ",".join(str(m) for m, _ in self.TEXTOS))
        saida = subprocess.run(["node", "-e", codigo, os.path.join(RAIZ, "web", "demo", "backend-demo.js")],
                               capture_output=True, text=True, timeout=60, check=True).stdout
        self.assertEqual(json.loads(saida), [t for _, t in self.TEXTOS])


class TestRespostaSemRolarNoCelular(unittest.TestCase):
    def test_celular_mostra_so_a_ultima_e_caixa_menor(self):
        js = ler("web", "js", "03-caixa-agenda.js")
        self.assertIn('k: "conv-anteriores"', js)
        self.assertIn('rows: celular ? "5" : "8"', js)
        self.assertIn('el("h2", { "class": celular ? "so-leitor" : null }, el("label", { "for": "resposta"', js)


if __name__ == "__main__":
    unittest.main()
