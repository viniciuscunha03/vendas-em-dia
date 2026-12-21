"""Tarefa 1, etapa 8: a conversa crua (antes de ser ligada a uma reunião) mora em privado/reunioes-entrada, dentro da trava
do agente. A da versão antiga (reunioes/entrada/) muda de lugar sozinha. Só dados fictícios."""
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from unittest import mock

from servidor import locais
from servidor.reunioes import PastaReunioes
from testes import apoio
from testes.apoio import chamar


def modo(c):
    return stat.S_IMODE(os.stat(c).st_mode)


class EntradaDentroDaTrava(unittest.TestCase):
    def setUp(self):
        self.raiz = tempfile.mkdtemp(prefix="entrada-privada-")
        self.addCleanup(shutil.rmtree, self.raiz, ignore_errors=True)

    def test_a_entrada_fica_dentro_de_privado(self):
        nova = locais.entrada(self.raiz)
        self.assertEqual(os.path.realpath(nova), os.path.realpath(os.path.join(self.raiz, "privado", "reunioes-entrada")))
        self.assertEqual(modo(nova), 0o700)

    def test_a_conversa_da_pasta_antiga_muda_de_lugar(self):
        antiga = os.path.join(self.raiz, "reunioes", "entrada")
        os.makedirs(antiga)
        for nome in ("conversa.txt", "outra.vtt"):
            with open(os.path.join(antiga, nome), "w", encoding="utf-8") as f:
                f.write("Bia: Bom dia, Marta!")
        nova = locais.entrada(self.raiz)
        self.assertEqual(sorted(os.listdir(nova)), ["conversa.txt", "outra.vtt"])
        self.assertFalse(os.path.exists(antiga))
        self.assertTrue(all(modo(os.path.join(nova, n)) == 0o600 for n in os.listdir(nova)))

    def test_nome_repetido_entra_ao_lado_e_nada_fica_fora(self):
        nova = locais.entrada(self.raiz)
        with open(os.path.join(nova, "conversa.txt"), "w", encoding="utf-8") as f:
            f.write("a nova")
        antiga = os.path.join(self.raiz, "reunioes", "entrada")
        os.makedirs(antiga)
        with open(os.path.join(antiga, "conversa.txt"), "w", encoding="utf-8") as f:
            f.write("a antiga")
        locais.entrada(self.raiz)
        self.assertEqual(sorted(os.listdir(nova)), ["conversa.txt", "copia-2-conversa.txt"])
        self.assertFalse(os.path.exists(antiga))

    def test_a_pasta_de_reunioes_le_e_arquiva_dentro_de_privado(self):
        pasta = PastaReunioes(os.path.join(self.raiz, "reunioes"), locais.processadas(self.raiz), locais.entrada(self.raiz),
                              "privado/reunioes-entrada")
        shutil.copy(os.path.join(apoio.EXEMPLOS, "aurora-2026-12-07.vtt"), pasta.entrada)
        self.assertEqual([a["nome"] for a in pasta.listar()], ["aurora-2026-12-07.vtt"])
        pasta.arquivar("aurora-2026-12-07.vtt", "R1")
        self.assertEqual(os.listdir(pasta.entrada), [])
        self.assertFalse(os.path.exists(os.path.join(self.raiz, "reunioes", "entrada")))


class PainelDeVerdade(unittest.TestCase):
    """Sem pasta de teste, o painel usa a entrada de dentro de privado/ e a tela diz onde salvar."""

    def test_painel_sem_pasta_de_teste_usa_privado(self):
        raiz = tempfile.mkdtemp(prefix="entrada-painel-")  # no lugar da pasta do projeto: o teste não semeia a pasta de verdade
        self.addCleanup(shutil.rmtree, raiz, ignore_errors=True)
        cfg = apoio.config()
        cfg.pop("pasta_reunioes", None)
        entrada, processadas = locais.entrada, locais.processadas
        with mock.patch.object(locais, "entrada", lambda: entrada(raiz)), \
                mock.patch.object(locais, "processadas", lambda: processadas(raiz)):
            p = apoio.montar(config=dict(cfg, atraso_analise=0), caminho_db=":memory:", relogio=apoio.RELOGIO)
        privado = os.path.realpath(os.path.join(raiz, "privado"))
        self.assertTrue(all(modo(os.path.join(p.pasta().entrada, n)) == 0o600 for n in os.listdir(p.pasta().entrada)))
        self.assertTrue(os.path.realpath(p.pasta().entrada).startswith(privado + os.sep))
        self.assertTrue(os.path.realpath(p.pasta().processadas).startswith(privado + os.sep))
        resposta = chamar(p, "GET", "/api/reunioes/pasta")[1]
        self.assertEqual(resposta["pasta"], "privado/reunioes-entrada")
        self.assertEqual(resposta["caminho"], os.path.abspath(p.pasta().entrada))  # usuária de teste: onde fica no computador

    def test_o_projeto_nao_guarda_conversa_na_pasta_antiga(self):
        """Confere o que vai ao Git, não o disco de quem roda (lá, uma versão antiga do painel pode ter recriado a pasta)."""
        if not shutil.which("git"):
            self.skipTest("git não instalado")
        r = subprocess.run(["git", "ls-files", "reunioes/entrada"], cwd=apoio.RAIZ, capture_output=True, text=True)
        if r.returncode:
            self.skipTest("fora de um repositório git")
        self.assertEqual(r.stdout.strip(), "")
        self.assertTrue(os.path.isfile(os.path.join(apoio.EXEMPLOS, "aurora-2026-12-07.vtt")))


if __name__ == "__main__":
    unittest.main()
