#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
registrar_contato.py: acrescenta uma linha na aba Contatos da base de acompanhamento.

Usado quando a pessoa dita o registro para o agente em vez de digitar na planilha.
Valida os valores (motivo, canal, respondeu, etapa, datas) antes de gravar e mantém
a formatação e as listas suspensas da planilha. Nunca altera linhas que já existem.
"""
from __future__ import annotations

import argparse
import re
import json
import os
import shutil
import tempfile
from datetime import date

import vendas_core as vc


def _escolher(valor, permitidos, nome_campo, de_onde=""):
    """Devolve o valor com a grafia oficial da lista, ou erro com as opções."""
    if valor is None or str(valor).strip() == "":
        return ""
    alvo = vc.normalizar_texto(valor)
    for p in permitidos:
        if vc.normalizar_texto(p) == alvo:
            return p
    raise vc.ErroVendas(
        f'Valor não aceito em {nome_campo}: "{valor}". Opções{de_onde}: {"; ".join(permitidos)}.'
    )


def registrar(caminho_base: str, *, data_contato=None, contato_id="", cliente="", motivo="",
              canal="", mensagem="", respondeu="", resposta="", etapa="", proximo_passo="",
              data_proximo_contato=None, responsavel="", simular: bool = False, hoje=None) -> dict:
    """Valida e grava um contato. Devolve o registro gravado e o número da linha."""
    from openpyxl.styles import Alignment

    wb = vc.abrir_planilha(caminho_base, somente_valores=False)
    try:
        cfg = vc.ler_config_da_planilha(wb, caminho_base)
        if vc.ABA_CONTATOS not in wb.sheetnames:
            raise vc.ErroVendas(f'A planilha "{caminho_base}" não tem a aba "{vc.ABA_CONTATOS}".')
        ws = wb[vc.ABA_CONTATOS]
        mapa = {}
        for c in range(1, (ws.max_column or 0) + 1):
            v = ws.cell(row=1, column=c).value
            if v is not None and str(v).strip():
                mapa.setdefault(vc.normalizar_texto(v), c)
        faltando = [c for c in vc.COLUNAS_CONTATOS if c not in mapa]
        if faltando:
            raise vc.ErroVendas(f'Na aba "{vc.ABA_CONTATOS}" falta a coluna: {", ".join(faltando)}.')

        # ---- validação ---------------------------------------------------
        # "hoje" pode vir de fora (--hoje), para não depender do relógio nem do fuso do computador.
        d_hoje = vc.ler_data(hoje, "parâmetro --hoje") or date.today()
        d_contato = vc.ler_data(data_contato, "data do contato") or d_hoje
        if d_contato > d_hoje:
            raise vc.ErroVendas(
                f"A data do contato ({vc.fmt_data(d_contato)}) está depois de hoje ({vc.fmt_data(d_hoje)}). "
                "Registre só contatos já feitos."
            )
        d_prox = vc.ler_data(data_proximo_contato, "data do próximo contato")
        if d_prox and d_prox < d_contato:
            raise vc.ErroVendas(
                f"A data do próximo contato ({vc.fmt_data(d_prox)}) é anterior à data do contato ({vc.fmt_data(d_contato)})."
            )
        cid = vc.normalizar_id(contato_id)
        nome = str(cliente or "").strip()
        avisos = []
        if cfg.get("modo_dados") == vc.MODO_PROTEGIDO:
            # Modo protegido: o cliente é só o código interno. O nome não é gravado na base.
            if not re.fullmatch(r"C\d{4,}", cid or ""):
                raise vc.ErroVendas(
                    "Esta empresa está no modo protegido: o registro é feito pelo código do cliente (por exemplo C0042), "
                    "informado em --contato-id. Para achar o código pelo nome, use o buscar_cliente.py. Nada foi gravado."
                )
            if nome and nome != cid:
                raise vc.ErroVendas(
                    f"No modo protegido o nome do cliente não entra na base: fica só o código {cid}. "
                    "Tire a opção --cliente e tente de novo. Nada foi gravado."
                )
            nome = cid
        # CPF e CNPJ nunca são gravados na base.
        for rotulo, valor in (("contato-id", cid), ("cliente", nome), ("mensagem", mensagem), ("resposta", resposta),
                              ("proximo-passo", proximo_passo), ("responsavel", responsavel)):
            vc.recusar_documento(valor, rotulo)

        # completa nome ou código pelo cadastro da aba Clientes, quando der
        nao_contatar = False
        if vc.ABA_CLIENTES in wb.sheetnames:
            wc = wb[vc.ABA_CLIENTES]
            cab = {vc.normalizar_texto(wc.cell(row=1, column=c).value): c
                   for c in range(1, (wc.max_column or 0) + 1) if wc.cell(row=1, column=c).value}
            if "contato_id" in cab and "cliente" in cab:
                for r in range(2, (wc.max_row or 1) + 1):
                    rid = vc.normalizar_id(wc.cell(row=r, column=cab["contato_id"]).value)
                    rnome = str(wc.cell(row=r, column=cab["cliente"]).value or "").strip()
                    bate = (cid and rid == cid) or (not cid and nome and vc.normalizar_texto(rnome) == vc.normalizar_texto(nome))
                    if not bate:
                        continue
                    nome = nome or rnome
                    cid = cid or rid
                    # Mesma leitura da lista do dia: só "não" ou vazio liberam o contato.
                    if "nao_contatar" in cab and vc._sim(wc.cell(row=r, column=cab["nao_contatar"]).value) is not False:
                        nao_contatar = True
                    break
        if not cid and not nome:
            raise vc.ErroVendas("Informe quem foi contatado: --contato-id (código no ERP) ou --cliente (nome).")
        if nao_contatar:
            avisos.append("Atenção: este cliente está marcado com nao_contatar = sim na aba Clientes.")

        v_motivo = _escolher(motivo, vc.MOTIVOS, "motivo")
        if not v_motivo:
            raise vc.ErroVendas("Informe o motivo do contato (--motivo). Opções: " + "; ".join(vc.MOTIVOS) + ".")
        v_canal = _escolher(canal, cfg["canais"], "canal", " (lista da aba Config)")
        v_etapa = _escolher(etapa, cfg["etapas"], "etapa", " (lista da aba Config)")
        v_resp = _escolher(respondeu, vc.SIM_NAO, "respondeu")
        if str(resposta or "").strip() and v_resp == "não":
            raise vc.ErroVendas('Há texto de resposta, mas respondeu está como "não". Corrija um dos dois.')
        if str(resposta or "").strip() and not v_resp:
            v_resp = "sim"

        registro = {
            "data_contato": d_contato, "contato_id": cid, "cliente": nome, "motivo": v_motivo,
            "canal": v_canal, "mensagem": str(mensagem or "").strip(), "respondeu": v_resp,
            "resposta": str(resposta or "").strip(), "etapa": v_etapa,
            "proximo_passo": str(proximo_passo or "").strip(),
            "data_proximo_contato": d_prox, "responsavel": str(responsavel or "").strip(),
        }

        # ---- primeira linha livre ---------------------------------------
        ultima = 1
        cols = [mapa[c] for c in vc.COLUNAS_CONTATOS]
        for r in range(ws.max_row or 1, 1, -1):
            if any(ws.cell(row=r, column=c).value not in (None, "") for c in cols):
                ultima = r
                break
        linha = ultima + 1

        if not simular:
            for campo, valor in registro.items():
                cel = ws.cell(row=linha, column=mapa[campo])
                if valor in ("", None):
                    continue
                if campo == "contato_id" and valor.isdigit():
                    cel.value = int(valor)
                    cel.number_format = "0"
                elif campo in ("data_contato", "data_proximo_contato"):
                    cel.value = valor
                    cel.number_format = "DD/MM/YYYY"
                else:
                    cel.value = valor
                    if campo in ("resposta", "proximo_passo"):
                        cel.alignment = Alignment(wrap_text=True, vertical="top")
            # grava em arquivo temporário e troca no fim, para não corromper a base se algo falhar
            pasta = os.path.dirname(os.path.abspath(caminho_base))
            fd, tmp = tempfile.mkstemp(suffix=".xlsx", prefix=".gravando-", dir=pasta)
            os.close(fd)
            try:
                wb.save(tmp)
                shutil.copymode(caminho_base, tmp)
                os.replace(tmp, caminho_base)
            except PermissionError:
                raise vc.ErroVendas(
                    f'Não consegui gravar em "{caminho_base}". Feche a planilha no Excel e tente de novo. Nada foi registrado.'
                ) from None
            except OSError as e:
                raise vc.ErroVendas(f'Não consegui gravar em "{caminho_base}": {e.strerror}. Nada foi registrado.') from None
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)
    finally:
        wb.close()

    saida = dict(registro)
    saida["data_contato"] = d_contato.isoformat()
    saida["data_proximo_contato"] = d_prox.isoformat() if d_prox else ""
    return {"gravado": not simular, "linha": linha, "registro": saida, "avisos": avisos}


def principal():
    p = argparse.ArgumentParser(
        description=(
            "Acrescenta um contato na aba Contatos da base de acompanhamento.\n"
            "Confere os valores antes de gravar e não mexe nas linhas que já existem.\n"
            "Feche a planilha no Excel antes de usar."
        ),
        epilog=(
            "Exemplo:\n"
            "  python3 registrar_contato.py --base base/base-de-acompanhamento.xlsx --contato-id 1501 --cliente \"Loja Exemplo\" \\\n"
            "      --motivo \"cliente parado\" --canal WhatsApp --mensagem L1 --respondeu sim \\\n"
            "      --resposta \"Volta a comprar em janeiro\" --etapa \"Em retomada\" \\\n"
            "      --proximo-passo \"Chamar de novo\" --data-proximo-contato 12/01/2027 --responsavel Ana\n"
            "Use --simular para ver como o registro vai ficar, sem gravar."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--base", required=True, metavar="ARQUIVO.xlsx", help="planilha da base de acompanhamento")
    p.add_argument("--data", metavar="DATA", help="dia em que o contato foi feito (AAAA-MM-DD ou DD/MM/AAAA). Padrão: hoje")
    p.add_argument("--hoje", metavar="DATA",
                   help="data de hoje (AAAA-MM-DD ou DD/MM/AAAA). Padrão: o relógio do computador. Serve para conferir se a data do contato não está no futuro")
    p.add_argument("--contato-id", default="", metavar="CÓDIGO",
                   help="código do cliente. No modo protegido é o código interno (C0042) e é obrigatório. No modo simples, o código no ERP")
    p.add_argument("--cliente", default="", metavar="NOME", help="nome do cliente (só no modo simples; obrigatório se não houver --contato-id)")
    p.add_argument("--motivo", required=True, metavar="MOTIVO", help="um de: " + "; ".join(vc.MOTIVOS))
    p.add_argument("--canal", default="", metavar="CANAL", help="por onde foi o contato (lista da aba Config). Ex.: WhatsApp")
    p.add_argument("--mensagem", default="", metavar="MODELO", help="modelo de mensagem usado. Ex.: L1")
    p.add_argument("--respondeu", default="", metavar="sim|não", help="se o cliente respondeu")
    p.add_argument("--resposta", default="", metavar="TEXTO", help="o que o cliente respondeu, com as palavras de quem atendeu")
    p.add_argument("--etapa", default="", metavar="ETAPA", help="etapa do cliente depois do contato (lista da aba Config)")
    p.add_argument("--proximo-passo", default="", metavar="TEXTO", help="o que ficou combinado")
    p.add_argument("--data-proximo-contato", metavar="DATA", help="data combinada para o próximo contato")
    p.add_argument("--responsavel", default="", metavar="NOME", help="quem fez o contato")
    p.add_argument("--simular", action="store_true", help="confere e mostra o registro, sem gravar na planilha")
    p.add_argument("--json", action="store_true", help="mostra o resultado em JSON")
    args = p.parse_args()

    r = registrar(
        args.base, data_contato=args.data, contato_id=args.contato_id, cliente=args.cliente,
        motivo=args.motivo, canal=args.canal, mensagem=args.mensagem, respondeu=args.respondeu,
        resposta=args.resposta, etapa=args.etapa, proximo_passo=args.proximo_passo,
        data_proximo_contato=args.data_proximo_contato, responsavel=args.responsavel, simular=args.simular, hoje=args.hoje,
    )
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 0
    reg = r["registro"]
    print(("Contato registrado na linha " if r["gravado"] else "SIMULAÇÃO, nada foi gravado. O contato iria para a linha ")
          + f'{r["linha"]} da aba Contatos:')
    for campo in vc.COLUNAS_CONTATOS:
        valor = reg[campo]
        if campo in ("data_contato", "data_proximo_contato") and valor:
            valor = vc.fmt_data(vc.ler_data(valor))
        print(f"  {campo}: {valor if valor != '' else '(vazio)'}")
    for a in r["avisos"]:
        print(a)
    return 0


if __name__ == "__main__":
    vc.executar(principal)
