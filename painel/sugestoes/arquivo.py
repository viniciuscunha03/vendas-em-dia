"""Sugestões por arquivo: o agente do Claude Code grava um .json por sugestão (ou uma lista) em sugestoes/entrada/.

Para analisar uma reunião, o painel grava o pedido em sugestoes/pedidos/<código>.json e a transcrição em
reunioes/analise/<código>.txt; o agente lê, analisa e grava a resposta em sugestoes/entrada/<código>.json.
Formato em sugestoes/LEIA-ME.md. Arquivo grande demais, fora do formato ou com CPF ou CNPJ é ignorado."""
import json
import os
import re

from . import CODIGO, FonteSugestoes, valida

LIMITE = 64 * 1024
_DOC = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b|\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b")


class Adaptador(FonteSugestoes):
    estado = "conectado"
    descricao = "Lê as sugestões que o agente grava em sugestoes/entrada/."

    def __init__(self, raiz=".", config=None, **_):
        self.raiz = raiz
        self.pasta = os.path.join(raiz, "sugestoes", "entrada")
        self.pedidos = os.path.join(raiz, "sugestoes", "pedidos")
        self.copias = os.path.join(raiz, (config or {}).get("pasta_reunioes", "reunioes"), "analise")
        self.ignorados = []

    def _ler(self):
        saida, self.ignorados = [], []
        if not os.path.isdir(self.pasta):
            return saida
        for nome in sorted(os.listdir(self.pasta)):
            if not nome.endswith(".json"):
                continue
            caminho = os.path.join(self.pasta, nome)
            try:
                if os.path.islink(caminho) or os.path.getsize(caminho) > LIMITE:
                    raise ValueError("grande demais ou atalho")
                with open(caminho, encoding="utf-8") as f:
                    texto = f.read()
                if _DOC.search(texto):
                    raise ValueError("tem CPF ou CNPJ")
                dados = json.loads(texto)
            except (OSError, ValueError) as e:
                self.ignorados.append((nome, str(e)))
                continue
            for s in dados if isinstance(dados, list) else [dados]:
                if valida(s):
                    saida.append(s)
                else:
                    self.ignorados.append((nome, "fora do formato"))
        return saida

    def listar(self):
        return [s for s in self._ler() if "pedido" not in s]

    def respostas(self):
        return [s for s in self._ler() if "pedido" in s and s["tipo"] == "pos_reuniao"]

    def _caminhos(self, codigo):
        if not CODIGO.match(codigo or ""):
            raise ValueError("código inválido")
        return os.path.join(self.pedidos, codigo + ".json"), os.path.join(self.copias, codigo + ".txt")

    def pedir_analise(self, pedido, texto):
        arq_pedido, arq_texto = self._caminhos(pedido["codigo"])
        for pasta in (self.pedidos, self.copias):
            os.makedirs(pasta, mode=0o700, exist_ok=True)
        with open(arq_texto, "w", encoding="utf-8") as f:
            f.write(texto)
        os.chmod(arq_texto, 0o600)
        with open(arq_pedido, "w", encoding="utf-8") as f:
            json.dump(pedido, f, ensure_ascii=False, indent=1)
        os.chmod(arq_pedido, 0o600)

    def pedidos_guardados(self):
        nomes = {os.path.splitext(n)[0] for pasta in (self.pedidos, self.copias) if os.path.isdir(pasta) for n in os.listdir(pasta)}
        return sorted(n for n in nomes if CODIGO.match(n))

    def cancelar_pedido(self, codigo):
        for c in self._caminhos(codigo) + (os.path.join(self.pasta, codigo + ".json"),):
            try:
                os.remove(c)
            except FileNotFoundError:
                pass
