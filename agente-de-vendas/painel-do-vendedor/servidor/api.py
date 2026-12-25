"""Rotas da API. A mesma tabela de rotas existe em web/backend-demo.js.

tratar(painel, metodo, caminho, consulta, corpo) -> (status, objeto). Não sabe nada de HTTP nem de sessão:
quem confere senha, sessão e CSRF é servidor/http.py.
"""
import re
import sys
import traceback

from .util import Erro

ROTAS = [
    ("GET", r"/api/inicio", lambda p, q, c: p.inicio()),
    ("GET", r"/api/contadores", lambda p, q, c: p.contadores()),
    ("POST", r"/api/preferencias", lambda p, q, c: p.preferencias(c)),
    ("POST", r"/api/sincronizar", lambda p, q, c: (p.sincronizar(), {"ok": True, "mensagem": "Atualizado"})[1]),
    ("GET", r"/api/bem-estar", lambda p, q, c: p.bem_estar()),
    ("POST", r"/api/bem-estar", lambda p, q, c: p.mudar_bem_estar(c)),
    ("GET", r"/api/hoje", lambda p, q, c: p.plano_hoje()),
    ("POST", r"/api/hoje", lambda p, q, c: p.mudar_plano(c)),
    ("GET", r"/api/caixa", lambda p, q, c: p.caixa()),
    ("GET", r"/api/caixa/(\d+)", lambda p, q, c, i: p.conversa(i)),
    ("POST", r"/api/caixa/(\d+)/enviar", lambda p, q, c, i: p.enviar_resposta(i, c)),
    ("POST", r"/api/caixa/(\d+)/rascunho", lambda p, q, c, i: p.guardar_texto_proposta(i, c)),
    ("POST", r"/api/caixa/(\d+)/ligar", lambda p, q, c, i: p.ligar_conversa(i, c)),
    ("POST", r"/api/caixa/(\d+)/tarefa", lambda p, q, c, i: p.tarefa_da_conversa(i, c)),
    ("GET", r"/api/agenda", lambda p, q, c: p.agenda(q.get("inicio", ""), q.get("dias", "1"))),
    ("POST", r"/api/agenda", lambda p, q, c: p.criar_evento(c)),
    ("POST", r"/api/agenda/(\d+)", lambda p, q, c, i: p.mudar_evento(i, c)),
    ("GET", r"/api/clientes", lambda p, q, c: p.clientes(q.get("q", ""))),
    ("GET", r"/api/clientes/(\d+)", lambda p, q, c, i: p.ficha(i)),
    ("POST", r"/api/clientes/novo", lambda p, q, c: p.cliente_novo(c)),
    ("POST", r"/api/clientes/(\d+)/registrar", lambda p, q, c, i: p.registrar_contato(i, c)),
    ("POST", r"/api/clientes/(\d+)/tirar", lambda p, q, c, i: p.tirar_contato(i)),
    ("POST", r"/api/clientes/(\d+)/tarefa", lambda p, q, c, i: p.tarefa_do_cliente(i, c)),
    ("POST", r"/api/clientes/(\d+)/email", lambda p, q, c, i: p.email_novo(i, c)),
    ("POST", r"/api/clientes/(\d+)/proximo", lambda p, q, c, i: p.mudar_proximo(i, c)),
    ("GET", r"/api/clientes/(\d+)/whatsapp", lambda p, q, c, i: p.whatsapp(i)),
    ("GET", r"/api/propostas", lambda p, q, c: p.propostas_em_aberto()),
    ("GET", r"/api/clientes/(\d+)/proposta", lambda p, q, c, i: p.proposta(i)),
    ("POST", r"/api/clientes/(\d+)/proposta/calcular", lambda p, q, c, i: p.calcular_proposta(i, c)),
    ("POST", r"/api/clientes/(\d+)/proposta/rascunho", lambda p, q, c, i: p.guardar_proposta(i, c)),
    ("POST", r"/api/clientes/(\d+)/proposta/descartar", lambda p, q, c, i: p.descartar_proposta(i)),
    ("POST", r"/api/clientes/(\d+)/proposta/email", lambda p, q, c, i: p.proposta_para_email(i)),
    ("POST", r"/api/clientes/(\d+)/whatsapp/abrir", lambda p, q, c, i: p.whatsapp_abrir(i, c)),
    ("POST", r"/api/clientes/(\d+)/whatsapp", lambda p, q, c, i: p.whatsapp_mandei(i, c)),
    ("POST", r"/api/clientes/(\d+)/escreveu", lambda p, q, c, i: p.cliente_escreveu(i, c)),
    ("POST", r"/api/clientes/(\d+)/nota", lambda p, q, c, i: p.nota_do_cliente(i, c)),
    ("POST", r"/api/clientes/(\d+)/problema", lambda p, q, c, i: p.problema_do_cliente(i, c)),
    ("GET", r"/api/clientes/(\d+)/pesquisa", lambda p, q, c, i: p.pesquisa_nota(i)),
    ("POST", r"/api/clientes/(\d+)/pesquisa", lambda p, q, c, i: p.pesquisa_mandei(i, c)),
    ("POST", r"/api/clientes/(\d+)/respondeu", lambda p, q, c, i: p.cliente_respondeu(i, c)),
    ("POST", r"/api/tarefas/(\d+)", lambda p, q, c, i: p.concluir_tarefa(i, c)),
    ("POST", r"/api/atividades/(\d+)/conversa", lambda p, q, c, i: p.anotar_conversa(i, c)),
    ("POST", r"/api/atividades/(\d+)/pessoal", lambda p, q, c, i: p.pessoal_confirmar(i, c)),
    ("GET", r"/api/funil", lambda p, q, c: p.funil(q.get("funil", "lojistas"))),
    ("POST", r"/api/negocios/(\d+)/etapa", lambda p, q, c, i: p.mover_negocio(i, c)),
    ("POST", r"/api/negocios/(\d+)/proposta", lambda p, q, c, i: p.resultado_da_proposta(i, c)),
    ("GET", r"/api/pos/(\d+)", lambda p, q, c, i: p.pos(i)),
    ("POST", r"/api/pos/(\d+)/confirmar", lambda p, q, c, i: p.pos_confirmar(i, c)),
    ("POST", r"/api/pos/(\d+)/ficha", lambda p, q, c, i: p.pos_para_ficha(i, c)),
    ("POST", r"/api/pos/(\d+)/descartar", lambda p, q, c, i: p.pos_descartar(i)),
    ("POST", r"/api/pos/(\d+)/concluir", lambda p, q, c, i: p.pos_concluir(i)),
    ("GET", r"/api/reunioes", lambda p, q, c: p.reunioes()),
    ("GET", r"/api/reunioes/pasta", lambda p, q, c: p.pasta_arquivos()),
    ("POST", r"/api/reunioes/pasta/conferir", lambda p, q, c: p.conferir_conversa(c)),
    ("POST", r"/api/reunioes/registrar", lambda p, q, c: p.registrar_conversa(c)),
    ("GET", r"/api/reunioes/(\d+)", lambda p, q, c, i: p.reuniao(i)),
    ("GET", r"/api/reunioes/(\d+)/transcricao", lambda p, q, c, i: p.leitura(i)),
    ("POST", r"/api/reunioes/(\d+)/transcricao", lambda p, q, c, i: p.adicionar_transcricao(i, c)),
    ("POST", r"/api/reunioes/(\d+)/transcricao/apagar", lambda p, q, c, i: p.apagar_transcricao(i)),
    ("POST", r"/api/reunioes/(\d+)/analisar", lambda p, q, c, i: p.analisar(i)),
    ("POST", r"/api/combinados/(\d+)", lambda p, q, c, i: p.marcar_combinado(i, c)),
    ("GET", r"/api/combinados/(\d+)/cobranca", lambda p, q, c, i: p.cobranca(i)),
    ("POST", r"/api/problemas/(\d+)", lambda p, q, c, i: p.resolver_problema(i, c)),
    ("POST", r"/api/clientes/(\d+)/resolver-junto", lambda p, q, c, i: p.resolver_junto(i, c)),
    ("POST", r"/api/agenda/(\d+)/convite", lambda p, q, c, i: p.enviar_convite(i)),
    ("POST", r"/api/relogio", lambda p, q, c: p.mudar_relogio(c)),
    ("GET", r"/api/numeros", lambda p, q, c: p.numeros()),
    ("GET", r"/api/conexoes", lambda p, q, c: p.conexoes()),
    ("GET", r"/api/busca", lambda p, q, c: p.busca(q.get("q", ""))),
    ("POST", r"/api/pessoal", lambda p, q, c: p.tem_parte_pessoal(c)),
    ("POST", r"/api/desfazer", lambda p, q, c: p.desfazer()),
]
_COMPILADAS = [(m, re.compile("^" + r + "$"), f) for m, r, f in ROTAS]


def tratar(painel, metodo, caminho, consulta=None, corpo=None):
    consulta = consulta or {}
    corpo = corpo if isinstance(corpo, dict) else {}
    achou_caminho = False
    for m, rx, f in _COMPILADAS:
        r = rx.match(caminho)
        if not r:
            continue
        achou_caminho = True
        if m != metodo:
            continue
        try:
            with painel.reg.trava:
                return 200, f(painel, consulta, corpo, *[int(g) for g in r.groups()])
        except Erro as e:
            return e.status, dict(e.extra, ok=False, erro=e.mensagem)
        except (ValueError, TypeError, KeyError, AttributeError):
            traceback.print_exc(file=sys.stderr)
            return 400, {"ok": False, "erro": "Pedido inválido."}
    if achou_caminho:
        return 405, {"ok": False, "erro": "Método não permitido."}
    return 404, {"ok": False, "erro": "Não encontrado."}
