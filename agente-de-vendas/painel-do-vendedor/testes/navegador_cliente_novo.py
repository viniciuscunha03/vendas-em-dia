#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px, claro e escuro. Decisão do Vini (21/12): quem ainda não é cliente
pode receber proposta, cadastrado no painel.

1. Em Propostas, Nova proposta: a busca sem resultado ainda deixa cadastrar, e o nome digitado já vem no campo da loja.
2. Faltando telefone e e-mail, o erro aparece na folha e nada é cadastrado.
3. Cadastrou: abre a montagem da proposta do cliente novo, com o aviso e o Desfazer.
4. Desfazer tira o cliente de novo da Nova proposta.
4b. Quem já é cliente ganha o Montar a proposta dele, ali mesmo.
5. Nada cortado, toques de 44 px, nenhum erro no console, nenhuma rede para fora.

Uso: python3 testes/navegador_cliente_novo.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402


def rodar(b, largo, tema, falhas):
    nome = "%s-%s" % ("1280" if largo else "390", tema)
    c = contexto(b, largo, tema)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")

    def conferir(certo, frase):
        if not certo:
            falhas.append("%s: %s" % (nome, frase))

    def pequenos(sel):
        return pg.evaluate("s => [...document.querySelectorAll(s)].filter(e => e.getBoundingClientRect().height < 44 && e.offsetParent).map(e => e.dataset.k || e.textContent)", sel)

    def cortados(sel):
        return pg.evaluate("s => [...document.querySelectorAll(s)].filter(e => e.scrollWidth > e.clientWidth + 1 || e.getBoundingClientRect().right > innerWidth).map(e => e.dataset.k || e.textContent)", sel)

    pg.goto(DEMO + "#/propostas")
    pg.wait_for_selector("[data-k=pr-nova]")
    pg.click("[data-k=pr-nova]")
    pg.fill("[data-k=np-q]", "Mercearia do Largo")
    conferir("Nenhum cliente com esse nome." in pg.inner_text("[data-k=np-lista]"), "a busca achou alguém")
    conferir(pg.locator("[data-k=np-cadastrar]").is_visible(), "sem o Ainda não é cliente: cadastrar")
    pg.click("[data-k=np-cadastrar]")
    pg.wait_for_selector("[data-k=cn-pessoa]")
    conferir(pg.input_value("[data-k=cn-loja]") == "Mercearia do Largo", "o nome da busca não veio")
    # usuária de teste (23/12): o exemplo "(00)" do telefone soava estranho
    conferir(pg.get_attribute("[data-k=cn-tel]", "placeholder") == "DDD e número", "exemplo do telefone: %s" % pg.get_attribute("[data-k=cn-tel]", "placeholder"))
    conferir(not pequenos("#folha input, #folha [data-k=cn-ok]"), "toque pequeno: %s" % pequenos("#folha input, #folha [data-k=cn-ok]"))
    conferir(not cortados("#folha [data-k=cn-ok], #folha label"), "cortado: %s" % cortados("#folha [data-k=cn-ok], #folha label"))
    # 2. falta como mandar
    pg.fill("[data-k=cn-pessoa]", "Rita Campos")
    pg.fill("[data-k=cn-loja]", "Mercearia do Largo")
    pg.click("[data-k=cn-ok]")
    pg.wait_for_timeout(300)
    conferir("Preencha o telefone ou o e-mail" in pg.inner_text("#folha"), "sem o erro de telefone ou e-mail")
    # usuária de teste (22/12): o aviso do número que parece CPF ficava longe do Telefone; vai para baixo dele, que fica marcado
    from testes.test_documento_no_texto import cpf
    pg.fill("[data-k=cn-tel]", cpf("123456789"))
    pg.click("[data-k=cn-ok]")
    pg.wait_for_timeout(300)
    junto = pg.evaluate("""() => { const t = document.querySelector('[data-k=cn-tel]'), e = t.parentNode.nextElementSibling;
        return [!!e && e.classList.contains('erro-campo') && e.textContent.indexOf('CPF') >= 0, t.getAttribute('aria-invalid'), document.activeElement === t]; }""")
    conferir(junto == [True, "true", True], "o aviso do CPF não ficou junto do Telefone: %s" % junto)
    conferir(pg.get_attribute("[data-k=cn-tel]", "aria-describedby") == pg.evaluate("document.querySelector('[data-k=cn-tel]').parentNode.nextElementSibling.id"),
             "o Telefone não aponta para o aviso")
    # revisor (23/12): e-mail incompleto vai para baixo do E-mail
    pg.fill("[data-k=cn-tel]", "")
    pg.fill("[data-k=cn-email]", "rita@")
    pg.click("[data-k=cn-ok]")
    pg.wait_for_timeout(300)
    conferir(pg.evaluate("() => { const t = document.querySelector('[data-k=cn-email]'); return t.getAttribute('aria-invalid') === 'true' && t.parentNode.nextElementSibling.classList.contains('erro-campo'); }"),
             "o aviso do e-mail incompleto não ficou junto do E-mail")
    pg.fill("[data-k=cn-email]", "")
    # 3. cadastra e abre a montagem
    pg.fill("[data-k=cn-tel]", "(00) 90000-0777")
    pg.click("[data-k=cn-ok]")
    pg.wait_for_timeout(700)
    conferir(pg.evaluate("location.hash") == "#/proposta/31", "não abriu a proposta do cliente novo: " + pg.evaluate("location.hash"))
    conferir("Mercearia do Largo" in pg.inner_text("#tela"), "a montagem não diz o nome da loja")
    # usuária de teste (23/12): o aviso flutuante tapava o frete; ele fica no alto da tela, com o Desfazer, e nada flutua
    conferir(pg.locator("[data-k=pt-cadastrado]").count() == 1 and "Cliente cadastrado: Mercearia do Largo" in pg.inner_text("[data-k=pt-cadastrado]"), "sem o aviso do cadastro no alto da tela")
    conferir(not pg.locator("#torrada").is_visible(), "o aviso do cadastro ainda flutua sobre a tela")
    conferir(pg.evaluate("""() => { const a = document.querySelector('[data-k=pt-cadastrado]').getBoundingClientRect(), f = document.querySelector('[data-k=pt-frete]').getBoundingClientRect();
        return a.bottom <= f.top; }"""), "o aviso do cadastro fica sobre o frete")
    conferir(pg.inner_text("[data-k=pt-origem]").endswith("Escolha os produtos abaixo."), "cliente novo: " + pg.inner_text("[data-k=pt-origem]"))
    conferir(pg.inner_text("[data-k=pt-produto] option:first-child") == "Escolha o produto", "a caixa de produtos diz Outro produto sem nenhum item")
    # 4. desfazer
    pg.click("[data-k=pt-cadastrado-desfazer]")
    pg.wait_for_timeout(700)
    # revisor (22/12): desfeito o cadastro, volta a Propostas, e não fica em "Cliente não encontrado"
    conferir(pg.evaluate("location.hash") == "#/propostas" and not pg.locator(".erro-tela").count(), "depois do Desfazer: " + pg.evaluate("location.hash"))
    pg.wait_for_selector("[data-k=pr-nova]")
    pg.click("[data-k=pr-nova]")
    pg.fill("[data-k=np-q]", "largo")
    conferir("Nenhum cliente com esse nome." in pg.inner_text("[data-k=np-lista]"), "depois do Desfazer, o cliente novo continua")
    # já é cliente: a proposta dele a um toque (usuária de teste, 22/12)
    pg.click("[data-k=np-cadastrar]")
    pg.fill("[data-k=cn-pessoa]", "Marta")
    pg.fill("[data-k=cn-tel]", "(00) 90000-0101")
    pg.click("[data-k=cn-ok]")
    pg.wait_for_selector("[data-k=cn-ja]")
    conferir(pg.inner_text("[data-k=cn-ja]") == "Montar a proposta de Empório Aurora", "botão: " + pg.inner_text("[data-k=cn-ja]"))
    conferir(not pequenos("[data-k=cn-ja]") and not cortados("[data-k=cn-ja]"), "Montar a proposta pequeno ou cortado")
    pg.click("[data-k=cn-ja]")
    pg.wait_for_timeout(600)
    conferir(pg.evaluate("location.hash") == "#/proposta/1", "não abriu a proposta da Empório Aurora")
    conferir(not erros, "console: %s" % erros[:2])
    conferir(not fora, "rede para fora: %s" % fora[:2])
    c.close()


def main():
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largo in (False, True):
            for tema in ("light", "dark"):
                rodar(b, largo, tema, falhas)
        b.close()
    for f in falhas:
        print("FALHOU", f)
    print("OK" if not falhas else "%d falhas" % len(falhas))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
