#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
painel_versoes.py: o trilho para mudar o código do painel (scripts/painel.py) sem quebrar o sistema.

Ordem do trilho: guardar, mudar o painel.py, conferir, previa, promover (ou restaurar), registrar.

Comandos:
  situacao   diz se há mudança em andamento, se o código de agora foi conferido e o que falta
  guardar    copia o painel.py de agora para painel/versoes/, com data, hora e descrição, e abre uma mudança
  listar     lista as versões guardadas
  conferir   roda os testes de regras fixas e os testes do painel e responde aprovado ou reprovado, com o motivo
  previa     monta saidas/painel-previa.html com o código novo, para o vendedor olhar antes de valer
  promover   faz a mudança valer. Só funciona se o código de agora passou no conferir
  restaurar  volta o painel.py a uma versão guardada, byte a byte
  registrar  anota a mudança promovida em painel/alteracoes.md
  ideia      anota em painel/ideias.md um pedido ou sugestão para a Lumina

Garantias: nenhuma versão é apagada; restaurar guarda antes o código que estava no lugar;
promover recusa código que não foi conferido ou que mudou depois de conferido.

ESTE ARQUIVO E OS TESTES DE REGRAS FIXAS (testes/test_painel_regras.py) NÃO PODEM SER ALTERADOS PELO AGENTE.
Só a Lumina altera. Só usa a biblioteca padrão do Python.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJETO = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import vendas_core as vc  # noqa: E402
import resumo_periodo  # noqa: E402

PAINEL = os.path.join(PROJETO, "scripts", "painel.py")
PASTA = os.path.join(PROJETO, "painel")
VERSOES = os.path.join(PASTA, "versoes")
INDICE = os.path.join(VERSOES, "indice.jsonl")
ESTADO = os.path.join(VERSOES, "estado.json")
ALTERACOES = os.path.join(PASTA, "alteracoes.md")
IDEIAS = os.path.join(PASTA, "ideias.md")
CONFIG = os.path.join(PASTA, "config.json")
FICHA = os.path.join(PROJETO, "referencias", "perfil-da-empresa.md")
PREVIA = os.path.join(PROJETO, "saidas", "painel-previa.html")
CHAVE_EVOLUCAO = "evolucao_do_painel_pelo_agente"
TESTES = os.path.join(PROJETO, "testes")
ARQUIVO_DE_REGRAS = "test_painel_regras.py"
# (arquivo de teste, é regra fixa?)
CONJUNTO = ((ARQUIVO_DE_REGRAS, True), ("test_painel.py", False), ("test_painel_config.py", False))
PROTEGIDOS = (os.path.join("testes", ARQUIVO_DE_REGRAS), os.path.join("scripts", "painel_versoes.py"))
TEMPO_MAXIMO = 600
TIPOS_DE_IDEIA = {
    "nao-pode": "Pedido que o painel não pode atender",
    "nao-consegui": "Pedido que o agente não conseguiu atender",
    "sugestao": "Sugestão de melhoria",
    "mudanca-promovida": "Mudança feita neste cliente, para levar ao modelo",
}
CABECALHO_ALTERACOES = ("# Alterações do painel nesta empresa\n\n"
                        "Cada linha é uma mudança no código do painel que passou pelo trilho e foi aprovada pelo vendedor. "
                        "Quem escreve aqui é só o `painel_versoes.py`.\n\n"
                        "| Data | Pedido do vendedor, nas palavras dele | O que mudou | Versão anterior | Versão nova |\n"
                        "|---|---|---|---|---|\n")
CABECALHO_IDEIAS = ("# Ideias para o painel, para a Lumina\n\n"
                    "Pedidos que o agente não pôde ou não conseguiu atender, sugestões e mudanças feitas neste cliente. "
                    "A Lumina lê este arquivo para decidir o que levar ao modelo de todos os clientes. "
                    "Quem escreve aqui é só o `painel_versoes.py`, depois do \"sim\" do vendedor.\n\n"
                    "| Data | Tipo | Ideia |\n"
                    "|---|---|---|\n")


# ---------------------------------------------------------------------------
# Apoio
# ---------------------------------------------------------------------------

def _agora():
    return resumo_periodo.agora_brasilia()


def _sha(caminho: str) -> str:
    with open(caminho, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _sha_do_painel() -> str:
    try:
        return _sha(PAINEL)
    except OSError:
        raise vc.ErroVendas("Não achei o programa do painel (scripts/painel.py). Use o comando restaurar para trazer "
                            "uma versão guardada de volta.") from None


def _ler_estado() -> dict:
    try:
        with open(ESTADO, encoding="utf-8") as f:
            dados = json.load(f)
        return dados if isinstance(dados, dict) else {}
    except (OSError, ValueError):
        return {}


def _gravar_estado(estado: dict):
    os.makedirs(VERSOES, exist_ok=True)
    provisorio = ESTADO + ".novo"
    with open(provisorio, "w", encoding="utf-8") as f:
        json.dump(estado, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    os.replace(provisorio, ESTADO)


def _ler_indice() -> list:
    itens = []
    try:
        with open(INDICE, encoding="utf-8") as f:
            for linha in f:
                try:
                    item = json.loads(linha)
                except ValueError:
                    continue
                if isinstance(item, dict) and item.get("versao"):
                    itens.append(item)
    except FileNotFoundError:
        pass
    return itens


def _texto_limpo(texto: str, nome: str, maximo: int = 400) -> str:
    """Uma linha só, sem documento e sem sinal que quebre a tabela."""
    limpo = " ".join(str(texto).split()).replace("|", "/")
    if not limpo:
        raise vc.ErroVendas(f"Faltou escrever {nome}.")
    if len(limpo) > maximo:
        raise vc.ErroVendas(f"O texto de {nome} ficou longo demais. Resuma em até {maximo} letras.")
    if vc.tem_documento(limpo):
        raise vc.ErroVendas(f"O texto de {nome} tem número com formato de CPF ou CNPJ. Tire o número e tente de novo.")
    return limpo


def _guardar_copia(descricao: str, tipo: str) -> dict:
    """Copia o painel.py de agora para a pasta de versões. Nunca escreve por cima de versão que já existe."""
    sha = _sha_do_painel()
    os.makedirs(VERSOES, exist_ok=True)
    agora = _agora()
    base = agora.strftime("%Y%m%d-%H%M%S")
    versao, n = base, 1
    while os.path.exists(os.path.join(VERSOES, f"painel-{versao}.py")):
        n += 1
        versao = f"{base}-{n}"
    arquivo = f"painel-{versao}.py"
    shutil.copyfile(PAINEL, os.path.join(VERSOES, arquivo))
    if _sha(os.path.join(VERSOES, arquivo)) != sha:
        raise vc.ErroVendas("A cópia da versão não ficou igual ao original. Nada foi mudado. Tente de novo.")
    item = {"versao": versao, "arquivo": arquivo, "sha256": sha, "descricao": descricao, "tipo": tipo,
            "quando": agora.strftime("%Y-%m-%d %H:%M:%S")}
    with open(INDICE, "a", encoding="utf-8") as f:
        f.write(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n")
    return item


def evolucao_ligada():
    """Devolve (ligada, motivo). Precisa estar ligada na ficha da empresa E na configuração do painel."""
    try:
        with open(FICHA, encoding="utf-8") as f:
            ficha = f.read()
        m = re.search(re.escape(CHAVE_EVOLUCAO) + r"\W*:\s*\**\s*([^\s.*|]+)", ficha)
        if m:
            valor = vc.normalizar_texto(m.group(1))
            if valor != "sim":
                if valor == "nao":
                    return False, "a ficha da empresa diz que o agente não muda o código do painel"
                return False, "a ficha da empresa não diz sim nem não para a evolução do painel pelo agente"
    except OSError:
        pass
    try:
        with open(CONFIG, encoding="utf-8-sig") as f:
            cfg = json.load(f)
        valor = cfg.get(CHAVE_EVOLUCAO) if isinstance(cfg, dict) else None
        if valor is False or (isinstance(valor, str) and vc.normalizar_texto(valor) in ("nao", "n", "desligado", "false")):
            return False, "a configuração do painel diz que o agente não muda o código do painel"
    except (OSError, ValueError):
        pass
    return True, ""


def _exigir_evolucao():
    ligada, motivo = evolucao_ligada()
    if not ligada:
        raise vc.ErroVendas(f"A evolução do painel pelo agente está desligada: {motivo}. Nada foi mudado. "
                            "O que dá para fazer: anotar a ideia para a Lumina, com o comando ideia.")


def _acrescentar_linha(caminho: str, cabecalho: str, colunas: list):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    novo = not os.path.isfile(caminho) or os.path.getsize(caminho) == 0
    with open(caminho, "a", encoding="utf-8") as f:
        if novo:
            f.write(cabecalho)
        f.write("| " + " | ".join(colunas) + " |\n")


# ---------------------------------------------------------------------------
# Conferência: roda os testes em outro processo, em pasta vazia, com tempo máximo
# ---------------------------------------------------------------------------

class _Coletor(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.passou = 0

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passou += 1


def _nome_simples(teste) -> str:
    doc = teste.shortDescription() if hasattr(teste, "shortDescription") else None
    if doc:
        return doc.strip().rstrip(".")
    nome = str(getattr(teste, "_testMethodName", teste))
    return nome.replace("test_", "", 1).replace("_", " ")


def _ultima_linha(detalhe: str) -> str:
    linhas = [li.strip() for li in str(detalhe).strip().splitlines() if li.strip()]
    return (linhas[-1] if linhas else "")[:300]


def _rodar_testes_aqui() -> dict:
    """Roda o conjunto de testes neste processo e devolve o resultado. Chamado pelo comando interno."""
    falhas, total = [], 0
    for arquivo, fixa in CONJUNTO:
        if not os.path.isfile(os.path.join(TESTES, arquivo)):
            falhas.append({"regra_fixa": fixa, "o_que": f"o arquivo de testes {arquivo} não está na pasta de testes", "detalhe": ""})
            continue
        suite = unittest.TestLoader().discover(TESTES, pattern=arquivo, top_level_dir=PROJETO)
        coletor = _Coletor()
        suite.run(coletor)
        total += coletor.testsRun
        for teste, detalhe in coletor.failures + coletor.errors:
            falhas.append({"regra_fixa": fixa, "o_que": _nome_simples(teste), "detalhe": _ultima_linha(detalhe)})
        if coletor.testsRun == 0:
            falhas.append({"regra_fixa": fixa, "o_que": f"nenhum teste rodou em {arquivo}", "detalhe": ""})
    return {"aprovado": not falhas, "testes": total, "falhas": falhas}


def cmd_interno(_args):
    with open(os.devnull, "w") as nulo:
        saida, sys.stdout = sys.stdout, nulo
        try:
            resultado = _rodar_testes_aqui()
        finally:
            sys.stdout = saida
    print("RESULTADO=" + json.dumps(resultado, ensure_ascii=False))
    return 0


def conferir() -> dict:
    sha = _sha_do_painel()
    ambiente = {k: v for k, v in os.environ.items() if not k.startswith("VENDAS_PAINEL_")}
    ambiente["PYTHONDONTWRITEBYTECODE"] = "1"
    ambiente["PYTHONIOENCODING"] = "utf-8"
    vazia = tempfile.mkdtemp(prefix="conferir-painel-")
    try:
        try:
            p = subprocess.run([sys.executable, os.path.abspath(__file__), "rodar-testes-interno"], cwd=vazia, env=ambiente,
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=TEMPO_MAXIMO)
            linha = next((li for li in reversed(p.stdout.splitlines()) if li.startswith("RESULTADO=")), None)
            if linha is None:
                resultado = {"aprovado": False, "testes": 0, "falhas": [{
                    "regra_fixa": True, "o_que": "os testes não conseguiram rodar com este painel",
                    "detalhe": _ultima_linha(p.stderr or p.stdout)}]}
            else:
                resultado = json.loads(linha[len("RESULTADO="):])
        except subprocess.TimeoutExpired:
            resultado = {"aprovado": False, "testes": 0, "falhas": [{
                "regra_fixa": True, "o_que": "os testes demoraram demais e foram interrompidos. O painel pode ter travado", "detalhe": ""}]}
    finally:
        shutil.rmtree(vazia, ignore_errors=True)
    if _sha_do_painel() != sha:
        resultado = {"aprovado": False, "testes": resultado.get("testes", 0), "falhas": [{
            "regra_fixa": True, "o_que": "o painel.py mudou enquanto era conferido. Rode o conferir de novo", "detalhe": ""}]}
    resultado["sha256"] = sha
    resultado["quando"] = _agora().strftime("%Y-%m-%d %H:%M:%S")
    return resultado


def _conferido(estado: dict, sha: str) -> bool:
    c = estado.get("ultima_conferencia")
    return isinstance(c, dict) and c.get("aprovado") is True and c.get("sha256") == sha


# ---------------------------------------------------------------------------
# Comandos
# ---------------------------------------------------------------------------

def cmd_situacao(args):
    estado = _ler_estado()
    ligada, motivo = evolucao_ligada()
    sha = _sha_do_painel()
    aberta = estado.get("mudanca_aberta")
    falta = estado.get("falta_registrar")
    info = {
        "evolucao_pelo_agente": "ligada" if ligada else "desligada", "motivo": motivo,
        "mudanca_em_andamento": aberta or None,
        "codigo_de_agora_conferido": _conferido(estado, sha),
        "falta_registrar": falta or None,
        "versoes_guardadas": len(_ler_indice()),
        "impressao_digital": {rel.replace(os.sep, "/"): (_sha(os.path.join(PROJETO, rel))[:16]
                                                          if os.path.isfile(os.path.join(PROJETO, rel)) else "arquivo ausente")
                              for rel in PROTEGIDOS},
    }
    if args.json:
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 0
    print("Evolução do painel pelo agente: " + ("ligada." if ligada else f"desligada ({motivo})."))
    if aberta:
        print(f'Há uma mudança em andamento desde {aberta.get("desde")}: "{aberta.get("descricao")}". '
              f'A versão de antes é a {aberta.get("versao_anterior")}.')
        print("O código de agora " + ("passou no conferir. Falta a prévia, o sim do vendedor e promover."
                                      if info["codigo_de_agora_conferido"] else "ainda não passou no conferir.")
              + " Para desistir, use restaurar.")
    else:
        print("Nenhuma mudança em andamento.")
    if falta:
        print(f'Falta registrar a mudança promovida (versão {falta.get("versao_nova")}). Use o comando registrar.')
    print(f"Versões guardadas: {info['versoes_guardadas']}.")
    return 0


def cmd_guardar(args):
    _exigir_evolucao()
    descricao = _texto_limpo(args.descricao, "a descrição da mudança", 200)
    estado = _ler_estado()
    if estado.get("mudanca_aberta"):
        raise vc.ErroVendas("Já existe uma mudança do painel em andamento. Termine essa primeiro: promover, se o vendedor "
                            "aprovou a prévia, ou restaurar, para desistir.")
    if estado.get("falta_registrar"):
        raise vc.ErroVendas("A última mudança promovida ainda não foi registrada. Use o comando registrar antes de começar outra.")
    item = _guardar_copia(descricao, "guardada")
    estado["mudanca_aberta"] = {"versao_anterior": item["versao"], "sha256_anterior": item["sha256"], "descricao": descricao,
                                "desde": item["quando"]}
    estado.pop("ultima_conferencia", None)
    _gravar_estado(estado)
    print(f'Versão guardada: {item["versao"]}. Mudança aberta: "{descricao}".')
    print("Agora faça a menor mudança possível em scripts/painel.py e rode o comando conferir.")
    return 0


def cmd_listar(args):
    itens = _ler_indice()
    if args.json:
        print(json.dumps(itens, ensure_ascii=False, indent=2))
        return 0
    if not itens:
        print("Nenhuma versão guardada ainda.")
        return 0
    nomes = {"guardada": "guardada antes de uma mudança", "promovida": "mudança que passou a valer",
             "tentativa": "código que estava no lugar na hora de restaurar"}
    print("Versões guardadas, da mais antiga para a mais nova:")
    for it in itens:
        print(f'  {it["versao"]}  {nomes.get(it.get("tipo"), it.get("tipo"))}: {it.get("descricao")}')
    return 0


def cmd_conferir(args):
    resultado = conferir()
    estado = _ler_estado()
    estado["ultima_conferencia"] = {"aprovado": resultado["aprovado"], "sha256": resultado["sha256"], "quando": resultado["quando"]}
    _gravar_estado(estado)
    if args.json:
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
        return 0 if resultado["aprovado"] else 1
    if resultado["aprovado"]:
        print(f"APROVADO. O painel passou nos {resultado['testes']} testes: as regras fixas e os testes do painel.")
        print("Próximo passo: gerar a prévia e pedir para o vendedor olhar.")
        return 0
    print("REPROVADO. O painel de agora não pode valer. Motivos:")
    for f in resultado["falhas"]:
        tipo = "Regra fixa" if f.get("regra_fixa") else "Teste do painel"
        print(f"- {tipo} que falhou: {f['o_que']}." + (f" Detalhe: {f['detalhe']}" if f.get("detalhe") else ""))
    print("O que fazer: corrigir o painel.py e conferir de novo (no máximo duas tentativas), ou restaurar a versão guardada.")
    return 1


def _modo_protegido() -> bool:
    """A base do projeto diz modo protegido? Sem base legível, vale o mais protegido se houver a pasta privado."""
    base = os.path.join(PROJETO, "base", "base-de-acompanhamento.xlsx")
    try:
        return vc.modo_da_base(base) == vc.MODO_PROTEGIDO
    except Exception:
        return os.path.isdir(os.path.join(PROJETO, "privado"))


def cmd_previa(args, repassar):
    estado = _ler_estado()
    sha = _sha_do_painel()
    if not _conferido(estado, sha):
        raise vc.ErroVendas("A prévia só é montada com código que passou no conferir. Rode o comando conferir antes.")
    if any(a == "--saida" or a.startswith("--saida=") for a in repassar):
        raise vc.ErroVendas("Não use --saida na prévia. Ela é sempre gravada em saidas/painel-previa.html.")
    if not repassar:
        raise vc.ErroVendas("Passe para a prévia as mesmas opções usadas para montar o painel de hoje (empresa, data, hora, lista, "
                            "placar e as outras), para o vendedor comparar com os mesmos dados.")
    os.makedirs(os.path.dirname(PREVIA), exist_ok=True)
    comando = [sys.executable, PAINEL, *repassar, "--saida", PREVIA]
    if _modo_protegido():
        # No modo protegido a prévia também sai cifrada, com a mesma senha do painel: nenhuma cópia em texto claro.
        comando = [sys.executable, os.path.join(PROJETO, "scripts", "painel_protegido.py"), *repassar, "--saida", PREVIA,
                   "--projeto", PROJETO]
    try:
        p = subprocess.run(comando, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    except subprocess.TimeoutExpired:
        raise vc.ErroVendas("O painel novo demorou demais para montar a prévia. Restaure a versão guardada.") from None
    if p.returncode != 0 or not os.path.isfile(PREVIA):
        raise vc.ErroVendas("O painel novo não conseguiu montar a prévia: " + (_ultima_linha(p.stderr) or "sem explicação")
                            + " Corrija ou restaure a versão guardada.")
    print(f"Prévia gravada em: {PREVIA}")
    print("É só para o vendedor olhar. O painel de verdade (saidas/painel.html) não foi trocado.")
    for linha in p.stdout.splitlines()[2:]:
        print(linha)
    return 0


def cmd_promover(args):
    _exigir_evolucao()
    estado = _ler_estado()
    aberta = estado.get("mudanca_aberta")
    if not aberta:
        raise vc.ErroVendas("Não há mudança do painel em andamento. Para começar uma, use o comando guardar.")
    sha = _sha_do_painel()
    if sha == aberta.get("sha256_anterior"):
        raise vc.ErroVendas("O painel.py está igual à versão guardada: não há mudança para promover. Para fechar, use restaurar.")
    if not _conferido(estado, sha):
        raise vc.ErroVendas("Não promovi. O código de agora não passou no conferir, ou mudou depois de conferido. "
                            "Rode o comando conferir. Se reprovar, corrija ou restaure a versão guardada.")
    item = _guardar_copia(aberta.get("descricao", ""), "promovida")
    estado["falta_registrar"] = {"versao_nova": item["versao"], "versao_anterior": aberta.get("versao_anterior"),
                                 "descricao": aberta.get("descricao", ""), "quando": item["quando"]}
    estado["mudanca_aberta"] = None
    _gravar_estado(estado)
    print(f'Mudança promovida. A versão nova é a {item["versao"]}. A de antes, {aberta.get("versao_anterior")}, continua guardada.')
    print("Falta registrar: use o comando registrar, com o pedido do vendedor nas palavras dele.")
    return 0


def cmd_restaurar(args):
    estado = _ler_estado()
    aberta = estado.get("mudanca_aberta")
    versao = args.versao or (aberta or {}).get("versao_anterior")
    if not versao:
        raise vc.ErroVendas("Diga qual versão restaurar, com --versao. Para ver as versões guardadas, use o comando listar.")
    item = next((it for it in _ler_indice() if it["versao"] == versao), None)
    origem = os.path.join(VERSOES, item["arquivo"]) if item else ""
    if not item or not os.path.isfile(origem):
        raise vc.ErroVendas(f'Não achei a versão "{versao}" entre as guardadas. Use o comando listar para ver os nomes.')
    if _sha(origem) != item.get("sha256"):
        raise vc.ErroVendas(f'O arquivo da versão "{versao}" não está igual a quando foi guardado. Não restaurei. '
                            "Escolha outra versão e avise a Lumina.")
    conhecidos = {it.get("sha256") for it in _ler_indice()}
    if os.path.isfile(PAINEL) and _sha(PAINEL) not in conhecidos:
        _guardar_copia(f"código que estava no lugar antes de restaurar a versão {versao}", "tentativa")
    shutil.copyfile(origem, PAINEL)
    if _sha(PAINEL) != item["sha256"]:
        raise vc.ErroVendas("A restauração não ficou igual à versão guardada. Tente de novo e avise a Lumina.")
    estado["mudanca_aberta"] = None
    estado.pop("ultima_conferencia", None)
    _gravar_estado(estado)
    print(f"Painel restaurado para a versão {versao}, igual a como estava guardada.")
    print("Para o vendedor ver, monte o painel de novo.")
    return 0


def cmd_registrar(args):
    estado = _ler_estado()
    falta = estado.get("falta_registrar")
    if not falta:
        raise vc.ErroVendas("Não há mudança promovida esperando registro. O registro vem depois do comando promover.")
    pedido = _texto_limpo(args.pedido, "o pedido do vendedor")
    mudou = _texto_limpo(args.mudou, "o que mudou")
    data = vc.fmt_data(_agora().date())
    _acrescentar_linha(ALTERACOES, CABECALHO_ALTERACOES, [data, pedido, mudou, str(falta.get("versao_anterior")), str(falta.get("versao_nova"))])
    _acrescentar_linha(IDEIAS, CABECALHO_IDEIAS, [data, TIPOS_DE_IDEIA["mudanca-promovida"],
                                                  f'{mudou} Pedido: "{pedido}". Versão {falta.get("versao_nova")}'])
    estado["falta_registrar"] = None
    _gravar_estado(estado)
    print("Mudança registrada em painel/alteracoes.md e anotada em painel/ideias.md, para a Lumina.")
    return 0


def cmd_ideia(args):
    texto = _texto_limpo(args.texto, "a ideia")
    _acrescentar_linha(IDEIAS, CABECALHO_IDEIAS, [vc.fmt_data(_agora().date()), TIPOS_DE_IDEIA[args.tipo], texto])
    print("Ideia anotada em painel/ideias.md, para a Lumina.")
    return 0


def principal(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["rodar-testes-interno"]:
        return cmd_interno(None)
    p = argparse.ArgumentParser(
        description=("O trilho para mudar o código do painel sem quebrar o sistema.\n"
                     "Ordem: guardar, mudar o painel.py, conferir, previa, promover (ou restaurar), registrar.\n"
                     "Nenhuma versão é apagada. Código que não passou no conferir não é promovido."),
        epilog=("Exemplos:\n"
                '  python3 scripts/painel_versoes.py guardar --descricao "bloco novo com os aniversários da semana"\n'
                "  python3 scripts/painel_versoes.py conferir\n"
                '  python3 scripts/painel_versoes.py previa --empresa "Nome da empresa" --hoje 2026-12-03 --hora 08:40 \\\n'
                "      --lista saidas/lista-do-dia-2026-12-03.json --placar saidas/placar-2026-11.json\n"
                "  python3 scripts/painel_versoes.py promover\n"
                '  python3 scripts/painel_versoes.py registrar --pedido "quero ver os aniversários" --mudou "bloco novo no fim da página"\n'
                "  python3 scripts/painel_versoes.py restaurar\n"
                '  python3 scripts/painel_versoes.py ideia --tipo nao-pode --texto "O vendedor pediu botão de enviar no painel"'),
        formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="comando", metavar="comando")
    sp = sub.add_parser("situacao", help="diz se há mudança em andamento e o que falta")
    sp.add_argument("--json", action="store_true", help="devolve a resposta em JSON")
    sp.set_defaults(func=cmd_situacao)
    sp = sub.add_parser("guardar", help="guarda o painel.py de agora e abre uma mudança")
    sp.add_argument("--descricao", required=True, help="em uma frase, o que vai mudar")
    sp.set_defaults(func=cmd_guardar)
    sp = sub.add_parser("listar", help="lista as versões guardadas")
    sp.add_argument("--json", action="store_true", help="devolve a resposta em JSON")
    sp.set_defaults(func=cmd_listar)
    sp = sub.add_parser("conferir", help="roda as regras fixas e os testes do painel: aprovado ou reprovado, com o motivo")
    sp.add_argument("--json", action="store_true", help="devolve a resposta em JSON")
    sp.set_defaults(func=cmd_conferir)
    sp = sub.add_parser(
        "previa", help="monta saidas/painel-previa.html com o código novo e os mesmos dados do painel de hoje",
        description=("Monta a prévia em saidas/painel-previa.html. Só funciona depois de um conferir aprovado.\n"
                     "Passe as mesmas opções usadas no painel.py para montar o painel de hoje. Elas são repassadas como estão:\n"
                     "  --empresa --hoje --hora --lista --placar --agenda --resumo --mensagens --para-saber --numeros --mostrar --config\n"
                     "A opção --saida não é aceita: a prévia tem lugar fixo e não troca o painel de verdade."),
        formatter_class=argparse.RawDescriptionHelpFormatter)
    sp.set_defaults(func=cmd_previa)
    sp = sub.add_parser("promover", help="faz a mudança valer. Só com conferir aprovado para o código de agora")
    sp.set_defaults(func=cmd_promover)
    sp = sub.add_parser("restaurar", help="volta o painel.py a uma versão guardada, byte a byte")
    sp.add_argument("--versao", default="", help="nome da versão, como aparece no listar. Sem isso, volta a de antes da mudança em andamento")
    sp.set_defaults(func=cmd_restaurar)
    sp = sub.add_parser("registrar", help="anota a mudança promovida em painel/alteracoes.md")
    sp.add_argument("--pedido", required=True, help="o pedido do vendedor, nas palavras dele")
    sp.add_argument("--mudou", required=True, help="o que mudou no painel, em uma frase")
    sp.set_defaults(func=cmd_registrar)
    sp = sub.add_parser("ideia", help="anota em painel/ideias.md um pedido ou sugestão para a Lumina")
    sp.add_argument("--tipo", required=True, choices=[t for t in TIPOS_DE_IDEIA if t != "mudanca-promovida"],
                    help="nao-pode: pedido fora das regras do painel; nao-consegui: o agente tentou e não deu; sugestao: melhoria")
    sp.add_argument("--texto", required=True, help="a ideia, em uma ou duas frases, sem dado de cliente")
    sp.set_defaults(func=cmd_ideia)
    args, repassar = p.parse_known_args(argv)
    if not args.comando:
        p.print_help()
        return 2
    if args.comando == "previa":
        return cmd_previa(args, repassar)
    if repassar:
        p.error("opção desconhecida: " + " ".join(repassar))
    return args.func(args)


if __name__ == "__main__":
    vc.executar(principal)
