#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ensaio.py: ensaio de ponta a ponta do Vendas em Dia com dados sintéticos.

Copia o projeto para uma pasta temporária e roda, lá dentro, os mesmos comandos que as
skills usam, com os caminhos padrão. A pasta do projeto não é alterada.
Passos 1 a 10: modo simples. O conector do Bling é simulado: as páginas sintéticas são
entregues de 100 em 100, da mais nova para a mais antiga, como o conector faz.
Passo 11: modo protegido, de ponta a ponta, numa segunda cópia. O Bling é o servidor falso
local (testes/servidor_bling_falso.py), com HTTPS; a pessoa que conecta o Bling e define a
senha é simulada pelas funções dos scripts, porque o ensaio não tem terminal.
Passo 12: a tela Meu dia, nas duas cópias: plano do dia, tela gerada (cifrada no modo protegido)
e a tradução do resumo que a tela copia.

Rodar, a partir da pasta do projeto:  python3 testes/ensaio.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJETO = os.path.dirname(AQUI)
HOJE = "2026-12-03"
BASE = "base/base-de-acompanhamento.xlsx"


def main():
    tmp = tempfile.mkdtemp(prefix="ensaio-vendas-")
    proj = os.path.join(tmp, "vendas-em-dia")
    shutil.copytree(PROJETO, proj, ignore=shutil.ignore_patterns("__pycache__", "sinteticos"))
    sint = os.path.join(tmp, "sinteticos")
    falhas = []

    def rodar(titulo, *args, espera=0, mostrar=40, cwd=None, env=None):
        p = subprocess.run([sys.executable] + list(args), cwd=cwd or proj, capture_output=True, text=True, encoding="utf-8",
                           env=env)
        print(f"\n=== {titulo}\n$ python3 {' '.join(args)}")
        saida = (p.stdout + p.stderr).rstrip().splitlines()
        print("\n".join(saida[:mostrar]))
        if len(saida) > mostrar:
            print(f"(... mais {len(saida) - mostrar} linhas)")
        if p.returncode != espera:
            falhas.append(titulo)
            print(f"FALHOU: código {p.returncode}, esperado {espera}")
        return p

    # 0. dados sintéticos
    sys.path.insert(0, os.path.join(proj, "scripts"))
    sys.path.insert(0, os.path.join(proj, "testes"))
    import gerar_sinteticos
    info = gerar_sinteticos.gerar(sint)
    print("=== 0. Dados sintéticos gerados (semente fixa)")
    print(json.dumps({k: v for k, v in info.items() if k != "pasta"}, ensure_ascii=False))

    # 1. base
    os.remove(os.path.join(proj, BASE))
    rodar("1. Criar a base", "scripts/criar_base.py", "--saida", BASE)
    shutil.copy(os.path.join(sint, "base-sintetica.xlsx"), os.path.join(proj, BASE))
    print("(a base modelo foi trocada pela base sintética, que já tem contatos registrados)")

    # 2. atualizar pedidos, com o conector simulado
    rodar("2a. Pedidos: status antes", "scripts/pedidos_bling.py", "status", "--hoje", HOJE)
    p = rodar("2b. Pedidos: plano", "scripts/pedidos_bling.py", "plano", "--base", BASE, "--hoje", HOJE, "--json", mostrar=14)
    plano = json.loads(p.stdout)
    par = plano["parametros"]
    itens, vistos = [], set()
    pasta_json = os.path.join(sint, "pedidos_json")
    for nome in sorted(os.listdir(pasta_json)):
        with open(os.path.join(pasta_json, nome), encoding="utf-8") as f:
            for it in json.load(f)["data"]:
                if it["id"] not in vistos and par["dataInicial"] <= it["data"] <= par["dataFinal"]:
                    vistos.add(it["id"])
                    itens.append(it)
    itens.sort(key=lambda it: (it["data"], it["id"]), reverse=True)
    pagina = 0
    while True:
        pagina += 1
        fatia = itens[(pagina - 1) * par["limite"]: pagina * par["limite"]]
        with open(os.path.join(proj, "dados", "pedidos", "_recebido.json"), "w", encoding="utf-8") as f:
            f.write(json.dumps({"_meta": {"has_more": True}, "data": fatia}, ensure_ascii=False) + "\n---\nNota: texto do conector.")
        r = json.loads(subprocess.run([sys.executable, "scripts/pedidos_bling.py", "conferir", "--pagina", str(pagina), "--json"],
                                      cwd=proj, capture_output=True, text=True, encoding="utf-8", check=True).stdout)
        print(f"   conferir página {pagina}: {r['registros']} registros, continuar = {r['continuar']}")
        if not r["continuar"]:
            break
    rodar("2c. Pedidos: fechar", "scripts/pedidos_bling.py", "fechar", "--base", BASE)
    rodar("2d. Pedidos: status depois", "scripts/pedidos_bling.py", "status", "--hoje", HOJE)
    with open(os.path.join(proj, "dados", "estado.json"), encoding="utf-8") as f:
        print("dados/estado.json:", json.dumps(json.load(f), ensure_ascii=False))
    achou_doc = any("numeroDocumento" in open(os.path.join(proj, "dados", "pedidos", n), encoding="utf-8").read()
                    for n in os.listdir(os.path.join(proj, "dados", "pedidos")) if n.endswith(".json"))
    print("CPF/CNPJ nos arquivos de pedidos:", "ENCONTRADO" if achou_doc else "nenhum")
    if achou_doc:
        falhas.append("documento gravado")

    # 3. lista do dia
    lista = f"saidas/lista-do-dia-{HOJE}.json"
    rodar("3. Lista do dia", "scripts/lista_diaria.py", "--pedidos", "dados/pedidos/", "--base", BASE, "--hoje", HOJE,
          "--saida", lista, mostrar=16)
    with open(os.path.join(proj, lista), encoding="utf-8") as f:
        texto = f.read()
        primeiro = json.loads(texto)["lista"][0]
    print("CPF/CNPJ na lista:", "ENCONTRADO" if ("numeroDocumento" in texto or "/0001-" in texto) else "nenhum")

    # 4. registrar um contato, só simulando
    rodar("4. Registrar contato (simulação, nada é gravado)", "scripts/registrar_contato.py", "--base", BASE, "--hoje", HOJE,
          "--data", HOJE, "--contato-id", primeiro["contato_id"], "--cliente", primeiro["cliente"],
          "--motivo", primeiro["motivo"], "--canal", "WhatsApp", "--mensagem", "L1", "--respondeu", "sim",
          "--resposta", "Volta a comprar em janeiro", "--etapa", "Em retomada", "--proximo-passo", "Chamar de novo",
          "--data-proximo-contato", "12/01/2027", "--responsavel", "Responsável Teste", "--simular")

    # 5. placar do último mês fechado
    shutil.copy(os.path.join(sint, "partida.json"), os.path.join(proj, "dados", "medicao-de-partida.json"))
    rodar("5. Placar do último mês fechado", "scripts/placar.py", "--base", BASE, "--pedidos", "dados/pedidos/", "--hoje", HOJE,
          "--roteiro", "lojistas", "--partida", "dados/medicao-de-partida.json", "--saida", "saidas/placar-2026-11.json", mostrar=24)

    # 6. transcrição
    shutil.copy(os.path.join(proj, "testes", "exemplos", "reuniao-emporio-aurora.vtt"), os.path.join(proj, "reunioes", "entrada"))
    rodar("6. Transcrição de exemplo", "scripts/transcricao.py", "reunioes/entrada/reuniao-emporio-aurora.vtt", "--info")

    # 7. agenda
    shutil.copy(os.path.join(proj, "testes", "exemplos", "agenda.ics"), os.path.join(proj, "agenda", "agenda.ics"))
    rodar("7. Agenda de exemplo", "scripts/agenda_ics.py", "agenda/agenda.ics", "--dia", HOJE)

    # 8. conhecimento
    rodar("8a. Conhecimento: criar ficha", "scripts/conhecimento.py", "criar-ficha", "--contato-id", "1501", "--nome", "Empório Aurora")
    rodar("8b. Conhecimento: acrescentar uma linha", "scripts/conhecimento.py", "anotar", "--contato-id", "1501",
          "--secao", "combinados", "--quem-disse", "cliente", "--texto", "Enviar a tabela nova", "--quem-deve", "nos",
          "--prazo", "04/12/2026", "--origem", "reunião de 03/12/2026, arquivo reuniao-emporio-aurora.vtt", "--data", HOJE)
    rodar("8c. Conhecimento: listar", "scripts/conhecimento.py", "listar")
    rodar("8d. Conhecimento: pendências", "scripts/conhecimento.py", "pendencias", "--data", HOJE)

    # 9. painel visual, só leitura, com o que os passos anteriores geraram
    for nome, args in (("agenda", ["scripts/agenda_ics.py", "agenda/agenda.ics", "--dia", HOJE]),
                       ("resumo", ["scripts/resumo_periodo.py", "--base", BASE, "--dia", HOJE, "--hoje", HOJE])):
        r = subprocess.run([sys.executable] + args, cwd=proj, capture_output=True, text=True, encoding="utf-8")
        with open(os.path.join(proj, "saidas", f"{nome}-{HOJE}.json"), "w", encoding="utf-8") as f:
            f.write(r.stdout)
    args_do_painel = ["--empresa", "Empresa de Teste", "--hoje", HOJE, "--hora", "08:40",
                      "--lista", lista, "--placar", "saidas/placar-2026-11.json", "--agenda", f"saidas/agenda-{HOJE}.json",
                      "--resumo", f"saidas/resumo-{HOJE}.json",
                      "--numeros", "clientes_ativos,clientes_que_compraram_no_mes,frequencia_media_pedidos_12m"]
    rodar("9. Painel visual do dia", "scripts/painel.py", *args_do_painel)
    with open(os.path.join(proj, "saidas", "painel.html"), encoding="utf-8") as f:
        pagina = f.read()
    print("Painel:", len(pagina.encode("utf-8")) // 1024, "KB;", pagina.count('<li class="cartao"'), "cartões de contato;",
          "recurso externo:", "ENCONTRADO" if "http" + "://" in pagina or "https" + "://" in pagina else "nenhum;",
          "CPF/CNPJ:", "ENCONTRADO" if ("numeroDocumento" in pagina or "/0001-" in pagina) else "nenhum")
    if "://" in pagina or "numeroDocumento" in pagina or "/0001-" in pagina:
        falhas.append("painel com recurso externo ou documento")

    # 10. evolução do painel: ajustar uma configuração, desfazer, guardar versão, conferir, prévia e restaurar
    def ler_bytes(*partes):
        with open(os.path.join(proj, *partes), "rb") as f:
            return f.read()

    def conferir_que(titulo, certo):
        print(f"   {titulo}:", "sim" if certo else "NÃO")
        if not certo:
            falhas.append(titulo)

    painel_de_fabrica, codigo_de_fabrica = ler_bytes("saidas", "painel.html"), ler_bytes("scripts", "painel.py")
    rodar("10a. Ajustar o painel: mudar a cor", "scripts/painel_config.py", "mudar", "cor", "azul")
    rodar("10b. Painel com a cor nova", "scripts/painel.py", *args_do_painel, mostrar=3)
    conferir_que("painel saiu com a cor azul", b"--destaque:#1d4f91" in ler_bytes("saidas", "painel.html"))
    rodar("10c. Desfazer o ajuste", "scripts/painel_config.py", "desfazer")
    rodar("10d. Painel depois de desfazer", "scripts/painel.py", *args_do_painel, mostrar=3)
    conferir_que("painel voltou a ser idêntico ao de fábrica", ler_bytes("saidas", "painel.html") == painel_de_fabrica)
    # o conferir roda os testes do painel, que usam os dados sintéticos da pasta de testes
    shutil.copytree(sint, os.path.join(proj, "testes", "sinteticos", "dados"))
    rodar("10e. Guardar a versão do painel", "scripts/painel_versoes.py", "guardar", "--descricao", "ensaio do trilho, sem mudança de verdade")
    rodar("10f. Conferir as regras fixas e os testes do painel", "scripts/painel_versoes.py", "conferir")
    rodar("10g. Prévia com os mesmos dados", "scripts/painel_versoes.py", "previa", *args_do_painel)
    conferir_que("prévia gravada à parte e igual ao painel (o código não mudou)",
                 ler_bytes("saidas", "painel-previa.html") == painel_de_fabrica == ler_bytes("saidas", "painel.html"))
    rodar("10h. Promover sem mudança é recusado", "scripts/painel_versoes.py", "promover", espera=2)
    rodar("10i. Restaurar a versão guardada", "scripts/painel_versoes.py", "restaurar")
    conferir_que("painel.py igual ao de antes, byte a byte", ler_bytes("scripts", "painel.py") == codigo_de_fabrica)
    rodar("10j. Situação no fim", "scripts/painel_versoes.py", "situacao")

    ensaio_protegido(tmp, sint, rodar, conferir_que)
    ensaio_meu_dia(tmp, rodar, conferir_que)

    print("\n=== RESULTADO DO ENSAIO:", "tudo rodou" if not falhas else "FALHAS: " + ", ".join(falhas))
    shutil.rmtree(tmp, ignore_errors=True)
    return 1 if falhas else 0


def ensaio_protegido(tmp, sint, rodar, conferir_que):
    """Passo 11: o mesmo dia de trabalho no modo protegido, com o Bling falso."""
    import conectar_bling
    import painel_senha
    import privado
    import servidor_bling_falso as sbf
    from fontes import bling_api

    proj = os.path.join(tmp, "vendas-em-dia-protegido")
    shutil.copytree(PROJETO, proj, ignore=shutil.ignore_patterns("__pycache__", "sinteticos"))
    # o Bling falso recebe os mesmos pedidos sintéticos, com documento e telefone de mentira
    pedidos, vistos, contatos = [], set(), {}
    pasta_json = os.path.join(sint, "pedidos_json")
    for nome in sorted(os.listdir(pasta_json)):
        with open(os.path.join(pasta_json, nome), encoding="utf-8") as f:
            for it in json.load(f)["data"]:
                if it["id"] not in vistos:
                    vistos.add(it["id"])
                    pedidos.append(it)
                    cid = str(it["contato"]["id"])
                    contatos[cid] = {"id": it["contato"]["id"], "nome": it["contato"].get("nome", ""),
                                     "celular": "(00) 9" + cid[-4:].rjust(4, "0") + "-0000", "email": f"c{cid}@exemplo.invalid",
                                     "endereco": {"geral": {"municipio": "Cidade Sintética"}}}
    srv = sbf.ServidorFalso(os.path.join(tmp, "certs"), pedidos, contatos)
    srv.__enter__()
    try:
        env = dict(os.environ, SSL_CERT_FILE=srv.ca)
        print("\n=== 11. MODO PROTEGIDO, de ponta a ponta")
        rodar("11a. Base nova (sai no modo protegido)", "scripts/criar_base.py", "--saida", BASE, "--forcar", cwd=proj)
        # a pessoa conecta o Bling no terminal dela: aqui, as mesmas funções, com o navegador simulado
        ctx = bling_api.contexto_ssl()
        ctx.load_verify_locations(srv.ca)
        conectar_bling.trocar_e_guardar(proj, sbf.CLIENT_ID, sbf.CLIENT_SECRET, sbf.CODIGO_BOM, contexto=ctx,
                                        token_url=srv.url_token, api_url=srv.url_api)
        painel_senha.gravar_chave(proj, painel_senha.nova_chave("senha do ensaio protegido"))
        print("   (a pessoa conectou o Bling e definiu a senha do painel: simulado, sem terminal)")
        rodar("11b. Situação da pasta privado", "scripts/privado.py", "situacao", cwd=proj)
        rodar("11c. Pedidos pela API, no computador", "scripts/atualizar_pedidos.py", "ler", "--base", BASE, "--hoje", HOJE,
              "--contatos", "200", cwd=proj, env=env)
        rodar("11d. Pedidos: status", "scripts/pedidos_bling.py", "status", "--hoje", HOJE, cwd=proj)
        lista = f"saidas/lista-do-dia-{HOJE}.json"
        rodar("11e. Lista do dia (só códigos)", "scripts/lista_diaria.py", "--pedidos", "dados/pedidos/", "--base", BASE,
              "--hoje", HOJE, "--saida", lista, mostrar=8, cwd=proj)
        p = rodar("11f. Busca pelo nome devolve só o código", "scripts/buscar_cliente.py", "procurar", "--nome", "Cliente 100", cwd=proj)
        codigo = p.stdout.strip().rstrip(".").split()[-1]
        rodar("11g. Registro pelo código (simulação)", "scripts/registrar_contato.py", "--base", BASE, "--hoje", HOJE,
              "--contato-id", codigo, "--motivo", "cliente parado", "--canal", "WhatsApp", "--mensagem", "L1",
              "--respondeu", "não", "--simular", cwd=proj)
        rodar("11h. Placar do último mês fechado", "scripts/placar.py", "--base", BASE, "--pedidos", "dados/pedidos/",
              "--hoje", HOJE, "--roteiro", "lojistas", "--saida", "saidas/placar-2026-11.json", mostrar=6, cwd=proj)
        with open(os.path.join(proj, "saidas", f"mensagens-{HOJE}.json"), "w", encoding="utf-8") as f:
            json.dump({"mensagens": [{"contato_id": codigo, "cliente": codigo, "modelo": "L1",
                                      "texto": "Oi, {nome}, tudo bem? Faz um tempo que não conversamos."}]}, f, ensure_ascii=False)
        rodar("11i. Painel protegido", "scripts/painel_protegido.py", "--empresa", "Empresa de Teste", "--hoje", HOJE,
              "--hora", "08:40", "--lista", lista, "--placar", "saidas/placar-2026-11.json",
              "--mensagens", f"saidas/mensagens-{HOJE}.json", cwd=proj)
        # conferências
        with open(os.path.join(proj, lista), encoding="utf-8") as f:
            lp = json.load(f)
        # comparação justa: o modo simples com a mesma base vazia e os mesmos pedidos
        base_simples = os.path.join(tmp, "base-simples-vazia.xlsx")
        rodar("11j. Mesma lista no modo simples, para comparar", "scripts/criar_base.py", "--saida", base_simples, "--modo", "simples",
              cwd=proj, mostrar=2)
        lista_simples = os.path.join(tmp, "lista-simples.json")
        rodar("11k. Lista no modo simples, base vazia, mesmos pedidos", "scripts/lista_diaria.py", "--pedidos",
              os.path.join(sint, "pedidos_json"), "--base", base_simples, "--hoje", HOJE, "--saida", lista_simples, cwd=proj, mostrar=3)
        with open(lista_simples, encoding="utf-8") as f:
            ls = json.load(f)
        pessoas = privado.ler_pessoas(proj)["pessoas"]
        conferir_que("lista igual à do modo simples, salvo o nome trocado pelo código",
                     [(i["ordem"], i["motivo"], i["dias_sem_pedido"], i["valor_na_janela"], pessoas[i["contato_id"]]["nome"])
                      for i in lp["lista"]]
                     == [(i["ordem"], i["motivo"], i["dias_sem_pedido"], i["valor_na_janela"], i["cliente"]) for i in ls["lista"]])
        vazou = []
        for pasta in ("dados", "saidas", "conhecimento"):
            for raiz, _, nomes in os.walk(os.path.join(proj, pasta)):
                for n in nomes:
                    with open(os.path.join(raiz, n), "rb") as f:
                        conteudo = f.read()
                    if b"Cliente 0" in conteudo or b"Cliente 1" in conteudo or b"exemplo.invalid" in conteudo:
                        vazou.append(os.path.relpath(os.path.join(raiz, n), proj))
        conferir_que("nenhum nome, e-mail ou telefone em dados/, saidas/ e conhecimento/", not vazou)
        with open(os.path.join(proj, "saidas", "painel.html"), encoding="utf-8") as f:
            cifrado = f.read()
        import re
        pacote = json.loads(re.search(r'id="dados-cifrados">(.*?)</script>', cifrado, re.S).group(1))
        claro = painel_senha.decifrar(pacote, "senha do ensaio protegido")
        conferir_que("painel cifrado: sem nome no arquivo e com os nomes depois de decifrar",
                     "Cliente 100" not in cifrado and "Cliente 100" in claro and "Oi, Cliente 100, tudo bem?" in claro)
        print(f"   Bling falso recebeu {len(srv.estado.requisicoes)} requisições; pedidos no servidor: {len(pedidos)}")
    finally:
        srv.__exit__()


def ensaio_meu_dia(tmp, rodar, conferir_que):
    """Passo 12: a tela Meu dia, no modo simples (cópia do passo 9) e no protegido (cópia do passo 11)."""
    import re
    import painel_senha
    print("\n=== 12. TELA MEU DIA, nos dois modos")
    for modo, pasta, letra in (("simples", "vendas-em-dia", "a"), ("protegido", "vendas-em-dia-protegido", "e")):
        proj = os.path.join(tmp, pasta)
        lista, plano = f"saidas/lista-do-dia-{HOJE}.json", f"saidas/plano-do-dia-{HOJE}.json"
        r = subprocess.run([sys.executable, "scripts/resumo_periodo.py", "--base", BASE, "--dia", HOJE, "--hoje", HOJE], cwd=proj,
                           capture_output=True, text=True, encoding="utf-8")
        with open(os.path.join(proj, "saidas", f"resumo-{HOJE}.json"), "w", encoding="utf-8") as f:
            f.write(r.stdout)
        args = ["scripts/plano_do_dia.py", "montar", "--empresa", "Empresa de Teste", "--vendedor", "Responsável Teste", "--hoje", HOJE,
                "--hora", "08:40", "--jornada", "08:00-18:00", "--almoco", "12:00-13:00", "--lista", lista,
                "--resumo", f"saidas/resumo-{HOJE}.json", "--placar", "saidas/placar-2026-11.json",
                "--numeros", "clientes_ativos,clientes_que_compraram_no_mes,frequencia_media_pedidos_12m"]
        if modo == "simples":
            args += ["--agenda", f"saidas/agenda-{HOJE}.json"]
        else:
            args += ["--sem-agenda", "--mensagens", f"saidas/mensagens-{HOJE}.json"]
        chr_ = ord(letra)
        rodar(f"12{chr(chr_)}. Plano do dia ({modo})", *args, mostrar=12, cwd=proj)
        rodar(f"12{chr(chr_ + 1)}. Tela Meu dia ({modo})", "scripts/meu_dia.py", "--plano", plano, mostrar=6, cwd=proj)
        p = rodar(f"12{chr(chr_ + 2)}. Resumo colado da tela traduzido ({modo})", "scripts/plano_do_dia.py", "traduzir", "--plano", plano,
                  "--texto", "Resumo do meu dia, 03/12, plano das 08:40, Responsável Teste. Feitos: 1. Sem resposta: 2. Adiados para amanhã: 3.",
                  mostrar=0, cwd=proj)
        trad = json.loads(p.stdout)
        print("   ações traduzidas:", ", ".join(f"{a['n']} {a['resultado']} {a.get('contato_id', '')} ({a.get('motivo_do_registro', a['tipo'])})"
                                             for a in trad["acoes"]))
        conferir_que(f"resumo colado confere com o plano guardado ({modo})", trad["confere"] and len(trad["acoes"]) == 3)
        with open(os.path.join(proj, plano), encoding="utf-8") as f:
            texto_plano = f.read()
        with open(os.path.join(proj, "saidas", "meu-dia.html"), encoding="utf-8") as f:
            tela = f.read()
        if modo == "simples":
            conferir_que("Meu dia simples: sem senha, com o plano embutido e sem recurso externo",
                         "dados-cifrados" not in tela and "/*PLANO*/" in tela and "https://" not in tela)
        else:
            pacote = json.loads(re.search(r'id="dados-cifrados">(.*?)</script>', tela, re.S).group(1))
            claro = painel_senha.decifrar(pacote, "senha do ensaio protegido")
            conferir_que("Meu dia protegido: plano só com códigos, arquivo cifrado sem nome e com os nomes depois de decifrar",
                         "Cliente 1" not in texto_plano and "Cliente 0" not in texto_plano and re.search(r'"titulo": "C\d{4}"', texto_plano)
                         and "Cliente 1" not in tela and "Cliente 0" not in tela and ("Cliente 1" in claro or "Cliente 0" in claro))


if __name__ == "__main__":
    sys.exit(main())
