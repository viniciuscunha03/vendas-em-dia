"""CRM simulado em planilhas: lê a base fictícia de painel/dados/crm/ (tarefa 15) como leria um CRM de verdade.

Só leitura. Nada sai do computador. Os quatro arquivos CSV se ligam pelo campo `id` (CLI-001 a CLI-030);
o formato está em painel/dados/crm/LEIA-ME.md. Dado fora do padrão fictício (telefone que não seja
(00) 90000-xxxx ou e-mail que não termine em .example) faz a leitura parar com erro, para nunca
entrar dado real por engano.
"""
import csv
import os
import re

PASTA_PADRAO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dados", "crm")
ARQUIVOS = ("clientes.csv", "relacionamento.csv", "historico.csv", "proximos-passos.csv")
TELEFONE = re.compile(r"^\(00\) 90000-\d{4}$")
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.example$")
DATA = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class DadoForaDoPadrao(ValueError):
    """A base tem algo que não parece fictício ou não se liga aos outros arquivos."""


def _ler(pasta, nome):
    with open(os.path.join(pasta, nome), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _num(txt, tipo):
    return tipo(txt) if txt not in (None, "") else None


class Adaptador:
    """Leitor da base de clientes. `listar_clientes()` devolve os clientes completos, na ordem do arquivo."""
    estado = "simulado"
    sistema = "Base de clientes (planilhas)"

    def __init__(self, pasta=None, **_):
        self.pasta = pasta or PASTA_PADRAO

    def listar_clientes(self):
        clientes = _ler(self.pasta, "clientes.csv")
        por_id = {}
        for c in clientes:
            cid = c["id"]
            if cid in por_id:
                raise DadoForaDoPadrao("id repetido em clientes.csv: %s" % cid)
            if not TELEFONE.match(c["telefone"]):
                raise DadoForaDoPadrao("%s: telefone fora do padrão fictício (00) 90000-xxxx" % cid)
            if not EMAIL.match(c["email"]):
                raise DadoForaDoPadrao("%s: e-mail precisa terminar em .example" % cid)
            c["valor_em_aberto"] = _num(c["valor_em_aberto"], float) or 0.0
            if c.get("nao_chamar", "nao") not in ("sim", "nao", ""):
                raise DadoForaDoPadrao("%s: nao_chamar precisa ser sim ou nao" % cid)
            c["nao_chamar"] = c.get("nao_chamar") == "sim"
            c.update(relacionamento=[], historico=[], proximos_passos=[])
            por_id[cid] = c
        for nome, campo in (("relacionamento.csv", "relacionamento"), ("historico.csv", "historico"),
                            ("proximos-passos.csv", "proximos_passos")):
            for linha in _ler(self.pasta, nome):
                cid = linha.pop("id")
                if cid not in por_id:
                    raise DadoForaDoPadrao("%s cita %s, que não está em clientes.csv" % (nome, cid))
                for chave in ("data", "quando"):
                    if linha.get(chave) and not DATA.match(linha[chave]):
                        raise DadoForaDoPadrao("%s, %s: data fora do formato AAAA-MM-DD" % (nome, cid))
                if campo == "historico":
                    linha["quantidade"] = _num(linha.get("quantidade"), int)
                    linha["valor"] = _num(linha.get("valor"), float)
                por_id[cid][campo].append(linha)
        for c in clientes:
            c["historico"].sort(key=lambda h: h["data"])
            c["proximos_passos"].sort(key=lambda p: p["quando"])
            contatos = [h["data"] for h in c["historico"] if h["tipo"] != "pedido"]  # pedidos ficam no Bling simulado
            c["ultimo_contato"] = contatos[-1] if contatos else ""
            c["proximo_passo"] = c["proximos_passos"][0] if c["proximos_passos"] else None
        return clientes

    def cliente(self, cid):
        for c in self.listar_clientes():
            if c["id"] == cid:
                return c
        return None

    def resumo_por_email(self, registro=None):
        """O que as telas de Clientes usam, por e-mail: {email: {contatos, registros, ultimo_contato, proximo_passo, proximo_data}}.
        `contatos` traz as datas de contato e reunião do histórico, em ordem, para a tela pegar a mais recente até hoje.
        Pedidos ficam de fora: por ora a fonte dos pedidos é o Bling simulado (revisor, 10/12 às 14h25).
        Com o registro inicial, marca `novo` quem está na base e ainda não estava nele (a marca "Novo" da lista)."""
        ja = None if registro is None else {(c.get("email") or "").lower() for c in registro.get("contatos", [])}
        r = {}
        for c in self.listar_clientes():
            p = c["proximo_passo"] or {}
            if c["nao_chamar"]:  # pediu para não ser chamado: a base não sugere contato nem próximo passo
                p = {}
            r[c["email"].lower()] = {"contatos": sorted(set(h["data"] for h in c["historico"] if h["tipo"] != "pedido")),
                                     "ultimo_contato": c["ultimo_contato"], "proximo_passo": p.get("o_que", ""),
                                     "proximo_data": p.get("quando", ""), "nao_chamar": c["nao_chamar"],
                                     "novo": ja is not None and c["email"].lower() not in ja,
                                     # tarefa 12, etapa 5: o que o cliente contou e quer que lembremos (Antes de ligar)
                                     "contou": [] if c["nao_chamar"] else [{"tipo": x["tipo"], "detalhe": x["detalhe"], "data": x.get("data") or ""}
                                                                           for x in c["relacionamento"]],
                                     # 11/12 (vendedora, 10h08): o que foi o contato, para a linha do tempo da ficha
                                     "registros": [{"data": h["data"], "tipo": h["tipo"], "resumo": h["resumo"]}
                                                   for h in c["historico"] if h["tipo"] != "pedido"]}
        return r

    def completar_registro(self, registro):
        """Devolve uma cópia do registro inicial com os clientes da base que ainda não estão nele (pelo e-mail).
        Entram como contato (e empresa, se tiverem loja), sem próximo passo próprio: a tela completa pela base."""
        novo = {k: list(v) for k, v in registro.items()}
        emails = {(c.get("email") or "").lower() for c in novo.get("contatos", [])}
        empresas = {e["nome"]: e["id"] for e in novo.get("empresas", [])}
        prox_c = max([c["id"] for c in novo.get("contatos", [])] or [0]) + 1
        prox_e = max([e["id"] for e in novo.get("empresas", [])] or [0]) + 1
        for c in self.listar_clientes():
            if c["email"].lower() in emails:
                continue
            consumidor = c["segmento"] == "Consumidor final"
            novo.setdefault("contatos", []).append({
                "id": prox_c, "nome": c["pessoa"], "cargo": c["cargo"], "email": c["email"], "telefone": c["telefone"],
                "cidade": c["cidade"], "roteiro": "consumidor" if consumidor else "lojistas", "etapa": c["etapa_funil"],
                "proximo_passo": "", "proximo_data": "", "nao_chamar": 1 if c["nao_chamar"] else 0,
                "bling_id": "", "hubspot_id": ""})
            if c["loja"]:
                if c["loja"] not in empresas:
                    novo.setdefault("empresas", []).append({"id": prox_e, "nome": c["loja"], "cidade": c["cidade"],
                                                            "segmento": c["segmento"], "bling_id": "", "hubspot_id": ""})
                    empresas[c["loja"]] = prox_e
                    prox_e += 1
                novo.setdefault("associacoes", []).append(["contato", prox_c, "empresa", empresas[c["loja"]]])
            prox_c += 1
        return novo
