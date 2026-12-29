"""O painel por dentro: lê o registro e os conectores, monta o que cada tela mostra e grava o que o vendedor confirma.

A mesma lógica existe em JavaScript em web/backend-demo.js, para a demonstração que abre sem servidor.
Os dois devolvem o mesmo formato (conferido por testes/test_paridade.py).
"""
import hashlib
import hmac
import json
import math
import re
import os
import secrets
import time
from contextlib import contextmanager
from datetime import date, datetime, timedelta

from . import espera as esp_
from . import giro
from . import locais
from . import promessas
from . import proposta as prop
from . import sensivel
from . import util as u
from .reunioes import FORA_DA_AGENDA, PastaReunioes, Reunioes, dm, palavras_principais
from .util import Erro

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CONTATO_CATS = {"retorno_vencido", "retorno_hoje", "cliente_parado", "proposta_aberta"}
TIPOS_CONTATO = {"ligacao", "whatsapp", "email", "reuniao", "anotacao"}
# gravações do painel que não são conversa com o cliente: a nota e o problema registrados, a espera que continua e Só anotar
# tarefa 18, etapa 3 (descoberta de 16/12): no máximo 3 cobranças sem resposta; cada uma pede uma novidade, não "viu a proposta?"
# o pedido de orçamento na mensagem do cliente; as palavras começam por letra sem acento, para o \b valer igual no JavaScript
PEDE_ORCAMENTO = re.compile(r"\b(or[cç]amentos?|or[cç]ar|cota[cç](?:ão|ões)|cotar|pre[cç]os?|tabela nova|quanto (?:custa|sai|fica|ficaria))(?![\wÀ-ÿ])", re.I)
# tarefa 18, etapa 6: o motivo da recusa em um toque (descoberta de 16/12); a ordem é a dos mais comuns na descoberta
# revisor (28/12): a lista de parados mostra só os 8 de maior valor; a data é a partir de quando ele pode voltar, não uma promessa
FRASE_PARADO_VOLTA = ". Pode voltar para Tarefas a partir de %s, para tentar de novo"
MOTIVOS_RECUSA = ("Preço", "Prazo de entrega", "Comprou de outro", "Não precisa agora", "Sem resposta")
ETAPAS_ANTES_DA_PROPOSTA = ("Parado", "Novo contato", "Em conversa", "Em atendimento")  # a proposta enviada muda a etapa do cliente
ETAPAS_DEPOIS_DA_PROPOSTA = ("Ativo", "Comprou", "Encerrado")  # de onde a proposta volta "Reaberta" pelo Funil
ETAPAS_DE_PROPOSTA = ("Novo contato", "Em conversa", "Em atendimento")  # onde o Funil oferece Enviar proposta
LIMITE_COBRANCAS = 3
# revisor (22/12): a parte pessoal sai do texto, e ela fica sabendo, para reescrever o que é de negócio
AVISO_GUARDADO = ". Na ficha, a cópia guardada ficou sem a parte pessoal: o painel não guarda dado sensível"
AVISO_EMAIL = ". O e-mail saiu inteiro; a cópia guardada no painel ficou sem a parte pessoal"
PROMESSA_SEM_FRASE = "o que prometeu no WhatsApp"
AVISO_PESSOAL = ". Uma parte pessoal saiu do texto: o painel não guarda dado sensível. Confira se o que é de negócio ficou"


ORDINAL = ("primeira", "segunda", "terceira")
DIA_DA_SEMANA = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")


def nome_cobranca(n):
    """A n-ésima cobrança da proposta, para a base da mensagem: "primeira cobrança"; da quarta em diante, "cobrança a mais"
    (revisor, 20/12: repetir "terceira" mentia). Igual na demonstração (nomeCobranca)."""
    return "%s cobrança" % ORDINAL[n - 1] if n <= LIMITE_COBRANCAS else "cobrança a mais (as %d já foram feitas)" % LIMITE_COBRANCAS


def quando_vale(val, hoje):
    """Usuária de teste (20/12): perto de vencer, "vale até quarta, 30/12" chama mais atenção que só a data. Até 6 dias diz o dia
    da semana (hoje e amanhã pelo nome); depois, só a data. Igual na demonstração (quandoVale)."""
    falta = u.dias_entre(hoje, val)
    if falta == 0:
        return "hoje"
    if falta == 1:
        return "amanhã, " + u.ddmm(val)
    if falta <= 6:
        return "%s, %s" % (DIA_DA_SEMANA[date.fromisoformat(val).weekday()], u.ddmm(val))
    return u.ddmm(val)


def passo_so_da_proposta(passo):
    """Sobra de 19/12 (revisor): resolvida a proposta, só sai o passo que fala só dela. "Mandar a tabela e ligar sexta" tem
    outra coisa junto e fica para ela decidir. Igual na demonstração (passoSoDaProposta)."""
    passo = passo or ""
    # revisor (20/12): "Mandar tabela depois ligar" também tem outra coisa junto
    return bool(re.search(r"proposta|or[cç]amento|tabela", passo, re.I)) and not re.search(r"\s(?:e|depois|dps|então|entao|aí|ai)\s|;|,|\+|(?<!\d)/|/(?!\d)", passo, re.I)
def passo_da_cobranca(passo):
    """Revisor (24/12): com a proposta nova no lugar da antiga, só sai o passo de cobrar ou acompanhar a proposta, e só ele
    ("Ligar sexta para falar da proposta" ou "Visitar dia 20 e fechar a proposta" ficam). Igual na demonstração (passoDaCobranca)."""
    return bool(re.match(r"\s*(cobrar|acompanhar)\b.*\bproposta\b", passo or "", re.I)) and passo_so_da_proposta(passo)


# usuária de teste (20/12): no celular a linha cortava em "como prazo ou..."; a contagem é a mesma do aviso do Mandei
# usuária de teste (21/12): a linha falava em frete e a mensagem não; a dica segue a mensagem pronta de cada cobrança
COBRANCA_NOVA = {1: ". Cobrança 2 de 3: ofereça outra opção", 2: ". Cobrança 3 de 3: pergunte se é o momento"}
ESPERAR_PROPOSTA = "Proposta: esperar mais o cliente"
NAO_E_CONVERSA = {"nota", "detrator", "problema", "resp_nao", "resp_depois", "anotado"}
PASSO = ("proximo_passo", "proximo_data", "proximo_desde")
ROTULOS_REGISTRAR = ("Contato registrado", "Anotado na ficha")  # os grupos do Desfazer que Tirar, foi engano pode voltar
NOME_TIPO = {"anotacao": "Anotação", "reuniao": "Reunião", "ligacao": "Ligação", "email": "E-mail",
             "whatsapp": "WhatsApp", "tarefa": "Tarefa"}


def _resultado_no_titulo(a, titulo):
    """Usuária de teste (26/12): registrou "Ligação" com Respondeu e a linha do tempo não dizia que o cliente respondeu.
    O contato registrado só com o tipo no título ganha o resultado: "Ligação, respondeu" ou "Ligação, sem resposta" (só
    na ligação: num WhatsApp ou e-mail recém-mandado, sem resposta ainda é o normal). Igual na demonstração (resultadoNoTitulo)."""
    if titulo != NOME_TIPO.get(a["tipo"]) or a["tipo"] not in ("ligacao", "whatsapp", "email"):
        return ""
    if a["resultado"] == "respondeu":
        return ", respondeu"
    return ", sem resposta" if a["resultado"] == "sem_resposta" and a["tipo"] == "ligacao" else ""


NOME_ORIGEM = {"painel": "Você",  # usuária de teste (25/12): "Painel" não dizia que foi ela
               "gmail": "Gmail", "agenda": "Google Agenda", "whatsapp": "WhatsApp",
               "bling": "Bling", "ia": "Assistente", "hubspot": "HubSpot", "mao": "Marcado à mão",
               "crm": "Base de clientes"}
CANAIS_ESCREVEU = {"whatsapp": "WhatsApp", "ligacao": "ligação", "email": "e-mail"}  # o painel não lê WhatsApp: a espera é marcada à mão
CAMPOS_POS = ["resumo", "quer", "objecoes", "combinados", "etapa", "tarefa", "email"]
# Bem-estar: uma dica curta por dia (igual em web/demo/backend-demo.js) e o lembrete de conversa a cada 15 dias
DICAS_DIA = [
    "Comece pelo cliente que mais espera. O resto fica mais leve.",
    "Antes de ligar, anote uma pergunta só. A conversa rende mais.",
    "Fale mais devagar no telefone. O cliente entende e confia.",
    "Beba água entre uma ligação e outra.",
    "A cada hora, levante e ande um pouco.",
    "Ouça até o fim antes de responder a uma objeção.",
    "Feche o dia anotando o primeiro passo de amanhã.",
    "Desconto não é a única saída: pergunte o que pesa para o cliente.",
    "Respire fundo três vezes antes de uma ligação difícil.",
    "No almoço, deixe o celular de lado por alguns minutos.",
]
DIAS_CONVERSA = 15
TELEFONE_NO_TEXTO = re.compile(r",?\s*(\(\d{2}\) \d{4,5}-\d{4})")
# tarefa 11, etapa 6: "poucos dias depois da entrega" (documento do produto, 3.5 e achado 10). O pedido simulado do Bling
# só traz a data do pedido; tomamos o pedido atendido como entregue nessa data (data de entrega no Bling: a confirmar).
PEDIR_NOTA_DE, PEDIR_NOTA_ATE = 3, 7
INTERVALO_PESQUISA_DIAS = 90  # pedido da nota: uma vez a cada três meses por cliente (documento do produto, achado 10)
PRAZO_CURTO = " horas"  # passo com prazo em horas (ex.: "até 48 horas") abre os retornos de hoje
GRUPOS_CAIXA = [("precisa", "Precisa de resposta"), ("aguardando", "Aguardando cliente"), ("outros", "Outros")]


def e_contato(a):
    """Um lugar só para dizer se a atividade é um contato com o cliente: último contato, Tarefas, Fechar o dia e Números
    usam a mesma regra. Igual na demonstração (eContato)."""
    return a["tipo"] in TIPOS_CONTATO and bool(a["feito"]) and a["resultado"] not in NAO_E_CONVERSA and not a["titulo"].startswith("Etapa:")


def pedido_recente(data, dia, n):
    """Um lugar só, e a mesma régua do agente de vendas (vendas_core.nos_ultimos, tarefa 1, etapa 7): ativo tem pedido há menos
    de n dias; parado, há n dias ou mais. Antes, com 60 dias certos, o painel dizia ativo e o agente, parado."""
    return 0 <= u.dias_entre(data, dia) < n


def so_tentou(contatos):
    """Os contatos do dia com um cliente terminaram sem resposta. Se ele respondeu em algum, a tentativa depois não apaga isso
    (revisor, 17/12). Igual na demonstração (soTentouHoje)."""
    return bool(contatos) and contatos[-1]["resultado"] == "sem_resposta" and not any(a["resultado"] == "respondeu" for a in contatos)


def plural_itens(n):
    return "1 item" if n == 1 else "%d itens" % n


def mensagem_levado(marcados, extras):
    """Rodada das 10h de 11/12 (vendedora, 10h08: "diz 6 itens, mas marquei 4"): só o que ela marcou, e o registro da
    reunião e o próximo passo, que entram sem caixa, pelo nome. Sessão das 13h30 (usuária de teste: "diz 4, marquei 2"):
    o número vem por tipo ("a etapa, 2 do lado pessoal e 1 lembrete"), porque etapa e lembrete já vêm marcados.
    `marcados` = {"etapa": bool, "pessoal": n, "lembretes": n, "dados": n}. Igual na demonstração."""
    partes = (["a etapa"] if marcados.get("etapa") else []) + \
             (["1 dado novo" if marcados.get("dados") == 1 else "%d dados novos" % marcados["dados"]] if marcados.get("dados") else []) + \
             (["%d do lado pessoal" % marcados["pessoal"]] if marcados.get("pessoal") else []) + \
             (["1 lembrete" if marcados.get("lembretes") == 1 else "%d lembretes" % marcados["lembretes"]] if marcados.get("lembretes") else [])
    partes += extras
    if not partes:
        return "Levado para a ficha: nenhum item marcado"
    return "Levado para a ficha: " + (partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + " e " + partes[-1])


TITULO_TAREFA_ANTIGA = "Tarefa de antes da conversa"


def textos_tarefas_antigas(ta):
    """Uma frase por tarefa que já estava aberta antes da conversa ("Título. O que virou dela"), na ordem da revisão.
    Igual na demonstração (textosTarefasAntigas)."""
    if not ta:
        return []
    return [(t["titulo"] + ". " + t["nota"]).strip() if t["nota"].strip() else t["titulo"].strip()
            for t in [ta] + list(ta.get("outras") or []) if t["titulo"].strip()]


def motivo_atraso(data, passo):
    """Motivo do retorno atrasado: a data combinada e o que foi combinado (ex.: "Chamar no começo de dezembro")."""
    return "Retorno combinado para " + u.ddmm(data) + (": " + passo if passo else "")


def reuniao_do_rascunho(cv, hoje):
    """Quando foi a reunião do rascunho: "hoje", "ontem, 17/12" ou "em 15/12"; vazio se não se sabe (sobra de 17/12).
    Igual na demonstração (reuniaoDoRascunho)."""
    dia = cv["rascunho_dia"] if cv["rascunho"] else ""
    if not dia:
        return ""
    n = u.dias_entre(dia, hoje)
    return "hoje" if n <= 0 else ("ontem, " if n == 1 else "em ") + u.ddmm(dia)


def falta_mandar(cv):
    """Motivo do e-mail que ela ainda não mandou (o rascunho da reunião). Igual na demonstração (faltaMandar)."""
    return "Falta você mandar o e-mail: " + cv["assunto"]


def outros_contatos(linha, principal):
    """Sobra da tarefa 16 (gabarito da Cantina): um dado novo levado à ficha com telefone ("Contato para entrega: Pietro,
    filho da Gio, (00) 90000-0313") vira um segundo contato no alto da ficha, com o telefone à parte. Igual na demonstração."""
    saida, vistos = [], {principal}
    for x in linha:
        m = TELEFONE_NO_TEXTO.search(x["corpo"] or "") if x["tipo"] == "anotacao" and x["titulo"] == "Dado novo da ficha" else None
        if m and m.group(1) not in vistos:
            vistos.add(m.group(1))
            saida.append({"texto": TELEFONE_NO_TEXTO.sub("", x["corpo"], count=1).strip(), "telefone": m.group(1)})
    return saida


def retornos_em_dia(tarefas, clientes, ini, ate, detalhe=False):
    """Tarefa 6, etapa 3: (feitos até a data, que venceram) entre ini e ate.
    Tarefas: feita até a data em que vence (feito_em). A espera marcada à mão fica de fora (regra da equipe de 08/12: vai
    no tempo de resposta). Feita sem a data de quando (registro antigo) fica de fora, porque não se sabe se foi em dia.
    Clientes (usuária de teste e revisor, 13/12): (data do retorno, datas dos contatos, dia em que saiu da ficha ou "").
    Em dia com um contato no dia combinado, como em Tarefas; se saiu da ficha antes do dia, com um contato no dia em que
    saiu (feito adiantado). Saiu antes do dia sem contato: foi remarcado, não conta. Saiu depois de ate: na conta de
    ate ainda estava na ficha. Vencido em ate só conta se já foi feito (ainda está no prazo). Igual na demonstração.
    Com detalhe, devolve a lista dos que contaram, com o rótulo e a situação (sobra da usuária de teste, 13/12: "quero
    ver quais entraram" e "o retorno atrasado feito não dá sinal")."""
    itens = [(t["vence"], t["feito_em"][:10] if t["feito"] else "", "", t.get("rotulo") or t.get("titulo", ""),
              t["feito_em"][:10] if t["feito"] else "", t.get("contato_id"), False)
             for t in tarefas if t["resultado"] != "espera" and not (t["feito"] and not t["feito_em"])]
    for c in clientes:
        vence, datas, saiu = c[0], c[1], c[2]
        saiu = saiu if saiu and saiu <= ate else ""
        dia = min(vence, saiu) if saiu else vence
        depois = [d for d in datas if d > dia and d <= ate]
        itens.append((vence, dia if dia in datas else "", saiu, c[3] if len(c) > 3 else "", "" if dia in datas else min(depois, default=""),
                      c[4] if len(c) > 4 else None, (dia if dia in datas else min(depois, default="")) in (c[5] if len(c) > 5 else ())))
    em_dia = venceram = 0
    lista = []
    for vence, feito, saiu, rot, quando, cid, tentou in itens:
        if not (ini <= vence <= ate):
            continue
        feita = bool(feito) and feito <= vence
        if feita or (saiu and saiu > vence) or (not saiu and vence < ate):
            venceram += 1
            em_dia += feita
            # usuária de teste (14/12): feito depois do dia diz que não conta como em dia
            # usuária de teste (17/12): "o 1 é o Rafael, Em dia, e ele nem atendeu": conta, porque ela ligou no dia, e a linha diz
            situacao = ("Em dia: tentou, sem resposta" if tentou else "Em dia") if feita else ("%s em %s, depois do dia: não conta como em dia" % ("Tentou" if tentou else "Feito", u.ddmm(quando)) if quando and quando <= ate else "Atrasado")
            lista.append({"titulo": rot, "data": u.ddmm(vence), "situacao": situacao, "em_dia": feita, "contato_id": cid, "_v": vence})
    if detalhe:
        return [{k: v for k, v in x.items() if k != "_v"} for x in sorted(lista, key=lambda x: (x["_v"], x["titulo"]))]
    return em_dia, venceram


def periodos_evolucao(hoje):
    """Tarefa 6, etapa 5: os períodos da evolução, do mais novo para o mais antigo. Quinzenas: a atual (até hoje) e as
    3 anteriores; meses: o atual (até hoje) e os 2 anteriores. Cada um é (rótulo, início, fim). Igual na demonstração."""
    def fim_do_mes(d):
        return u.mais_dias(u.mais_dias(d[:8] + "28", 4)[:8] + "01", -1)

    def nome_mes(d):
        return u.MESES_LONGOS[int(d[5:7]) - 1]
    quinzenas, d = [], hoje
    for _ in range(4):
        ini = d[:8] + ("01" if d[8:10] <= "15" else "16")
        fim = min(d[:8] + "15" if ini[8:10] == "01" else fim_do_mes(d), hoje)
        dias = "%d" % int(ini[8:10]) if ini == fim else "%d a %d" % (int(ini[8:10]), int(fim[8:10]))
        inteira = fim == (ini[:8] + "15" if ini[8:10] == "01" else fim_do_mes(ini))
        quinzenas.append(("%s de %s%s" % (dias, nome_mes(ini), "" if inteira else ", até hoje"), ini, fim))
        d = u.mais_dias(ini, -1)
    meses, d = [], hoje
    for _ in range(3):
        ini, fim = d[:8] + "01", min(fim_do_mes(d), hoje)
        rot = nome_mes(ini).capitalize() + (", até dia %d" % int(fim[8:10]) if fim == hoje and fim != fim_do_mes(d) else "")
        meses.append((rot, ini, fim))
        d = u.mais_dias(ini, -1)
    return {"quinzenas": quinzenas, "meses": meses}


def frase_placar(pos, pos_ant, resp, resp_ant, ret, ret_ant, periodo_ant):
    """Tarefa 6, etapa 6 (usuária de teste, 14/12: "falta a frase pronta de melhor ou pior"): o mês até hoje contra o
    mesmo período do mês passado, nos três números do placar. pos: (compraram, ativos); resp: lista de minutos;
    ret: (em dia, venceram). Sem dado nos dois lados, diz "sem dado para comparar". Igual na demonstração."""
    def veredito(agora, antes, menor_melhor=False):
        if agora == antes:
            return "igual"
        return "melhor" if (agora < antes) == menor_melhor else "pior"
    partes = []
    if pos[1] and pos_ant[1]:
        # usuária de teste e revisor (15/12: "a porcentagem subiu porque os ativos caíram de 13 para 9; os que compraram são 2
        # nos dois meses"): aqui a frase só diz quantos de quantos, sem "melhor" nem "pior"
        partes.append("compraram %d de %d clientes ativos (%d%%), contra %d de %d (%d%%)" % (
            tuple(pos) + (u.porcentagem(*pos),) + tuple(pos_ant) + (u.porcentagem(*pos_ant),)))
    else:
        partes.append("clientes que compraram, sem dado para comparar")
    if resp and resp_ant:
        a, b = esp_.mediana(resp), esp_.mediana(resp_ant)
        ra, rb = esp_.rotulo_tempo(a), esp_.rotulo_tempo(b)
        # "8 h contra 8 h" é igual para quem lê, mesmo com minutos diferentes
        partes.append("tempo de resposta %s (%s contra %s)" % ("igual" if ra == rb else veredito(a, b, True), ra, rb))
    else:
        partes.append("tempo de resposta sem dado para comparar")
    if ret[1] and ret_ant[1]:
        partes.append("%s, contra %d de %d" % ((retornos_no_prazo(*ret),) + tuple(ret_ant)))
    else:
        partes.append("retornos no prazo sem dado para comparar")
    return "Comparado com %s: %s." % (periodo_ant, "; ".join(partes))


def retornos_no_prazo(feitos, venceram):
    """Usuária de teste (15/12): leu duas vezes "retornos em dia pior (0% contra 100%)"; prefere a conta dita por extenso.
    Igual na demonstração (retornosNoPrazo)."""
    if venceram == 1:
        return "o único retorno foi feito no prazo" if feitos else "o único retorno não foi feito no prazo"
    if not feitos:
        return "nenhum dos %d retornos foi feito no prazo" % venceram
    if feitos == venceram:
        return "os %d retornos foram feitos no prazo" % venceram
    return "%d de %d retornos no prazo" % (feitos, venceram)


def resposta_do_mes(vend, vend_ant, mes_ant, faltam):
    """Usuária de teste (15/12: "nenhuma frase responde se o mês está melhor ou pior"): a primeira linha de Números diz
    quanto vendeu a mais ou a menos e quantos clientes ativos ainda não compraram. Igual na demonstração (respostaDoMes)."""
    dif = int(round(vend * 100)) - int(round(vend_ant * 100))
    if dif:
        frase = "Você vendeu %s a %s que nos mesmos dias de %s." % (u.dinheiro(abs(dif) / 100.0), "mais" if dif > 0 else "menos", mes_ant)
    else:
        frase = "Você vendeu o mesmo que nos mesmos dias de %s." % mes_ant
    if faltam:
        frase += " %s ainda não %s neste mês." % (u.plural(faltam, "cliente ativo", "clientes ativos"), "comprou" if faltam == 1 else "compraram")
    return frase


def sem_contato(texto):
    """O motivo do problema de quem pediu para não ser chamado, com o ponto antes do aviso. Igual na demonstração."""
    t = texto.rstrip()
    return t + ("" if not t or t[-1] in ".!?" else ".") + " Pediu para não ser chamado: resolver sem contato."


def texto_resposta(resp, ant, periodo_ant):
    frase = ("Conta %s, só no seu horário de trabalho." % u.plural(len(resp), "resposta", "respostas")) if resp else "Nenhuma resposta neste mês ainda."
    return frase + " %s: %s" % (periodo_ant, (esp_.rotulo_tempo(esp_.mediana(ant)) + ".") if ant else "nenhuma resposta.")


def texto_retornos(r, ant, periodo_ant):
    if r[1]:
        frase = "Feitos no prazo: %d%% dos que venceram até hoje." % u.porcentagem(r[0], r[1])
    else:
        frase = "Nenhum retorno venceu neste mês ainda."
    return frase + " %s: %s" % (periodo_ant, ("%d%%." % u.porcentagem(ant[0], ant[1])) if ant[1] else "nenhum venceu.")


def sem_pessoal(t, nome):
    """Revisor (22/12): o próximo passo e o nome da tarefa aparecem em Tarefas, na lista e na ficha. Texto curto com dado
    sensível é recusado (cortar um pedaço dele deixaria o passo sem sentido); ela reescreve só a parte de negócio. Igual na
    demonstração (semPessoal)."""
    if t and sensivel.limpar_texto(t)[1]:
        raise Erro("Tire a parte pessoal do %s: o painel não guarda dado sensível." % nome)
    return t


def so_digitos(t):
    return re.sub(r"\D", "", str(t or ""), flags=re.ASCII)


def telefone_valido(t):
    """Telefone com DDD: 10 ou 11 números, como (00) 90000-0101, só com números, espaço, ( ) + e -. Não passa pelo filtro de
    documento: 11 números seguidos é o jeito comum de digitar no celular (revisor, 22/12). Igual na demonstração."""
    t = str(t if t is not None else "").strip()
    if t and (len(t) > 30 or not re.match(r"^[\d\s()+-]+$", t, re.ASCII) or len(so_digitos(t)) not in (10, 11)):
        raise Erro("Telefone com DDD, como (00) 90000-0101.")
    # tarefa 19, etapa 8 (auditor, 22/12): só o DDD entre parênteses no começo libera (revisor: qualquer parêntese liberava)
    if not re.match(r"^\(\d{2}\)", t, re.ASCII) and parece_cpf(so_digitos(t)):
        raise Erro("Este número parece um CPF, e o painel não guarda CPF. Se é telefone, escreva o DDD entre parênteses, como (00) 90000-0101.")
    return t


parece_cpf = sensivel.parece_cpf  # um lugar só (tarefa 19, etapa 9)


def copia_do_evento(titulo, local):
    """Tarefa 19, etapa 5: o evento fica inteiro na Agenda dela; a cópia do painel perde a parte pessoal. Título que era só
    pessoal vira "Compromisso pessoal" (o horário continua ocupado); local só pessoal fica vazio. Igual na demonstração (copiaDoEvento)."""
    t, n = sensivel.limpar_texto(titulo)
    lo, m = sensivel.limpar_texto(local)
    return ("Compromisso pessoal" if n and t == sensivel.MARCA else t), ("" if m and lo == sensivel.MARCA else lo)


def pediu_orcamento(m):
    """O cliente pediu orçamento na mensagem: visto no texto inteiro, na chegada (tarefa 19). Igual na demonstração (pediuOrcamento)."""
    return bool(m["pede_orcamento"]) or bool(PEDE_ORCAMENTO.search(m["corpo"] or ""))


def email_valido(t):
    t = u.limpo(t, 120, nome="e-mail").lower()
    if t and not re.match(r"^[^@\s<>,;]+@[^@\s<>,;]+\.[^@\s<>,;]+$", t):
        raise Erro("E-mail incompleto, como nome@loja.com.br.")
    return t


class Painel(Reunioes):
    def __init__(self, registro, conectores, sugestoes, ficticios, config, relogio=None, demo=False):
        self.reg = registro
        self.con = conectores
        self.sug = sugestoes
        self.f = ficticios
        self.cfg = config
        self.demo = demo
        # tarefa 19, etapa 7: a marca do texto inteiro de cada e-mail enviado (HMAC-sha256), só na memória do programa, nunca gravada;
        # serve para não barrar como igual um e-mail que só muda na parte pessoal
        # revisor (24/12): a chave junta a linha da mensagem, a conversa e o minuto (id de envio recomeça ao reiniciar; linha
        # apagada pelo Desfazer pode voltar com o mesmo número), e a marca usa um segredo sorteado a cada vez que o programa abre
        self._marca_enviado, self._segredo_marca = {}, secrets.token_bytes(32)
        try:  # base de clientes que simula o CRM (tarefa 15); sem ela, as telas seguem só com o registro
            from conectores.simulado_crm_planilhas import Adaptador as _Crm
            self.crm = _Crm().resumo_por_email(ficticios.get("registro"))
        except (ImportError, OSError):
            self.crm = {}
        self.regras = ficticios.get("regras", {"dias_parado": 60, "dias_proposta_aberta": 7, "dias_sem_movimento": 10,
                                               "intervalo_contatos": 15})
        self.funis = ficticios["funis"]
        self.jornada_padrao = ficticios["jornada"]
        self.empresa = ficticios.get("empresa", "")
        self.vendedor = ficticios.get("vendedor", "")
        self.eu = ficticios.get("vendedor_email", "")
        self._inicio = time.monotonic()
        self.desloc_dias = 0  # avanço do relógio da demonstração, em dias
        self.relogio_simulado = config.get("relogio", "real") != "real"
        if relogio is not None:
            base_rel = relogio
        elif not self.relogio_simulado:
            base_rel = lambda: datetime.now().replace(second=0, microsecond=0)  # noqa: E731
        else:
            base = u.parse_iso(config["relogio"])
            base_rel = lambda: base + timedelta(minutes=int((time.monotonic() - self._inicio) // 60))  # noqa: E731
        self.relogio = lambda: base_rel() + timedelta(days=self.desloc_dias)
        self.reg.relogio = self.agora  # o registro grava quando cada tarefa foi feita (tarefa 6, etapa 3)
        pasta = config.get("pasta_reunioes")
        self.con.setdefault("reunioes", PastaReunioes(os.path.join(RAIZ, pasta)) if pasta else PastaReunioes(
            os.path.join(RAIZ, "reunioes"), locais.processadas(), locais.entrada()))
        self.sincronizado_em = ""
        self.lidos = {}   # 10/12 14h: hora da última vez que cada conexão respondeu (cada uma a sua)

    # ================================================================ básicos
    def agora(self):
        return u.agora_iso(self.relogio())

    def hoje(self):
        return self.agora()[:10]

    def contato(self, cid):
        c = self.reg.um("contatos", cid)
        if not c:
            raise Erro("Cliente não encontrado.", 404)
        return c

    def empresa_de(self, cid):
        eid = self.reg.primeiro("contato", cid, "empresa")
        return self.reg.um("empresas", eid) if eid else None

    def nome_cliente(self, c):
        e = self.empresa_de(c["id"])
        return e["nome"] if e else c["nome"]

    def resumo_cliente(self, cid):
        if not cid:
            return None
        c = self.reg.um("contatos", cid)
        if not c:
            return None
        return {"id": c["id"], "nome": self.nome_cliente(c), "pessoa": c["nome"]}

    def pedidos_de(self, cid):
        ids = self.reg.associados("contato", cid, "pedido")
        ps = [self.reg.um("pedidos", i) for i in ids]
        return sorted([p for p in ps if p], key=lambda p: p["data"])

    # tarefa 18, etapa 1 (primeira parte): o que a proposta leva e quanto dá, sem gravar nada
    def _tabela_de_precos(self):
        try:
            return self.con["pedidos"].tabela_de_precos()
        except Exception:  # Bling fora do ar ou ainda não ligado: sem tabela, nenhum preço, a proposta trava
            return {"em": "", "itens": []}

    def _cliente_para_proposta(self, cid):
        c = self.contato(cid)
        if self.nao_chamar(c):  # quem pediu para não ser chamado não recebe proposta (descoberta de 16/12)
            raise Erro("Este cliente pediu para não ser chamado: sem proposta.", 409)
        return c

    def proposta(self, cid):
        """O ponto de partida da proposta: o rascunho guardado ou, sem ele, os itens que o cliente compra; com o preço
        da tabela de agora e a conta."""
        self._cliente_para_proposta(cid)
        tabela = self._tabela_de_precos()
        c = self.contato(cid)
        # sobra de 18/12: rascunho que já saiu não volta como se fosse a proposta em montagem; a ficha diz Montar outra
        rasc = self.reg.pref("proposta:%d" % cid) if self._proposta_da_ficha(cid)["rascunho"] else None
        cond = {"chegada": "", "pagamento": "", "validade": ""}
        if rasc:
            itens, frete = rasc["itens"], rasc["frete"]
            cond.update({k: v for k, v in rasc.get("condicoes", {}).items() if k in cond})
        else:
            ps = [{"data": p["data"], "itens": json.loads(p["itens"])} for p in self.pedidos_de(cid)]
            itens, frete = prop.itens_sugeridos(ps, tabela, self.hoje(), u.dias_entre), None
        conta = self._giro_na_proposta(cid, prop.calcular(itens, None, tabela, self.regras.get("pedido_minimo_centavos", 0), frete_centavos=frete))
        prop.avisar_datas(conta, cond["chegada"], cond["validade"], self.hoje())
        falta = prop.faltam(conta, cond, self.hoje())
        return {"cliente_id": cid, "itens": itens, "conta": conta, "tabela_em_rotulo": u.ddmmaaaa(tabela["em"]) if tabela.get("em") else "",
                "rascunho": {"salvo_em_rotulo": u.rotulo_quando(rasc["salvo_em"], self.hoje())} if rasc else None,
                "condicoes": cond, "falta": falta, "substitui": self._proposta_substituida(cid),
                "datas_entre": {"min": self.hoje(), "validade_max": prop.limite_validade(self.hoje())},
                "texto": "" if falta else prop.texto(c["nome"], self.empresa, self.vendedor, conta, cond),
                "produtos": [{"codigo": i["codigo"], "produto": i["produto"], "preco_rotulo": prop.rotulo(i["preco_centavos"])}
                             for i in tabela.get("itens", [])]}

    def _giro_na_proposta(self, cid, conta):
        """Tarefa 18, etapa 5: quantidade bem acima do giro só avisa, nunca muda o número. "Bem acima" é mais de 3 vezes o
        que o cliente gira por mês (decisão da sessão de 18/12; a Aurora pediu 1.000 caixas e gira 100). Igual na demonstração."""
        ps = [{"data": p["data"], "itens": json.loads(p["itens"])} for p in self.pedidos_de(cid)]
        giro_ = {g["produto"]: g for g in giro.giro_por_produto(ps, self.hoje(), u.dias_entre) if g["por_mes"]}
        # usuária de teste (19/12): a Rita compra a cada 6 semanas e todo item avisava; o que ela já comprou de uma vez não avisa
        maior = giro.maior_por_codigo(ps)
        # usuária de teste (18/12): "mais de 3 vezes" diminuía o tamanho; a frase diz quantas vezes
        conta["giro"] = {x["codigo"]: "%s é %s vezes o que o cliente gira: %s. Se fizer sentido, ofereça menos ou entrega dividida."
                         % (giro.numero_rotulo(x["quantidade"]), giro.numero_rotulo(math.floor(x["quantidade"] * 10 / giro_[x["produto"]]["por_mes"]) / 10),
                            giro_[x["produto"]]["por_mes_rotulo"])
                         for x in conta["itens"] if x["produto"] in giro_ and x["quantidade"] > 3 * giro_[x["produto"]]["por_mes"]
                         and x["quantidade"] > maior.get(x["codigo"], 0)}
        return conta

    def calcular_proposta(self, cid, corpo):
        """A conta da proposta que ela está montando. Não grava nada; o preço vem sempre da tabela, nunca do corpo."""
        self._cliente_para_proposta(cid)
        corpo = corpo if isinstance(corpo, dict) else {}
        conta = self._giro_na_proposta(cid, prop.calcular(corpo.get("itens") or [], corpo.get("frete"), self._tabela_de_precos(),
                                                          self.regras.get("pedido_minimo_centavos", 0)))
        try:  # data estranha aqui só não avisa; quem recusa é o guardar
            return prop.avisar_datas(conta, u.data_valida(corpo.get("chegada")), u.data_valida(corpo.get("validade")), self.hoje())
        except Erro:
            return dict(conta, aviso_datas="")

    def guardar_proposta(self, cid, corpo):
        """Guarda o rascunho da proposta (fora do Desfazer: é rascunho, como o texto de um e-mail). Não envia nada."""
        self._cliente_para_proposta(cid)
        corpo = corpo if isinstance(corpo, dict) else {}
        conta = prop.calcular(corpo.get("itens") or [], corpo.get("frete"), self._tabela_de_precos(), self.regras.get("pedido_minimo_centavos", 0))
        cond = prop.condicoes(corpo, self.hoje(), u.data_valida, u.limpo)
        itens = [{"codigo": x["codigo"], "produto": x["produto"], "quantidade": x["quantidade"]} for x in conta["itens"]]
        antes = self.reg.pref("proposta:%d" % cid) or {}
        novo = {"itens": itens, "frete": conta["frete"] if conta["frete_informado"] else None, "condicoes": cond, "salvo_em": self.agora()}
        if antes.get("levado"):  # revisor (19/12): guardar depois de levar ao e-mail marca que mudou, sem comparar minutos
            novo.update(levado=True, mudou_depois=True)
        self.reg.definir_pref("proposta:%d" % cid, novo)
        conta = prop.avisar_datas(self._giro_na_proposta(cid, conta), cond["chegada"], cond["validade"], self.hoje())
        return {"ok": True, "mensagem": "Rascunho da proposta guardado. Nada foi enviado", "desfazer": False, "conta": conta}

    def proposta_para_email(self, cid):
        """Leva o texto da proposta guardada para o e-mail do cliente, como rascunho na Caixa. Quem envia é ela, lá,
        com o Enviar de sempre. Não passa por cima de outro e-mail começado."""
        c = self._cliente_para_proposta(cid)
        p = self.proposta(cid)
        if p["falta"] or not p["rascunho"]:
            raise Erro("A proposta ainda não está pronta: guarde e confira o que falta.")
        if not c["email"]:
            raise Erro("Este cliente não tem e-mail na ficha.")
        # revisor (18/12): levar de novo troca o texto da proposta que espera envio, em vez de prender a antiga na Caixa
        for i in self.reg.associados("contato", cid, "conversa"):
            cv = self.reg.um("conversas", i)
            if cv and cv["origem"] == "proposta" and cv["rascunho"]:
                # sobra de 18/12: o texto que ela mudou à mão não some; fica guardado para ver e copiar
                a_mao = cv["proposta_texto"] and cv["rascunho"] != cv["proposta_texto"]
                with self.reg.grupo("Proposta trocada no e-mail"):
                    self.reg.atualizar("conversas", cv["id"], {"rascunho": p["texto"], "proposta_texto": p["texto"],
                                                                "rascunho_anterior": cv["rascunho"] if a_mao else cv["rascunho_anterior"],
                                                                "rascunho_mao": prop.frases_a_mao(cv["rascunho"], cv["proposta_texto"]) if a_mao else cv["rascunho_mao"],
                                                                "proposta_centavos": p["conta"]["total"],
                                                                "proposta_validade": p["condicoes"]["validade"]})
                self._marcar_levado(cid)
                return {"ok": True, "mensagem": "Proposta trocada na Caixa. Confira e toque em Enviar", "desfazer": True, "conversa_id": cv["id"]}
        # revisor (18/12): conversa nova, com o assunto da proposta, e não a resposta da reunião
        c_ = self.reg.um("contatos", cid)
        with self.reg.grupo("Proposta levada ao e-mail"):  # o Desfazer tira a conversa da Caixa
            cvid = self.reg.inserir("conversas", {"gmail_thread_id": "", "assunto": "Proposta " + self.empresa, "categoria": "principal",
                                                  "estado": "precisa", "ultima_em": self.agora(), "outro_nome": c_["nome"],
                                                  "outro_email": c_["email"], "rascunho": p["texto"], "proposta_texto": p["texto"],
                                                  "rascunho_dia": "", "origem": "proposta",
                                                  "proposta_centavos": p["conta"]["total"], "proposta_validade": p["condicoes"]["validade"]})
            self.reg.associar("conversa", cvid, "contato", cid)
        self._marcar_levado(cid)
        return {"ok": True, "mensagem": "Proposta no e-mail, como rascunho. Confira e toque em Enviar", "desfazer": True, "conversa_id": cvid}

    def guardar_texto_proposta(self, cid_, corpo):
        """Sobra de 18/12: o texto da proposta mudado à mão na Caixa fica guardado, para não sumir ao sair da tela nem
        ao levar a proposta de novo. Só o rascunho da proposta que ainda não saiu. Igual na demonstração."""
        cv = self.reg.um("conversas", cid_)
        if not cv:
            raise Erro("Conversa não encontrada.", 404)
        if cv["origem"] != "proposta" or not cv["rascunho"] or cv["estado"] != "precisa":
            raise Erro("Só o texto da proposta que ainda não saiu fica guardado por aqui.")
        texto = u.limpo(corpo.get("corpo"), 5000, True, "texto do e-mail")
        with self.reg.sem_diario():  # escrever não é um passo do Desfazer
            self.reg.atualizar("conversas", cv["id"], {"rascunho": texto})
        return {"ok": True}

    def _marcar_levado(self, cid):
        """O rascunho foi levado ao e-mail agora (fora do Desfazer, como o rascunho)."""
        rasc = self.reg.pref("proposta:%d" % cid)
        self.reg.definir_pref("proposta:%d" % cid, dict(rasc, levado=True, mudou_depois=False))

    def descartar_proposta(self, cid):
        self.contato(cid)
        self.reg.definir_pref("proposta:%d" % cid, None)
        return {"ok": True, "mensagem": "Rascunho da proposta descartado", "desfazer": False}

    def ultimo_pedido(self, cid):
        ps = self.pedidos_de(cid)
        return ps[-1] if ps else None

    def respondeu_desde(self, cid, desde):
        """O cliente respondeu a partir de `desde`: e-mail dele numa conversa ou contato com resposta. `desde` é um dia
        (AAAA-MM-DD, vale o dia inteiro) ou um momento (AAAA-MM-DDTHH:MM: o e-mail dele tem de ser depois; o contato
        registrado vale no mesmo minuto). Igual na demonstração (respondeuDesde)."""
        return bool(self.respondeu_em(cid, desde))

    def respondeu_em(self, cid, desde):
        """Quando veio a primeira resposta do cliente a partir de `desde` (mesma regra de respondeu_desde), ou vazio.
        Igual na demonstração (respondeuEm)."""
        return self.primeira_resposta(cid, desde)[0]

    def primeira_resposta(self, cid, desde):
        """(quando, conversa_id) da primeira resposta a partir de `desde`; conversa_id é None se ela veio por contato
        registrado. ("", None) sem resposta. Igual na demonstração (primeiraResposta)."""
        dia = len(desde) <= 10
        vezes = [(a["quando"], 1, None) for a in self.atividades_de(cid)
                 if a["resultado"] == "respondeu" and (a["quando"][:10] if dia else a["quando"]) >= desde]
        for i in self.reg.associados("contato", cid, "conversa"):
            vezes += [(m["quando"], 0, i) for m in self.reg.todos("mensagens", "conversa_id=?", (i,), "quando, id")
                      if not m["minha"] and (m["quando"][:10] >= desde if dia else m["quando"] > desde)]
        if not vezes:
            return "", None
        q, _, conversa = min(vezes, key=lambda v: (v[0], v[1], v[2] or 0))  # no mesmo minuto, o e-mail antes do contato
        return q, conversa

    def _desde_da_proposta(self, cid, n):
        """Sobra de 18/12: o e-mail do cliente no mesmo dia, antes do envio, contava como resposta. Se a proposta saiu pelo
        painel no dia em que o negócio mudou de etapa, conta a partir do minuto do envio. Igual na demonstração."""
        t = self._enviada_em(cid)
        return t if t and t[:10] == n["etapa_desde"] else n["etapa_desde"]

    def _enviada_em(self, cid):
        """O momento do envio da proposta mais recente ao cliente (vazio se nenhum). Cada proposta enviada tem a sua conversa; o envio é
        a primeira mensagem dela ali. Revisor (21/12): pela última, a resposta dela depois da do cliente virava o envio, e o
        cliente que respondeu era cobrado aos 7 dias."""
        enviada = ""
        for i in self.reg.associados("contato", cid, "conversa"):
            cv = self.reg.um("conversas", i)
            if cv and cv["origem"] == "proposta":
                ms = [m["quando"] for m in self.reg.todos("mensagens", "conversa_id=?", (cv["id"],), "quando, id") if m["minha"]]
                if ms and ms[0] > enviada:
                    enviada = ms[0]
        return enviada

    def atividades_de(self, cid):
        ids = self.reg.associados("contato", cid, "atividade")
        a = [self.reg.um("atividades", i) for i in ids]
        return sorted([x for x in a if x], key=lambda x: (x["quando"], x["id"]))

    def ultimo_contato(self, cid):
        for a in reversed(self.atividades_de(cid)):
            # usuária de teste (12/12, 06h48): registrar a nota que o cliente deu não é conversar com ele (Feira Fina virava "hoje")
            if e_contato(a):
                return a["quando"]
        return ""

    def contato_por_email(self, email):
        email = (email or "").strip().lower()
        if not email:
            return None
        for c in self.reg.todos("contatos"):
            if c["email"].lower() == email:
                return c
        return None

    def _associar_atividade(self, aid, cid, negocio=None):
        if cid:
            self.reg.associar("atividade", aid, "contato", cid)
            e = self.empresa_de(cid)
            if e:
                self.reg.associar("atividade", aid, "empresa", e["id"])
        if negocio:
            self.reg.associar("atividade", aid, "negocio", negocio)

    def nova_atividade(self, tipo, titulo, corpo="", cid=None, negocio=None, origem="painel", vence="", feito=1,
                       resultado="", **externos):
        aid = self.reg.inserir("atividades", dict({"tipo": tipo, "titulo": titulo, "corpo": corpo, "quando": self.agora(),
                                                   "vence": vence, "feito": feito, "origem": origem, "resultado": resultado},
                                                  **externos))
        self._associar_atividade(aid, cid, negocio)
        return aid

    def negocio_do_contato(self, cid):
        """O negócio de um contato com o cliente (WhatsApp, ligação, pedido da nota): com proposta esperando, o dela, que é o
        que Tarefas cobra; senão o primeiro aberto (sobras do revisor, 21 e 22/12). Igual na demonstração (negocioDoContato)."""
        return self._proposta_a_cobrar(cid) or self.negocio_aberto(cid)

    def negocio_aberto(self, cid):
        for nid in self.reg.associados("contato", cid, "negocio"):
            n = self.reg.um("negocios", nid)
            if n and n["etapa"] != "Encerrado":
                return n
        return None

    # ================================================================ sincronização com os sistemas
    def sincronizar(self):
        hoje = self.hoje()
        desde = u.mais_dias(hoje, -400)
        with self.reg.sem_diario():
            for p in self.con["pedidos"].listar_pedidos(desde):
                c = self.reg.achar("contatos", bling_id=p["cliente_bling_id"]) if p.get("cliente_bling_id") else None
                atual = self.reg.achar("pedidos", bling_id=p["bling_id"])
                campos = {"bling_id": p["bling_id"], "numero": p.get("numero", ""), "data": p["data"], "valor": p["valor"],
                          "situacao": p.get("situacao", ""), "itens": json.dumps(p.get("itens", []), ensure_ascii=False)}
                if atual:
                    self.reg.atualizar("pedidos", atual["id"], campos)
                    pid = atual["id"]
                else:
                    pid = self.reg.inserir("pedidos", campos)
                if c:
                    self.reg.associar("pedido", pid, "contato", c["id"])
            self.lidos["pedidos"] = self.agora()
            for t in self.con["email"].listar_conversas(u.mais_dias(hoje, -60)):
                self._sincronizar_conversa(t)
            self._limpar_registros_de_email()
            self.lidos["email"] = self.agora()
            for e in self.con["agenda"].listar_eventos(u.mais_dias(hoje, -14) + "T00:00", u.mais_dias(hoje, 28) + "T00:00"):
                self._sincronizar_evento(e)
            self.lidos["agenda"] = self.agora()
            for s in self.sug.listar():
                self._guardar_sugestao(s)
            self.lidos["sugestoes"] = self.agora()
        self.sincronizado_em = self.agora()

    def _limpar_registros_de_email(self):
        """Sobra do revisor (22/12): o registro na ficha de um e-mail guardado inteiro antes da etapa 4 perde a parte pessoal,
        também o de conversa que o Gmail já não lista (mais de 60 dias). Igual na demonstração (limparRegistrosDeEmail)."""
        for a in self.reg.todos("atividades", "origem='gmail' AND corpo<>''"):
            corpo, n = sensivel.limpar_texto(a["corpo"])
            if n:
                self.reg.atualizar("atividades", a["id"], {"corpo": corpo})

    def _sincronizar_conversa(self, t):
        conv = self.reg.achar("conversas", gmail_thread_id=t["thread_id"])
        # antes do Gmail real (revisor, 15/12): endereço com nome junto ou hora em outro fuso enganariam a trava de quem pediu
        # para não ser chamado e a conta da espera
        # hora que não dá para ler vira a da chegada aqui: um e-mail estranho não para a leitura dos outros
        msgs = [dict(m, de=u.endereco(m["de"]), quando=u.hora_de_brasilia(m["quando"]) or self.agora()) for m in t["mensagens"]]
        outro = next((m for m in msgs if m["de"] != self.eu), None)
        outro_email = outro["de"] if outro else self._destino(msgs[0].get("para") if msgs else "")
        if not conv:
            # revisor (23/12): o assunto aparece em Tarefas e na busca; CPF e CNPJ saem dele também
            cid = self.reg.inserir("conversas", {"gmail_thread_id": t["thread_id"], "assunto": sensivel.tirar_documentos(t["assunto"])[0],
                                                 "categoria": t.get("categoria", "principal"), "estado": "",
                                                 "outro_nome": outro.get("nome", "") if outro else "", "outro_email": outro_email})
            conv = self.reg.um("conversas", cid)
            c = self.contato_por_email(outro_email)
            if c:
                self.reg.associar("conversa", cid, "contato", c["id"])
        elif sensivel.tirar_documentos(conv["assunto"])[1]:  # guardado inteiro antes de 23/12
            self.reg.atualizar("conversas", conv["id"], {"assunto": sensivel.tirar_documentos(conv["assunto"])[0]})
        novas = 0
        for m in msgs:
            # tarefa 19, etapa 4: o e-mail fica inteiro no Gmail dela; a cópia do painel perde a parte pessoal, com a marca no
            # lugar. O pedido de orçamento é visto antes, no texto inteiro (revisor, 22/12: o filtro tira a frase toda)
            copia = {"corpo": sensivel.limpar_texto(m["corpo"])[0], "pede_orcamento": 1 if PEDE_ORCAMENTO.search(m["corpo"] or "") else 0}
            ja = self.reg.achar("mensagens", externo_id=m["id"])
            if ja:
                if ja["corpo"] != copia["corpo"] and (sensivel.tem_sensivel(ja["corpo"]) or sensivel.tirar_documentos(ja["corpo"])[1]):  # guardada inteira antes
                    self.reg.atualizar("mensagens", ja["id"], copia)
                continue
            novas += 1
            self.reg.inserir("mensagens", dict(copia, conversa_id=conv["id"], externo_id=m["id"], de=m["de"], nome=m.get("nome", ""),
                                               quando=m["quando"], minha=1 if m["de"] == self.eu else 0))
        if novas:
            ult = msgs[-1]
            if conv["categoria"] != "principal":
                estado = "outros"
            elif ult["de"] == self.eu:
                estado = "aguardando"
            else:
                estado = "precisa"
            self.reg.atualizar("conversas", conv["id"], {"estado": estado, "ultima_em": ult["quando"]})

    def _destino(self, para):
        """Com quem é a conversa que ela começou. Entre vários, quem pediu para não ser chamado vem primeiro: a trava vale para
        ele mesmo com outra pessoa no mesmo e-mail (revisor, 17/12). Igual na demonstração (destino)."""
        l = [e for e in u.enderecos(para) if e != self.eu]
        donos = ((e, self.contato_por_email(e)) for e in l)
        return next((e for e, c in donos if c and self.nao_chamar(c)), l[0] if l else "")

    def _sincronizar_evento(self, e):
        ev = self.reg.achar("eventos", google_event_id=e["event_id"])
        titulo, local = copia_do_evento(e["titulo"], e.get("local", ""))
        campos = {"google_event_id": e["event_id"], "titulo": titulo, "inicio": e["inicio"], "fim": e["fim"], "local": local}
        if ev:
            self.reg.atualizar("eventos", ev["id"], campos)
            return
        eid = self.reg.inserir("eventos", campos)
        for email in e.get("participantes", []):
            c = self.contato_por_email(email)
            if c:
                self.reg.associar("evento", eid, "contato", c["id"])
                n = self.negocio_aberto(c["id"])
                if n:
                    self.reg.associar("evento", eid, "negocio", n["id"])
                break

    def _guardar_sugestao(self, s):
        alvo = s["alvo"]
        tipo_alvo, alvo_id = alvo.get("tipo", ""), None
        if tipo_alvo == "evento":
            ev = self.reg.achar("eventos", google_event_id=alvo.get("google_event_id", ""))
            alvo_id = ev["id"] if ev else None
        elif tipo_alvo == "conversa":
            cv = self.reg.achar("conversas", gmail_thread_id=alvo.get("gmail_thread_id", ""))
            alvo_id = cv["id"] if cv else None
        elif tipo_alvo == "contato":
            c = self.contato_por_email(alvo.get("email", ""))
            alvo_id = c["id"] if c else None
        elif tipo_alvo == "dia":
            alvo_id = int(alvo.get("data", "0").replace("-", "") or 0)
        if alvo_id is None:
            return
        chave = "%s:%s:%s" % (s["tipo"], tipo_alvo, alvo_id)
        if self.reg.achar("sugestoes", chave=chave):
            return
        self.reg.inserir("sugestoes", {"chave": chave, "tipo": s["tipo"], "alvo_tipo": tipo_alvo, "alvo_id": alvo_id,
                                       "origem": s.get("origem", "Assistente"), "fontes": json.dumps(s.get("fontes", []), ensure_ascii=False),
                                       "criado_em": s.get("criado_em", ""), "conteudo": json.dumps(s["conteudo"], ensure_ascii=False),
                                       "estado": "nova", "gravados": "[]"})

    def sugestao(self, tipo, alvo_tipo, alvo_id):
        s = self.reg.achar("sugestoes", chave="%s:%s:%s" % (tipo, alvo_tipo, alvo_id))
        if not s:
            return None
        return {"id": s["id"], "estado": s["estado"], "origem": s["origem"], "fontes": json.loads(s["fontes"]),
                "criado_em": s["criado_em"], "hora": s["criado_em"][11:16], "conteudo": json.loads(s["conteudo"]),
                "gravados": json.loads(s["gravados"])}

    # ================================================================ Hoje
    def _evento_cliente(self, ev):
        return self.reg.primeiro("evento", ev["id"], "contato")

    def eventos_do_dia(self, data):
        return self.reg.todos("eventos", "substr(inicio,1,10)=?", (data,), "inicio, id")

    def plano_hoje(self):
        hoje, agora = self.hoje(), self.agora()
        J = self.jornada
        ini, fim = u.minutos(J["inicio"]), u.minutos(J["fim"])
        blocos, usados, avisos = [], set(), []
        marcados = self.reg.plano(hoje, "estados", {})

        def item(iid, titulo, motivo, prioridade, dur, acao, selo="", mensagem=False):
            return {"id": iid, "titulo": titulo, "motivo": motivo, "prioridade": prioridade, "duracao": dur,
                    "acao": acao, "selo": selo, "mensagem": mensagem, "estado": "pendente"}

        def bloco(bid, categoria, titulo, pede, itens, tipo="sugestao", fim_=None, unico=False):
            if itens:
                blocos.append({"id": bid, "tipo": tipo, "categoria": categoria, "titulo": titulo, "pede": pede,
                               "fim": fim_, "unico": unico, "itens": itens})

        # 1. agenda do dia (fixos), preparar e registrar
        for ev in self.eventos_do_dia(hoje):
            cid = self._evento_cliente(ev)
            a, b = u.minutos(ev["inicio"][11:16]), u.minutos(ev["fim"][11:16])
            cli = self.resumo_cliente(cid)
            motivo = (cli["pessoa"] + ", " if cli else "") + (ev["local"] or "")
            it = item("ev-%d" % ev["id"], ev["titulo"], motivo.strip(", "), "hoje", b - a,
                      {"tipo": "evento", "evento_id": ev["id"], "contato_id": cid})
            bloco("ev-%d" % ev["id"], "reuniao" if cid else "interno", ev["titulo"], a, [it], "fixo", b, True)
            if cid and ev["fim"] <= agora:
                bloco("pos-%d" % ev["id"], "pos_reuniao", "Registrar reunião", b,
                      [item("pos-%d" % ev["id"], "Registrar reunião", cli["nome"], "hoje", 10,
                            {"tipo": "pos", "evento_id": ev["id"], "contato_id": cid})], unico=True)
            elif cid and ev["inicio"] > agora:
                bloco("prep-%d" % ev["id"], "preparar_reuniao", "Preparar reunião das " + ev["inicio"][11:16], a - 30,
                      [item("prep-%d" % ev["id"], "Preparar reunião das " + ev["inicio"][11:16], cli["nome"], "hoje", 15,
                            {"tipo": "preparar", "evento_id": ev["id"], "contato_id": cid})], unico=True)

        # 1b. reuniões de dias anteriores (até 7) ainda sem registro
        for ev in self.reg.todos("eventos", "registrado=0 AND fim<? AND tipo<>'bloco'", (hoje + "T00:00",), "inicio, id"):
            cid = self._evento_cliente(ev)
            if cid and u.dias_entre(ev["inicio"], hoje) <= 7:
                cli = self.resumo_cliente(cid)
                bloco("pos-%d" % ev["id"], "pos_reuniao", "Registrar reunião", ini,
                      [item("pos-%d" % ev["id"], "Registrar reunião", "%s, %s" % (cli["nome"], dm(ev["inicio"])), "hoje", 10,
                            {"tipo": "pos", "evento_id": ev["id"], "contato_id": cid})], unico=True)

        # 2. tarefas vencidas e de hoje (a de um combinado leva a reunião de origem em uma linha)
        # tarefa 11, etapa 1 (sessão das 04h de 12/12; antes das tarefas, para vir antes do prazo): problema aberto vira item, com o motivo do cliente e prazo de
        # 2 dias úteis desde que foi registrado; no dia do prazo já é urgente. Some quando ela marca Resolvido na ficha.
        its = []
        for a in self.reg.todos("atividades", "resultado IN ('problema', 'detrator')", (), "quando, id"):
            # aberto, ou resolvido hoje pela caixa do dia (continua na lista como feito, como as tarefas)
            if a["feito"] and "p-%d" % a["id"] not in marcados:
                continue
            cid = self.reg.primeiro("atividade", a["id"], "contato")
            if a["resultado"] == "detrator" and cid and self.nao_chamar(self.reg.um("contatos", cid)):
                continue  # nunca "Ligar" para quem pediu para não ser chamado (revisor, 06h35)
            cli = self.resumo_cliente(cid)
            prazo = self.situacao_prazo(a)
            # revisor (12/12, 05h59): prazo que cai hoje já é urgente, para o dia não mandar resolver depois do prazo
            nome_cli = cli["nome"] if cli else "cliente"
            # etapa 2: nota de 0 a 6 é ligar para o cliente, com o motivo dele (o título da atividade diz a nota)
            its.append(item("p-%d" % a["id"], ("Ligar para %s: %s" % (nome_cli, a["titulo"].lower())) if a["resultado"] == "detrator"
                            else "Resolver o problema de " + nome_cli,
                            # revisor (14/12): quem pediu para não ser chamado tem o problema resolvido sem contato, e o item diz isso
                            sem_contato(a["corpo"] or a["titulo"]) if cid and self.nao_chamar(self.reg.um("contatos", cid)) else (a["corpo"] or a["titulo"]),
                            "urgente" if prazo["urgente"] else "hoje", 15,
                            {"tipo": "problema", "atividade_id": a["id"], "contato_id": cid},
                            prazo["prazo_rotulo"],
                            # usuária de teste (19/12): o cartão Agora do problema da Aurora não tinha a mensagem pronta (etapa 7)
                            a["resultado"] == "problema" and bool(cid) and not self.nao_chamar(self.reg.um("contatos", cid))))
        bloco("b-problemas", "problema", "Problemas abertos", ini, its)

        its, espera_mao = [], []
        de_combinado = self.tarefas_de_combinado()
        for t in self.reg.todos("atividades", "tipo='tarefa' AND vence<>'' AND vence<=?", (hoje,), "vence, id"):
            if t["feito"] and "t-%d" % t["id"] not in marcados:
                continue
            cid = self.reg.primeiro("atividade", t["id"], "contato")
            atraso = u.dias_entre(t["vence"], hoje)
            cli = self.resumo_cliente(cid)
            k = de_combinado.get(t["id"])
            evk = self.reg.um("eventos", k["evento_id"]) if k and k["evento_id"] else (
                self.reg.achar("eventos", google_event_id=t["google_event_id"]) if t["google_event_id"] else None)
            motivo = self.origem_reuniao(evk) if evk else (cli["nome"] if cli else "Tarefa")
            its.append(item("t-%d" % t["id"], t["titulo"], motivo, "urgente" if atraso > 0 else "hoje", 10,
                            {"tipo": "tarefa", "atividade_id": t["id"], "contato_id": cid},
                            u.plural(atraso, "dia de atraso", "dias de atraso") if atraso > 0 else ""))
            if t["origem"] == "mao" and t["resultado"] == "espera":
                if atraso <= 0 and not t["feito"]:
                    its[-1]["selo"] = esp_.espera_aproximada(t["quando"], self.agora())["rotulo"]  # tarefa 10, etapa 7
                # usuária de teste (12/12, 05h05: "procurei o Sérgio em Responder e só achei em Tarefas avulsas"): quem
                # escreveu e foi marcado à mão fica na fila de quem espera resposta, também feito ou atrasado (revisor, 05h15)
                espera_mao.append((t["quando"], its.pop()))
        bloco("b-tarefas", "tarefa", "Tarefas", ini, its)


        # 2b. cobranças: o que o cliente ficou de fazer, a partir do dia seguinte ao prazo
        its = []
        for k in self.reg.todos("combinados", "quem='Cliente' AND cumprido=0 AND data<>'' AND data<?", (hoje,), "data, id"):
            c = self.reg.um("contatos", k["contato_id"]) if k["contato_id"] else None
            if not c or self.nao_chamar(c):
                continue
            evk = self.reg.um("eventos", k["evento_id"]) if k["evento_id"] else None
            atraso = u.dias_entre(k["data"], hoje)
            its.append(item("k-%d" % k["id"], "Cobrar %s: %s" % (self.nome_cliente(c), k["texto"][:1].lower() + k["texto"][1:]),
                            "Era até %s. %s" % (dm(k["data"]), self.origem_reuniao(evk) if evk else ""), "hoje", 5,
                            {"tipo": "cobranca", "combinado_id": k["id"], "contato_id": c["id"]},
                            u.plural(atraso, "dia de atraso", "dias de atraso"), True))
            usados.add(c["id"])
        bloco("b-cobrar", "cobranca", "Cobrar clientes", ini + 15, its)

        # 3. e-mails (antes dos retornos: responder o e-mail resolve o retorno) que precisam de resposta
        # próximo passo de cada cliente: o do registro, ou o da base de clientes quando o registro não tem
        contatos = []
        for c in self.reg.todos("contatos", ordem="id"):
            if self.nao_chamar(c) or c["etapa"] == "Encerrado":
                continue
            c = dict(c)
            c["proximo_passo"], c["proximo_data"] = self.proximo_do_cliente(c)
            contatos.append(c)
        contatos.sort(key=lambda c: (c["proximo_data"], c["id"]))
        livres = {c["id"]: c for c in contatos}  # nem quem pediu para não ser chamado, nem encerrado
        its, email_atrasado, desde_de = [], [], {}
        for cv in self.reg.todos("conversas", "estado='precisa' OR (estado='aguardando' AND substr(ultima_em,1,10)=?)", (hoje,), "ultima_em DESC, id"):
            cid = self.reg.primeiro("conversa", cv["id"], "contato")
            cli = self.resumo_cliente(cid)
            c = livres.get(cid)  # de quem não pode ser chamado, só o e-mail que ele escreveu, sem o retorno (revisor, 16/12)
            ppasso, pdata = (c["proximo_passo"], c["proximo_data"]) if c else ("", "")
            atraso = u.dias_entre(pdata, hoje) if pdata and pdata < hoje and cid not in usados else 0
            nome = cli["nome"] if cli else (cv["outro_nome"] or cv["outro_email"])
            if atraso:  # retorno atrasado com e-mail esperando: fica em Retornos atrasados (mesma conta do Início)
                # usuária de teste (12/12, 05h28: "a Caixa diz Espera há 3 dias e Tarefas diz 1 dia de atraso"): a linha diz
                # também há quanto tempo o e-mail espera, com o mesmo tempo da Caixa
                d_ = esp_.da_conversa(self.reg.todos("mensagens", "conversa_id=?", (cv["id"],), "quando, id"))[0] if cv["estado"] == "precisa" else None
                email_txt = (". E-mail " + esp_.espera_real(d_, self.agora())["rotulo"].replace("Espera há ", "esperando há ") + ": ") if d_ else ". E-mail: "
                # usuária de teste (17/12): o e-mail dela por mandar parecia do cliente; vem na frente, que no celular o fim da linha some
                motivo = falta_mandar(cv) + ". " + motivo_atraso(pdata, ppasso) if self._so_rascunho(cv) else motivo_atraso(pdata, ppasso) + email_txt + cv["assunto"]
                email_atrasado.append((pdata, item("m-%d" % cv["id"], nome, motivo,
                                                   "urgente", 5, {"tipo": "email", "conversa_id": cv["id"], "contato_id": cid},
                                                   u.plural(atraso, "dia de atraso", "dias de atraso"))))
            else:
                its.append(item("m-%d" % cv["id"], nome, falta_mandar(cv) if self._so_rascunho(cv) else cv["assunto"], "hoje", 5,
                                {"tipo": "email", "conversa_id": cv["id"], "contato_id": cid}, ""))
                if cv["estado"] == "precisa":
                    desde = esp_.da_conversa(self.reg.todos("mensagens", "conversa_id=?", (cv["id"],), "quando, id"))[0]
                    desde_de[its[-1]["id"]] = desde
                    if desde:  # usuária de teste (11/12, 15h58): a linha diz há quanto tempo espera, como na Caixa
                        its[-1]["selo"] = esp_.espera_real(desde, self.agora())["rotulo"]
                        if self.reg.pref("jornada", None):  # etapa 8: e quanto disso foi no horário dela
                            h = esp_.com_horario(its[-1]["selo"], esp_.minutos_expediente(desde, self.agora(), self.jornada))
                            its[-1]["selo"] += ", " + h if h else ""
            # o rascunho dela (o da reunião) não é o cliente esperando: o retorno de hoje continua à parte (usuária de teste, 17/12)
            if cid and (atraso or not self._so_rascunho(cv)):
                usados.add(cid)
        for desde, it in espera_mao:
            its.append(it)
            desde_de[it["id"]] = desde
        # tarefa 10, etapa 6: só depois que ela configura o horário, quem espera além do limite vira urgente
        if self.reg.pref("jornada", None):
            for it in its:
                if desde_de.get(it["id"]) and esp_.atrasada(desde_de[it["id"]], self.agora(), self.jornada):
                    it["prioridade"] = "urgente"
        # tarefa 10, etapa 4 (sessão das 13h30 de 11/12): quem espera há mais tempo vem primeiro, como na Caixa
        # mesma hora de espera: desempata pela conversa, como a Caixa (sobra de 11/12)
        its.sort(key=lambda x: (desde_de.get(x["id"]) is None, desde_de.get(x["id"]) or "", x["acao"].get("conversa_id") or 0))
        bloco("b-emails", "email", "Responder clientes" if espera_mao else "Responder e-mails", ini + 30, its)

        # 4. retornos atrasados, do mais atrasado para o menos (a mesma ordem de Início e Clientes)
        its = email_atrasado
        for c in contatos:
            if c["proximo_data"] and c["proximo_data"] < hoje and c["id"] not in usados:
                atraso = u.dias_entre(c["proximo_data"], hoje)
                usados.add(c["id"])
                its.append((c["proximo_data"], item("c-%d" % c["id"], self.nome_cliente(c), motivo_atraso(c["proximo_data"], c["proximo_passo"]),
                                                    "urgente", 5, {"tipo": "contato", "contato_id": c["id"]},
                                                    u.plural(atraso, "dia de atraso", "dias de atraso"), True)))
        its.sort(key=lambda x: (x[0], u.sem_acento(x[1]["titulo"])))
        bloco("b-atrasados", "retorno_vencido", "Retornos atrasados", ini, [x[1] for x in its])

        # 5. retornos de hoje
        its = []
        for c in contatos:
            if c["proximo_data"] == hoje and c["id"] not in usados:
                # a reunião de hoje com ele, ainda por acontecer, ou o problema aberto já estão na lista. Depois deles, o retorno
                # que sobrou aparece hoje mesmo, e não atrasado amanhã (usuária de teste, 17/12)
                evs = [e for e in self.eventos_hoje_com(c["id"], hoje) if e["tipo"] != "bloco"]  # bloco é tempo dela, não conversa com ele
                if evs and (self.problema_aberto(c["id"]) or any(e["fim"] > agora for e in evs) or self.tarefa_igual(c["id"], c["proximo_passo"], hoje)):
                    continue
                usados.add(c["id"])
                its.append(item("c-%d" % c["id"], self.nome_cliente(c), c["proximo_passo"] or "Retorno de hoje", "hoje", 10,
                                {"tipo": "contato", "contato_id": c["id"]}, "", True))
        its.sort(key=lambda i: 0 if PRAZO_CURTO in i["motivo"] else 1)  # o que tem prazo de horas vem primeiro
        bloco("b-retorno-hoje", "retorno_hoje", "Retornos de hoje", ini + 60, its)

        # 6. propostas paradas, só de quem pode ser chamado
        its = []
        for n in self.reg.todos("negocios", "etapa IN ('Proposta enviada','Oferta enviada')", (), "etapa_desde, id"):
            dias = u.dias_entre(n["etapa_desde"], hoje)
            cid = self.reg.primeiro("negocio", n["id"], "contato")
            c = livres.get(cid)
            if not c or self.respondeu_desde(cid, self._desde_da_proposta(cid, n)):
                continue
            # tarefa 18, etapa 3 (descoberta de 16/12, Bistrô): quem já respondeu depois da proposta não aparece para cobrar.
            # Lembra aos 7 dias da proposta ou da última cobrança, ou uma vez até 2 dias antes de vencer; no máximo 3 cobranças
            # sem resposta, cada uma pedindo uma novidade, e então pergunta se encerra; vencida, só pede para rever
            # sobra do revisor (20/12): com duas propostas do mesmo cliente, só a mais nova é cobrada. Limite (revisor, 21/12): se a
            # antiga é reaberta pelo Funil em outro dia, ela vira a mais nova, mas a validade segue a da última proposta enviada
            if self._proposta_a_cobrar(cid)["id"] != n["id"]:
                continue
            cobrar = self._cobrar_proposta_em(cid, n, hoje)
            if not cobrar:
                continue
            val, vence, feitas, vencida, perto = cobrar
            if vencida:
                its.append(item("v-%d" % n["id"], self.nome_cliente(c), "Proposta venceu em %s: reveja antes de cobrar" % u.ddmm(val),
                                "hoje", 5, {"tipo": "rever_proposta", "contato_id": cid, "negocio_id": n["id"]}))
                usados.add(cid)
                continue
            if feitas >= LIMITE_COBRANCAS:
                its.append(item("v-%d" % n["id"], self.nome_cliente(c), "Encerrar a proposta? %d cobranças sem resposta" % feitas,
                                "hoje", 3, {"tipo": "decidir_proposta", "contato_id": cid, "negocio_id": n["id"]}))
                usados.add(cid)
                continue
            motivo = ("Proposta de %s vence %s, sem resposta" % (u.dinheiro(n["valor"]), "hoje" if vence == 0 else "em " + u.ddmm(val)) if perto
                      else "Proposta sem resposta há %d dias" % dias) + COBRANCA_NOVA.get(feitas, "")
            # usuária de teste (18/12, nota 2): perto de vencer, a proposta ficava no meio dos atrasados, depois do atraso
            # antigo; ela ganha linha própria, urgente no último dia
            if perto:
                its.append(item("v-%d" % n["id"], self.nome_cliente(c), motivo, "urgente" if vence == 0 else "hoje", 10,
                                {"tipo": "contato", "contato_id": cid, "negocio_id": n["id"], "so_proposta": True}, "", True))
                usados.add(cid)
                continue
            if cid in usados:
                # usuária de teste (18/12): a Aurora já estava no dia por outro motivo e a proposta sumia. Vai na frente do motivo
                # do item de contato ou de e-mail dela (a linha corta o fim); reunião e tarefa guardam o nome no motivo (revisor),
                # então sem um desses, a proposta ganha a própria linha
                alvo = next((i_ for b_ in blocos for i_ in b_["itens"] if i_["acao"].get("contato_id") == cid and i_["acao"]["tipo"] in ("contato", "email")), None)
                if alvo:
                    if not alvo["motivo"].startswith("Proposta "):
                        alvo["motivo"] = "%s. %s" % (motivo, alvo["motivo"])
                    if alvo["acao"]["tipo"] == "contato":  # revisor (18/12): a caixa dessa linha também pergunta, não marca Respondeu
                        alvo["acao"]["negocio_id"] = n["id"]
                    continue
            usados.add(cid)
            # revisor (21/12): só a linha que é só da proposta abre a cobrança direto; a juntada a outro retorno abre a ficha
            its.append(item("c-%d" % cid, self.nome_cliente(c), motivo, "hoje", 10,
                            {"tipo": "contato", "contato_id": cid, "negocio_id": n["id"], "so_proposta": True}, "", True))
        bloco("b-propostas", "proposta_aberta", "Propostas em aberto", u.minutos("15:00"), its)

        # 6b. tarefa 11, etapa 6: pedir a nota poucos dias depois do pedido atendido, só para quem pode receber o pedido
        # (a mesma trava da ficha: problema aberto, nota baixa sem ligação, 90 dias, não chamar). Nunca envia sozinho.
        its = []
        for c in contatos:
            p = self.ultimo_pedido(c["id"])
            if c["id"] in usados or not p or p["situacao"] != "Atendido":
                continue
            dias = u.dias_entre(p["data"], hoje)
            # revisor (13/12): pedida hoje, a nota fica no dia como feita (conta no Feito e no Fechar o dia)
            if PEDIR_NOTA_DE <= dias <= PEDIR_NOTA_ATE and (self.pesquisa_nota(c["id"])["pode"] or self._nota_pedida_hoje(c["id"], hoje)):
                its.append(item("n-%d" % c["id"], self.nome_cliente(c), "Pedido atendido há %d dias" % dias, "se_der_tempo", 3,
                                {"tipo": "pedir_nota", "contato_id": c["id"]}))
        bloco("b-nota", "pedir_nota", "Pedir a nota", u.minutos("16:00"), its)

        # 7. clientes parados
        parados = []
        for c in contatos:
            if c["id"] in usados or (c["proximo_data"] and c["proximo_data"] >= hoje):
                continue
            p = self.ultimo_pedido(c["id"])
            if not p:
                continue
            dias = u.dias_entre(p["data"], hoje)
            ult = self.ultimo_contato(c["id"])
            if not pedido_recente(p["data"], hoje, self.regras["dias_parado"]) and (not ult or u.dias_entre(ult, hoje) >= self.regras["intervalo_contatos"]):
                total = sum(round(x["valor"] * 100) for x in self.pedidos_de(c["id"]) if u.dias_entre(x["data"], hoje) <= 365) / 100
                parados.append((-total, c["id"], c, dias))
        parados.sort(key=lambda x: (x[0], x[1]))
        prim = [item("c-%d" % c["id"], self.nome_cliente(c), "Sem pedido há %d dias" % d, "hoje", 6,
                     {"tipo": "contato", "contato_id": c["id"]}, "", True) for _, _, c, d in parados[:5]]
        seg = [item("c-%d" % c["id"], self.nome_cliente(c), "Sem pedido há %d dias" % d, "se_der_tempo", 6,
                    {"tipo": "contato", "contato_id": c["id"]}, "", True) for _, _, c, d in parados[5:8]]
        bloco("b-parados-1", "cliente_parado", "Clientes parados", u.minutos("11:15"), prim)
        bloco("b-parados-2", "cliente_parado", "Clientes parados, segunda rodada", u.minutos("15:30"), seg)
        if len(parados) > 8:
            avisos.append({"titulo": u.plural(len(parados) - 8, "cliente parado ficou", "clientes parados ficaram") + " para outro dia",
                           "detalhe": "O limite do dia é de 8 clientes parados. Os outros aparecem nos próximos dias."})

        # 8. fechar o dia
        bloco("b-fechar", "fechar_dia", "Fechar o dia", fim - 30,
              [item("fechar", "Fechar o dia", "Ver o que você resolveu hoje", "hoje", 15, {"tipo": "fechar"})], unico=True)

        for k in ("agenda", "email", "pedidos"):
            if getattr(self.con[k], "estado", "") == "desligado":
                avisos.append({"titulo": {"agenda": "Sem acesso à agenda", "email": "Sem acesso ao e-mail",
                                          "pedidos": "Sem acesso aos pedidos"}[k],
                               "detalhe": "A conexão está desligada. Veja a tela Conexões."})

        # e-mail que não saiu (o Gmail real envia depois da espera do Desfazer; a falha chega aqui)
        for f in self._falhas_de_envio():
            c = self.contato_por_email(f["para"])
            avisos.append({"titulo": "O e-mail para %s não saiu" % (c["nome"] if c else f["para"]),
                           "detalhe": "Tente de novo."})

        # o que ela já resolveu hoje e sairia da lista porque o próximo passo mudou (ver _feito_fica_no_dia)
        no_plano = {it["id"] for b in blocos for it in b["itens"]}
        for iid, g in sorted(self.reg.plano(hoje, "feitos", {}).items()):
            if iid not in no_plano and (iid in marcados or self._estado_derivado(g["item"], hoje, agora) == "feito"):
                b = next((b for b in blocos if b["id"] == g["bloco"]["id"]), None)
                if b is None:
                    b = dict(g["bloco"], itens=[])
                    blocos.append(b)
                b["itens"].append(self._item_que_voltou(g["item"]) if marcados.get(iid) == "pendente" else dict(g["item"]))

        # estados: o que o vendedor marcou, senão o que o registro já diz
        for b in blocos:
            for it in b["itens"]:
                it["estado"] = marcados.get(it["id"]) or self._estado_derivado(it, hoje, agora)
                it["vence_hoje"] = self._vence_hoje(it["acao"], hoje)
                if it["acao"]["tipo"] == "email":
                    it["contatado_hoje"] = self._contatado_hoje(it["acao"]["contato_id"])
                    cid, cv = it["acao"]["contato_id"], self.reg.um("conversas", it["acao"]["conversa_id"])
                    it["rascunho"] = self._so_rascunho(cv)
                    it["segue"] = self._passo_vencido(cid) if cid and it["estado"] == "feito" else ""  # e-mail respondido, retorno por fazer
                if it["acao"]["tipo"] == "contato":
                    it["como"] = self._como_foi(it["acao"]["contato_id"], b["id"], hoje) if it["estado"] in ("feito", "sem_resposta") else ""
                    if it["estado"] in ("feito", "sem_resposta") and it["acao"].get("negocio_id"):
                        it["motivo"] = self._cobrada_hoje(it["acao"], hoje) or it["motivo"]

        pri = self.sugestao("prioridades", "dia", int(hoje.replace("-", "")))
        return {"data": hoje, "agora": agora[11:16], "dia_rotulo": u.rotulo_dia(hoje), "jornada": J, "blocos": blocos,
                "estado": {"ref": self.reg.plano(hoje, "ref"), "pede": self.reg.plano(hoje, "pede", {}),
                           "mov": self.reg.plano(hoje, "mov", {}), "fechado": self.reg.plano(hoje, "fechado")},
                "avisos": avisos, "contatos": self._contatos_do_dia(blocos),
                "prioridades": ({"itens": pri["conteudo"]["itens"], "origem": pri["origem"], "hora": pri["hora"]} if pri else None)}

    def _cobrada_hoje(self, acao, hoje):
        """Revisor (22/12): depois do Mandei, a linha vai para Feito e o aviso some; a linha diz qual cobrança foi. Vazio se a
        proposta já saiu de Proposta enviada ou se o contato de hoje não foi cobrança. Igual na demonstração (cobradaHoje)."""
        n = self.reg.um("negocios", acao["negocio_id"])
        if not n or n["etapa"] not in ("Proposta enviada", "Oferta enviada") or not self._contatado_hoje(acao["contato_id"]):
            return ""
        feitas = self._cobrancas_da_proposta(acao["contato_id"], n["etapa_desde"], u.mais_dias(hoje, 1))[0]
        return "Cobrada hoje: cobrança %d de %d" % (feitas, LIMITE_COBRANCAS) if 0 < feitas <= LIMITE_COBRANCAS else ""

    def _vence_hoje(self, acao, hoje):
        """O que, se ficar, volta amanhã como atrasado: a tarefa de hoje e o cliente com retorno para hoje, mesmo quando ele está
        na lista pelo e-mail (revisor, 17/12). Igual na demonstração (venceHoje)."""
        if acao["tipo"] == "tarefa":
            a = self.reg.um("atividades", acao["atividade_id"])
            return bool(a) and a["vence"] == hoje
        c = self.reg.um("contatos", acao["contato_id"]) if acao["tipo"] in ("contato", "email") and acao["contato_id"] else None
        return bool(c) and not self.nao_chamar(c) and c["etapa"] != "Encerrado" and self.proximo_do_cliente(c)[1] == hoje

    def _item_que_voltou(self, it):
        """Revisor (16/12): o cliente devolvido à lista depois de ela escrever um passo novo ainda citava o retorno já feito.
        Igual na demonstração (itemQueVoltou)."""
        cid = it["acao"].get("contato_id")
        passo, data = self.proximo_do_cliente(self.reg.um("contatos", cid)) if it["acao"]["tipo"] == "contato" else ("", "")
        if not passo:
            return dict(it)
        return dict(it, motivo="Próximo passo" + (" para " + u.ddmm(data) if data else "") + ": " + passo, prioridade="hoje", selo="")

    def _contatos_do_dia(self, blocos):
        """Usuária de teste (15/12 e 16/12): o dia não contava quem ela contatou sem estar na lista, nem dizia quem ficou sem
        nada marcado. outros = contatados hoje que nenhum item do dia já conta; sem_passo = contatados hoje sem próximo passo com
        data, tarefa com data ou reunião marcada, com o passo que já estava anotado na base. Igual na demonstração (contatosDoDia)."""
        hoje, dia = self.hoje(), {}
        for a in self.reg.todos("atividades", "substr(quando,1,10)=?", (hoje,), "quando, id"):
            cid = self.reg.primeiro("atividade", a["id"], "contato")
            if cid and e_contato(a):
                dia.setdefault(cid, []).append(a)
        # já contado: o cliente da lista (também se ela o devolveu ou deixou para amanhã) e o item feito que é conversa com ele
        contados = {it["acao"].get("contato_id") for b in blocos for it in b["itens"]
                    if it["acao"]["tipo"] == "contato" or (it["estado"] == "feito" and it["acao"]["tipo"] in ("email", "pos", "cobranca", "pedir_nota"))}
        outros, sem_passo = [], []
        for cid in sorted(dia):
            c = self.reg.um("contatos", cid)
            nome = self.nome_cliente(c)
            if cid not in contados:
                outros.append({"id": cid, "nome": nome, "como": "tentou" if so_tentou(dia[cid]) else "contato"})
            # usuária de teste (17/12): passo escrito sem data não aparece em dia nenhum; a Casa Pimenta sumiu assim
            passo, data = self.proximo_do_cliente(c)
            if self.nao_chamar(c) or c["etapa"] == "Encerrado" or data or self.proxima_reuniao(cid) \
                    or any(a["tipo"] == "tarefa" and not a["feito"] and a["vence"] for a in self.atividades_de(cid)):
                continue
            s = self.passo_seguinte(c)
            sem_passo.append({"id": cid, "nome": nome, "passo": passo or (s["passo"] if s else ""), "data": s["data"] if s else "", "sem_data": bool(passo)})
        # a mesma usuária: o retorno de hoje do Empório Aurora não estava na lista (o cliente já aparece por outro motivo) e voltou
        # atrasado na manhã seguinte sem ninguém ter avisado. O fechamento diz quais são.
        na_lista = {i["acao"]["contato_id"] for b in blocos for i in b["itens"] if i["acao"]["tipo"] == "contato" or
                    (i["acao"]["tipo"] == "email" and (not i["rascunho"] or b["id"] == "b-atrasados"))}
        retornos = []
        for c in self.reg.todos("contatos", ordem="id"):
            passo, data = self.proximo_do_cliente(c)
            if data and data <= hoje and c["id"] not in na_lista and c["etapa"] != "Encerrado" and not self.nao_chamar(c) \
                    and not self.tarefa_igual(c["id"], passo, data):  # a tarefa igual já está na lista
                retornos.append({"id": c["id"], "nome": self.nome_cliente(c), "passo": passo or "Retorno de hoje", "vence_hoje": data == hoje})
        return {"outros": outros, "sem_passo": sem_passo, "retornos": retornos}

    def eventos_hoje_com(self, cid, hoje):
        return [e for e in self.eventos_do_dia(hoje) if cid in self.reg.associados("evento", e["id"], "contato")]

    def _nota_pedida_hoje(self, cid, hoje):
        return any(a["resultado"] == "pesquisa" and a["quando"][:10] == hoje for a in self.atividades_de(cid))

    def _como_foi(self, cid, bloco, hoje):
        """Revisor (15/12): Fechar o dia dizia "retorno feito" com o retorno ainda na ficha. "retorno" só quando ele saiu;
        quando o último contato de hoje ficou sem resposta, "tentou" (o retorno segue vencido) ou "remarcou". Igual na demonstração (comoFoi)."""
        ult = [a for a in self.atividades_de(cid) if e_contato(a) and a["quando"][:10] == hoje]
        data = self.proximo_do_cliente(self.reg.um("contatos", cid))[1]
        if so_tentou(ult):
            return "tentou" if data and data <= hoje else "remarcou"
        if data and data <= hoje:
            return "segue"  # revisor (15/12): falou, mas o retorno vencido continua (Mandei): volta amanhã
        return "retorno" if bloco in ("b-atrasados", "b-retorno-hoje") else "contato"

    def _itens_do_dia(self):
        """{id: (bloco sem os itens, item)} da lista de hoje."""
        return {it["id"]: ({k: v for k, v in b.items() if k != "itens"}, it) for b in self.plano_hoje()["blocos"] for it in b["itens"]}

    @contextmanager
    def _feito_fica_no_dia(self, retorno=None, sem=""):
        """Usuária de teste e revisor (15/12: "registrei a ligação e ela sumiu do meu dia"; "resolvi pela ficha e não conta"):
        o que estava na lista de hoje e foi feito por outra tela continua nela, como feito, em vez de sumir. Usar dentro do
        grupo do Desfazer. retorno = (cliente, motivo, data): o retorno que este contato cumpriu conta mesmo se a lista o
        mostrava dentro do e-mail do cliente. sem = item que não entra, porque a tarefa igual já conta. Igual na demonstração
        (feitoFicaNoDia)."""
        antes = self._itens_do_dia()
        yield
        hoje, agora = self.hoje(), self.agora()
        depois = self._itens_do_dia()
        if retorno and "c-%d" % retorno[0] not in antes:
            cid, motivo, data = retorno
            bloco = ("b-atrasados", "retorno_vencido", "Retornos atrasados") if data < hoje else ("b-retorno-hoje", "retorno_hoje", "Retornos de hoje")
            antes["c-%d" % cid] = ({"id": bloco[0], "tipo": "sugestao", "categoria": bloco[1], "titulo": bloco[2], "pede": u.minutos(self.jornada["inicio"]),
                                    "fim": None, "unico": False},
                                   {"id": "c-%d" % cid, "titulo": self.nome_cliente(self.reg.um("contatos", cid)), "motivo": motivo, "prioridade": "hoje",
                                    "duracao": 5, "acao": {"tipo": "contato", "contato_id": cid}, "selo": "", "mensagem": True, "estado": "pendente"})
        marcados = self.reg.plano(hoje, "estados", {})
        # a tarefa igual ao retorno cumprido por Respondeu já conta no cliente: um toque, um feito
        fora = {sem} | {"t-%d" % r["tarefa"] for r in self.reg.plano(hoje, "retornos_feitos", {}).values() if r["tarefa"]}
        novos = {iid: {"bloco": b, "item": it} for iid, (b, it) in antes.items()
                 if iid not in depois and iid not in fora and (iid[:2] != "c-" or marcados.get(iid) != "pendente") and "feito" in (marcados.get(iid), self._estado_derivado(it, hoje, agora))}
        if novos:
            self.reg.definir_plano(hoje, "feitos", dict(self.reg.plano(hoje, "feitos", {}), **novos))

    def _so_rascunho(self, cv):
        """Ninguém espera resposta nesta conversa: é o e-mail dela por mandar. Igual na demonstração (soRascunho)."""
        ms = self.reg.todos("mensagens", "conversa_id=?", (cv["id"],), "quando, id")
        return bool(cv["rascunho"]) and (not ms or bool(ms[-1]["minha"]))

    def _contatado_hoje(self, cid):
        return bool(cid) and self.ultimo_contato(cid)[:10] == self.hoje()

    def _estado_derivado(self, it, hoje, agora):
        a = it["acao"]
        t = a["tipo"]
        if t == "pedir_nota":
            return "feito" if self._nota_pedida_hoje(a["contato_id"], hoje) else "pendente"
        if t == "evento":
            ev = self.reg.um("eventos", a["evento_id"])
            return "feito" if ev and ev["fim"] <= agora else "pendente"
        if t == "pos":
            ev = self.reg.um("eventos", a["evento_id"])
            if ev and ev["registrado"]:
                return "feito"
            # 11/12 (vendedora e orquestrador às 07h20): a conversa registrada hoje fora da agenda já é o registro da
            # reunião. Entra no dia como feita, não como tarefa nova; a revisão das sugestões segue em Reuniões.
            tr_ = self.transcricao_de(ev["id"]) if ev and ev["local"] == FORA_DA_AGENDA else None
            return "feito" if tr_ and tr_["recebida_em"][:10] == hoje else "pendente"
        if t == "email":
            cv = self.reg.um("conversas", a["conversa_id"])
            return "feito" if cv and cv["estado"] != "precisa" else "pendente"
        if t == "tarefa":
            at = self.reg.um("atividades", a["atividade_id"])
            return "feito" if at and at["feito"] else "pendente"
        if t == "cobranca":
            k = self.reg.um("combinados", a["combinado_id"])
            return "feito" if k and (k["cumprido"] or k["cobrado_em"][:10] == hoje) else "pendente"
        if t == "problema":
            at = self.reg.um("atividades", a["atividade_id"])
            return "feito" if at and at["feito"] else "pendente"
        if t in ("decidir_proposta", "rever_proposta") or t == "contato" and a.get("negocio_id"):
            # tarefa 18 (usuária de teste, 18/12): encerrada, aceita ou recusada hoje, a proposta conta como feita no dia
            n = self.reg.um("negocios", a["negocio_id"])
            if n and n["etapa"] not in ("Proposta enviada", "Oferta enviada") and n["etapa_desde"] == hoje:
                return "feito"
            if t != "contato":
                return "pendente"
            # revisor (22/12): na linha só da proposta, feita é a cobrança de hoje; o pedido da nota não a fecha
            if a.get("so_proposta") and n and n["etapa"] in ("Proposta enviada", "Oferta enviada"):
                # revisor (23/12): o "Esperar mais" de hoje não é cobrança; feita é a linha com contato de cobrança hoje
                com_hoje = self._cobrancas_da_proposta(a["contato_id"], n["etapa_desde"], u.mais_dias(hoje, 1))[0]
                return "feito" if com_hoje > self._cobrancas_da_proposta(a["contato_id"], n["etapa_desde"], hoje)[0] else "pendente"
        if t == "contato":
            ult = self.ultimo_contato(a["contato_id"])
            return "feito" if ult and ult[:10] == hoje and not self._so_a_reuniao(a["contato_id"], hoje) else "pendente"
        return "pendente"

    def _so_a_reuniao(self, cid, hoje):
        """Usuária de teste (17/12): respondeu "Ainda não" em "A reunião resolveu isso?" e o retorno ficou riscado em Tarefas, com a
        ficha dizendo Hoje. Registrar a reunião, sozinho, não dá baixa no retorno que continua,
        nem o que se leva dela para a ficha (revisor, 17/12). Contato de verdade tem resultado, ou é e-mail, WhatsApp ou ligação. Igual
        na demonstração (soAReuniao)."""
        return bool(self._passo_vencido(cid)) and not any(e_contato(a) and a["quando"][:10] == hoje and (a["resultado"] or a["tipo"] in ("email", "whatsapp", "ligacao"))
                                                          for a in self.atividades_de(cid))

    def mudar_plano(self, corpo):
        hoje = self.hoje()
        plano = self.plano_hoje()
        itens = {it["id"]: it for b in plano["blocos"] for it in b["itens"]}
        rotulo = str(corpo.get("rotulo") or "Mudança no dia")[:80]
        if corpo.get("inicial"):  # primeiro encaixe do dia: guarda a hora, fora do Desfazer
            if self.reg.plano(hoje, "ref") is None:
                with self.reg.sem_diario():
                    self.reg.definir_plano(hoje, "ref", int(corpo.get("ref") or 0))
            return {"ok": True}
        avisos, cumprir = [], None
        self._anotavel = None
        # usuária de teste (21/12): copiou o número, ligou e tocou em Respondeu no cartão Agora; ficava Anotação, não Ligação
        canal = corpo.get("canal") or ""
        if canal not in ("", "ligacao"):
            raise Erro("Ação desconhecida.")
        with self.reg.grupo(rotulo), self._feito_fica_no_dia():
            ests = corpo.get("estados") or {}
            if ests:
                atual = self.reg.plano(hoje, "estados", {})
                for iid, est in ests.items():
                    if est not in ("pendente", "feito", "sem_resposta", "amanha") or iid not in itens:
                        raise Erro("Ação desconhecida.")
                    if est in ("feito", "sem_resposta") and itens[iid]["acao"]["tipo"] == "pedir_nota":
                        # revisor (13/12): pedir a nota só conta com o Mandei, também aqui no servidor
                        raise Erro("O pedido da nota só conta quando você toca em Mandei.")
                    if est in ("feito", "sem_resposta") and itens[iid]["acao"]["tipo"] == "rever_proposta" or \
                            est == "sem_resposta" and itens[iid]["acao"]["tipo"] == "decidir_proposta":
                        # tarefa 18, etapa 3: a vencida não é cobrada; depois de 3, ela decide, não cobra de novo
                        raise Erro("Esta proposta não é para cobrar: reveja ou decida antes.")
                    atual[iid] = est
                    if itens[iid]["acao"]["tipo"] == "contato" and est == "pendente" and self._voltar_contato(itens[iid]["acao"]["contato_id"]):
                        del atual[iid]
                    extra = self._efeito_do_estado(itens[iid], est, canal) or ""
                    a = itens[iid]["acao"]
                    if a["tipo"] == "problema" and est == "feito" and a["contato_id"]:
                        falta = self.falta_fechar(a["contato_id"])  # a mesma pergunta da ficha, também em Tarefas
                        cumprir = dict(falta, cliente=self.nome_cliente(self.reg.um("contatos", a["contato_id"]))) if falta else None
                    if a["tipo"] == "tarefa" and est == "feito":
                        cumprir = self._passo_da_tarefa(a["atividade_id"]) or cumprir
                    if extra and extra not in avisos:  # sobra da tarefa 11 (13/12): vários problemas do mesmo cliente, um lembrete só
                        avisos.append(extra)
                        rotulo += extra
                self.reg.definir_plano(hoje, "estados", atual)
            for chave in ("pede", "mov"):
                if corpo.get(chave):
                    atual = self.reg.plano(hoje, chave, {})
                    for bid, v in corpo[chave].items():
                        atual[str(bid)] = int(v)
                    self.reg.definir_plano(hoje, chave, atual)
            if "ref" in corpo:
                self.reg.definir_plano(hoje, "ref", int(corpo["ref"]) if corpo["ref"] is not None else None)
            if "fechado" in corpo:
                self.reg.definir_plano(hoje, "fechado", corpo["fechado"])
        r = {"ok": True, "mensagem": rotulo, "desfazer": True}
        # usuária de teste (21/12): o Respondeu de Tarefas não pedia o que conversaram; a tela oferece anotar, sem toque a mais
        if self._anotavel and len(ests) == 1:
            r["anotar"] = self._anotavel
        return dict(r, cumprir=cumprir) if cumprir else r

    def anotar_conversa(self, aid, corpo):
        """O que conversaram, depois do Respondeu de Tarefas: entra no mesmo registro, na ficha. Só o registro de hoje marcado
        em Tarefas; dado sensível sai do texto. Com Desfazer. Igual na demonstração (anotarConversa)."""
        a = self.reg.um("atividades", aid)
        if not a or a["resultado"] != "respondeu" or not a["corpo"].startswith("Marcado em Tarefas") or a["quando"][:10] != self.hoje():
            raise Erro("Esse registro não pode mais ser anotado. Use Registrar contato na ficha.", 409)
        texto, pessoal = sensivel.limpar_texto(u.limpo(corpo.get("texto"), 1000, True, "texto"))
        if not texto.strip():
            raise Erro("Preencha o texto.")
        with self.reg.grupo("Conversa anotada"):
            self.reg.atualizar("atividades", aid, {"corpo": texto + "\n\n" + a["corpo"]})
        r = {"ok": True, "mensagem": "Conversa anotada na ficha" + (AVISO_PESSOAL if pessoal else ""), "desfazer": True}
        marcar = self._retorno_anotado(self.reg.primeiro("atividade", aid, "contato"), texto)
        return dict(r, marcar=marcar) if marcar else r

    def _retorno_anotado(self, cid, texto):
        """Usuária de teste (22/12): anotou "ligar na sexta" e o aviso não oferecia marcar essa data. A primeira frase com data
        depois de hoje vira a oferta de próximo passo; a frase com a parte pessoal tirada não entra. O painel só oferece: quem
        marca é ela, com um toque. Igual na demonstração (retornoAnotado)."""
        c = self.reg.um("contatos", cid) if cid else None
        if not c or self.nao_chamar(c):
            return None
        hoje = self.hoje()
        for frase in promessas.RE_SEPARA.split(texto):
            frase = frase.strip()
            n = u.sem_acento(frase).lower()
            # revisor (23/12): "no domingo passado" é o que já aconteceu
            if not frase or sensivel.MARCA in frase or "passad" in n:
                continue
            d = promessas.prazo_dito(n, hoje)
            # revisor (23/12): "comprou dia 01/12" virava retorno no ano seguinte; só até 60 dias à frente
            if d and hoje < d <= u.mais_dias(hoje, DIAS_RETORNO_ANOTADO):
                # revisor (23/12): o Marcar trocava o próximo passo que já existia sem dizer; a oferta diz qual sai
                return {"contato_id": cid, "passo": frase[:140], "data": d, "troca": self.proximo_do_cliente(c)[0],
                        "data_rotulo": "%s, %s" % (DIAS_LONGOS[date.fromisoformat(d).weekday()], u.ddmm(d))}
        return None

    def _volta_parado(self, cid):
        """usuária de teste (28/12): pela ficha, o "Sem resposta" do cliente parado não dizia quando ele volta para Tarefas. Mesma
        regra da lista de parados (sem retorno marcado, último pedido antigo): volta depois do intervalo entre contatos."""
        c, hoje = self.reg.um("contatos", cid), self.hoje()
        p, retorno = self.ultimo_pedido(cid), self.proximo_do_cliente(c)[1]  # revisor (28/12): o retorno da base também conta
        if (retorno and retorno >= hoje) or not p or pedido_recente(p["data"], hoje, self.regras["dias_parado"]):
            return ""
        return FRASE_PARADO_VOLTA % u.ddmm(u.mais_dias(hoje, self.regras["intervalo_contatos"]))

    def _quando_tentar_de_novo(self, it):
        """usuária de teste (26/12): "sem resposta" não dizia quando tentar de novo. Cliente parado volta depois do intervalo entre
        contatos (a mesma regra da lista); o resto (retorno, resposta, problema) segue em Tarefas amanhã. Igual na demonstração."""
        if it["motivo"].startswith("Sem pedido há"):
            return FRASE_PARADO_VOLTA % u.ddmm(u.mais_dias(self.hoje(), self.regras["intervalo_contatos"]))
        return ". Fica em Tarefas amanhã, para tentar de novo"

    def _efeito_do_estado(self, it, est, canal=""):
        """Resultado dado no Hoje vira registro: contato vira atividade (ligação, se ela tocou em Ligar ou copiou o número), tarefa
        vira feita."""
        a = it["acao"]
        if a["tipo"] == "contato" and est in ("feito", "sem_resposta"):
            aid = self.nova_atividade(canal or "anotacao", "Respondeu" if est == "feito" else "Sem resposta",
                                      "Marcado em Tarefas: " + it["motivo"], a["contato_id"], a.get("negocio_id"),
                                      resultado="respondeu" if est == "feito" else "sem_resposta")
            if est == "feito":
                self._anotavel = aid
            return self._cumprir_retorno(a["contato_id"]) if est == "feito" else self._quando_tentar_de_novo(it)
        if a["tipo"] == "decidir_proposta" and est == "feito":  # tarefa 18, etapa 3: "Esperar mais" volta a lembrar em 7 dias
            self.nova_atividade("anotacao", ESPERAR_PROPOSTA, "Marcado em Tarefas: " + it["motivo"], a["contato_id"], a.get("negocio_id"),
                                resultado="anotado")
            return ". A proposta volta a aparecer em %d dias" % self.regras["dias_proposta_aberta"]
        if a["tipo"] == "contato" and est == "pendente" and self._contatado_hoje(a["contato_id"]):
            # usuária de teste (16/12): "Voltou para a lista me fez acreditar que estava tudo desfeito"
            return ". O contato de hoje continua na ficha: se foi engano, tire na linha do tempo"
        if a["tipo"] == "tarefa":
            self.reg.atualizar("atividades", a["atividade_id"], {"feito": 1 if est == "feito" else 0})
            self.tarefa_mudou(a["atividade_id"], est == "feito")
        if a["tipo"] == "cobranca":
            self.reg.atualizar("combinados", a["combinado_id"], {"cobrado_em": self.agora() if est == "feito" else ""})
        if a["tipo"] == "problema":  # revisor (12/12, 05h59): Resolvido no dia vale como o Resolvido da ficha, com Desfazer
            self.reg.atualizar("atividades", a["atividade_id"], {"feito": 1 if est == "feito" else 0})
            at = self.reg.um("atividades", a["atividade_id"])
            if at and at["resultado"] == "detrator":
                self._ligacao_da_nota(at, a["contato_id"], it["motivo"], est == "feito")
            return self.ainda_aberto(a["atividade_id"]) if est == "feito" else ""  # revisor (12/12, 10h42): o mesmo lembrete da ficha
        return ""

    def _cumprir_retorno(self, cid):
        """Revisor (15/12): Respondeu marcado em Tarefas cumpre o retorno vencido (e a tarefa ou combinado igual), como
        Registrar contato na ficha; antes o cliente voltava atrasado no dia seguinte. Guarda o que saiu, para voltar à lista."""
        c = self.reg.um("contatos", cid)
        passo, data = self.proximo_do_cliente(c)
        if not data or data > self.hoje():
            return ""
        igual = self.tarefa_igual(cid, passo, data)
        self._guardar_retorno(c, data, igual)
        self.mudar_proximo_do_cliente(cid, "", "")
        if igual:
            self.reg.atualizar("atividades", igual["id"], {"feito": 1})
            self.tarefa_mudou(igual["id"], True)
        # usuária de teste (24/12, nota 3): o retorno saía calado e, ao anotar "ligar na sexta", ela não sabia por que o botão dizia Marcar
        return ". Retorno de %s cumprido: %s. Sem próximo passo marcado" % (u.ddmm(data), re.sub(r"[.\s]+$", "", passo or "sem descrição"))

    def _guardar_retorno(self, c, data, igual):
        saiu = self.reg.plano(self.hoje(), "retornos_feitos", {})
        saiu[str(c["id"])] = {"vence": data, "tarefa": igual["id"] if igual else None,
                              "era": {k: c[k] for k in PASSO}}
        self.reg.definir_plano(self.hoje(), "retornos_feitos", saiu)

    def _voltar_contato(self, cid):
        """Voltou o cliente para a lista: sai a anotação do toque de hoje e volta o que o Respondeu tirou, inteiro (a data em
        que foi marcado também, senão o placar perdia o retorno). Se ela já escreveu um próximo passo novo, ele fica.
        Devolve se a lista já mostra o cliente sozinha, sem a marca de pendente."""
        hoje = self.hoje()
        for a in self.atividades_de(cid):
            if (a["tipo"] == "anotacao" or a["tipo"] == "ligacao" and a["titulo"] in ("Respondeu", "Sem resposta")) \
                    and a["corpo"].startswith("Marcado em Tarefas") and a["quando"][:10] == hoje:
                self.reg.apagar("atividades", a["id"])
        saiu = self.reg.plano(hoje, "retornos_feitos", {})
        volta = saiu.pop(str(cid), None)
        c = self.reg.um("contatos", cid)
        if not volta or c["proximo_passo"] or c["proximo_data"]:
            return False
        self.reg.definir_plano(hoje, "retornos_feitos", saiu)
        for r in self.reg.todos("retornos", "contato_id=? AND vence=? AND substr(fechado_em,1,10)=?", (cid, volta["vence"], hoje)):
            self.reg.apagar("retornos", r["id"])
        self.reg.atualizar("contatos", cid, volta["era"])
        # com o retorno de volta, a lista já mostra o cliente; a cópia do feito sairia de novo, em dobro com a linha do e-mail
        feitos = self.reg.plano(hoje, "feitos", {})
        if feitos.pop("c-%d" % cid, None):
            self.reg.definir_plano(hoje, "feitos", feitos)
        if volta["tarefa"]:
            self.reg.atualizar("atividades", volta["tarefa"], {"feito": 0})
            self.tarefa_mudou(volta["tarefa"], False)
        return not self._contatado_hoje(cid)

    def _contato_novo(self, cid):
        """Contato de verdade depois de uma marca na lista (voltou, sem resposta, amanhã): a marca sai, senão vencia o contato."""
        marcados = self.reg.plano(self.hoje(), "estados", {})
        if marcados.get("c-%d" % cid, "feito") != "feito":
            del marcados["c-%d" % cid]
            self.reg.definir_plano(self.hoje(), "estados", marcados)

    def _ligacao_da_nota(self, at, cid, motivo, feita):
        """Sobra da tarefa 11 (13/12): marcar no dia que ligou para quem deu nota baixa registra a ligação com a data de
        hoje; voltar o item para a lista tira essa ligação (revisor, 13/12: não fica ligação que não aconteceu, nem duas).
        Igual na demonstração (ligacaoDaNota)."""
        titulo = "Ligação sobre a " + at["titulo"].lower()
        hoje = self.hoje()
        ja = [x for x in self.atividades_de(cid) if x["tipo"] == "ligacao" and x["titulo"] == titulo
              and x["corpo"].startswith("Marcado em Tarefas") and x["quando"][:10] == hoje]
        if feita and not ja:
            self.nova_atividade("ligacao", titulo, "Marcado em Tarefas: " + motivo, cid, self.reg.primeiro("atividade", at["id"], "negocio"))
        if not feita:
            for x in ja:
                self.reg.apagar("atividades", x["id"])

    # ================================================================ contadores da navegação
    def contadores(self):
        plano = self.plano_hoje()
        # Tarefas: a mesma conta do cartão do Início e da tela Tarefas. Pendentes de hoje (urgentes, para hoje e
        # se der tempo), sem os compromissos fixos e sem o Fechar o dia.
        pend = sum(1 for b in plano["blocos"] if b["tipo"] == "sugestao" for it in b["itens"]
                   if it["estado"] == "pendente" and it["acao"]["tipo"] != "fechar")
        caixa = len(self.reg.todos("conversas", "estado='precisa'"))
        hoje = self.hoje()
        # 11/12 11h (vendedora, 10h21: "3 na tela, 2 no Início, nada no menu"): o número da Agenda é um só, as reuniões
        # em Para registrar (a mesma regra da lista de Reuniões), igual no menu, no Início e na tela da Agenda
        registrar = sum(1 for ev in self.reg.todos("eventos", "registrado=0")
                        if self._e_reuniao(ev) and self.ja_aconteceu(ev) and u.dias_entre(ev["inicio"], hoje) <= 7)
        atrasados = 0
        for c in self.reg.todos("contatos"):
            if self.nao_chamar(c) or c["etapa"] == "Encerrado":
                continue
            data = self.proximo_do_cliente(c)[1]
            atrasados += bool(data and data < hoje)
        parados = sum(1 for n in self.reg.todos("negocios", "etapa NOT IN ('Ativo','Comprou','Encerrado')")
                      if u.dias_entre(n["etapa_desde"], hoje) >= self.regras["dias_sem_movimento"])
        return {"hoje": pend, "caixa": caixa, "agenda": registrar, "clientes": atrasados, "funil": parados}

    def inicio(self):
        return {"empresa": self.empresa, "vendedor": self.vendedor, "data": self.hoje(), "agora": self.agora()[11:16],
                "dia_rotulo": u.rotulo_dia(self.hoje()), "demo": self.demo, "relogio_simulado": self.relogio_simulado,
                "desloc": self.desloc_dias,
                "simulado": any(getattr(c, "estado", "") == "simulado" for c in self.con.values()),
                "prefs": {"dicas": self.reg.pref("dicas", 0), "tema": self.reg.pref("tema", "auto")},
                "contadores": self.contadores()}

    def preferencias(self, corpo):
        if "dicas" in corpo:
            self.reg.definir_pref("dicas", max(0, min(3, int(corpo["dicas"]))))
        if "tema" in corpo:
            if corpo["tema"] not in ("auto", "claro", "escuro"):
                raise Erro("Tema inválido.")
            self.reg.definir_pref("tema", corpo["tema"])
        return {"ok": True}

    @property
    def jornada(self):
        """Tarefa 10, etapa 5: o horário que a vendedora configurou em Bem-estar; sem configuração, o dos dados fictícios."""
        return self.reg.pref("jornada", None) or self.jornada_padrao

    # ================================================================ Bem-estar (só da vendedora)
    # Guarda só três preferências: se a dica do dia está ligada, a data da última conversa marcada e o horário de trabalho.
    # Nada de humor, sono, sintoma ou pergunta sobre como ela se sente.
    def bem_estar(self):
        hoje = self.hoje()
        ligada = bool(self.reg.pref("dica_dia", True))
        n = (date.fromisoformat(hoje) - date(1970, 1, 1)).days
        ultima = self.reg.pref("conversa_em", "")
        dias = u.dias_entre(ultima, hoje) if ultima else None
        lembrar = dias is None or dias >= DIAS_CONVERSA
        return {"jornada": self.jornada, "horario_configurado": bool(self.reg.pref("jornada", None)),
                "limite_atraso_h": esp_.LIMITE_ATRASO_H, "dia": self._dia_cabe(),
                "dica": {"ligada": ligada, "texto": DICAS_DIA[n % len(DICAS_DIA)] if ligada else ""},
                "conversa": {"lembrar": lembrar, "faltam": 0 if lembrar else DIAS_CONVERSA - dias}}

    def _dia_cabe(self):
        """O que falta fazer cabe do horário de agora até o fim do dia? Fora o almoço e os compromissos fixos.
        Se não cabe, sugere adiar primeiro o "se der tempo", depois o "hoje"; urgente nunca."""
        p = self.plano_hoje()
        J = self.jornada
        ini, fim = u.minutos(J["inicio"]), u.minutos(J["fim"])
        comeco = max(u.minutos(p["agora"]), ini)
        ocupado = []
        if J.get("almoco"):
            ocupado.append([u.minutos(J["almoco"]["inicio"]), u.minutos(J["almoco"]["fim"])])
        pend = []
        for b in p["blocos"]:
            for it in b["itens"]:
                if b["tipo"] == "fixo":
                    if it["estado"] == "pendente" and b["fim"] is not None:
                        ocupado.append([b["pede"], b["fim"]])
                elif it["estado"] == "pendente" and it["acao"]["tipo"] != "fechar":
                    pend.append(it)
        livre, cursor = 0, comeco
        for a, z in sorted([max(a, comeco), min(z, fim)] for a, z in ocupado):
            if z <= a:
                continue
            if a > cursor:
                livre += a - cursor
            cursor = max(cursor, z)
        livre += max(0, fim - cursor)
        precisa = sum(it["duracao"] for it in pend)
        adiar, sobra = [], precisa - livre
        ordem = {"se_der_tempo": 0, "hoje": 1}
        for _, _, it in sorted((ordem[it["prioridade"]], i, it) for i, it in enumerate(pend) if it["prioridade"] in ordem):
            if sobra <= 0:
                break
            adiar.append({"id": it["id"], "titulo": it["titulo"]})
            sobra -= it["duracao"]
        return {"cabe": precisa <= livre, "precisa": precisa, "livre": livre, "itens": len(pend),
                "urgentes": sum(1 for it in pend if it["prioridade"] == "urgente"), "adiar": adiar}

    def mudar_bem_estar(self, corpo):
        if set(corpo) - {"dica", "conversa", "jornada"} or not corpo:
            raise Erro("Pedido inválido.")
        if "jornada" in corpo:
            try:
                j = esp_.validar_jornada(corpo["jornada"])
            except ValueError as e:
                raise Erro(str(e))
            self.reg.definir_pref("jornada", j)
            return {"ok": True, "mensagem": "Horário salvo: das %s às %s" % (j["inicio"], j["fim"])}
        if "dica" in corpo:
            self.reg.definir_pref("dica_dia", bool(corpo["dica"]))
        if "conversa" in corpo:
            if corpo["conversa"] != "feito":
                raise Erro("Pedido inválido.")
            self.reg.definir_pref("conversa_em", self.hoje())
        return {"ok": True, "mensagem": ("Dica do dia ligada" if corpo.get("dica") else "Dica do dia desligada") if "dica" in corpo
                else "Combinado. Lembro de novo em %d dias." % DIAS_CONVERSA}

    # ================================================================ Caixa de entrada
    def _resumo_conversa(self, cv):
        hoje = self.hoje()
        cid = self.reg.primeiro("conversa", cv["id"], "contato")
        cli = self.resumo_cliente(cid)
        msgs = self.reg.todos("mensagens", "conversa_id=?", (cv["id"],), "quando, id")
        ult = msgs[-1] if msgs else None
        trecho = (ult["corpo"] if ult else "").replace("\n", " ")
        so_rascunho = self._so_rascunho(cv)
        if so_rascunho:  # usuária de teste (18/12): a linha mostrava a mensagem antiga, não o e-mail que falta mandar (o selo diz Rascunho)
            ult, trecho = None, cv["rascunho"].replace("\n", " ")
        r = {"id": cv["id"], "assunto": cv["assunto"], "de": cli["nome"] if cli else (cv["outro_nome"] or cv["outro_email"]),
             "cliente": cli, "trecho": (("Você: " if ult and ult["minha"] else "") + trecho)[:110],
             "quando": cv["ultima_em"], "quando_rotulo": u.rotulo_quando(cv["ultima_em"], hoje),
             "rascunho": bool(cv["rascunho"]), "estado": cv["estado"]}
        if so_rascunho and cv["rascunho_dia"]:  # o dia do rascunho, não o da mensagem antiga (revisor, 18/12)
            r["quando_rotulo"] = "Hoje" if cv["rascunho_dia"] == hoje else u.rotulo_quando(cv["rascunho_dia"], hoje)
        if cv["estado"] == "precisa":  # tarefa 10: quanto tempo espera, só em horas de expediente
            desde, seguidas = esp_.da_conversa(msgs)  # sem mensagem do cliente (só rascunho meu): sem espera
            r["espera"] = esp_.espera(desde, self.agora(), self.jornada) if seguidas else None
            # tarefa 14: o que a tela mostra é o tempo de relógio desde a mensagem sem resposta ("Espera há 2 dias")
            r["espera_real"] = esp_.espera_real(desde, self.agora()) if seguidas else None
            r["seguidas"] = seguidas
            if seguidas and self.reg.pref("jornada", None):  # tarefa 10, etapas 6 e 8: só com o horário confirmado por ela
                r["espera_horario"] = esp_.com_horario(r["espera_real"]["rotulo"], r["espera"]["minutos"])
                r["atrasada"] = esp_.atrasada(desde, self.agora(), self.jornada)
        return r

    def caixa(self):
        grupos = []
        for chave, titulo in GRUPOS_CAIXA:
            cvs = self.reg.todos("conversas", "estado=?", (chave,), "ultima_em DESC, id")
            lista = [self._resumo_conversa(c) for c in cvs]
            if chave == "precisa":  # quem espera há mais tempo vem primeiro (a mensagem sem resposta mais antiga)
                lista.sort(key=lambda x: (x["espera"] is None, (x["espera"] or {"desde": ""})["desde"], x["id"]))
            grupos.append({"chave": chave, "titulo": titulo, "conversas": lista})
        return {"grupos": grupos}

    def conversa(self, cid_):
        cv = self.reg.um("conversas", cid_)
        if not cv:
            raise Erro("Conversa não encontrada.", 404)
        hoje = self.hoje()
        r = self._resumo_conversa(cv)
        msgs = self.reg.todos("mensagens", "conversa_id=?", (cv["id"],), "quando, id")
        r["mensagens"] = [{"id": m["id"], "minha": bool(m["minha"]), "nome": "Você" if m["minha"] else (m["nome"] or m["de"]),
                           "quando_rotulo": u.rotulo_quando(m["quando"], hoje) if m["quando"] else "Agora", "corpo": m["corpo"],
                           "parte_pessoal": not m["minha"] and (sensivel.MARCA in (m["corpo"] or "") or sensivel.MARCA_DOCUMENTO in (m["corpo"] or ""))}
                          for m in msgs]
        r["para"] = cv["outro_email"]
        s = self.sugestao("resposta_email", "conversa", cv["id"])
        r["sugestao"] = s if s and s["estado"] == "nova" and cv["estado"] == "precisa" else None
        r["rascunho_texto"] = cv["rascunho"]
        r["rascunho_reuniao"] = reuniao_do_rascunho(cv, hoje)
        r["rascunho_origem"] = "proposta" if cv["origem"] == "proposta" else ("reuniao" if cv["rascunho"] else "")
        r["rascunho_anterior"] = cv["rascunho_anterior"] if cv["origem"] == "proposta" and cv["rascunho"] else ""
        # as frases dela saem da tela quando já estão de volta no texto
        mao = cv["rascunho_mao"] if r["rascunho_anterior"] else ""
        r["rascunho_mao"] = "\n".join(x for x in mao.split("\n") if x and x not in cv["rascunho"])  # uma por uma (revisor, 19/12)
        r["nao_chamar"] = bool(self._sem_resposta_possivel(cv, msgs))
        r["falou_hoje"] = self._falou_depois_do_email(cv, msgs)
        # tarefa 18 (decisão do Vini, 18/12 às 14h29): o cliente pediu orçamento na última mensagem dele; a tela oferece
        # Montar proposta ao lado do Enviar. Igual na demonstração (PEDE_ORCAMENTO)
        deles = [m for m in msgs if not m["minha"]]
        # revisor (19/12): o rascunho da proposta mudou depois de vir para a Caixa; o texto daqui é o antigo
        dono = self.reg.primeiro("conversa", cv["id"], "contato")
        rasc = self.reg.pref("proposta:%d" % dono) if dono and cv["origem"] == "proposta" and cv["rascunho"] else None
        r["proposta_mudou"] = bool(rasc and rasc.get("mudou_depois"))
        r["pede_orcamento"] = bool(deles) and cv["estado"] == "precisa" and cv["origem"] != "proposta" and not r["nao_chamar"] and pediu_orcamento(deles[-1])
        return r

    def _falou_depois_do_email(self, cv, msgs):
        """Usuária de teste (16/12): a resposta pronta não sabia da ligação registrada no mesmo dia. Diz o contato de hoje feito
        depois do e-mail que espera, para ela conferir o texto. Igual na demonstração (falouDepoisDoEmail)."""
        cid = self.reg.primeiro("conversa", cv["id"], "contato")
        if cv["estado"] != "precisa" or not cid or not msgs:
            return ""
        feitos = [a for a in self.atividades_de(cid) if e_contato(a) and a["resultado"] != "sem_resposta" and a["quando"][:10] == self.hoje()
                  and a["quando"] >= msgs[-1]["quando"]]
        return "%s, às %s" % (NOME_TIPO[feitos[-1]["tipo"]].lower(), feitos[-1]["quando"][11:16]) if feitos else ""

    def _sem_resposta_possivel(self, cv, msgs):
        """Quem pediu para não ser chamado só recebe resposta ao que escreveu: começar a conversa ou insistir, não. Vale para o
        cliente ligado e para o dono do endereço, que pode ser outro (revisor, 15/12); propaganda automática não é ele
        escrevendo. A resposta vai para o endereço da conversa: se a última mensagem é de outra pessoa (em cópia), ele não
        escreveu. Devolve o cliente que trava, ou None. Igual na demonstração (semRespostaPossivel)."""
        if cv["categoria"] == "principal" and msgs and not msgs[-1]["minha"] and u.endereco(msgs[-1]["de"]) == u.endereco(cv["outro_email"]):
            return None
        cli = self.reg.primeiro("conversa", cv["id"], "contato")
        donos = (self.reg.um("contatos", cli) if cli else None, self.contato_por_email(cv["outro_email"]))
        return next((c for c in donos if c and self.nao_chamar(c)), None)

    def enviar_resposta(self, cid_, corpo):
        cv = self.reg.um("conversas", cid_)
        if not cv:
            raise Erro("Conversa não encontrada.", 404)
        texto = u.limpo(corpo.get("corpo"), 5000, True, "texto do e-mail")
        guardado, pessoal = sensivel.limpar_texto(texto)  # tarefa 19, etapa 4: o e-mail sai inteiro; a cópia guardada, não
        cli = self.reg.primeiro("conversa", cv["id"], "contato")
        trava = self._sem_resposta_possivel(cv, self.reg.todos("mensagens", "conversa_id=?", (cv["id"],), "quando, id"))
        if trava:
            self.exigir_pode_chamar(trava)
        if not u.endereco(cv["outro_email"]):
            raise Erro("Esta conversa está sem endereço de e-mail.")
        self._exigir_email_novo([cv], guardado, texto)
        with self.reg.grupo("E-mail enviado"):
            env = self.con["email"].enviar(cv["gmail_thread_id"], cv["outro_email"], "Re: " + cv["assunto"], texto, self.agora())
            self.reg.compensar("email", "desfazer_envio", {"mensagem_id": env["id"]})
            mid = self.reg.inserir("mensagens", {"conversa_id": cv["id"], "externo_id": env["id"], "de": self.eu, "nome": self.vendedor,
                                                 "quando": self.agora(), "corpo": guardado, "minha": 1})
            self._guardar_marca(mid, cv["id"], texto)
            self.reg.atualizar("conversas", cv["id"], {"estado": "aguardando", "ultima_em": self.agora(), "rascunho": "",
                                                        "gmail_thread_id": cv["gmail_thread_id"] or env["thread_id"]})
            self.nova_atividade("email", "E-mail: " + cv["assunto"], guardado, cli, origem="gmail", gmail_thread_id=env["thread_id"])
            s = self.reg.achar("sugestoes", chave="resposta_email:conversa:%d" % cv["id"])
            if s:
                self.reg.atualizar("sugestoes", s["id"], {"estado": "confirmada"})
            troca = ""
            if cv["origem"] == "proposta" and cli:
                troca = self._proposta_substituida(cli)
                self._proposta_enviada(cli, cv["proposta_centavos"], cv["id"])
        r = {"ok": True, "mensagem": ("E-mail enviado (simulação)" if self.con["email"].estado == "simulado" else "E-mail enviado")
             + (". A proposta nova ficou no lugar da que estava em aberto: " + troca if troca else "") + (AVISO_EMAIL if pessoal else ""), "desfazer": True}
        # usuária de teste (18/12): mandar a proposta não resolve o atraso; a pergunta do próximo passo não cabe aqui
        passo = self._passo_vencido(cli) if cli and cv["origem"] != "proposta" else ""
        return dict(r, cumprir={"passo": True, "texto": passo}) if passo else r

    def _proposta_enviada(self, cid, centavos, conversa_id=None):
        """Tarefa 18, etapa 2: a proposta saiu, o painel sabe. O negócio aberto do cliente (ou um novo) vai para
        Proposta enviada (Oferta enviada no roteiro do consumidor) com o valor da proposta. Dentro do passo do envio:
        o Desfazer do e-mail desfaz isto junto."""
        c = self.reg.um("contatos", cid)
        funil = c["roteiro"] if c["roteiro"] in self.funis else "lojistas"
        etapa = "Oferta enviada" if funil == "consumidor" else "Proposta enviada"
        valor = centavos / 100  # o total do e-mail que saiu, não o do rascunho de agora (revisor, 18/12)
        n = self._negocio_da_nova_proposta(cid)
        trocou = bool(n) and n["etapa"] in ("Proposta enviada", "Oferta enviada")
        if n:
            self.reg.atualizar("negocios", n["id"], {"valor": valor, "etapa": etapa, "etapa_desde": self.hoje()})
            nid = n["id"]
        else:
            nid = self.reg.inserir("negocios", {"titulo": "Proposta de " + u.ddmm(self.hoje()), "valor": valor, "funil": funil, "etapa": etapa,
                                                "etapa_desde": self.hoje(), "criado_em": self.hoje(), "hubspot_id": ""})
            self.reg.associar("contato", cid, "negocio", nid)
        # revisor (24/12): o e-mail da proposta fica ligado ao negócio, para a tela Propostas saber qual negócio foi enviado
        self.reg.associar("conversa", conversa_id, "negocio", nid)
        # revisor (19/12): o e-mail em que o cliente pediu orçamento fica respondido pela proposta e sai de Responder
        for i in self.reg.associados("contato", cid, "conversa"):
            cv = self.reg.um("conversas", i)
            if cv and cv["estado"] == "precisa" and cv["origem"] != "proposta":
                deles = [m for m in self.reg.todos("mensagens", "conversa_id=?", (cv["id"],), "quando, id") if not m["minha"]]
                if deles and pediu_orcamento(deles[-1]):
                    self.reg.atualizar("conversas", cv["id"], {"estado": "aguardando"})
        # sobra de 18/12 (usuária de teste): com a proposta aberta, a ficha dizia Parado e "Nenhum próximo passo". O cliente vai
        # para a etapa da proposta. O passo vazio fica vazio: a cobrança da proposta já vem sozinha em Tarefas aos 7 dias
        # revisor (19/12): só quem ainda não comprava muda; Ativo, Comprou, Em retomada e Em reativação ficam como estão
        if c["etapa"] in ETAPAS_ANTES_DA_PROPOSTA:
            self.reg.atualizar("contatos", cid, {"etapa": etapa})
        # descoberta de 16/12 (revisor, 18/12): enviada, o "Enviar a proposta" some e o próximo contato fica marcado
        passo = self.proximo_do_cliente(c)[0] or ""
        # usuária de teste (19/12): "Mandar a tabela nova" da Rita também se cumpre com a proposta
        # usuária de teste (24/12): a proposta nova ficou no lugar da antiga e a ficha seguia com "Cobrar resposta da proposta"
        if re.match(r"\s*(enviar|mandar)\b.*\b(proposta|tabela|or[cç]amento)", passo, re.I) or (trocou and passo_da_cobranca(passo)):
            self.mudar_proximo_do_cliente(cid, "Acompanhar a proposta de " + u.ddmm(self.hoje()), u.mais_dias(self.hoje(), self.regras["dias_proposta_aberta"]))

    def _negocio_da_nova_proposta(self, cid):
        """O negócio aberto mais novo do cliente, que a próxima proposta enviada atualiza (None: ela cria um negócio). Igual na
        demonstração (negocioDaNovaProposta)."""
        abertos = [n for n in (self.reg.um("negocios", i) for i in self.reg.associados("contato", cid, "negocio"))
                   if n and n["etapa"] not in ("Encerrado", "Ativo", "Comprou")]
        return max(abertos, key=lambda x: (x["etapa_desde"], x["id"])) if abertos else None

    def _proposta_substituida(self, cid):
        """Usuária de teste (24/12): a proposta nova que sai para um cliente com outra em aberto fica no lugar dela, e a antiga
        sumia de Propostas sem aviso. Diz qual sai do lugar, pelo nome do negócio, como no Funil: "Embalagens para delivery, de
        R$ 3.120,00" (vazio se nenhuma). A data não serve: a reaberta tem a data de hoje. Igual na demonstração
        (propostaSubstituida)."""
        n = self._negocio_da_nova_proposta(cid)
        if not n or n["etapa"] not in ("Proposta enviada", "Oferta enviada"):
            return ""
        return "%s, de %s" % (n["titulo"], u.dinheiro(n["valor"]))

    def _cobrar_proposta_em(self, cid, n, dia):
        """Se a proposta do negócio `n` entra em Tarefas no `dia`: aos 7 dias da proposta ou da última cobrança, ou uma vez
        até 2 dias antes de vencer. Devolve (validade, dias até vencer, cobranças feitas, vencida, perto) ou None. A regra
        mora aqui só, para Tarefas e a ficha dizerem o mesmo dia. Igual na demonstração (cobrarPropostaEm)."""
        dias = u.dias_entre(n["etapa_desde"], dia)
        val = self._validade_enviada(cid)
        vence = u.dias_entre(dia, val) if val else None
        feitas, ultima = self._cobrancas_da_proposta(cid, n["etapa_desde"], dia)
        vencida = vence is not None and vence < 0
        perto = vence is not None and vence <= 2 and dias >= 1 and (vencida or ultima < u.mais_dias(val, -2))
        if u.dias_entre(ultima or n["etapa_desde"], dia) < self.regras["dias_proposta_aberta"] and not perto:
            return None
        return val, vence, feitas, vencida, perto

    def _espera_da_proposta(self, c):
        """Sobra de 19/12 (usuária de teste e revisor): a proposta saiu e o cliente não respondeu. Mesmo critério de Tarefas e
        de Propostas (negócio em Proposta enviada, cliente que pode ser chamado, sem resposta depois do envio) e o dia em que
        a cobrança aparece em Tarefas. Vazio se não espera. Igual na demonstração (esperaDaProposta)."""
        if self.nao_chamar(c) or c["etapa"] == "Encerrado":
            return None
        hoje = self.hoje()
        n = self._proposta_a_cobrar(c["id"])
        for n in [n] if n else []:
            if self.respondeu_desde(c["id"], self._desde_da_proposta(c["id"], n)):
                continue
            # cobrou ou escolheu esperar hoje: a linha de hoje em Tarefas já foi feita, a ficha diz a próxima
            k0 = 1 if self._cobrancas_da_proposta(c["id"], n["etapa_desde"], u.mais_dias(hoje, 1))[1] == hoje else 0
            dia, cobrar = next(((d, x) for d, x in ((d, self._cobrar_proposta_em(c["id"], n, d)) for d in (u.mais_dias(hoje, k) for k in range(k0, 61))) if x), ("", None))
            # revisor (20/12): diz o que Tarefas vai pedir naquele dia; vencida pede para rever, 3 cobranças perguntam se encerra
            acao = "" if not cobrar else "rever" if cobrar[3] else "decidir" if cobrar[2] >= LIMITE_COBRANCAS else "cobrar"
            return {"cobrar_em": dia, "cobrar_rotulo": u.rotulo_data(dia, hoje), "acao": acao}
        return None

    def _proposta_a_cobrar(self, cid):
        """Sobra do revisor (20/12): o negócio cuja proposta Tarefas cobra, a ficha conta e o WhatsApp numera. Com mais de um em
        Proposta enviada, o mais novo: a validade que vale é a da última proposta enviada. None se nenhum. Igual na demonstração
        (propostaACobrar)."""
        ns = [self.reg.um("negocios", i) for i in self.reg.associados("contato", cid, "negocio")]
        ns = [n for n in ns if n and n["etapa"] in ("Proposta enviada", "Oferta enviada")]
        return max(ns, key=lambda n: (n["etapa_desde"], n["id"])) if ns else None

    def _cobrancas_da_proposta(self, cid, desde, hoje):
        """Em quantos dias ela cobrou a proposta enviada em `desde`, antes de hoje (a de hoje não muda a linha do dia), e o dia
        da última cobrança ou do "Esperar mais". Contato do próprio dia do envio é o envio. Igual na demonstração (cobrancasDaProposta)."""
        dias, ultima = set(), ""
        for a in self.atividades_de(cid):
            dia = a["quando"][:10]
            if not desde < dia < hoje:
                continue
            # revisor (22/12): o pedido da nota não é cobrança da proposta
            if e_contato(a) and a["resultado"] != "pesquisa":  # revisor (18/12): Mandei no WhatsApp e Sem resposta no mesmo dia são uma cobrança só
                dias.add(dia)
                ultima = dia
            elif a["titulo"] == ESPERAR_PROPOSTA:
                ultima = dia
        return len(dias), ultima

    def _validade_enviada(self, cid):
        """Até quando vale a última proposta enviada ao cliente (vazio se nenhuma). Igual na demonstração (validadeEnviada)."""
        melhor, val = "", ""
        for i in self.reg.associados("contato", cid, "conversa"):
            cv = self.reg.um("conversas", i)
            if cv and cv["origem"] == "proposta":
                ms = [m["quando"] for m in self.reg.todos("mensagens", "conversa_id=?", (cv["id"],), "quando, id") if m["minha"]]
                if ms and ms[-1] > melhor:
                    melhor, val = ms[-1], cv["proposta_validade"]
        return val

    def _proposta_da_ficha(self, cid):
        """O que a ficha diz da proposta: o rascunho guardado e o último envio. Rascunho mais novo que o envio é proposta nova."""
        rasc = self.reg.pref("proposta:%d" % cid)
        enviada, valor = "", 0
        for i in self.reg.associados("contato", cid, "conversa"):
            cv = self.reg.um("conversas", i)
            if cv and cv["origem"] == "proposta":
                ms = [m for m in self.reg.todos("mensagens", "conversa_id=?", (cv["id"],), "quando, id") if m["minha"]]
                if ms and ms[-1]["quando"] > enviada:
                    enviada, valor = ms[-1]["quando"], cv["proposta_centavos"]
        # sobra de 18/12: rascunho mudado depois de levar ao e-mail, e antes do envio, segue sendo proposta nova
        nova = bool(rasc) and (not enviada or rasc["salvo_em"] > enviada or bool(rasc.get("mudou_depois")))
        # usuária de teste (18/12): encerrada em Tarefas, a ficha ainda dizia só "enviada"
        # revisor (18/12): vale a última mudança de etapa depois do envio; reaberta, deixa de estar encerrada
        etapas = [a for a in self.atividades_de(cid) if a["titulo"].startswith("Etapa: ") and enviada and a["quando"] >= enviada]
        fim = etapas[-1]["quando"] if etapas and etapas[-1]["titulo"] == "Etapa: Encerrado" else ""
        # tarefa 18, etapa 6: aceita ou recusada, enquanto a última mudança de etapa for a do resultado (reaberta, some)
        res = [a for a in self.atividades_de(cid) if enviada and a["quando"] >= enviada and a["titulo"].startswith(("Proposta aceita: ", "Proposta recusada: "))]
        resultado = ""
        if res and etapas:
            r, ult = res[-1], etapas[-1]["titulo"]
            if r["titulo"].startswith("Proposta aceita: ") and ult in ("Etapa: Ativo", "Etapa: Comprou"):
                resultado = "aceita em %s por %s" % (u.ddmm(r["quando"]), r["titulo"][len("Proposta aceita: "):])
            elif r["titulo"].startswith("Proposta recusada: ") and fim:
                resultado, fim = "recusada em %s (%s)" % (u.ddmm(r["quando"]), r["titulo"][len("Proposta recusada: "):]), ""
        return {"rascunho": u.ddmm(rasc["salvo_em"]) if nova else "", "enviada": u.ddmm(enviada) if enviada else "",
                "valor_rotulo": prop.rotulo(valor) if enviada else "", "encerrada": u.ddmm(fim) if fim else "", "resultado": resultado}

    def _enviada_do_negocio(self, nid):
        """O momento do último envio de proposta ligado a este negócio (vazio se nenhum): a primeira mensagem dela em cada
        e-mail de proposta ligado a ele. Igual na demonstração (enviadaDoNegocio)."""
        enviada = ""
        for i in self.reg.associados("negocio", nid, "conversa"):
            ms = [m["quando"] for m in self.reg.todos("mensagens", "conversa_id=?", (i,), "quando, id") if m["minha"]]
            if ms and ms[0] > enviada:
                enviada = ms[0]
        return enviada

    def _rotulo_do_envio(self, cid, n, dias, titulo=""):
        """Usuária de teste (23/12): a proposta reaberta pelo Funil dizia "Enviada em" no dia da reabertura, e as duas do mesmo
        cliente diziam a mesma data. Se o negócio entrou na etapa pelo Funil, e não por um envio do painel naquele dia, diz
        "Reaberta" (vinha de Ativo, Comprou ou Encerrado) ou "Marcada como enviada". Igual na demonstração (rotuloDoEnvio)."""
        quando = "hoje" if dias <= 0 else "em " + u.ddmm(n["etapa_desde"])
        antes, volta, saiu = None, "", ""
        for i in self.reg.associados("negocio", n["id"], "atividade"):
            a = self.reg.um("atividades", i)
            if not a or ": de " not in (a["corpo"] or ""):
                continue
            de = a["corpo"].rsplit(": de ", 1)[1].split(" para ")[0]  # "Título: de Ativo para Proposta enviada."
            if a["titulo"] == "Etapa: " + n["etapa"] and a["quando"][:10] == n["etapa_desde"]:
                antes, volta = de, a["quando"]
            elif de in ("Proposta enviada", "Oferta enviada") and a["titulo"][7:] in ETAPAS_DEPOIS_DA_PROPOSTA and (not saiu or a["quando"] >= saiu["quando"]):
                saiu = a  # usuária de teste (24/12): quando ela tinha sido aceita ou encerrada (a última saída)
        # revisor (24/12): reaberta e enviada pelo painel depois, no mesmo dia, é enviada
        # usuária de teste (24/12): reaberta e enviada no mesmo minuto (o relógio da demonstração é parado) é enviada
        enviada = self._enviada_do_negocio(n["id"])
        if antes is None or enviada >= volta:
            return "Enviada " + quando
        if antes not in ETAPAS_DEPOIS_DA_PROPOSTA:
            return "Marcada como enviada " + quando
        # usuária de teste (24/12): a reaberta diz também quando a proposta saiu da primeira vez, se saiu pelo painel
        # e o nome à mostra ("Proposta de 07/12") já não disser
        fatos = [["enviada", u.ddmm(enviada)]] if enviada and titulo != "Proposta de " + u.ddmm(enviada) else []
        if saiu and saiu["quando"] < volta:
            fatos.append(["encerrada" if saiu["titulo"] == "Etapa: Encerrado" else "aceita", u.ddmm(saiu["quando"])])
        if len(fatos) == 2 and fatos[0][1] == fatos[1][1]:  # usuária de teste (25/12): "enviada e aceita em 07/12" lê mais rápido
            fatos = [[fatos[0][0] + " e " + fatos[1][0], fatos[0][1]]]
        return "Reaberta " + quando + (" (%s)" % ", ".join("%s em %s" % tuple(f) for f in fatos) if fatos else "")

    def propostas_em_aberto(self):
        """Tarefa 18, etapa 4 (decisão do Vini, 18/12 às 14h29): a tela Propostas. O que falta terminar (rascunho guardado ou
        e-mail da proposta na Caixa sem enviar), o que espera o cliente (negócio em Proposta enviada) e os clientes para a
        Nova proposta. Quem pediu para não ser chamado ou está encerrado fica de fora, como em Tarefas. Igual na demonstração
        (propostasEmAberto)."""
        hoje = self.hoje()
        livres = {c["id"]: c for c in self.reg.todos("contatos", ordem="id") if not self.nao_chamar(c) and c["etapa"] != "Encerrado"}
        terminar, respondeu, esperando = [], [], []
        for cid, c in livres.items():
            nome = self.nome_cliente(c)
            caixa = None
            for i in self.reg.associados("contato", cid, "conversa"):
                cv = self.reg.um("conversas", i)
                if cv and cv["origem"] == "proposta" and cv["rascunho"]:
                    caixa = cv
            if caixa:
                terminar.append({"contato_id": cid, "nome": nome, "valor_rotulo": prop.rotulo(caixa["proposta_centavos"]),
                                 "situacao": "No e-mail, falta enviar", "conversa_id": caixa["id"]})
            elif self._proposta_da_ficha(cid)["rascunho"]:
                q = u.rotulo_quando(self.reg.pref("proposta:%d" % cid)["salvo_em"], hoje)
                conta = self.proposta(cid)["conta"]
                # revisor (19/12): rascunho sem nenhum item não é "R$ 0,00"
                terminar.append({"contato_id": cid, "nome": nome, "valor_rotulo": conta["total_rotulo"] if conta["itens"] else "Sem itens",
                                 "situacao": "Rascunho guardado " + ("às " + q if ":" in q else "ontem" if q == "Ontem" else "em " + q),
                                 "conversa_id": None})
        for n in self.reg.todos("negocios", "etapa IN ('Proposta enviada','Oferta enviada')", (), "etapa_desde, id"):
            cid = self.reg.primeiro("negocio", n["id"], "contato")
            if cid not in livres:
                continue
            # sobras do revisor (21/12): com duas propostas do mesmo cliente, a mais antiga não estava "esperando" como a outra
            # (Tarefas só cobra a mais nova) e mostrava a validade da mais nova. Ela fica na lista, para Aceitou e Recusou, e diz isso
            cobrada = self._proposta_a_cobrar(cid)
            antiga = cobrada["id"] != n["id"]
            val, dias = "" if antiga else self._validade_enviada(cid), u.dias_entre(n["etapa_desde"], hoje)
            # revisor (19/12): quem respondeu não está "esperando o cliente"; quem deve agora é a vendedora
            # usuária de teste (24/12): com duas propostas do mesmo cliente, o nome do negócio (como no Funil) diz qual é qual
            mostra = sum(1 for i in self.reg.associados("contato", cid, "negocio")
                         if (self.reg.um("negocios", i) or {}).get("etapa") in ("Proposta enviada", "Oferta enviada")) > 1 \
                and n["titulo"] != "Proposta de " + u.ddmm(n["etapa_desde"])  # usuária de teste (24/12): "Proposta de 13/12. Enviada em 13/12" repetia a data
            enviada, grupo, alerta = self._rotulo_do_envio(cid, n, dias, n["titulo"] if mostra else ""), esperando, False
            if mostra:
                enviada = n["titulo"] + ". " + enviada
            resposta, conversa_resposta = self.primeira_resposta(cid, self._desde_da_proposta(cid, n))
            if resposta:  # usuária de teste (24/12): "respondeu depois" não dizia quando
                situacao, grupo = enviada + ". Respondeu\u00a0" + u.rotulo_resposta(resposta, hoje), respondeu
            elif antiga:
                # usuária de teste (22/12): as duas podem ter a mesma data; o valor diz qual é a cobrada
                situacao = enviada + ". Tarefas cobra só a outra, de " + u.dinheiro(cobrada["valor"])
            elif val and val < hoje:
                situacao, alerta = enviada + ". Venceu em " + u.ddmm(val), True
            else:
                situacao = enviada if dias <= 0 else enviada + ", sem resposta há " + u.plural(dias, "dia", "dias")
            if val and val >= hoje:
                situacao += ". Vale até " + u.ddmm(val)
            grupo.append({"contato_id": cid, "negocio_id": n["id"], "nome": self.nome_cliente(livres[cid]), "valor_rotulo": u.dinheiro(n["valor"]),
                          "situacao": situacao, "alerta": alerta, "_antiga": antiga,
                          "resposta_conversa_id": conversa_resposta if resposta else None})
        respondeu, esperando = _cobrada_primeiro(respondeu), _cobrada_primeiro(esperando)
        clientes = sorted(({"id": c["id"], "nome": self.nome_cliente(c), "pessoa": c["nome"]} for c in livres.values()),
                          key=lambda x: (x["nome"].lower(), x["id"]))
        return {"terminar": terminar, "respondeu": respondeu, "esperando": esperando, "clientes": clientes}

    def cliente_novo(self, corpo):
        """Decisão do Vini (21/12): quem ainda não é cliente pode receber proposta, cadastrado no painel. Pede só o que a
        proposta usa: o nome da pessoa, a loja (se for loja) e um jeito de mandar (telefone ou e-mail). Entra em Novo contato,
        no funil de lojistas se tem loja, senão no de consumidor. Recusa quem já está cadastrado, para não virar dois. Igual na
        demonstração (clienteNovo)."""
        pessoa = u.limpo(corpo.get("pessoa"), 80, True, "nome da pessoa")
        loja = u.limpo(corpo.get("loja"), 80, nome="nome da loja")
        telefone, email = telefone_valido(corpo.get("telefone")), email_valido(corpo.get("email"))
        if not telefone and not email:
            raise Erro("Preencha o telefone ou o e-mail, para mandar a proposta.")
        for c in self.reg.todos("contatos", ordem="id"):
            if email and c["email"].lower() == email:
                raise self._ja_cadastrado("Esse e-mail já é de %s." % self.nome_cliente(c), c)
            if telefone and so_digitos(c["telefone"]) == so_digitos(telefone):
                raise self._ja_cadastrado("Esse telefone já é de %s." % self.nome_cliente(c), c)
        if loja:
            for e in self.reg.todos("empresas", ordem="id"):
                if " ".join(u.sem_acento(e["nome"]).split()) == " ".join(u.sem_acento(loja).split()):
                    cid = self.reg.primeiro("empresa", e["id"], "contato")
                    raise self._ja_cadastrado("%s já está cadastrada." % e["nome"], self.reg.um("contatos", cid) if cid else None)
        with self.reg.grupo("Cliente cadastrado"):
            cid = self.reg.inserir("contatos", {"nome": pessoa, "email": email, "telefone": telefone,
                                                "roteiro": "lojistas" if loja else "consumidor", "etapa": "Novo contato",
                                                "criado_em": self.agora()})
            if loja:
                eid = self.reg.inserir("empresas", {"nome": loja, "segmento": "Loja", "criado_em": self.agora()})
                self.reg.associar("contato", cid, "empresa", eid)
        return {"ok": True, "id": cid, "desfazer": True, "mensagem": "Cliente cadastrado: " + (loja or pessoa)}

    def _ja_cadastrado(self, frase, c):
        """Usuária de teste (22/12): quem já é cliente ganha a saída para a proposta dele, ali mesmo; quem pediu para não ser
        chamado ou está encerrado, não (como na Nova proposta)."""
        if c and not self.nao_chamar(c) and c["etapa"] != "Encerrado":
            return Erro(frase, 409, {"cliente_id": c["id"], "cliente_nome": self.nome_cliente(c)})
        return Erro(frase + " Veja a ficha em Clientes.", 409)

    def _passo_vencido(self, cid):
        """Usuária de teste (17/12): respondeu o e-mail da Loja Ninho e, no dia seguinte, foi cobrada do retorno que era aquele
        e-mail. O próximo passo com data até hoje que continua na ficha; a tela pergunta se a resposta resolveu."""
        passo, data = self.proximo_do_cliente(self.reg.um("contatos", cid))
        return passo if data and data <= self.hoje() else ""

    def ligar_conversa(self, cid_, corpo):
        cv = self.reg.um("conversas", cid_)
        if not cv:
            raise Erro("Conversa não encontrada.", 404)
        c = self.contato(int(corpo.get("contato_id") or 0))
        with self.reg.grupo("Conversa ligada ao cliente"):
            self.reg.desassociar("conversa", cv["id"], "contato")
            self.reg.associar("conversa", cv["id"], "contato", c["id"])
        return {"ok": True, "mensagem": "Ligada a " + self.nome_cliente(c), "desfazer": True}

    def tarefa_da_conversa(self, cid_, corpo):
        cv = self.reg.um("conversas", cid_)
        if not cv:
            raise Erro("Conversa não encontrada.", 404)
        cli = self.reg.primeiro("conversa", cv["id"], "contato")
        return self._criar_tarefa(cli, corpo, "Tarefa criada")

    def _criar_tarefa(self, cid, corpo, rotulo):
        titulo = sem_pessoal(u.limpo(corpo.get("titulo"), 140, True, "nome da tarefa"), "nome da tarefa")
        vence = u.data_valida(corpo.get("vence"), True)
        with self.reg.grupo(rotulo):
            neg = self.negocio_aberto(cid) if cid else None
            self.nova_atividade("tarefa", titulo, "", cid, neg["id"] if neg else None, vence=vence, feito=0)
        return {"ok": True, "mensagem": rotulo + " para " + u.rotulo_data(vence, self.hoje()).lower(), "desfazer": True}

    # ================================================================ Agenda
    def agenda(self, inicio, dias):
        inicio = u.data_valida(inicio) or self.hoje()
        dias = max(1, min(7, int(dias or 1)))
        agora = self.agora()
        saida = []
        for k in range(dias):
            d = u.mais_dias(inicio, k)
            evs = []
            for ev in self.eventos_do_dia(d):
                cid = self._evento_cliente(ev)
                nid = self.reg.primeiro("evento", ev["id"], "negocio")
                n = self.reg.um("negocios", nid) if nid else None
                passado = ev["fim"] <= agora
                evs.append({"id": ev["id"], "titulo": ev["titulo"], "data": d, "inicio": ev["inicio"][11:16], "fim": ev["fim"][11:16],
                            "local": ev["local"], "cliente": self.resumo_cliente(cid),
                            "negocio": {"id": n["id"], "titulo": n["titulo"]} if n else None,
                            "passado": passado, "agora": ev["inicio"] <= agora < ev["fim"],
                            "registrar": bool(cid and passado and not ev["registrado"]), "registrado": bool(ev["registrado"]),
                            "tipo": ev["tipo"], "convite": ev["convite"]})
            saida.append({"data": d, "rotulo": u.rotulo_dia(d), "hoje": d == self.hoje(), "eventos": evs})
        return {"inicio": inicio, "hoje": self.hoje(), "agora": agora[11:16], "dias": saida}

    def _campos_evento(self, corpo, exigir_titulo):
        data = u.data_valida(corpo.get("data"), True)
        a, b = u.hora_valida(corpo.get("inicio")), u.hora_valida(corpo.get("fim"))
        if u.minutos(b) <= u.minutos(a):
            raise Erro("O fim precisa ser depois do início.")
        campos = {"inicio": data + "T" + a, "fim": data + "T" + b}
        if exigir_titulo or "titulo" in corpo:
            campos["titulo"] = sem_pessoal(u.limpo(corpo.get("titulo"), 120, True, "título"), "título")  # tarefa 19, etapa 5
        if "local" in corpo:
            campos["local"] = sem_pessoal(u.limpo(corpo.get("local"), 120), "local")
        return campos

    def criar_evento(self, corpo):
        campos = self._campos_evento(corpo, True)
        cid = int(corpo["contato_id"]) if corpo.get("contato_id") else None
        nid = int(corpo["negocio_id"]) if corpo.get("negocio_id") else None
        if cid:
            self.contato(cid)
        with self.reg.grupo("Evento criado"):
            c = self.reg.um("contatos", cid) if cid else None
            gid = self.con["agenda"].criar_evento(dict(campos, participantes=[c["email"]] if c and c["email"] and not self.nao_chamar(c) else []))
            self.reg.compensar("agenda", "apagar_evento", {"event_id": gid})
            eid = self.reg.inserir("eventos", dict(campos, google_event_id=gid, registrado=0, local=campos.get("local", "")))
            self.reg.associar("evento", eid, "contato", cid)
            self.reg.associar("evento", eid, "negocio", nid)
        return {"ok": True, "mensagem": "Evento salvo" + self._sufixo("agenda"), "desfazer": True, "id": eid}

    def mudar_evento(self, eid, corpo):
        ev = self.reg.um("eventos", eid)
        if not ev:
            raise Erro("Evento não encontrado.", 404)
        campos = self._campos_evento(corpo, False)
        with self.reg.grupo("Evento remarcado"):
            antes = {k: ev[k] for k in campos}
            self.con["agenda"].mudar_evento(ev["google_event_id"], campos)
            self.reg.compensar("agenda", "mudar_evento", {"event_id": ev["google_event_id"], "campos": antes})
            self.reg.atualizar("eventos", eid, campos)
            if "contato_id" in corpo:
                self.reg.desassociar("evento", eid, "contato")
                if corpo["contato_id"]:
                    self.reg.associar("evento", eid, "contato", self.contato(int(corpo["contato_id"]))["id"])
            if "negocio_id" in corpo:
                self.reg.desassociar("evento", eid, "negocio")
                if corpo["negocio_id"] and self.reg.um("negocios", int(corpo["negocio_id"])):
                    self.reg.associar("evento", eid, "negocio", int(corpo["negocio_id"]))
        return {"ok": True, "mensagem": "Evento salvo" + self._sufixo("agenda"), "desfazer": True}

    def _sufixo(self, tipo):
        return " (simulação)" if getattr(self.con[tipo], "estado", "") == "simulado" else ""

    # ================================================================ Clientes
    def mudar_proximo_do_cliente(self, cid, passo, data):
        """Um lugar só para trocar o próximo passo. Revisor (13/12): o retorno que sai da ficha (feito com nova data, ou
        remarcado) fica guardado em retornos, para o placar contar o que já passou, não só a data de agora."""
        c = self.reg.um("contatos", cid)
        if passo or data:  # tirar o próximo passo sempre pode
            self.exigir_pode_chamar(c)
        antigo_passo, antiga = self.proximo_do_cliente(c)
        # revisor (13/12): a data marcada e trocada no mesmo dia é correção, não um retorno a mais
        corrigida = c["proximo_desde"][:10] == self.hoje()
        if antiga and antiga != data and not corrigida and self._retorno_conta(c) and not self._tarefa_do_retorno(cid, antigo_passo, antiga):
            self.reg.inserir("retornos", {"contato_id": cid, "vence": antiga, "passo": antigo_passo, "fechado_em": self.agora()})
        mudou = {"proximo_passo": passo, "proximo_data": data}
        if data != antiga:
            mudou["proximo_desde"] = self.agora()
        self.reg.atualizar("contatos", cid, mudou)
        if passo:
            hoje = self.hoje()
            marcados = self.reg.plano(hoje, "passos_marcados", {})
            marcados[str(cid)] = marcados.get(str(cid), []) + [passo]
            self.reg.definir_plano(hoje, "passos_marcados", marcados)

    def _retorno_conta(self, c):
        return not self.nao_chamar(c) and c["etapa"] != "Encerrado"

    def _tarefa_do_retorno(self, cid, passo, data):
        """Revisor (13/12): a tarefa do pós-reunião também vira o próximo passo (mesmo título e data); conta uma vez, pela tarefa."""
        return any(a["tipo"] == "tarefa" and a["vence"] == data and a["titulo"] == passo for a in self.atividades_de(cid))

    def _retornos_de_clientes(self):
        """(data do retorno, datas dos contatos, dia em que saiu da ficha, rótulo, cliente, datas em que só tentou): os que já saíram e os de agora (os mesmos
        clientes e a mesma data de Tarefas)."""
        datas = {}

        def contatos_de(cid):
            """(datas dos contatos, as datas em que ela só tentou)"""
            if cid not in datas:
                dias = {}
                for a in self.atividades_de(cid):
                    if e_contato(a):
                        dias.setdefault(a["quando"][:10], []).append(a)
                datas[cid] = sorted(dias), [d for d, l in dias.items() if so_tentou(l)]
            return datas[cid]
        def rotulo(cid, passo):
            # tarefa 6 (sobra da usuária de teste): o nome do cliente e o combinado, para a lista "Ver quais entraram"
            c = self.reg.um("contatos", cid)
            return (self.nome_cliente(c) if c else "Cliente") + (": " + passo if passo else "")
        saida = [(r["vence"], contatos_de(r["contato_id"])[0], r["fechado_em"][:10], rotulo(r["contato_id"], r["passo"]), r["contato_id"], contatos_de(r["contato_id"])[1])
                 for r in self.reg.todos("retornos", ordem="id")]
        for c in self.reg.todos("contatos", ordem="id"):
            passo, data = self.proximo_do_cliente(c)
            if data and self._retorno_conta(c) and not self._tarefa_do_retorno(c["id"], passo, data):
                saida.append((data, contatos_de(c["id"])[0], "", rotulo(c["id"], passo), c["id"], contatos_de(c["id"])[1]))
        return saida

    def nao_chamar(self, c):
        """Pediu para não ser chamado, no registro ou na base de clientes que simula o CRM."""
        base = self.crm.get((c["email"] or "").lower())
        return bool(c["nao_chamar"]) or bool(base and base.get("nao_chamar"))

    def exigir_pode_chamar(self, c):
        """A trava de quem pediu para não ser chamado, num lugar só: todo caminho que leva a um contato passa por aqui, porque
        esconder o botão na tela não basta (auditor, 15/12). Igual na demonstração (exigirPodeChamar)."""
        if self.nao_chamar(c):
            raise Erro("Este cliente pediu para não ser chamado.")

    def proximo_do_cliente(self, c):
        """Próximo passo do cliente: primeiro o registro; se vazio, a base de clientes que simula o CRM.
        Encerrado e quem pediu para não ser chamado não ganham nada da base. Usado em Clientes, Tarefas e Início."""
        passo, data = c["proximo_passo"], c["proximo_data"]
        if self.nao_chamar(c) or c["etapa"] == "Encerrado":
            return passo, data
        base = self.crm.get((c["email"] or "").lower())
        # a base vale quando o registro está vazio ou ainda igual ao de exemplo e a vendedora não mudou no painel (15/12:
        # proximo_desde diz que mudou; sem isso, o retorno feito e tirado voltava da base)
        if base and base["proximo_data"] and not c["proximo_desde"] and (not data or (passo, data) == self._semente_proximo(c)):
            return base["proximo_passo"], base["proximo_data"]
        return passo, data

    def _semente_proximo(self, c):
        for s in (self.f.get("registro") or {}).get("contatos", []):
            if s.get("id") == c["id"]:
                return s.get("proximo_passo", ""), s.get("proximo_data", "")
        return None

    def _linha_cliente(self, c):
        hoje = self.hoje()
        ult = self.ultimo_contato(c["id"])
        passo, data = self.proximo_do_cliente(c)
        base = self.crm.get((c["email"] or "").lower())
        nao_chamar = self.nao_chamar(c)
        if base and not nao_chamar and c["etapa"] != "Encerrado":
            # a base de clientes completa o que o registro ainda não tem: contato mais recente
            antes = [d for d in base["contatos"] if d <= hoje]
            if antes and antes[-1] > (ult or ""):
                ult = antes[-1]
        atrasado = bool(data and data < hoje)
        if atrasado:
            prox = "Atrasado " + u.plural(u.dias_entre(data, hoje), "dia", "dias")
        else:
            prox = u.rotulo_data(data, hoje)
        return {"id": c["id"], "nome": self.nome_cliente(c), "pessoa": c["nome"], "roteiro": c["roteiro"], "etapa": c["etapa"],
                "proximo_passo": passo, "proximo_data": data, "proximo_rotulo": prox,
                # 11/12 (vendedora, 04h18): o atraso mostra o combinado e a data, igual a Tarefas
                "retorno_motivo": motivo_atraso(data, passo) if atrasado else "",
                "atrasado": atrasado, "ultimo_contato": ult, "ultimo_rotulo": u.rotulo_ha(ult, hoje),
                # 11/12 (vendedora, 10h08): a ficha diz a data do último contato, da mesma conta da lista
                "ultimo_dia": u.ddmm(ult) if ult else "",
                "encerrado": c["etapa"] == "Encerrado" or nao_chamar, "nao_chamar": nao_chamar,
                "novo": bool(base and base.get("novo")),
                # sobra de 19/12: sem próximo passo, a lista e a ficha dizem que espera a proposta e o dia da cobrança
                # revisor (20/12): com passo marcado também; a ficha lembra a proposta sem resposta abaixo do passo
                "espera_proposta": self._espera_da_proposta(c),
                # sobra de 20/12 (usuária de teste): depois do "Resolvi tudo" a lista dizia "Sem próximo passo" e a ficha
                # sugeria um; a lista mostra a mesma sugestão, ainda não marcada
                "passo_sugerido": self.passo_seguinte(c)}

    def _contatos_da_base(self, c, linha):
        """11/12 (vendedora, 10h08): o contato da base de clientes que a lista usa como último contato aparece também
        na linha do tempo da ficha. Só até hoje, sem repetir o dia que o registro já trazia; encerrado e não chamar, nada.
        Usuária de teste (15/12: "registrei a ligação e a cotação de 1000 caixas sumiu"): o que ela grava no painel não
        esconde o contato da base do mesmo dia; só a reunião registrada esconde a reunião. Igual na demonstração."""
        base = self.crm.get((c["email"] or "").lower())
        if not base or self.nao_chamar(c) or c["etapa"] == "Encerrado":
            return []
        hoje = self.hoje()
        semente = {a["id"] for a in (self.f.get("registro") or {}).get("atividades", [])}
        # revisor (21/12): pela data em que a atividade aconteceu, não pela da linha (o problema resolvido muda de dia nela)
        dias = {a["quando"][:10] for a in self.atividades_de(c["id"]) if a["id"] in semente}
        dias_reuniao = {x["quando"][:10] for x in linha if x["tipo"] == "reuniao"}
        saida = []
        for i, r in enumerate(base.get("registros", [])):
            reuniao = r["tipo"] == "reuniao"
            if r["data"] > hoje or r["data"] in dias or (reuniao and r["data"] in dias_reuniao):
                continue
            saida.append({"id": "b%d-%d" % (c["id"], i), "tipo": "reuniao" if reuniao else "contato",
                          "tipo_rotulo": "Reunião" if reuniao else "Contato", "corpo": "",
                          # revisor, 11/12 às 10h: a frase da base passa pelo filtro de dado sensível (tarefa 8), igual à demonstração.
                          # Usuária de teste (26/12): Hoje e Ontem também no que veio da base, como no que ela registra
                          "titulo": sensivel.limpar_texto(r["resumo"])[0],
                          "quando": r["data"] + "T00:00", "quando_rotulo": u.rotulo_data(r["data"], hoje), "origem": "crm",
                          "origem_rotulo": NOME_ORIGEM["crm"], "feito": True, "vence": "", "vence_rotulo": ""})
        return saida

    def clientes(self, q=""):
        q = u.sem_acento(q).strip()
        linhas = []
        for c in self.reg.todos("contatos"):
            l = self._linha_cliente(c)
            if q and q not in u.sem_acento(" ".join([l["nome"], l["pessoa"], c["email"]])):
                # usuária de teste (13/12): achado pelo segundo contato, a linha diz quem é ("o resultado é o certo?")
                outros = [t for t in self._nomes_outros_contatos(c) if q in u.sem_acento(t)]
                if not outros:
                    continue
                l = dict(l, achado=outros[0])
            linhas.append(l)
        linhas.sort(key=lambda l: (l["encerrado"], 0 if l["atrasado"] else 1, l["proximo_data"] or (l["espera_proposta"] or {}).get("cobrar_em") or "9999",
                                   u.sem_acento(l["nome"])))
        return {"clientes": linhas, "total": len(linhas)}

    def _nomes_outros_contatos(self, c):
        """Sobra da tarefa 16 (usuária de teste, 12/12 11h: "busquei Pietro e não achei"): a busca também olha o
        segundo contato levado à ficha. Igual na demonstração."""
        return [o["texto"] for o in outros_contatos(self.atividades_de(c["id"]), c["telefone"])]

    def ficha(self, cid):
        c = self.contato(cid)
        hoje = self.hoje()
        l = self._linha_cliente(c)
        e = self.empresa_de(cid)
        negs = []
        for nid in self.reg.associados("contato", cid, "negocio"):
            n = self.reg.um("negocios", nid)
            if n and n["etapa"] not in ("Encerrado",):
                dias = u.dias_entre(n["etapa_desde"], hoje)
                negs.append({"id": n["id"], "titulo": n["titulo"], "valor": n["valor"], "valor_rotulo": u.dinheiro(n["valor"]),
                             "etapa": n["etapa"], "funil": n["funil"], "dias_na_etapa": dias})
        ps = self.pedidos_de(cid)
        ano = [p for p in ps if u.dias_entre(p["data"], hoje) <= 365]
        total = sum(round(p["valor"] * 100) for p in ano) / 100  # soma em centavos (12/12: 6431.610000000001)
        linha = []
        for a in reversed(self.atividades_de(cid)):
            # usuária de teste (12/12, 06h13: "a linha do tempo ainda diz Problema aberto, sem registro de que resolvi")
            titulo = "Problema resolvido" if a["resultado"] == "problema" and a["feito"] else a["titulo"]
            # usuária de teste (20 e 21/12): a linha dizia "Problema resolvido" na data do problema, e duas datas confundiam;
            # resolvido em outro dia, a linha fica no dia em que resolveu e diz quando o problema abriu
            quando = a["quando"]
            if titulo == "Problema resolvido" and (a["feito_em"] or "")[:10] not in ("", (a["quando"] or "")[:10]):
                titulo, quando = "Problema resolvido, aberto em " + u.ddmm(a["quando"]), a["feito_em"]
            titulo += _resultado_no_titulo(a, titulo)
            # usuária de teste (26/12): o contato de agora dizia "07/12"; hoje e ontem dizem Hoje e Ontem, como em Tarefas
            linha.append({"id": a["id"], "tipo": a["tipo"], "tipo_rotulo": NOME_TIPO.get(a["tipo"], a["tipo"]), "titulo": titulo,
                          "corpo": a["corpo"], "quando": quando, "quando_rotulo": u.rotulo_data(quando, hoje) if quando else "",
                          "origem": a["origem"], "origem_rotulo": NOME_ORIGEM.get(a["origem"], a["origem"]),
                          "feito": bool(a["feito"]), "vence": a["vence"], "vence_rotulo": u.rotulo_data(a["vence"], hoje)})
        for p in reversed(ps[-3:]):
            linha.append({"id": "p%d" % p["id"], "tipo": "pedido", "tipo_rotulo": "Pedido", "titulo": "Pedido " + p["numero"],
                          "corpo": u.dinheiro(p["valor"]), "quando": p["data"] + "T00:00", "quando_rotulo": u.ddmm(p["data"]),
                          "origem": "bling", "origem_rotulo": "Bling", "feito": True, "vence": "", "vence_rotulo": ""})
        engano = self._contato_para_tirar(cid)[0]
        for x in linha:
            x["tirar"] = bool(engano) and x["id"] == engano["id"]
        linha.extend(self._contatos_da_base(c, linha))
        linha.sort(key=lambda x: x["quando"], reverse=True)
        de_combinado = self.tarefas_de_combinado()
        esp = self.espera_de(cid)
        tarefas = [x for x in linha if x["tipo"] == "tarefa" and not x["feito"] and x["id"] not in de_combinado
                   and not (esp and x["id"] == esp["tarefa_id"])]
        convs = [{"id": i, "assunto": self.reg.um("conversas", i)["assunto"]} for i in self.reg.associados("contato", cid, "conversa")]
        # usuária de teste (18/12): a ficha não dizia que havia proposta começada, nem que ela já tinha saído
        # revisor (20/12): no dia da cobrança, a ficha diz em que parte de Tarefas ela está (a proposta pode ir junto de outra linha)
        if l["espera_proposta"] and l["espera_proposta"]["cobrar_em"] == hoje:
            b = next((b for b, it in self._itens_do_dia().values()
                      if it["acao"].get("contato_id") == cid and "Proposta" in it["motivo"]), None)
            # usuária de teste (20/12): em Tarefas o bloco vinha fechado; a ficha leva até ele, aberto
            l = dict(l, espera_proposta=dict(l["espera_proposta"], onde=b["titulo"] if b else "", onde_bloco=b["id"] if b else ""))
        return dict(l, proposta=self._proposta_da_ficha(cid), cargo=c["cargo"], email=c["email"], telefone=c["telefone"], cidade=c["cidade"],
                    empresa={"id": e["id"], "nome": e["nome"]} if e else None, negocios=negs,
                    pedidos={"total_12m": total, "total_rotulo": u.dinheiro(total), "quantidade": len(ano),
                             "ultimo": ({"data": ps[-1]["data"], "data_rotulo": u.ddmmaaaa(ps[-1]["data"]),
                                         "valor_rotulo": u.dinheiro(ps[-1]["valor"]),
                                         "dias": u.dias_entre(ps[-1]["data"], hoje),
                                         "itens": json.loads(ps[-1]["itens"])} if ps else None),
                             "giro": giro.giro_por_produto([{"data": p["data"], "itens": json.loads(p["itens"])} for p in ps],
                                                           hoje, u.dias_entre),
                             "lista": [{"numero": p["numero"], "data_rotulo": u.ddmmaaaa(p["data"]), "valor_rotulo": u.dinheiro(p["valor"]),
                                        "situacao": p["situacao"], "itens": json.loads(p["itens"])} for p in reversed(ps)]},
                    linha=[x for x in linha if not (x["tipo"] == "tarefa" and not x["feito"])], tarefas=tarefas, conversas=convs,
                    combinados=self.combinados_do_cliente(cid), proxima_reuniao=self.proxima_reuniao(cid),
                    ultimo_combinado=self.ultimo_combinado(cid), combinados_vencendo=self.combinados_vencendo(cid), problema_aberto=self.problema_aberto(cid),
                    # sobra de 19/12 (usuária de teste): com o problema aberto, a pergunta única da ficha mostra o combinado que fecha junto
                    combinado_junto=self.falta_cumprir(cid) if self.problema_aberto(cid) else None,
                    passo_seguinte=self.passo_seguinte(c), nota_baixa=self.nota_baixa_aberta(cid), contou=self.o_que_contou(c, linha),
                    whatsapp=bool(c["telefone"]) and not l["nao_chamar"], espera=esp,
                    # 10/12 (vendedora, 15h24): quem pediu para não ser chamado não tem Ligar nem E-mail ativos
                    pode_ligar=bool(c["telefone"]) and not l["nao_chamar"], pode_email=bool(c["email"]) and not l["nao_chamar"],
                    # usuária de teste (12/12, 10h20): a trava do pedido da nota aparece na ficha, antes de tocar
                    pedir_nota={k: v for k, v in self.pesquisa_nota(cid).items() if k != "texto"},
                    outros_contatos=outros_contatos(linha, c["telefone"]))

    def passo_seguinte(self, c):
        """Usuária de teste (15/12: "resolvo a reclamação e esqueço a cotação de R$ 4.800"): sem próximo passo marcado, a ficha
        lembra o passo seguinte que já estava anotado na base de clientes, se for da vendedora (o do estoque não é contato). Só sugere; ela marca com um toque. O que já foi
        próximo passo não volta. Passa pelo filtro de dado sensível. Igual na demonstração (passoSeguinte)."""
        passo, data = self.proximo_do_cliente(c)
        if passo or data or self.nao_chamar(c) or c["etapa"] == "Encerrado":
            return None
        base = self.crm.get((c["email"] or "").lower()) or {}
        # o marcado e feito no mesmo dia não entra em retornos (é correção, para o placar): vem do plano
        # (de todos os dias: o sugerido e tirado à mão voltava no dia seguinte, usuária de teste, 15/12)
        feitos = {r["passo"] for r in self.reg.todos("retornos", "contato_id=?", (c["id"],))}
        for r in self.reg.todos("plano", "chave='passos_marcados'"):
            feitos.update(json.loads(r["valor"]).get(str(c["id"]), []))
        for x in base.get("seguintes", []):
            if x["quem"] == self.vendedor and x["data"] >= self.hoje() and x["passo"] not in feitos and not sensivel.tem_sensivel(x["passo"]):
                return {"passo": x["passo"], "data": x["data"], "data_rotulo": u.ddmm(x["data"])}
        return None

    def o_que_contou(self, c, linha):
        """Tarefa 12, etapa 5: o que a pessoa contou, para o Antes de ligar. Só lembrete, nunca mensagem pronta.
        Só o lado pessoal que a vendedora confirmou (com o sim dela e Desfazer, decisão de 08/12): a base de clientes
        não entra sem esse sim. Passa de novo pelo filtro de dado sensível: item com trecho sensível sai inteiro.
        Quem pediu para não ser chamado não tem nada. No máximo 4, e diz quantos mais."""
        if self.nao_chamar(c):
            return {"itens": [], "mais": 0}
        saida = []
        # usuária de teste (11/12, 15h): o lembrete que ela marcou ao levar para a ficha também é para lembrar na conversa
        for t in (x["corpo"] for x in linha if x["tipo"] == "anotacao" and x["titulo"] in ("Lado pessoal", "Lembrete (não é tarefa)") and x["corpo"]):
            if not sensivel.limpar_texto(t)[1] and t not in saida:
                saida.append(t)
        # usuária de teste (11/12, 15h): o que tem data (aniversário, viagem) vem primeiro
        saida.sort(key=lambda t: 0 if re.search(r"\b\d{2}/\d{2}\b", t) else 1)
        return {"itens": saida[:4], "mais": max(0, len(saida) - 4)}

    # ---------------------------------------------------------------- Tarefa 9: "Cliente escreveu" e "Respondeu?"
    def _espera_aberta(self, cid):
        for a in reversed(self.atividades_de(cid)):
            if a["tipo"] == "tarefa" and a["origem"] == "mao" and a["resultado"] == "espera" and not a["feito"]:
                return a
        return None

    def espera_de(self, cid):
        """Espera marcada à mão (o painel não lê o WhatsApp). "pergunta": mostrar "Respondeu?" depois de um envio;
        "promessa": a última mensagem só prometeu ("estamos verificando" não conta como resposta)."""
        t = self._espera_aberta(cid)
        if not t:
            return None
        hoje = self.hoje()
        depois = [a for a in self.atividades_de(cid) if a["id"] > t["id"]]
        envios = [a for a in depois if a["resultado"] == "enviada" or (a["tipo"] in ("whatsapp", "email") and a["origem"] != "mao")]
        respostas = [a for a in depois if a["origem"] == "mao" and a["resultado"] in ("resp_nao", "resp_depois")]
        ult_env = envios[-1] if envios else None
        ult_resp = respostas[-1] if respostas else None
        prom = promessas.achar(ult_env["corpo"], ult_env["quando"][:10]) if ult_env else None
        if ult_env and not prom:
            # revisor (23/12): a cópia guardada perdeu a frase pessoal com a promessa; vale o combinado que ela criou no envio
            for a in depois:
                if (a["tipo"] == "tarefa" and a["origem"] == "whatsapp" and a["quando"] == ult_env["quando"]
                        and (a["corpo"] or "").startswith("Promessa no WhatsApp") and a["titulo"].endswith(PROMESSA_SEM_FRASE)):
                    prom = {"frase": PROMESSA_SEM_FRASE, "prazo": a["vence"]}
        pergunta = bool(ult_env) and not prom and t["vence"] <= hoje and (
            not ult_resp or ult_env["id"] > ult_resp["id"] or ult_resp["resultado"] == "resp_depois")
        return {"tarefa_id": t["id"], "desde": t["quando"], "desde_rotulo": u.ddmm(t["quando"]) + " às " + t["quando"][11:16],
                "hoje": t["quando"][:10] == hoje, "hora": t["quando"][11:16],
                "pergunta": pergunta, "promessa": prom["frase"] if prom else "", "promessa_prazo": u.ddmm(prom["prazo"]) if prom else ""}

    def cliente_escreveu(self, cid, corpo):
        c = self.contato(cid)
        canal = corpo.get("canal") if corpo.get("canal") in CANAIS_ESCREVEU else "whatsapp"
        if self._espera_aberta(cid):
            return {"ok": True, "mensagem": "Já está marcado que %s espera resposta" % c["nome"].split()[0], "desfazer": False}
        with self.reg.grupo("Cliente escreveu"):
            neg = self.negocio_aberto(cid)
            self.nova_atividade("tarefa", "Responder a " + c["nome"], "Cliente escreveu (%s). Espera marcada por você às %s."
                                % (CANAIS_ESCREVEU[canal], self.agora()[11:16]), cid, neg["id"] if neg else None,
                                origem="mao", vence=self.hoje(), feito=0, resultado="espera")
        return {"ok": True, "mensagem": "Marcado: %s espera resposta" % c["nome"].split()[0], "desfazer": True}

    def nota_do_cliente(self, cid, corpo):
        """Tarefa 11, etapa 2 (sessão das 04h de 12/12): a vendedora registra a nota que o cliente deu (0 a 10) e o motivo.
        Nota de 0 a 6 vira item em Tarefas com prazo de 2 dias úteis, como o problema aberto. O motivo passa
        pelo filtro de dado sensível antes de gravar. Um passo do Desfazer. Igual na demonstração (notaDoCliente)."""
        c = self.contato(cid)
        n = corpo.get("nota")
        if isinstance(n, bool) or not isinstance(n, int) or not 0 <= n <= 10:
            raise Erro("Escolha a nota de 0 a 10.")
        motivo = sensivel.limpar_texto(u.limpo(corpo.get("motivo"), 500, False, "motivo"))[0]
        # revisor (12/12, 06h35): quem pediu para não ser chamado não ganha "Ligar"; a nota fica só no histórico
        nc = self.nao_chamar(c)
        baixa = n <= 6 and not nc
        with self.reg.grupo("Nota registrada"):
            neg = self.negocio_aberto(cid)
            self.nova_atividade("anotacao", "Nota %d de 10" % n, motivo, cid, neg["id"] if neg else None, origem="mao",
                                feito=0 if baixa else 1, resultado="detrator" if baixa else "nota")
        # usuária de teste (12/12, 06h48: "48 horas e depois até 14/12 me confundiu"): a mensagem diz a data do prazo
        fim = ": ligar até " + u.ddmm(esp_.prazo_problema(self.agora())) if baixa else (". Pediu para não ser chamado: fica só no histórico" if nc and n <= 6 else "")
        return {"ok": True, "desfazer": True, "mensagem": "Nota %d registrada%s" % (n, fim)}

    def problema_do_cliente(self, cid, corpo):
        """Sobra da tarefa 11 (usuária de teste, 13/12: "a reclamação não vira problema aberto pela ficha"): a vendedora
        registra a reclamação na ficha e ela vira problema aberto, com prazo de 2 dias úteis em Tarefas, como o
        problema que vem da base. O texto passa pelo filtro de dado sensível. Um passo do Desfazer. Igual na demonstração."""
        self.contato(cid)
        texto = sensivel.limpar_texto(u.limpo(corpo.get("texto"), 500, True, "texto da reclamação"))[0]
        with self.reg.grupo("Problema registrado"):
            neg = self.negocio_aberto(cid)
            self.nova_atividade("anotacao", "Problema aberto", texto, cid, neg["id"] if neg else None, origem="mao",
                                feito=0, resultado="problema")
        return {"ok": True, "desfazer": True, "mensagem": "Problema registrado: resolver até " + u.ddmm(esp_.prazo_problema(self.agora()))}

    def pesquisa_nota(self, cid):
        """Tarefa 11, etapas 3 e 4 (sessão das 10h de 12/12): o pedido da nota em duas perguntas (método Bain, documento do
        produto, achado 10). Travado aqui, não só na tela: quem pediu para não ser chamado, sem WhatsApp, problema aberto,
        nota baixa ainda sem ligação, ou nota pedida ou registrada nos últimos 90 dias. Igual na demonstração (pesquisaNota)."""
        c = self.contato(cid)
        primeiro = c["nome"].split()[0]
        motivo = ""
        if self.nao_chamar(c):
            motivo = "Pediu para não ser chamado."
        elif not c["telefone"]:
            motivo = "Sem WhatsApp na ficha."
        elif self.problema_aberto(cid):
            motivo = "Resolva antes o problema aberto."
        else:
            hoje = self.hoje()
            for a in reversed(self.atividades_de(cid)):
                if a["resultado"] == "detrator" and not a["feito"]:
                    motivo = "A nota baixa de %s ainda espera sua ligação." % u.ddmm(a["quando"][:10])
                    break
                if a["resultado"] in ("pesquisa", "nota", "detrator") and u.dias_entre(a["quando"][:10], hoje) < INTERVALO_PESQUISA_DIAS:
                    pediu = "pediu" if a["resultado"] == "pesquisa" else "registrou"
                    motivo = "Você %s a nota em %s. A próxima, a partir de %s." % (
                        pediu, u.ddmm(a["quando"][:10]), u.ddmm(u.mais_dias(a["quando"][:10], INTERVALO_PESQUISA_DIAS)))
                    break
        texto = ("Oi, %s! %s, da %s. Duas perguntas rápidas: de 0 a 10, qual a chance de você nos recomendar a um amigo "
                 "ou colega? E qual o principal motivo da sua nota?" % (primeiro, self.vendedor, self.empresa))
        return {"pode": not motivo, "motivo": motivo, "texto": "" if motivo else texto}

    def pesquisa_mandei(self, cid, corpo):
        """Só registra quando a vendedora toca em Mandei, depois de abrir o WhatsApp: o painel nunca envia sozinho."""
        c = self.contato(cid)
        p = self.pesquisa_nota(cid)
        if not p["pode"]:
            raise Erro(p["motivo"], 409)
        texto, pessoal = sensivel.limpar_texto(u.limpo(corpo.get("texto"), 1500, True, "texto da mensagem"))  # tarefa 19
        with self.reg.grupo("Pedido da nota registrado"):
            neg = self.negocio_do_contato(cid)
            self.nova_atividade("whatsapp", "Pedido da nota no WhatsApp", texto, cid, neg["id"] if neg else None, origem="whatsapp",
                                resultado="pesquisa")
        return {"ok": True, "desfazer": True, "mensagem": "Pedido da nota registrado. Quando %s responder, registre a nota" % c["nome"].split()[0]
                + (AVISO_GUARDADO if pessoal else "") + "."}

    def cliente_respondeu(self, cid, corpo):
        c = self.contato(cid)
        r = corpo.get("resposta")
        if r not in ("sim", "nao", "depois"):
            raise Erro("Escolha Sim, Não ou Depois.")
        esp = self.espera_de(cid)
        if not esp:
            raise Erro("Ninguém esperando resposta deste cliente.")
        if r == "sim" and esp["promessa"]:
            raise Erro("Promessa não é resposta: \"%s\" virou combinado até %s." % (esp["promessa"], esp["promessa_prazo"]))
        primeiro = c["nome"].split()[0]
        with self.reg.grupo("Respondeu?"):
            if r == "sim":
                self.reg.atualizar("atividades", esp["tarefa_id"], {"feito": 1})
                self.nova_atividade("anotacao", "Respondido", "Você marcou que respondeu o que %s pediu." % primeiro, cid,
                                    origem="mao", resultado="resp_sim")
                msg = "Respondido. %s sai da espera" % primeiro
            elif r == "nao":
                self.nova_atividade("anotacao", "Ainda sem resposta", "Você marcou que %s continua esperando." % primeiro, cid,
                                    origem="mao", resultado="resp_nao")
                msg = "%s continua esperando" % primeiro
            else:
                amanha = u.mais_dias(self.hoje(), 1)
                self.reg.atualizar("atividades", esp["tarefa_id"], {"vence": amanha})
                self.nova_atividade("anotacao", "Responder depois", "Pergunto de novo em %s." % u.ddmm(amanha), cid,
                                    origem="mao", resultado="resp_depois")
                msg = "Pergunto de novo amanhã"
        return {"ok": True, "mensagem": msg, "desfazer": True}

    def registrar_contato(self, cid, corpo):
        c = self.contato(cid)
        tipo = corpo.get("tipo")
        if tipo not in ("ligacao", "whatsapp", "email", "reuniao", "anotacao"):
            raise Erro("Escolha como foi o contato.")
        # revisor (22/12): o que ela escreve sobre o cliente também passa pelo filtro de dado sensível (limite 8 do agente)
        texto, pessoal = sensivel.limpar_texto(u.limpo(corpo.get("texto"), 2000, False, "texto"))
        passo = sem_pessoal(u.limpo(corpo.get("proximo_passo"), 140, False, "próximo passo"), "próximo passo")
        data = u.data_valida(corpo.get("proximo_data"))
        # Só anotar não é conversa (revisor e usuária de teste, 17/12: "escrevi um aniversário e a ficha disse que falei com ela"):
        # fica como Anotação na linha do tempo, sem mudar o último contato, Tarefas nem Números
        resultado = corpo.get("resultado") if corpo.get("resultado") in ("respondeu", "sem_resposta") and tipo != "anotacao" else "anotado"
        if resultado == "anotado":
            tipo = "anotacao"
        antigo_passo, antiga = self.proximo_do_cliente(c)
        vencido = bool(antiga) and antiga <= self.hoje() and (not data or (passo, data) == (antigo_passo, antiga))
        # usuária de teste (15/12: "registrei a ligação e a cliente continuou atrasada"): quem respondeu cumpre o retorno que
        # já tinha vencido; o que fica é só o que ela escrever de novo
        cumpriu = vencido and resultado == "respondeu" and tipo != "anotacao"
        if data and not passo and antiga and antiga <= self.hoje() and resultado == "respondeu" and tipo != "anotacao":
            # revisor (15/12): a folha disse que o passo antigo fica feito; com data nova e sem texto, ele voltaria sem ela ver
            raise Erro("Escreva o próximo passo dessa data.")
        # revisor (15/12): o próximo passo também pode ser um combinado ou tarefa igual; a ligação feita cumpre os dois
        igual = self.tarefa_igual(cid, antigo_passo, antiga) if cumpriu else None
        feito = "Anotado na ficha" if resultado == "anotado" else "Contato registrado"
        with self.reg.grupo(feito), self._feito_fica_no_dia(
                (cid, motivo_atraso(antiga, antigo_passo), antiga) if cumpriu and not self.nao_chamar(c) else None, "c-%d" % cid if igual else ""):
            if resultado != "anotado":
                self._contato_novo(cid)
            neg = self.negocio_do_contato(cid)
            self.nova_atividade(tipo, NOME_TIPO[tipo], texto, cid, neg["id"] if neg else None, resultado=resultado)
            if cumpriu:
                novo = passo if passo != antigo_passo else ""
                self._fechar_passo(cid, novo, igual)
            elif passo or data:
                self.mudar_proximo_do_cliente(cid, passo or antigo_passo, data or (antiga if vencido else ""))  # o passo que a ficha mostra, também o da base; sem data nova, o retorno vencido continua
            # usuária de teste (13/12, cenário do detrator): registrar na ficha a ligação feita resolve o "Ligar" da nota baixa
            notas = [a for a in self.atividades_de(cid) if a["resultado"] == "detrator" and not a["feito"]] \
                if tipo == "ligacao" and resultado == "respondeu" else []  # revisor (13/12): "Só anotar" não é a ligação feita
            for a in notas:
                self.reg.atualizar("atividades", a["id"], {"feito": 1})
        # revisor (14/12): quem pediu para não ser chamado não tem o Ligar em Tarefas: nenhum aviso sobre ele
        livre = not self.nao_chamar(self.reg.um("contatos", cid))
        fim = (". A ligação da nota baixa saiu de Tarefas" + self.ainda_aberto(notas[0]["id"])) if notas and livre else ""
        # usuária de teste (14/12): outro contato com a nota baixa esperando diz que a ligação continua esperando
        if not notas and livre \
                and any(a["resultado"] == "detrator" and not a["feito"] for a in self.atividades_de(cid)):
            fim = ". A ligação da nota baixa continua esperando"
        if cumpriu:
            fim = ". Retorno de %s feito" % u.ddmm(antiga) + ("" if novo else ", sem próximo passo marcado") + fim
        elif vencido:
            fim = ". O retorno de %s continua" % u.ddmm(antiga) + fim
        elif resultado == "sem_resposta" and livre and not (passo or data):
            fim = self._volta_parado(cid) + fim
        r = {"ok": True, "mensagem": feito + fim + (AVISO_PESSOAL if pessoal else ""), "desfazer": True}
        falta = self.falta_cumprir(cid) if resultado == "respondeu" and tipo != "anotacao" else None
        return dict(r, cumprir=falta) if falta else r

    # ---------------------------------------------------------------- contato registrado por engano
    def _contato_para_tirar(self, cid):
        """(atividade, grupo do Desfazer) do último contato ou anotação que ela registrou hoje pela ficha. Usuária de teste
        (16/12): "registrei por engano e não achei como apagar". Só o último, para um contato não levar a baixa do outro
        (revisor, 16/12). Igual na demonstração (contatoParaTirar)."""
        for a in reversed(self.atividades_de(cid)):
            g = self.reg.grupo_que_criou("atividades", a["id"], ROTULOS_REGISTRAR) if a["quando"][:10] == self.hoje() else None
            if g:
                return a, g
        return None, None

    def tirar_contato(self, cid):
        """Volta o que o registro mudou (próximo passo, tarefa igual, ligação da nota baixa), menos o que ela já mexeu depois
        (usuária de teste, 17/12: mudou o próximo passo e ficava com uma ligação que não aconteceu)."""
        self.contato(cid)
        a, g = self._contato_para_tirar(cid)
        if not a:
            raise Erro("Nenhum contato registrado hoje nesta ficha.", 409)
        antes = self.proximo_do_cliente(self.reg.um("contatos", cid))
        with self.reg.grupo("Contato tirado"):
            era = self.reg.reverter(g).get(("contatos", cid))  # só quando ela mudou o próximo passo depois
            velho = self.proximo_do_cliente(dict(self.reg.um("contatos", cid), **{k: era[k] for k in PASSO})) if era else ("", "")
            if velho[0] and not any(antes):  # sem passo nenhum agora, o que o engano tirou volta: continua por fazer (revisor, 17/12)
                self.reg.atualizar("contatos", cid, {k: era[k] for k in PASSO})
                for r in self.reg.todos("retornos", "contato_id=? AND vence=? AND passo=? AND substr(fechado_em,1,10)=?", (cid, velho[1], velho[0], self.hoje())):
                    self.reg.apagar("retornos", r["id"])
        passo = self.proximo_do_cliente(self.reg.um("contatos", cid))
        fim = ""
        if passo != antes and passo[0]:
            fim = ". Voltou o próximo passo: " + passo[0]
        elif velho[0] and velho != passo:
            fim = ". O próximo passo de agora continua. O de antes era: " + velho[0] + (", " + u.ddmm(velho[1]) if velho[1] else "")
        return {"ok": True, "desfazer": True, "mensagem": ("Anotação tirada" if a["resultado"] == "anotado" else "Contato tirado") + fim}

    def tarefa_do_cliente(self, cid, corpo):
        self.contato(cid)
        return self._criar_tarefa(cid, corpo, "Tarefa criada")

    def concluir_tarefa(self, aid, corpo):
        a = self.reg.um("atividades", aid)
        if not a or a["tipo"] != "tarefa":
            raise Erro("Tarefa não encontrada.", 404)
        with self.reg.grupo("Tarefa feita"), self._feito_fica_no_dia():
            self.reg.atualizar("atividades", aid, {"feito": 0 if corpo.get("feito") is False else 1})
            self.tarefa_mudou(aid, corpo.get("feito") is not False)
        r = {"ok": True, "mensagem": "Tarefa feita", "desfazer": True}
        cumprir = self._passo_da_tarefa(aid) if corpo.get("feito") is not False else None
        return dict(r, cumprir=cumprir) if cumprir else r

    def _passo_da_tarefa(self, aid):
        """Revisor (17/12): feita a tarefa igual ao próximo passo que já venceu, o passo aparecia pendente na mesma hora e ela dava
        baixa duas vezes. A tela pergunta, como no problema e no combinado. Igual na demonstração (passoDaTarefa)."""
        a, cid = self.reg.um("atividades", aid), self.reg.primeiro("atividade", aid, "contato")
        passo = self._passo_vencido(cid) if cid else ""
        if not passo or u.sem_acento(passo).strip(" .") != u.sem_acento(a["titulo"]).strip(" ."):
            return None
        return {"passo": True, "texto": passo, "cid": cid, "cliente": self.nome_cliente(self.reg.um("contatos", cid))}

    def email_novo(self, cid, corpo):
        c = self.contato(cid)
        if not c["email"]:
            raise Erro("Este cliente não tem e-mail no registro.")
        self.exigir_pode_chamar(c)
        assunto = u.limpo(corpo.get("assunto"), 160, True, "assunto")
        texto = u.limpo(corpo.get("corpo"), 5000, True, "texto do e-mail")
        guardado, pessoal = sensivel.limpar_texto(texto)  # tarefa 19, etapa 4: o e-mail sai inteiro; a cópia guardada, não
        self._exigir_email_novo(self.reg.todos("conversas", "lower(outro_email)=? AND assunto=?", (c["email"].lower(), assunto)), guardado, texto)
        with self.reg.grupo("E-mail enviado"), self._feito_fica_no_dia():
            self._contato_novo(cid)
            env = self.con["email"].enviar("", c["email"], assunto, texto, self.agora())
            self.reg.compensar("email", "desfazer_envio", {"mensagem_id": env["id"]})
            cvid = self.reg.inserir("conversas", {"gmail_thread_id": env["thread_id"], "assunto": assunto, "categoria": "principal",
                                                  "estado": "aguardando", "ultima_em": self.agora(), "outro_nome": c["nome"],
                                                  "outro_email": c["email"], "rascunho": ""})
            self.reg.associar("conversa", cvid, "contato", cid)
            mid = self.reg.inserir("mensagens", {"conversa_id": cvid, "externo_id": env["id"], "de": self.eu, "nome": self.vendedor,
                                                 "quando": self.agora(), "corpo": guardado, "minha": 1})
            self._guardar_marca(mid, cvid, texto)
            self.nova_atividade("email", "E-mail: " + assunto, guardado, cid, origem="gmail", gmail_thread_id=env["thread_id"])
            self.marcar_cobrado(corpo.get("combinado_id"))
        return self._com_passo(cid, {"ok": True, "mensagem": "E-mail enviado" + self._sufixo("email") + (AVISO_EMAIL if pessoal else ""),
                                     "desfazer": True})

    def _falhas_de_envio(self):
        mail = self.con["email"]
        return mail.falhas_de_envio() if getattr(mail, "estado", "") == "real" else []

    def _marca(self, texto):
        """Marca de uma via do texto inteiro, com o segredo desta abertura do programa: compara sem guardar o texto."""
        return hmac.new(self._segredo_marca, texto.encode("utf-8"), hashlib.sha256).hexdigest()

    def _guardar_marca(self, mid, cvid, texto):
        hoje = self.hoje()
        # só as de hoje importam (a trava vale no mesmo dia): as de outros dias saem
        self._marca_enviado = {k: v for k, v in self._marca_enviado.items() if k[2][:10] == hoje}
        # auditor (24/12): o minuto é o da mensagem gravada, e não um segundo pedido da hora, que podia virar o minuto
        self._marca_enviado[(mid, cvid, self.reg.um("mensagens", mid)["quando"])] = self._marca(texto)

    def _exigir_email_novo(self, conversas, texto, inteiro=None):
        """Descoberta de 16/12, defeito 2: dois envios iguais seguidos saíam os dois. O mesmo texto, no mesmo dia e assunto,
        não sai duas vezes seguidas. Pode se o cliente escreveu no meio, se o envio foi desfeito ou se o e-mail não saiu
        (revisor, 16/12). Igual na demonstração (exigirEmailNovo)."""
        falhou = {f["id"] for f in self._falhas_de_envio()}
        for cv in conversas:
            for m in self.reg.todos("mensagens", "conversa_id=?", (cv["id"],), "quando, id")[-1:]:
                if m["minha"] and m["corpo"] == texto and m["quando"][:10] == self.hoje() and m["externo_id"] not in falhou:
                    # auditor e revisor (22/12): dois e-mails que só mudam na parte pessoal tinham a mesma cópia guardada e o
                    # segundo era barrado; vale a marca do texto inteiro, se o programa ainda a tem
                    antes = self._marca_enviado.get((m["id"], m["conversa_id"], m["quando"]))
                    if inteiro is not None and antes and antes != self._marca(inteiro):
                        continue
                    raise Erro("Este e-mail já foi enviado hoje às %s. Para mandar outro, mude o texto." % m["quando"][11:16], 409)

    def _com_passo(self, cid, r):
        """Descoberta de 16/12, defeito 4: enviado o e-mail prometido, a ficha seguia mandando enviar. O painel não sabe se a
        mensagem era essa: pergunta no próximo passo, e ela dá baixa com um toque. Igual na demonstração (comPasso)."""
        passo = self.proximo_do_cliente(self.reg.um("contatos", cid))[0]
        return dict(r, cumprir={"passo": True, "texto": passo}) if passo else r

    def mudar_proximo(self, cid, corpo):
        c = self.contato(cid)
        passo = sem_pessoal(u.limpo(corpo.get("proximo_passo"), 140, False, "próximo passo"), "próximo passo")
        data = u.data_valida(corpo.get("proximo_data"))
        if corpo.get("feito") is True:  # com passo e data, o feito dá lugar a eles
            if corpo.get("de") and corpo["de"] != self.proximo_do_cliente(c)[0]:  # revisor (17/12): não apaga o passo escrito depois da pergunta
                raise Erro("O próximo passo mudou. Confira na ficha.", 409)
            return self._proximo_feito(c, passo, data if passo else "")
        with self.reg.grupo("Próximo passo salvo"), self._feito_fica_no_dia():
            self.mudar_proximo_do_cliente(cid, passo, data)
        return {"ok": True, "mensagem": "Próximo passo salvo", "desfazer": True}

    def _proximo_feito(self, c, novo="", nova_data=""):
        passo, data = self.proximo_do_cliente(c)
        if not passo:
            raise Erro("Este cliente não tem próximo passo para marcar como feito.")
        igual = self.tarefa_igual(c["id"], passo, data)
        venceu = bool(data) and data <= self.hoje()
        with self.reg.grupo("Próximo passo feito"), self._feito_fica_no_dia(
                (c["id"], motivo_atraso(data, passo), data) if venceu and not self.nao_chamar(c) else None, "c-%d" % c["id"] if igual else ""):
            self._contato_novo(c["id"])
            self._fechar_passo(c["id"], novo, igual, nova_data)
        falta = self.falta_cumprir(c["id"])
        return {**({"cumprir": falta} if falta else {}), "ok": True, "mensagem": "Próximo passo feito" + (". Agora: " + novo if novo else "")
                + (". O problema aberto continua na ficha" if novo and self.problema_aberto(c["id"]) else ""), "desfazer": True}

    def _fechar_passo(self, cid, novo, igual, nova_data=""):
        """O próximo passo foi feito: fica só o novo, se houver, e a tarefa ou o combinado igual fecha junto.
        O retorno vencido fica guardado: voltar o cliente para a lista devolve o passo (revisor, 15/12: voltava pendente
        citando um retorno que a ficha já não tinha). Com tarefa igual, quem volta é a tarefa."""
        c = self.reg.um("contatos", cid)
        data = self.proximo_do_cliente(c)[1]
        if data and data <= self.hoje() and not igual:
            self._guardar_retorno(c, data, None)
        self.mudar_proximo_do_cliente(cid, novo, nova_data)
        if igual:
            self.reg.atualizar("atividades", igual["id"], {"feito": 1})
            self.tarefa_mudou(igual["id"], True)

    def whatsapp(self, cid):
        c = self.contato(cid)
        self.exigir_pode_chamar(c)
        s = self.sugestao("rascunho_whatsapp", "contato", cid)
        # usuária de teste (17/12): o próximo passo era "Ligar em vez de mandar mensagem" e a folha da mensagem não dizia
        passo = self.proximo_do_cliente(c)[0]
        if s:
            return {"passo": passo, "telefone": c["telefone"], "texto": s["conteudo"]["texto"], "origem": s["origem"], "fontes": s["fontes"],
                    "hora": s["hora"]}
        primeiro = c["nome"].split()[0]
        e = self.empresa_de(cid)
        historia = self._mensagem_pela_historia(cid, primeiro)
        if historia:
            return dict(historia, passo=passo, telefone=c["telefone"], origem="Modelo de mensagem", hora="")
        if e:
            texto = "Oi, %s! %s, da %s. Faz um tempo que a gente não se fala e lembrei de vocês. Posso te mandar a tabela atual?" % (
                primeiro, self.vendedor, self.empresa)
            modelo = "Modelo L1, variação B"
        else:
            texto = "Oi, %s! Aqui é a %s, da %s. Passando para saber se posso te ajudar com alguma coisa. Quer ver o que chegou de novo?" % (
                primeiro, self.vendedor, self.empresa)
            modelo = "Modelo C4"
        return {"passo": passo, "telefone": c["telefone"], "texto": texto, "origem": "Modelo de mensagem", "fontes": [modelo], "hora": ""}

    def _mensagem_pela_historia(self, cid, primeiro):
        """Tarefa 18, etapa 7 (descoberta de 16/12; usuária de teste, 18/12): a mensagem pronta lê a história do cliente. Com
        problema aberto, fala dele primeiro (resolver vem antes de vender; a Aurora recebia "faz um tempo que a gente não se
        fala"), com um pedido de desculpa e sem copiar a nota, que é da vendedora para ela mesma (revisor, 19/12). Com proposta
        enviada e sem resposta, fala da proposta pela oferta, não por "viu a proposta?" (descoberta de 16/12), e da segunda
        cobrança em diante muda o texto. Sem nada disso, fica o modelo de sempre (None). Não promete prazo. Igual na
        demonstração (mensagemPelaHistoria)."""
        oi = "Oi, %s! %s, da %s. " % (primeiro, self.vendedor, self.empresa)
        p = self.problema_aberto(cid)
        if p:
            # sobra de 19/12 (usuária de teste: "genérica, ela vai perguntar qual pedido"): diz o pedido do Bling mais recente até o
            # dia do problema, sem copiar a nota; a base mostra de onde veio, para ela conferir antes de mandar
            # revisor (20/12): o pedido feito no mesmo dia da reclamação ainda não chegou; é de um pedido de antes
            ped = [x for x in self.pedidos_de(cid) if x["data"] < p["desde"][:10]]
            qual = "o pedido %s, de %s" % (ped[-1]["numero"], u.ddmm(ped[-1]["data"])) if ped else "o seu pedido"
            fontes = ["Problema aberto %s: %s" % (p["quando_rotulo"], p["texto"].rstrip("."))]
            if ped:
                fontes.append("Pedido mais recente antes do dia do problema, no Bling: %s, de %s" % (ped[-1]["numero"], u.ddmm(ped[-1]["data"])))
            return {"texto": oi + "Desculpa pelo problema com %s. Quero resolver isso com você: pode falar agora?" % qual, "fontes": fontes}
        n = self._proposta_a_cobrar(cid)  # revisor (21/12): a mesma proposta que Tarefas cobra
        for n in [n] if n else []:
            if not self.respondeu_desde(cid, self._desde_da_proposta(cid, n)):
                val = self._validade_enviada(cid)
                feitas = self._cobrancas_da_proposta(cid, n["etapa_desde"], self.hoje())[0]
                # usuária de teste (20/12): "Ela" ficava longe de proposta; diz "A proposta"
                vale = " A proposta vale até %s." % quando_vale(val, self.hoje()) if val and val >= self.hoje() else ""
                # sobra de 19/12 (revisor): a terceira cobrança repetia a segunda
                oferta = ("se ajudar, ajusto quantidade, prazo ou frete." if not feitas
                          else "quer que eu monte uma opção com outra quantidade ou outro prazo?" if feitas == 1
                          else "se não for o momento, me avisa que eu deixo para mais adiante, sem problema.")
                # usuária de teste (20/12): da segunda cobrança em diante, sem se apresentar de novo nem repetir o valor ("parece
                # robô"); a base diz qual cobrança é
                # revisor (20/12): no dia do envio não é cobrança; a mensagem só avisa que a proposta saiu
                # revisor (20/12, segunda e terceira vez): só diz que mandou por e-mail se o e-mail saiu hoje mesmo ("hoje", não "agora"); movida à mão
                # no Funil ou pela reunião, no mesmo dia, não há mensagem da proposta
                if n["etapa_desde"] >= self.hoje():
                    if self._enviada_em(cid)[:10] != self.hoje():
                        return None
                    return {"texto": oi + "Te mandei a proposta por e-mail hoje: qualquer dúvida, me chama por aqui.",
                            "fontes": ["Proposta de %s, enviada hoje" % u.ddmm(n["etapa_desde"])]}
                if feitas:
                    texto = "Oi, %s! Sobre a proposta de %s: %s%s" % (primeiro, u.ddmm(n["etapa_desde"]), oferta, vale)
                else:
                    texto = oi + "Sobre a proposta de %s de %s: %s%s" % (u.dinheiro(n["valor"]), u.ddmm(n["etapa_desde"]), oferta, vale)
                return {"texto": texto, "fontes": ["Proposta de %s, %s" % (u.ddmm(n["etapa_desde"]), nome_cobranca(feitas + 1))]}
        return None

    def whatsapp_abrir(self, cid, corpo):
        c = self.contato(cid)
        self.exigir_pode_chamar(c)
        if corpo.get("pesquisa") is True:  # revisor (12/12, 10h19): o pedido da nota confere a trava também ao abrir
            p = self.pesquisa_nota(cid)
            if not p["pode"]:
                raise Erro(p["motivo"], 409)
        texto = u.limpo(corpo.get("texto"), 1500, True, "texto da mensagem")
        r = self.con["mensageria"].preparar(c["telefone"], texto)
        self.lidos["mensageria"] = self.agora()   # o WhatsApp não lê nada: guarda a última conversa aberta
        return r

    def whatsapp_mandei(self, cid, corpo):
        c = self.contato(cid)
        self.exigir_pode_chamar(c)
        # tarefa 19 (revisor, 22/12): a mensagem segue inteira no WhatsApp dela; a cópia que o painel guarda na ficha perde a parte pessoal
        inteiro = u.limpo(corpo.get("texto"), 1500, True, "texto da mensagem")
        texto, pessoal = sensivel.limpar_texto(inteiro)
        with self.reg.grupo("WhatsApp registrado"), self._feito_fica_no_dia():
            self._contato_novo(cid)
            neg = self.negocio_do_contato(cid)
            self.nova_atividade("whatsapp", "Mensagem no WhatsApp", texto, cid, neg["id"] if neg else None, origem="whatsapp",
                                resultado="enviada")
            if c["etapa"] == "Parado":
                self.reg.atualizar("contatos", cid, {"etapa": "Em retomada" if c["roteiro"] == "lojistas" else "Em reativação"})
            s = self.reg.achar("sugestoes", chave="rascunho_whatsapp:contato:%d" % cid)
            if s:
                self.reg.atualizar("sugestoes", s["id"], {"estado": "confirmada"})
            self.marcar_cobrado(corpo.get("combinado_id"))
            # tarefa 19, etapa 7: a promessa é vista no texto inteiro; com parte pessoal na frase, o combinado não a guarda
            prom = promessas.achar(inteiro, self.hoje())  # "te retorno", "vou verificar": a promessa vira combinado com prazo
            if prom:
                # revisor (23/12): parte pessoal antes da promessa ("Deu PT? Sim, te retorno amanhã.") também tira a frase
                frase = PROMESSA_SEM_FRASE if sensivel.limpar_texto(prom["frase"])[1] or sensivel.limpar_texto(inteiro[:max(0, inteiro.find(prom["frase"]))])[1] else prom["frase"]
                tc = ("Retornar a %s: %s" % (c["nome"].split()[0], frase))[:200]
                nid = neg["id"] if neg else None
                aid = self.nova_atividade("tarefa", tc, "Promessa no WhatsApp" + (", prazo posto pelo painel" if prom["vago"] else ""), cid, nid,
                                          vence=prom["prazo"], feito=0, origem="whatsapp")
                self.reg.inserir("combinados", {"evento_id": None, "contato_id": cid, "negocio_id": nid, "quem": "Nós", "tipo": "tarefa",
                                                "texto": tc, "data": prom["prazo"], "atividade_id": aid, "cumprido": 0, "criado_em": self.agora()})
        return self._com_passo(cid, {"ok": True, "desfazer": True, "mensagem": "Mensagem registrada" + self._qual_cobranca(cid)
                                     + (". Promessa virou combinado até " + u.ddmm(prom["prazo"]) if prom else "")
                                     + (AVISO_GUARDADO if pessoal else "")})

    def _qual_cobranca(self, cid):
        """Usuária de teste (20/12: "queria ler Cobrança 1 de 3 registrada"): o WhatsApp para quem tem proposta sem resposta
        diz qual cobrança foi. No dia do envio não é cobrança. Igual na demonstração (qualCobranca)."""
        hoje = self.hoje()
        n = self._proposta_a_cobrar(cid)
        for n in [n] if n else []:
            if n["etapa_desde"] < hoje \
                    and not self.respondeu_desde(cid, self._desde_da_proposta(cid, n)):
                feitas = self._cobrancas_da_proposta(cid, n["etapa_desde"], u.mais_dias(hoje, 1))[0]
                # revisor (20/12): da quarta em diante não repete "3 de 3"
                return (": cobrança %d de %d da proposta" % (feitas, LIMITE_COBRANCAS) if feitas <= LIMITE_COBRANCAS
                        else ": cobrança a mais, as %d já foram feitas" % LIMITE_COBRANCAS) + self._se_nao_responder(cid)
        return ""

    def _se_nao_responder(self, cid):
        """Sobra da usuária de teste (20/12): no WhatsApp não há "sem resposta" para marcar, e não precisa: o Mandei já é a
        cobrança. Diz o que Tarefas faz se o cliente não responder, e quando. Igual na demonstração (seNaoResponder)."""
        e = self._espera_da_proposta(self.reg.um("contatos", cid))
        if not e or not e["acao"]:
            return ""
        r = e["cobrar_rotulo"]
        q = "hoje" if r == "Hoje" else "amanhã" if r == "Amanhã" else "em " + r
        faz = {"cobrar": "lembra de cobrar " + q, "decidir": "pergunta %s se encerra" % q,
               "rever": "pede %s para rever a proposta vencida" % q}[e["acao"]]
        return ". Sem resposta, não precisa marcar: Tarefas " + faz

    # ================================================================ Funil
    def funil(self, nome):
        if nome not in self.funis:
            nome = "lojistas"
        hoje = self.hoje()
        etapas = []
        for et in self.funis[nome]:
            negs = []
            for n in self.reg.todos("negocios", "funil=? AND etapa=?", (nome, et), "etapa_desde, id"):
                cid = self.reg.primeiro("negocio", n["id"], "contato")
                dias = u.dias_entre(n["etapa_desde"], hoje)
                parado = et not in ("Ativo", "Comprou", "Encerrado") and dias >= self.regras["dias_sem_movimento"]
                negs.append({"id": n["id"], "titulo": n["titulo"], "valor": n["valor"], "valor_rotulo": u.dinheiro(n["valor"]),
                             "cliente": self.resumo_cliente(cid), "dias_na_etapa": dias, "parado": parado,
                             "proximo": self.proximo_combinado(n["id"]),
                             # tarefa 18 (decisão do Vini, 18/12 às 14h29): Enviar proposta no negócio em conversa, nunca para quem
                             # pediu para não ser chamado
                             "proposta": et in ETAPAS_DE_PROPOSTA and bool(cid) and not self.nao_chamar(self.reg.um("contatos", cid))})
            valor = sum(n["valor"] for n in negs)
            etapas.append({"nome": et, "valor": valor, "valor_rotulo": u.dinheiro(valor), "quantidade": len(negs), "negocios": negs})
        aberto = sum(e["valor"] for e in etapas if e["nome"] not in ("Ativo", "Comprou", "Encerrado"))
        return {"funil": nome, "funis": list(self.funis), "etapas": etapas, "aberto_rotulo": u.dinheiro(aberto)}

    def mover_negocio(self, nid, corpo):
        n = self.reg.um("negocios", nid)
        if not n:
            raise Erro("Negócio não encontrado.", 404)
        etapa = corpo.get("etapa")
        if etapa not in self.funis[n["funil"]]:
            raise Erro("Etapa desconhecida.")
        if etapa == n["etapa"]:
            return {"ok": True, "mensagem": "Já está em " + etapa, "desfazer": False}
        # usuária de teste (18/12): encerrar a proposta pela lista do dia conta no Feito
        with self.reg.grupo("Negócio movido"), self._feito_fica_no_dia():
            self._mudar_etapa(n, etapa)
        return {"ok": True, "mensagem": "Movido para " + etapa, "desfazer": True}

    def resultado_da_proposta(self, nid, corpo):
        """Tarefa 18, etapa 6: a proposta foi aceita (com o valor final, que pode ser diferente do enviado) ou recusada (com o
        motivo, em um toque). Aceita vai para Ativo (Comprou no roteiro do consumidor); recusada, para Encerrado. Desfazer volta
        tudo. Igual na demonstração (resultadoDaProposta)."""
        n = self.reg.um("negocios", nid)
        if not n:
            raise Erro("Negócio não encontrado.", 404)
        if n["etapa"] not in ("Proposta enviada", "Oferta enviada"):
            raise Erro("Este negócio não está com proposta enviada.", 409)
        corpo = corpo if isinstance(corpo, dict) else {}
        cid = self.reg.primeiro("negocio", nid, "contato")
        if corpo.get("resultado") == "aceita":
            valor = prop.centavos(corpo.get("valor")) if str(corpo.get("valor") or "").strip() else int(round(n["valor"] * 100))
            if not valor:
                raise Erro("Ponha o valor final da venda.")
            # sobra de 19/12 (revisor): negócio de valor zero ficava sem teto; vale o total da última proposta enviada
            proposto = int(round(n["valor"] * 100)) or (self._ultima_proposta_centavos(cid) if cid else 0)
            if proposto and valor > 3 * proposto:  # revisor (19/12): um zero a mais estragava o negócio e os números do mês
                raise Erro("O valor final passa de 3 vezes o da proposta (%s): confira." % prop.rotulo(proposto))
            etapa = "Comprou" if n["funil"] == "consumidor" else "Ativo"
            titulo, msg = "Proposta aceita: " + prop.rotulo(valor), "Proposta aceita, " + prop.rotulo(valor)
        elif corpo.get("resultado") == "recusada":
            if corpo.get("motivo") not in MOTIVOS_RECUSA:
                raise Erro("Escolha o motivo.")
            valor, etapa = None, "Encerrado"
            titulo = msg = "Proposta recusada: " + corpo["motivo"].lower()
        else:
            raise Erro("Diga se a proposta foi aceita ou recusada.")
        c = self.reg.um("contatos", cid) if cid else None
        with self.reg.grupo(msg), self._feito_fica_no_dia():
            if valor is not None:
                self.reg.atualizar("negocios", nid, {"valor": valor / 100})
            self._mudar_etapa(n, etapa)
            self.nova_atividade("anotacao", titulo, "", cid, negocio=nid)
            if c:
                self._cliente_depois_da_proposta(c, etapa)
        return {"ok": True, "mensagem": msg, "desfazer": True}

    def _ultima_proposta_centavos(self, cid):
        """O total, em centavos, da última proposta enviada ao cliente (0 se nenhuma)."""
        quando, valor = "", 0
        for i in self.reg.associados("contato", cid, "conversa"):
            cv = self.reg.um("conversas", i)
            if cv and cv["origem"] == "proposta":
                ms = [m["quando"] for m in self.reg.todos("mensagens", "conversa_id=?", (cv["id"],), "quando, id") if m["minha"]]
                if ms and ms[-1] > quando:
                    quando, valor = ms[-1], cv["proposta_centavos"] or 0
        return valor

    def _cliente_depois_da_proposta(self, c, etapa):
        """Usuária de teste (19/12): resolvida a proposta, a ficha seguia "Oferta enviada" e o retorno "Cobrar resposta da
        proposta" seguia atrasado no dia. A etapa do cliente acompanha (recusada volta a Parado) e o passo que falava da
        proposta sai (a linha desse retorno no dia fica como feita, pelo _feito_fica_no_dia). Igual na demonstração."""
        if etapa != "Encerrado":
            self.reg.atualizar("contatos", c["id"], {"etapa": etapa})
        elif c["etapa"] in ("Proposta enviada", "Oferta enviada"):
            # sobra de 19/12 (revisor): quem nunca comprou não fica "Parado"; volta a "Em conversa"
            self.reg.atualizar("contatos", c["id"], {"etapa": "Parado" if self.pedidos_de(c["id"]) else "Em conversa"})
        if passo_so_da_proposta(self.proximo_do_cliente(c)[0]):
            self.mudar_proximo_do_cliente(c["id"], "", "")

    def _mudar_etapa(self, n, etapa):
        antes = n["etapa"]
        self.reg.atualizar("negocios", n["id"], {"etapa": etapa, "etapa_desde": self.hoje()})
        cid = self.reg.primeiro("negocio", n["id"], "contato")
        aid = self.reg.inserir("atividades", {"tipo": "anotacao", "titulo": "Etapa: " + etapa, "corpo": "%s: de %s para %s." % (n["titulo"], antes, etapa),
                                              "quando": self.agora(), "vence": "", "feito": 1, "origem": "painel", "resultado": ""})
        self._associar_atividade(aid, cid, n["id"])

    # ================================================================ Pós-reunião
    def pos(self, eid):
        self.receber_analises()
        ev = self.reg.um("eventos", eid)
        if not ev:
            raise Erro("Reunião não encontrada.", 404)
        cid = self._evento_cliente(ev)
        nid = self.reg.primeiro("evento", eid, "negocio")
        n = self.reg.um("negocios", nid) if nid else (self.negocio_aberto(cid) if cid else None)
        s = self.sugestao("pos_reuniao", "evento", eid)
        if s and s["estado"] == "descartada":
            s = None
        t = self.transcricao_de(eid)
        falas = json.loads(t["falas"]) if t else []
        conferencia = self.conferencia(ev, cid, s, falas)
        if s:
            c = s["conteudo"]
            c["combinados"] = self.preparar_combinados(c, falas)
            itens = {i["chave"]: i["falas"] for i in self.itens_com_trecho(c, falas)}
            for campo in ("quer", "objecoes"):
                if isinstance(c.get(campo + "_itens"), list):
                    c[campo + "_itens"] = [{"texto": str(x.get("texto", "")), "falas": itens.get("%s:%d" % (campo, i), [])}
                                           for i, x in enumerate(c[campo + "_itens"]) if isinstance(x, dict)]
            if isinstance(c.get("tarefa"), dict):
                c["tarefa"] = {"titulo": str(c["tarefa"].get("titulo", "")), "data": str(c["tarefa"].get("data", "") or ""),
                               "falas": itens.get("tarefa:0", [])}
        criados = [self._comb(k) for k in self.reg.todos("combinados", "evento_id=?", (eid,), "id")]
        co = self.reg.um("contatos", cid) if cid else None
        return {"ficha": self.ficha_da_analise(s["conteudo"] if s else None, co, n),
                "transcricao_origem": t["origem"] if t else "",
                "evento": {"id": ev["id"], "titulo": ev["titulo"], "data_rotulo": u.rotulo_dia(ev["inicio"]),
                           "inicio": ev["inicio"][11:16], "fim": ev["fim"][11:16], "local": ev["local"],
                           "registrado": bool(ev["registrado"]), "passado": self.ja_aconteceu(ev)},
                "cliente": self.resumo_cliente(cid), "nao_chamar": bool(co and self.nao_chamar(co)),
                "negocio": {"id": n["id"], "titulo": n["titulo"], "etapa": n["etapa"], "funil": n["funil"]} if n else None,
                "etapas": self.funis[n["funil"]] if n else [], "campos": CAMPOS_POS, "sugestao": s,
                "transcricao": bool(t), "proposta_livre": self.primeiro_livre(u.mais_dias(self.hoje(), 7), 45),
                "criados": criados, "conferencia": conferencia, "proximo_passo": self.proximo_do_cliente(co)[0] if co else "",
                "rascunho_id": self._rascunho_do_cliente(cid)}

    def _rascunho_do_cliente(self, cid):
        """A conversa com o e-mail por mandar: "Abrir rascunho" abria a conversa de outro cliente (usuária de teste, 17/12).
        Igual na demonstração (rascunhoDoCliente)."""
        conv = self._conversa_principal(cid)
        return conv["id"] if conv and conv["rascunho"] else None

    def ficha_da_analise(self, c, co, n):
        """Tarefa 16, item 4: o que a análise sugere para a ficha e que a vendedora confere (só mostra, não grava).
        Etapa do cliente quando a reunião não tem negócio, lado pessoal "a confirmar", lembretes (não são tarefas)
        e o que mudou numa tarefa que já estava aberta. Igual na demonstração."""
        if not isinstance(c, dict):
            return None
        def textos(lista):
            return [str(x.get("texto", "")) for x in (lista or []) if isinstance(x, dict) and str(x.get("texto", "")).strip()]
        etapa = None
        if not n and co and c.get("etapa") and c.get("etapa") != co["etapa"]:
            etapa = {"atual": co["etapa"], "sugerida": str(c["etapa"])}
        ta = c.get("tarefa_antiga") if isinstance(c.get("tarefa_antiga"), dict) else None

        def tarefa_antiga(t):
            # 14/12 (usuária de teste): a conversa pode mexer em mais de uma tarefa aberta (a da Cantina e a do Estoque);
            # cada uma vem no seu item, para o título dizer "tarefas" quando são duas
            def tx(v):
                return "" if v is None else str(v)
            outras = [{"titulo": tx(x.get("titulo")), "nota": tx(x.get("nota"))}
                      for x in (t.get("outras") if isinstance(t.get("outras"), list) else []) if isinstance(x, dict) and tx(x.get("titulo")).strip()]
            return {"titulo": tx(t.get("titulo")), "nota": tx(t.get("nota")), "outras": outras}
        # sessão das 04h de 12/12 (sobra da tarefa 16, gabaritos da Cantina e da Boa Mesa): dado de negócio novo para a ficha,
        # como o contato do Pietro só para entrega ou o assunto a retomar que mudou de mês
        f = {"etapa": etapa, "dados": textos(c.get("dados_ficha")), "pessoal": textos(c.get("pessoal_itens")), "lembretes": textos(c.get("lembretes")),
             "tarefa_antiga": tarefa_antiga(ta) if ta else None}
        return f if (f["etapa"] or f["dados"] or f["pessoal"] or f["lembretes"] or f["tarefa_antiga"]) else None

    def pos_para_ficha(self, eid, corpo):
        """Tarefa 16 (rodada das 4h de 11/12): leva para a ficha, com um toque, o que a vendedora deixou marcado no bloco
        "Para conferir na ficha do cliente": etapa sugerida, lado pessoal "a confirmar" e lembretes. O registro da reunião
        entra na linha do tempo do cliente (se o resumo ainda não foi gravado). Frase com dado sensível nunca entra.
        Um passo do Desfazer. Igual na demonstração (web/demo/backend-demo.js, posParaFicha)."""
        dados = self.pos(eid)
        f = dados["ficha"]
        cid = dados["cliente"]["id"] if dados["cliente"] else None
        s = dados["sugestao"]
        if not f or not cid or not s:
            raise Erro("Não há nada para levar à ficha.")
        ja = set(s["gravados"])
        if "ficha" in ja:
            return {"ok": True, "mensagem": "Já estava na ficha", "desfazer": False, "cliente_id": cid, "entrou": []}
        if corpo.get("dispensar") is True:  # usuária de teste (16/12): "Falta levar para a ficha" não aceitava "não quero levar"
            with self.reg.grupo("Nada levado para a ficha"):
                self.reg.atualizar("sugestoes", s["id"], {"gravados": json.dumps(sorted(ja | {"ficha"}))})
            return {"ok": True, "mensagem": "Certo. Na ficha fica só o registro da reunião", "desfazer": True, "cliente_id": cid, "entrou": []}
        k = dados["conferencia"]
        if k and not k["bate"]:
            raise Erro("A análise não bate com a conversa. Confira antes de levar para a ficha.")

        def marcados(nome, lista):
            v = corpo.get(nome)
            if not isinstance(v, list):
                return []
            return [lista[i] for i in sorted({i for i in v if isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(lista)})]
        ev = self.reg.um("eventos", eid)
        n = dados["negocio"]
        quando = ev["inicio"][:16]
        entrou = []
        marcados_n, extras = {"etapa": False, "pessoal": 0, "lembretes": 0, "dados": 0}, []
        # rodada das 5h de 11/12 (vendedora, 04h18: "Desfazer apagou também a reunião"): o registro da reunião na linha
        # do tempo fica num passo próprio, antes; o Desfazer do Levar para a ficha volta só o que foi levado à ficha.
        if "resumo" not in ja:
            resumo = str(s["conteudo"].get("resumo") or "").strip()
            if resumo and not sensivel.tem_sensivel(resumo):
                with self.reg.grupo("Reunião registrada na linha do tempo"):
                    self.nova_atividade("reuniao", ev["titulo"], resumo, cid, n["id"] if n else None, origem="ia", quando=quando,
                                        google_event_id=ev["google_event_id"])
                    ja.add("resumo")
                    self.reg.atualizar("sugestoes", s["id"], {"gravados": json.dumps(sorted(ja))})
                entrou.append("Registro da reunião na linha do tempo")
                extras.append("o registro da reunião")
        with self.reg.grupo("Levado para a ficha"):
            if corpo.get("etapa") is True and f["etapa"]:
                self.reg.atualizar("contatos", cid, {"etapa": f["etapa"]["sugerida"]})
                entrou.append("Etapa: " + f["etapa"]["sugerida"])
                marcados_n["etapa"] = True
            # sessão das 13h30 de 11/12 (usuária de teste: "confirmei a mesma coisa duas vezes"): marcar na revisão e tocar
            # em Levar para a ficha já é o sim da vendedora; o lado pessoal entra confirmado, e o Desfazer volta tudo
            for tit, nome in (("Dado novo da ficha", "dados"), ("Lado pessoal", "pessoal"), ("Lembrete (não é tarefa)", "lembretes")):
                for texto in marcados(nome, f[nome]):
                    if sensivel.tem_sensivel(texto):
                        continue  # dado sensível continua descartado
                    self.nova_atividade("anotacao", tit, texto, cid, n["id"] if n else None, origem="ia", quando=quando)
                    entrou.append(tit + ": " + texto)
                    marcados_n[nome] += 1
            # rodada das 5h de 11/12 (vendedora: a ficha ainda manda "marcar uma visita" já marcada): se o próximo passo
            # do cliente ainda é a tarefa antiga que a conversa resolveu, ele vira a próxima tarefa da análise.
            prox = self._proximo_da_analise(cid, f, s, ja)
            if prox:
                self.mudar_proximo_do_cliente(cid, prox[0], prox[1])
                entrou.append("Próximo passo: " + prox[0])
                extras.append("o próximo passo")
            # sessão das 10h de 14/12 (sobra da usuária de teste): o que virou de cada tarefa que já estava aberta fica
            # anotado na linha do tempo, para a ficha dizer o que foi feito e o que segue aberto
            antigas = [x for x in textos_tarefas_antigas(f["tarefa_antiga"]) if not sensivel.tem_sensivel(x)]
            # gravadas de trás para a frente: a linha do tempo mostra a mais nova em cima, na ordem da revisão (revisor, 14/12)
            for texto in reversed(antigas):
                self.nova_atividade("anotacao", TITULO_TAREFA_ANTIGA, texto, cid, n["id"] if n else None, origem="ia", quando=quando)
            entrou += [TITULO_TAREFA_ANTIGA + ": " + x for x in antigas]
            if antigas:
                extras.append("o que virou da tarefa de antes da conversa" if len(antigas) == 1 else "o que virou das %d tarefas de antes da conversa" % len(antigas))
            ja.add("ficha")
            self.reg.atualizar("sugestoes", s["id"], {"gravados": json.dumps(sorted(ja))})
        return {"ok": True, "mensagem": mensagem_levado(marcados_n, extras), "desfazer": True,
                "cliente_id": cid, "entrou": entrou}

    def pessoal_confirmar(self, aid, corpo):
        """Rodada das 5h de 11/12 (vendedora, 04h18: "não achei onde confirmar o a confirmar"): na linha do tempo da ficha,
        o lado pessoal "a confirmar" vira confirmado (Confirmar) ou sai da ficha (Não é isso). Um passo do Desfazer.
        Igual na demonstração (pessoalConfirmar)."""
        a = self.reg.um("atividades", aid)
        if not a or a["tipo"] != "anotacao" or a["titulo"] != "Lado pessoal, a confirmar":
            raise Erro("Não há lado pessoal a confirmar aqui.", 404)
        if corpo.get("confirmar") is True:
            with self.reg.grupo("Lado pessoal confirmado"):
                self.reg.atualizar("atividades", aid, {"titulo": "Lado pessoal"})
            return {"ok": True, "mensagem": "Confirmado na ficha", "desfazer": True}
        if corpo.get("confirmar") is False:
            with self.reg.grupo("Lado pessoal tirado da ficha"):
                self.reg.apagar("atividades", aid)
            return {"ok": True, "mensagem": "Tirado da ficha", "desfazer": True}
        raise Erro("Diga se confirma ou não.")

    def _proximo_da_analise(self, cid, f, s, ja):
        """Próximo passo novo quando o atual é a tarefa antiga que a conversa já resolveu em parte (tarefa_antiga) e a
        análise traz a próxima tarefa com data. Devolve (titulo, data) ou None. Igual na demonstração (proximoDaAnalise)."""
        ta, t = f.get("tarefa_antiga"), s["conteudo"].get("tarefa")
        if not ta or "tarefa" in ja or not isinstance(t, dict):
            return None
        titulo = str(t.get("titulo") or "").strip()[:140]
        try:
            data = u.data_valida(t.get("data"), False)
        except Erro:
            return None
        if not titulo or not data or sensivel.tem_sensivel(titulo):
            return None
        c = self.reg.um("contatos", cid)
        return (titulo, data) if self.proximo_do_cliente(c)[0] == ta["titulo"] and not self.nao_chamar(c) else None

    @staticmethod
    def _editado_por_ela(s, q, texto):
        """Usuária de teste (24/12): o resumo que ela corrigiu aparecia na ficha como do Assistente. Texto diferente do que a
        análise sugeriu (com o mesmo filtro de dado sensível) entra como dela, do Painel. Igual na demonstração (editadoPorEla)."""
        def sem_marca(t):  # a parte pessoal que o filtro tirou não conta como mudança dela
            return " ".join(t.replace(sensivel.MARCA, " ").split())
        return sem_marca(sensivel.limpar_texto(str(s["conteudo"].get(q) or "").strip())[0]) != sem_marca(texto)

    def pos_confirmar(self, eid, corpo):
        dados = self.pos(eid)
        ev = self.reg.um("eventos", eid)
        cid = dados["cliente"]["id"] if dados["cliente"] else None
        n = dados["negocio"]
        campos = corpo.get("campos") or {}
        quais = [q for q in (corpo.get("quais") or []) if q in CAMPOS_POS]
        if not quais:
            raise Erro("Nada para confirmar.")
        s = dados["sugestao"]
        k = dados["conferencia"]
        if k and not k["bate"] and len(quais) > 1:
            raise Erro("A análise não bate com a conversa colada. Confira e confirme campo por campo.")
        if k and not k["bate"] and "email" in quais:
            raise Erro("Rascunho de e-mail desligado: " + k["motivos"][0])
        ja = set(s["gravados"]) if s else set()
        quais = [q for q in quais if q not in ja]
        if not quais:
            return {"ok": True, "mensagem": "Já estava gravado", "desfazer": False}
        # quem pediu para não ser chamado: a reunião fica registrada, sem próximo passo na ficha e sem rascunho de e-mail
        livre = not cid or not self.nao_chamar(self.reg.um("contatos", cid))
        sem_rascunho = not livre and "email" in quais
        if sem_rascunho:
            quais = [q for q in quais if q != "email"]
            if not quais:
                self.exigir_pode_chamar(self.reg.um("contatos", cid))
        hoje = self.hoje()
        criado, cumprir, pessoal, pessoal_campos = {"tarefas": 0, "eventos": 0, "cobrancas": []}, None, 0, []
        # a reunião de outro dia saía da lista ao ser registrada e não contava no Feito (usuária de teste, 17/12)
        with self.reg.grupo("Reunião registrada"), self._feito_fica_no_dia():
            for q in quais:
                v = campos.get(q)
                if q in ("resumo", "quer", "objecoes"):
                    texto = u.limpo(v, 3000, True, {"resumo": "resumo", "quer": "o que o cliente quer", "objecoes": "objeções"}[q])
                    texto, n_ = sensivel.limpar_texto(texto)  # tarefa 19, etapa 6: o que ela editou também passa pelo filtro
                    pessoal += n_
                    if n_:  # usuária de teste (23/12): a tela diz de qual campo a parte pessoal saiu
                        pessoal_campos.append({"resumo": "Resumo", "quer": "O que o cliente quer", "objecoes": "Objeções"}[q])
                    titulo = {"resumo": ev["titulo"], "quer": "O que o cliente quer", "objecoes": "Objeções"}[q]
                    # sessão das 04h de 12/12 (usuária de teste: "a ligação foi em 03/12 e a ficha diz 07/12"): o registro
                    # entra na linha do tempo com a data e a hora da reunião, como no Levar para a ficha
                    self.nova_atividade("reuniao" if q == "resumo" else "anotacao", titulo, texto, cid, n["id"] if n else None,
                                        origem="ia" if s and not self._editado_por_ela(s, q, texto) else "painel",
                                        google_event_id=ev["google_event_id"], quando=ev["inicio"][:16])
                elif q == "combinados":
                    if not isinstance(v, list):
                        raise Erro("Combinados inválidos.")
                    c2 = self.criar_combinados(ev, cid, n["id"] if n else None, v, bool(s))
                    for x in ("tarefas", "eventos"):
                        criado[x] += c2[x]
                    criado["cobrancas"] += c2["cobrancas"]
                elif q == "etapa":
                    if not n:
                        raise Erro("Esta reunião não tem negócio ligado.")
                    if v not in self.funis[n["funil"]]:
                        raise Erro("Etapa desconhecida.")
                    neg = self.reg.um("negocios", n["id"])
                    if neg["etapa"] != v:
                        self._mudar_etapa(neg, v)
                elif q == "tarefa":
                    v = v or {}
                    titulo = u.limpo(v.get("titulo"), 140, True, "próxima tarefa")
                    if sensivel.limpar_texto(titulo)[1]:  # tarefa 19, etapa 6: vira tarefa e próximo passo, como na ficha
                        raise Erro("Tire a parte pessoal da próxima tarefa: o painel não guarda dado sensível.")
                    data = u.data_valida(v.get("data"), True)
                    igual = self.tarefa_igual(cid, titulo, data)
                    if igual:
                        titulo = igual["titulo"]
                    else:
                        self.nova_atividade("tarefa", titulo, "", cid, n["id"] if n else None, vence=data, feito=0, origem="ia" if s else "painel",
                                            google_event_id=ev["google_event_id"])
                        criado["tarefas"] += 1
                        criado["proxima"] = {"titulo": titulo, "data": data}  # a tela lista as 3 que a frase conta (usuária de teste, 17/12)
                    if cid and livre:
                        pendente = self._passo_que_a_reuniao_nao_resolveu(cid, titulo, dados["ficha"])
                        if pendente:
                            cumprir = {"passo": True, "texto": pendente, "depois": {"passo": titulo, "data": data}}
                        else:
                            self.mudar_proximo_do_cliente(cid, titulo, data)
                elif q == "email":
                    v = v or {}
                    assunto = u.limpo(v.get("assunto"), 160, True, "assunto")
                    texto = u.limpo(v.get("corpo"), 5000, True, "texto do e-mail")
                    self._guardar_rascunho(cid, assunto, texto, ev["inicio"][:10])
                ja.add(q)
            if s:
                self.reg.atualizar("sugestoes", s["id"], {"gravados": json.dumps(sorted(ja)),
                                                         "estado": "confirmada" if ja >= set(CAMPOS_POS) else "nova"})
            if ja >= set(CAMPOS_POS) or corpo.get("encerrar"):
                self.reg.atualizar("eventos", eid, {"registrado": 1})
            # usuária de teste (12/12, 11h: "dois Levar para a ficha e um Confirmar tudo, não sei qual tocar"): o Confirmar
            # tudo leva junto o que está marcado no bloco da ficha, no mesmo passo do Desfazer. O lado pessoal só vai marcado.
            # revisor (13/12): vale também quando só um campo faltava (encerrar); nada marcado, a ficha segue para depois
            levado, fm = None, corpo.get("ficha")
            marcou = isinstance(fm, dict) and (fm.get("etapa") is True or any(isinstance(fm.get(x), list) and fm.get(x) for x in ("dados", "pessoal", "lembretes")))
            if corpo.get("encerrar") is True and marcou and dados["ficha"] and cid and s and "ficha" not in ja:
                levado = self.pos_para_ficha(eid, fm)
                ja.add("ficha")
        frase = self.frase_criado(criado)
        msg = ("Reunião registrada" if len(quais) > 1 else "Campo gravado") + (": " + frase if frase else "")
        if levado and levado["entrou"]:
            msg += ". " + levado["mensagem"]
        if pessoal:
            msg += AVISO_PESSOAL
        if sem_rascunho:
            msg += ". Sem rascunho de e-mail: pediu para não ser chamado"
        if cumprir and not corpo.get("encerrar"):  # na tela Reunião registrada, a pergunta já diz
            msg += ". O próximo passo da ficha continua: " + cumprir["texto"]
        r = {"ok": True, "mensagem": msg, "desfazer": True, "gravados": sorted(ja), "criado": dict(criado, frase=frase),
             "ficha_entrou": levado["entrou"] if levado else [], "pessoal": bool(pessoal), "pessoal_campos": pessoal_campos}
        return dict(r, cumprir=cumprir) if cumprir else r

    def _passo_que_a_reuniao_nao_resolveu(self, cid, novo, ficha):
        """Descoberta de 16/12, defeito 6: confirmar a reunião da Aurora trocava o próximo passo das 50 caixas que faltaram por
        "Enviar tabela", sem avisar. O passo que a análise não deu como tratado (tarefa_antiga) continua na ficha, e a tela
        pergunta se a reunião resolveu; a próxima tarefa já está em Tarefas. Igual na demonstração (passoNaoResolvido)."""
        passo = self.proximo_do_cliente(self.reg.um("contatos", cid))[0]
        ta = (ficha or {}).get("tarefa_antiga")
        tratadas = [t["titulo"] for t in [ta] + ta["outras"]] if ta else []
        igual = passo == novo or (palavras_principais(passo) or None) == palavras_principais(novo)  # "Confirmar a reposição" e "Confirmar reposição"
        return passo if passo and not igual and passo not in tratadas else ""

    def _conversa_principal(self, cid):
        conv = None
        for i in self.reg.associados("contato", cid, "conversa") if cid else []:
            c = self.reg.um("conversas", i)
            # a conversa da proposta tem assunto próprio: o e-mail da reunião não vai para ela (revisor, 18/12)
            if c and c["categoria"] == "principal" and c["origem"] != "proposta" and (conv is None or c["ultima_em"] > conv["ultima_em"]):
                conv = c
        return conv

    def _guardar_rascunho(self, cid, assunto, texto, dia=""):
        conv = self._conversa_principal(cid)
        if conv:
            self.reg.atualizar("conversas", conv["id"], {"rascunho": texto, "estado": "precisa", "rascunho_dia": dia})
            return conv["id"]
        c = self.reg.um("contatos", cid) if cid else None
        cvid = self.reg.inserir("conversas", {"gmail_thread_id": "", "assunto": assunto, "categoria": "principal", "estado": "precisa",
                                              "ultima_em": self.agora(), "outro_nome": c["nome"] if c else "",
                                              "outro_email": c["email"] if c else "", "rascunho": texto, "rascunho_dia": dia})
        if cid:
            self.reg.associar("conversa", cvid, "contato", cid)
        return cvid

    def pos_descartar(self, eid):
        dados = self.pos(eid)
        s = dados["sugestao"]
        if not s:
            raise Erro("Não há sugestão para descartar.")
        with self.reg.grupo("Sugestão descartada"):
            self.reg.atualizar("sugestoes", s["id"], {"estado": "descartada"})
        return {"ok": True, "mensagem": "Sugestão descartada. Nada foi gravado", "desfazer": True}

    def pos_concluir(self, eid):
        ev = self.reg.um("eventos", eid)
        if not ev:
            raise Erro("Reunião não encontrada.", 404)
        with self.reg.grupo("Reunião marcada como registrada"), self._feito_fica_no_dia():
            self.reg.atualizar("eventos", eid, {"registrado": 1})
        return {"ok": True, "mensagem": "Reunião marcada como registrada", "desfazer": True}

    # ================================================================ Números
    def numeros(self):
        hoje = self.hoje()
        mes_ini = hoje[:8] + "01"
        ant_fim = u.mais_dias(mes_ini, -1)
        ant_ini = ant_fim[:8] + "01"
        mes = u.MESES_LONGOS[int(hoje[5:7]) - 1]
        mes_ant = u.MESES_LONGOS[int(ant_fim[5:7]) - 1]
        # mesmo período do mês anterior: do dia 1 até o mesmo dia de hoje (ou o último dia, se o mês for mais curto)
        ant_ate = min(ant_ini[:8] + hoje[8:10], ant_fim)
        periodo_ant = ("1 de %s" % mes_ant) if ant_ate[8:10] == "01" else ("1 a %d de %s" % (int(ant_ate[8:10]), mes_ant))
        pedidos = self.reg.todos("pedidos")
        dono = {}
        for p in pedidos:
            dono[p["id"]] = self.reg.primeiro("pedido", p["id"], "contato")

        def ativos_em(d):
            return len({dono[p["id"]] for p in pedidos if dono[p["id"]] and pedido_recente(p["data"], d, self.regras["dias_parado"])})

        def compraram(a, b):
            return len({dono[p["id"]] for p in pedidos if dono[p["id"]] and a <= p["data"] <= b})

        def contatos(a, b):
            return sum(1 for x in self.reg.todos("atividades", "feito=1")
                       if a <= x["quando"][:10] <= b and e_contato(x) and x["origem"] != "bling")

        def diferenca_vendido(agora, antes):
            # 10/12 14h (sobra da vendedora): a diferença em reais vem pronta, a Bia não faz conta
            dif = (int(round(agora * 100)) - int(round(antes * 100))) / 100.0
            if dif == 0:
                return "Igual ao mesmo período."
            return "%s %s." % (u.dinheiro(abs(dif)), "a mais" if dif > 0 else "a menos")

        def diferenca(agora, antes):
            # 10/12 16h (sobra da vendedora): quantidade diz "a mais" ou "a menos" que o mês passado, sem conta de cabeça
            if agora == antes:
                return " Igual."
            return " %d a %s." % (abs(agora - antes), "mais" if agora > antes else "menos")

        def vendido(a, b):
            return sum(p["valor"] for p in pedidos if a <= p["data"] <= b)

        # 10/12 15h (sobra da vendedora): "Clientes ativos" compara com o mesmo dia do mês anterior (antes, 30/11),
        # igual aos outros números; e a comparação diz a palavra junto do número ("9 clientes", não só "9")
        ativos, ativos_ant = ativos_em(hoje), ativos_em(ant_ate)
        comp, comp_ant = compraram(mes_ini, hoje), compraram(ant_ini, ant_ate)
        cont, cont_ant = contatos(mes_ini, hoje), contatos(ant_ini, ant_ate)
        # 10/12 14h (sobra da vendedora): o valor vendido em reais vem primeiro, contra o MESMO período do mês anterior
        vend, vend_ant = vendido(mes_ini, hoje), vendido(ant_ini, ant_ate)
        # tarefa 6, etapa 2 (13/12): positivação, a parte dos clientes ativos que comprou no mês. Usuária de teste (13/12):
        # "9 clientes ativos e uma carteira de 29? 2 de 9 faria mais sentido", e queria comparar com o mês passado.
        # A mesma regra de cliente ativo do cartão ao lado. Porcentagem com o meio para cima. Igual na demonstração.
        positivacao = "%d de %d clientes ativos (%d%%). %s: %d de %d (%d%%)." % (
            comp, ativos, u.porcentagem(comp, ativos), periodo_ant, comp_ant, ativos_ant, u.porcentagem(comp_ant, ativos_ant))
        # sobra da usuária de teste (13/12): quem está ativo e ainda não comprou no mês, para chamar pela ficha. Quem pediu
        # para não ser chamado e os encerrados ficam fora. Quem está há mais tempo sem comprar vem primeiro. Igual na demonstração.
        ultimo = {}
        for p in pedidos:
            if dono[p["id"]] and p["data"] <= hoje and p["data"] > ultimo.get(dono[p["id"]], ""):
                ultimo[dono[p["id"]]] = p["data"]
        faltam = []
        for cid, data in sorted(ultimo.items(), key=lambda x: (x[1], x[0])):
            c = self.reg.um("contatos", cid)
            if data < mes_ini and pedido_recente(data, hoje, self.regras["dias_parado"]) and c and not self.nao_chamar(c) and c["etapa"] != "Encerrado":
                faltam.append({"id": cid, "nome": self.nome_cliente(c), "ultimo": "Último pedido há " + u.plural(u.dias_entre(data, hoje), "dia", "dias")})
        # revisor (13/12): só conversas de cliente (categoria principal, a mesma regra da Caixa); fornecedor e promoção ficam fora
        principais = {cv["id"] for cv in self.reg.todos("conversas", "categoria='principal'")}
        conversas = {}
        for m in self.reg.todos("mensagens", ordem="quando, id"):
            if m["conversa_id"] in principais:
                conversas.setdefault(m["conversa_id"], []).append(m)

        def respostas(a, b):
            return [x for msgs in conversas.values() for x in esp_.tempos_de_resposta(msgs, a, b, self.jornada)]
        resp, resp_ant = respostas(mes_ini, hoje), respostas(ant_ini, ant_ate)
        # usuária de teste (14/12): na lista "Ver quais entraram", a tarefa diz de quem é e abre a ficha
        def com_cliente(t):
            cid = self.reg.primeiro("atividade", t["id"], "contato")
            c = self.reg.um("contatos", cid) if cid else None
            return dict(t, rotulo=(self.nome_cliente(c) + ": " + t["titulo"]) if c else t["titulo"], contato_id=cid or None)
        tarefas, clientes = [com_cliente(t) for t in self.reg.todos("atividades", "tipo='tarefa'")], self._retornos_de_clientes()
        ret, ret_ant = retornos_em_dia(tarefas, clientes, mes_ini, hoje), retornos_em_dia(tarefas, clientes, ant_ini, ant_ate)
        ret_lista = retornos_em_dia(tarefas, clientes, mes_ini, hoje, detalhe=True)
        numeros = [
            {"nome": "Vendido no mês", "valor": u.dinheiro(vend), "unidade": "",
             "comparacao": "%s: %s. %s" % (periodo_ant, u.dinheiro(vend_ant), diferenca_vendido(vend, vend_ant)),
             "definicao": "Soma dos valores dos pedidos de 01/%s até hoje." % hoje[5:7]},
            {"nome": "Clientes ativos", "valor": ativos, "unidade": "clientes",
             "comparacao": "Em %d de %s: %s." % (int(ant_ate[8:10]), mes_ant, u.plural(ativos_ant, "cliente", "clientes")) + diferenca(ativos, ativos_ant),
             "definicao": "Clientes diferentes com pelo menos um pedido nos últimos %d dias, contados até hoje." % self.regras["dias_parado"]},
            {"nome": "Compraram no mês", "valor": comp, "unidade": "clientes",
             # 10/12 17h (vendedora): diz também Igual, a mais ou a menos, como Clientes ativos e Contatos
             "comparacao": "%s: %s." % (periodo_ant, u.plural(comp_ant, "cliente", "clientes")) + diferenca(comp, comp_ant),
             "definicao": "Clientes diferentes com pelo menos um pedido de 01/%s até hoje. A porcentagem é a parte dos clientes ativos "
                          "que comprou no mês; a do mês passado usa os clientes ativos em %d de %s." % (hoje[5:7], int(ant_ate[8:10]), mes_ant),
             "positivacao": positivacao, "faltam": faltam},
            {"nome": "Contatos registrados", "valor": cont, "unidade": "contatos",
             "comparacao": "%s: %s." % (periodo_ant, u.plural(cont_ant, "contato", "contatos")) + diferenca(cont, cont_ant),
             "definicao": "Ligações, mensagens, e-mails e reuniões gravados no painel neste mês, também as tentativas. Só anotar não conta."},
            # tarefa 6, etapa 4: tempo de resposta em horas de expediente, o do meio
            {"nome": "Tempo de resposta", "valor": esp_.rotulo_tempo(esp_.mediana(resp)) if resp else "Nenhuma mensagem",
             "unidade": "", "comparacao": texto_resposta(resp, resp_ant, periodo_ant),
             "definicao": "Da primeira mensagem do cliente até a sua resposta, contando só o seu horário de trabalho "
                          "(Bem-estar), por isso pode ser menor que a espera da Caixa, que conta as horas corridas. Vale o "
                          "tempo do meio: metade das suas respostas do mês saiu mais rápido. Entram as respostas de 01/%s "
                          "até hoje, só nos e-mails de clientes da Caixa de entrada. O WhatsApp fica de fora: o painel não "
                          "lê as mensagens, e a espera que você marca à mão não tem a hora exata." % hoje[5:7]},
            # usuária de teste (13/12): "0 retornos" em letra grande parecia "não fiz nenhum"; o número diz "a de b"
            {"nome": "Retornos em dia", "valor": ("%d de %d" % ret) if ret[1] else "Nenhum", "unidade": "",
             "comparacao": texto_retornos(ret, ret_ant, periodo_ant), "itens": ret_lista,
             "definicao": "Tarefas e retornos dos clientes com data de 01/%s até hoje. O retorno do cliente conta como feito "
                          "quando você registra um contato com ele no dia combinado; a tarefa, quando é marcada feita até a "
                          "data. Os de hoje só contam depois de feitos. Mensagens esperando resposta ficam de "
                          "fora: vão no tempo de resposta. Tentar contato sem resposta também conta; Só anotar, não. Feito depois da data conta como atrasado. Os atrasados estão em Tarefas, em "
                          "Retornos atrasados e em Tarefas avulsas." % hoje[5:7]}]
        # usuária de teste (15/12): quem ainda falta comprar vem logo depois do vendido, na primeira tela do celular
        numeros.insert(1, numeros.pop([n["nome"] for n in numeros].index("Compraram no mês")))
        # tarefa 6, etapa 5: evolução dos três números do placar, por quinzena e por mês, do mais novo para o mais antigo
        def linha_evolucao(rot, a, b):
            at, cp, rt, rs = ativos_em(b), compraram(a, b), retornos_em_dia(tarefas, clientes, a, b), respostas(a, b)
            return {"periodo": rot, "positivacao": ("%d%%" % u.porcentagem(cp, at)) if at else "Sem dado",
                    "positivacao_de": "%d de %d" % (cp, at) if at else "",
                    "retornos": ("%d de %d" % rt) if rt[1] else "Nenhum venceu",
                    # revisor (14/12): "Sem resposta" parecia "você não respondeu"; aqui é que não houve mensagem para medir
                    "resposta": esp_.rotulo_tempo(esp_.mediana(rs)) if rs else "Nenhuma mensagem"}
        evolucao = {k: [linha_evolucao(*x) for x in v] for k, v in periodos_evolucao(hoje).items()}
        evolucao["resumo"] = frase_placar((comp, ativos), (comp_ant, ativos_ant), resp, resp_ant, ret, ret_ant, periodo_ant)
        funis = []
        for nome in self.funis:
            f = self.funil(nome)
            funis.append({"funil": nome, "aberto_rotulo": f["aberto_rotulo"],
                          "etapas": [{"nome": e["nome"], "valor": e["valor"], "valor_rotulo": e["valor_rotulo"], "quantidade": e["quantidade"]}
                                     for e in f["etapas"]]})
        return {"titulo": "Números de " + mes, "periodo": "De %s a %s. Compara com %s." % (u.ddmmaaaa(mes_ini), u.ddmmaaaa(hoje), periodo_ant),
                "resposta": resposta_do_mes(vend, vend_ant, mes_ant, len(faltam)), "numeros": numeros, "evolucao": evolucao, "vendido_rotulo": u.dinheiro(vend),
                "vendido_ant_rotulo": u.dinheiro(vend_ant), "funis": funis}

    # ================================================================ Conexões
    def conexoes(self):
        from conectores._base import DESCRICOES
        sistemas = []
        for chave in ("pedidos", "email", "agenda", "mensageria", "crm_externo"):
            d = DESCRICOES[chave]
            sistemas.append({"chave": chave, "sistema": d["sistema"], "resumo": d["resumo"], "estado": getattr(self.con[chave], "estado", "desligado"),
                             "le": d["le"], "grava": d["grava"], "ia": d["ia"], "passos": d["passos"]})
        d = DESCRICOES["sugestoes"]
        sistemas.append({"chave": "sugestoes", "sistema": d["sistema"], "resumo": d["resumo"], "estado": getattr(self.sug, "estado", "desligado"),
                         "le": d["le"], "grava": d["grava"], "ia": d["ia"], "passos": d["passos"]})
        # 10/12 14h (vendedora, 12h): cada cartão diz em palavras se funciona ("Funcionando" ou o problema)
        # e a hora da SUA última resposta, não a mesma do rodapé; no WhatsApp, sem a palavra "leitura"
        for x in sistemas:
            x["funciona"], x["situacao"] = self._situacao_conexao(x["chave"], x["estado"])
        return {"sistemas": sistemas, "resumo": self._resumo_conexoes(sistemas),
                "sincronizado_em": self.sincronizado_em[11:16], "docs": "docs/conexoes.md"}

    @staticmethod
    def _resumo_conexoes(sistemas):
        # 10/12 15h (sobra da vendedora): uma frase no topo diz se está tudo certo hoje, tirada dos mesmos cartões
        def juntar(nomes):
            return nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]
        atencao = [x for x in sistemas if x["funciona"] in ("Desligada", "Ainda não respondeu")]
        if atencao:
            n = len(atencao)
            texto = "%d %s de atenção: %s." % (n, "conexão precisa" if n == 1 else "conexões precisam",
                                               juntar(["%s (%s)" % (x["sistema"], x["funciona"].lower()) for x in atencao]))
            return {"ok": False, "texto": texto}
        # 10/12 17h (vendedora, parada desde as 15h): sem "HubSpot ainda não é usado", que confundia; a conexão que
        # não é usada fica só no cartão dela
        return {"ok": True, "texto": "Tudo funcionando hoje."}

    def _situacao_conexao(self, chave, estado):
        lido = getattr(self, "lidos", {}).get(chave, "")
        quando = (("hoje, " if lido[:10] == self.hoje() else u.ddmm(lido[:10]) + ", ") + lido[11:16]) if lido else ""
        # 10/12 15h (sobra da vendedora): sem o selo "Simulado" ao lado de "Funcionando"; a palavra diz as duas coisas
        # uma vez só ("Funcionando (dados de teste)") e a linha de baixo não repete "de teste"
        funcionando = "Funcionando (dados de teste)" if estado == "simulado" else "Funcionando"
        if estado == "desligado":
            return "Desligada", "Não lê nada."
        if chave == "crm_externo":   # o painel ainda não chama o HubSpot em lugar nenhum
            return "Ainda não usada", "Não lê nem grava nada por enquanto."
        if chave == "mensageria":
            return funcionando, ("Última conversa aberta: %s" % quando) if quando else "Ainda nenhuma conversa aberta."
        if not quando:
            return "Ainda não respondeu", "Ainda sem leitura."
        return funcionando, "Última leitura: %s" % quando

    # ================================================================ Parte pessoal ao digitar
    def tem_parte_pessoal(self, corpo):
        """Usuária de teste (24/12): na revisão da reunião, nada avisava da parte pessoal antes de gravar. A tela pergunta
        enquanto ela digita; a resposta é só sim ou não, e o texto não é guardado nem registrado."""
        t = corpo.get("texto")
        if not isinstance(t, str) or len(t) > 10000:
            raise Erro("Texto inválido.")
        return {"pessoal": bool(t.strip()) and sensivel.limpar_texto(t)[1] > 0}

    # ================================================================ Busca
    def busca(self, q):
        q = u.sem_acento(q).strip()
        if len(q) < 2:
            return {"clientes": [], "empresas": [], "emails": []}
        cl, em, ml = [], [], []
        for c in self.reg.todos("contatos"):
            if q in u.sem_acento(c["nome"] + " " + c["email"]):
                cl.append({"id": c["id"], "nome": c["nome"], "detalhe": self.nome_cliente(c) if self.empresa_de(c["id"]) else c["email"]})
        for e in self.reg.todos("empresas"):
            if q in u.sem_acento(e["nome"]):
                cid = self.reg.primeiro("empresa", e["id"], "contato")
                em.append({"id": e["id"], "nome": e["nome"], "contato_id": cid, "detalhe": e["cidade"]})
        for cv in self.reg.todos("conversas", ordem="ultima_em DESC, id"):
            if q in u.sem_acento(cv["assunto"] + " " + cv["outro_nome"] + " " + cv["outro_email"]):
                ml.append({"id": cv["id"], "nome": cv["assunto"], "detalhe": cv["outro_nome"] or cv["outro_email"]})
        return {"clientes": cl[:6], "empresas": em[:6], "emails": ml[:6]}

    # ================================================================ Desfazer
    def desfazer(self):
        rotulo, comp = self.reg.desfazer()
        if not rotulo:
            return {"ok": False, "mensagem": "Nada para desfazer"}
        for c in comp:
            alvo = self.sug if c["conector"] == "sugestoes" else self.con.get(c["conector"])
            try:
                getattr(alvo, c["acao"])(**c["dados"])
            except Exception:  # sistema externo indisponível: o registro já voltou; avisa
                return {"ok": True, "mensagem": "Desfeito no painel. Confira em " + getattr(alvo, "sistema", "o sistema")}
        return {"ok": True, "mensagem": "Desfeito: " + rotulo}


DIAS_RETORNO_ANOTADO = 60
DIAS_LONGOS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


def _cobrada_primeiro(linhas):
    """Usuária de teste (22/12): em Propostas, a proposta antiga do mesmo cliente ficava em cima da cobrada. A antiga passa a vir
    logo depois da cobrada do mesmo cliente, quando as duas estão no mesmo grupo. Igual na demonstração (cobradaPrimeiro)."""
    novas = {x["contato_id"] for x in linhas if not x["_antiga"]}
    saida = []
    for x in linhas:
        if x["_antiga"] and x["contato_id"] in novas:
            continue
        saida.append(x)
        if not x["_antiga"]:
            saida += [y for y in linhas if y["_antiga"] and y["contato_id"] == x["contato_id"]]
    for x in saida:
        x.pop("_antiga", None)
    return saida
