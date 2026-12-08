#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
painel_protegido.py: monta o painel do modo protegido, com os nomes dos clientes, e grava só a versão cifrada.

Como funciona, tudo na memória do computador, sem arquivo intermediário:
  1. lê os mesmos arquivos de apoio que o painel.py lê (lista, placar, agenda, resumo, mensagens,
     para saber hoje), que no modo protegido trazem só o código do cliente (C0042);
  2. troca, só na memória, cada código conhecido por "Nome (C0042)", põe telefone e cidade nos cartões
     da lista e preenche o marcador {nome} das mensagens com o nome do cliente;
  3. roda o painel.py de sempre sobre esses dados, também na memória (o painel.py não sabe de nada disso
     e continua passando pelas regras fixas dele);
  4. cifra o HTML em AES-GCM de 256 bits (painel_senha.py) e grava em saidas/painel.html só o texto
     cifrado e uma tela de senha que decifra no navegador, sem internet.

Nenhuma cópia do painel em texto claro vai para o disco. Senha errada não mostra nada.
A saída no terminal não traz nome, telefone, e-mail nem cidade.

Para a pessoa abrir: dois cliques em saidas/painel.html e a senha definida no painel_senha.py.

ESTE ARQUIVO NÃO PODE SER ALTERADO PELO AGENTE. Só a Lumina altera.
"""
from __future__ import annotations

import argparse
import builtins
import contextlib
import html as html_mod
import importlib.util
import io
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import vendas_core as vc  # noqa: E402
import privado  # noqa: E402
import painel_senha  # noqa: E402

PROGRAMA_DO_PAINEL = os.path.join(AQUI, "painel.py")
SAIDA_PADRAO = os.path.join("saidas", "painel.html")
ENTRADAS = ("lista", "placar", "agenda", "resumo", "mensagens", "para_saber")
RE_CODIGO = re.compile(r"\bC\d{4,}\b")
MARCADOR = "{nome}"
CHAVES_DE_CODIGO = {"contato_id"}


# --------------------------------------------------------------------------- dados com nome, só na memória

class Pessoas:
    def __init__(self, dados: dict):
        self.p = dados.get("pessoas", {})
        self.usados, self.sem_nome = set(), set()

    def nome(self, codigo: str) -> str:
        pessoa = self.p.get(codigo)
        if not pessoa or not pessoa.get("nome"):
            self.sem_nome.add(codigo)
            return ""
        self.usados.add(codigo)
        return pessoa["nome"]

    def rotulo(self, codigo: str) -> str:
        n = self.nome(codigo)
        return f"{n} ({codigo})" if n else codigo

    def campo(self, codigo: str, campo: str) -> str:
        return (self.p.get(codigo) or {}).get(campo, "") or ""


def _trocar_codigos(texto: str, pessoas: Pessoas) -> str:
    def troca(m):
        cod = m.group(0)
        return pessoas.rotulo(cod) if cod in pessoas.p else cod
    return RE_CODIGO.sub(troca, texto)


def enriquecer(obj, pessoas: Pessoas):
    """Devolve uma cópia com os nomes no lugar dos códigos. Nada disso é gravado no disco."""
    if isinstance(obj, list):
        return [enriquecer(x, pessoas) for x in obj]
    if not isinstance(obj, dict):
        return _trocar_codigos(obj, pessoas) if isinstance(obj, str) else obj
    codigo = str(obj.get("contato_id") or "").strip()
    if not RE_CODIGO.fullmatch(codigo):
        codigo = str(obj.get("cliente") or "").strip() if RE_CODIGO.fullmatch(str(obj.get("cliente") or "").strip()) else ""
    conhecido = codigo in pessoas.p
    saida = {}
    for k, v in obj.items():
        if k in CHAVES_DE_CODIGO:
            saida[k] = v
        elif k == "cliente" and conhecido:
            saida[k] = pessoas.rotulo(codigo)
        elif k == "texto" and isinstance(v, str) and MARCADOR in v:
            nome = pessoas.nome(codigo) if conhecido else ""
            saida[k] = _trocar_codigos(v.replace(MARCADOR, nome) if nome else v, pessoas)
        else:
            saida[k] = enriquecer(v, pessoas)
    if conhecido and ("motivo" in obj or "frase" in obj):   # cartão da lista do dia
        for campo in ("telefone", "cidade"):
            valor = pessoas.campo(codigo, campo)
            if valor:
                saida[campo] = valor
    return saida


# --------------------------------------------------------------------------- painel.py na memória

def montar_html(opcoes: dict, pessoas: Pessoas, programa: str = PROGRAMA_DO_PAINEL) -> tuple:
    """Roda o painel.py com os dados enriquecidos, sem gravar nada. Devolve (html, o que o painel.py escreveu)."""
    entradas = {}
    for nome in ENTRADAS:
        caminho = opcoes.get(nome)
        if not caminho:
            continue
        try:
            with open(caminho, encoding="utf-8-sig") as f:
                entradas[os.path.abspath(caminho)] = json.dumps(enriquecer(json.load(f), pessoas), ensure_ascii=False)
        except (OSError, ValueError):
            pass   # o painel.py mostra o aviso de arquivo ausente ou quebrado, como sempre
    alvo = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(opcoes.get("saida") or SAIDA_PADRAO)),
                                        "_painel-em-memoria.html"))
    capturado = {}

    class Memoria(io.StringIO):
        def close(self):
            capturado["html"] = self.getvalue()
            super().close()

    real = builtins.open

    def abrir(arquivo, modo="r", *a, **kw):
        caminho = os.path.abspath(arquivo) if isinstance(arquivo, (str, bytes, os.PathLike)) else None
        if caminho == alvo:
            if "w" not in modo:
                raise OSError("o painel em memória só aceita gravação")
            return Memoria()
        if caminho in entradas and "r" in modo and "b" not in modo:
            return io.StringIO(entradas[caminho])
        return real(arquivo, modo, *a, **kw)

    spec = importlib.util.spec_from_file_location("painel_em_memoria", programa)
    modulo = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(modulo)
    except Exception:
        raise vc.ErroVendas("O programa do painel tem um problema e não abriu. Nenhum painel foi gerado. "
                            "Se houver mudança de painel em andamento, ela precisa ser restaurada.") from None
    modulo.open = abrir
    argv = []
    for nome in ("empresa", "hoje", "hora", "numeros", "mostrar", "config"):
        if opcoes.get(nome) not in (None, ""):
            argv += ["--" + nome.replace("_", "-"), str(opcoes[nome])]
    for nome in ENTRADAS:
        if opcoes.get(nome):
            argv += ["--" + nome.replace("_", "-"), opcoes[nome]]
    argv += ["--saida", alvo]
    escrito = io.StringIO()
    with contextlib.redirect_stdout(escrito):
        modulo.principal(argv)
    if not capturado.get("html"):
        raise vc.ErroVendas("O programa do painel não entregou a página. Nenhum painel foi gerado. Chame a Lumina.")
    if os.path.exists(alvo):   # nunca deveria existir; se existir, sai daqui
        os.remove(alvo)
    return capturado["html"], escrito.getvalue()


# --------------------------------------------------------------------------- arquivo cifrado

TELA = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; form-action 'none'; base-uri 'none'">
<meta name="referrer" content="no-referrer">
<title>Painel protegido</title>
<style>
body{font-family:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;background:#f4f6f7;color:#1d2b2f;margin:0}
main{max-width:30rem;margin:12vh auto;padding:2rem;background:#fff;border-radius:.8rem;box-shadow:0 1px 4px rgba(0,0,0,.12)}
h1{font-size:1.4rem;margin:0 0 .6rem}
p{line-height:1.5}
label{display:block;font-weight:700;margin:1.2rem 0 .4rem}
input{font:inherit;font-size:1.1rem;width:100%;box-sizing:border-box;padding:.6rem;border:2px solid #5b6b70;border-radius:.4rem}
button{font:inherit;font-weight:700;margin-top:1rem;padding:.6rem 1.6rem;border:0;border-radius:.4rem;background:#0f5c66;color:#fff;cursor:pointer}
#retorno{min-height:1.5rem;font-weight:700;color:#8a1c1c}
.faixa{background:#fff3cd;padding:.4rem .8rem;border-radius:.4rem;font-size:.9rem}
</style>
</head>
<body>
<main>
<p class="faixa">Protótipo em teste, acompanhado pela Lumina.</p>
<h1>Painel do dia: protegido por senha</h1>
<p>Gerado em __GERADO__. Este arquivo guarda o painel cifrado. Ele abre neste computador, sem internet, com a senha que você definiu.</p>
<form id="entrar" autocomplete="off">
<label for="senha">Senha do painel</label>
<input id="senha" type="password" autocomplete="current-password" required>
<button type="submit">Abrir o painel</button>
<p id="retorno" role="status" aria-live="polite"></p>
</form>
<p>Esqueceu a senha? Ela não pode ser recuperada. Quem cuida do computador define uma nova com o painel_senha.py, e o agente monta o painel de novo.</p>
</main>
<script type="application/json" id="dados-cifrados">__DADOS__</script>
<script>
(function () {
  'use strict';
  var dados = JSON.parse(document.getElementById('dados-cifrados').textContent);
  var retorno = document.getElementById('retorno');
  function bytes(texto) {
    var bruto = atob(texto), saida = new Uint8Array(bruto.length);
    for (var i = 0; i < bruto.length; i++) { saida[i] = bruto.charCodeAt(i); }
    return saida;
  }
  function abrir(senha) {
    var cod = new TextEncoder();
    if (!window.crypto || !window.crypto.subtle) { return Promise.reject(new Error('sem-crypto')); }
    var sub = window.crypto.subtle;
    return sub.importKey('raw', cod.encode(senha.normalize('NFC')), 'PBKDF2', false, ['deriveKey'])
      .then(function (base) {
        return sub.deriveKey({name: 'PBKDF2', salt: bytes(dados.sal), iterations: dados.iteracoes, hash: 'SHA-256'},
                             base, {name: 'AES-GCM', length: 256}, false, ['decrypt']);
      })
      .then(function (kek) {
        return sub.decrypt({name: 'AES-GCM', iv: bytes(dados.chave_nonce), additionalData: cod.encode(dados.aad_chave)},
                           kek, bytes(dados.chave_cifrada));
      })
      .then(function (bruta) { return sub.importKey('raw', bruta, 'AES-GCM', false, ['decrypt']); })
      .then(function (chave) {
        return sub.decrypt({name: 'AES-GCM', iv: bytes(dados.nonce), additionalData: cod.encode(dados.aad)},
                           chave, bytes(dados.cifrado));
      })
      .then(function (claro) { return new TextDecoder().decode(claro); });
  }
  document.getElementById('entrar').addEventListener('submit', function (ev) {
    ev.preventDefault();
    var campo = document.getElementById('senha');
    retorno.textContent = 'Abrindo...';
    abrir(campo.value).then(function (pagina) {
      campo.value = '';
      document.open();
      document.write(pagina);
      document.close();
    }, function (erro) {
      campo.value = '';
      retorno.textContent = (erro && erro.message === 'sem-crypto')
        ? 'Este navegador não consegue abrir o painel protegido. Tente com o Chrome, o Edge ou o Firefox atualizados.'
        : 'Senha errada. O painel não abriu.';
    });
  });
})();
</script>
</body>
</html>
"""


def pagina_cifrada(pacote: dict, gerado: str) -> str:
    dados = json.dumps(pacote, ensure_ascii=True).replace("<", "\\u003c")
    return TELA.replace("__GERADO__", html_mod.escape(gerado)).replace("__DADOS__", dados)


def gravar_cifrado(caminho: str, conteudo: str):
    """Grava o arquivo cifrado de uma vez. O provisório também só tem texto cifrado e é trocado no fim."""
    pasta = os.path.dirname(os.path.abspath(caminho))
    os.makedirs(pasta, exist_ok=True)
    provisorio = os.path.join(pasta, "_" + os.path.basename(caminho) + ".novo")
    try:
        with open(provisorio, "w", encoding="utf-8") as f:
            f.write(conteudo)
        os.replace(provisorio, caminho)
    finally:
        if os.path.exists(provisorio):
            os.remove(provisorio)


def gerar(opcoes: dict, projeto: str = ".") -> dict:
    painel_senha._cripto()                      # sem a biblioteca, para aqui, antes de qualquer coisa
    chave = painel_senha.ler_chave(projeto)     # sem senha definida, para aqui
    pessoas = Pessoas(privado.ler_pessoas(projeto))
    html, escrito = montar_html(opcoes, pessoas)
    pacote = painel_senha.cifrar(html, chave)
    gerado = f'{opcoes.get("hoje") or ""} {opcoes.get("hora") or ""}'.strip() or "agora"
    if opcoes.get("hoje"):
        d = vc.ler_data(opcoes["hoje"])
        gerado = f'{vc.fmt_data(d)} às {opcoes.get("hora") or ""}'.strip(" às")
    saida = opcoes.get("saida") or SAIDA_PADRAO
    gravar_cifrado(saida, pagina_cifrada(pacote, gerado))
    linhas = [l for l in escrito.splitlines() if l.startswith(("Blocos sem dados", "Atenção"))]
    return {"saida": os.path.abspath(saida), "clientes_com_nome": len(pessoas.usados),
            "codigos_sem_nome": len(pessoas.sem_nome), "linhas_do_painel": linhas}


def principal(argv=None):
    p = argparse.ArgumentParser(
        description=("Monta o painel do modo protegido: os nomes dos clientes entram só na memória e o arquivo\n"
                     "gravado em saidas/painel.html é cifrado (AES-GCM de 256 bits). Abre no navegador, sem internet,\n"
                     "com a senha definida pela pessoa no painel_senha.py. Aceita as mesmas opções do painel.py."),
        epilog=("Exemplo:\n"
                '  python3 scripts/painel_protegido.py --empresa "Nome da empresa" --hoje 2026-12-03 --hora 08:40 \\\n'
                "      --lista saidas/lista-do-dia-2026-12-03.json --placar saidas/placar-2026-11.json \\\n"
                "      --mensagens saidas/mensagens-2026-12-03.json --numeros clientes_ativos,clientes_que_compraram_no_mes,frequencia_media_pedidos_12m\n"
                "Nas mensagens, escreva {nome} onde vai o nome do cliente: o painel preenche no computador."),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--empresa", metavar="NOME", default="", help="nome da empresa, como está na ficha da empresa")
    p.add_argument("--hoje", metavar="DATA", help="data de hoje (AAAA-MM-DD ou DD/MM/AAAA)")
    p.add_argument("--hora", metavar="HH:MM", help='hora mostrada em "gerado em"')
    p.add_argument("--lista", metavar="ARQUIVO.json", help="lista do dia, saída do lista_diaria.py")
    p.add_argument("--placar", metavar="ARQUIVO.json", help="placar do mês, saída do placar.py")
    p.add_argument("--agenda", metavar="ARQUIVO.json", help="agenda do dia")
    p.add_argument("--resumo", metavar="ARQUIVO.json", help="resumo do dia, saída do resumo_periodo.py")
    p.add_argument("--mensagens", metavar="ARQUIVO.json", help="mensagens redigidas, com {nome} no lugar do nome")
    p.add_argument("--para-saber", metavar="ARQUIVO.json", dest="para_saber", help='prioridades e o "para saber hoje"')
    p.add_argument("--numeros", metavar="LISTA", help="os três números do placar, separados por vírgula")
    p.add_argument("--mostrar", metavar="N", type=int, default=None, help="quantos nomes da lista aparecem abertos")
    p.add_argument("--config", metavar="ARQUIVO.json", default=None, help="configuração de aparência (padrão: a do painel.py)")
    p.add_argument("--saida", metavar="ARQUIVO.html", default=SAIDA_PADRAO, help=f"onde gravar o painel cifrado (padrão: {SAIDA_PADRAO})")
    p.add_argument("--projeto", default=".", metavar="PASTA", help="pasta do projeto, onde fica a pasta privado (padrão: a atual)")
    args = p.parse_args(argv)
    opcoes = {k: v for k, v in vars(args).items() if k != "projeto"}
    r = gerar(opcoes, args.projeto)
    print(f"Painel protegido gravado em: {r['saida']}")
    print("Ele só abre com a senha do painel. O arquivo guarda o painel cifrado: sem a senha, não mostra nada.")
    for linha in r["linhas_do_painel"]:
        print(linha)
    if r["codigos_sem_nome"]:
        print(f"Atenção: {vc.plural(r['codigos_sem_nome'], 'código de cliente não tem nome', 'códigos de cliente não têm nome')} "
              "na pasta privado e apareceu só como código. Atualize os pedidos ou chame a Lumina.")
    return 0


if __name__ == "__main__":
    vc.executar(principal)
