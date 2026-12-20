"""Prepara a demonstração para publicar como página do Vendas em Dia (homologação).

Uso (dentro de painel/): python3 ferramentas/preparar_publicacao_demo.py
Gera /tmp/vendas-demo/index.html, igual à demo/painel-demo.html sem a política de
segurança embutida (a página publicada já tem a sua) e com a descrição da página.
"""
import os
import re

origem = os.path.join(os.path.dirname(__file__), "..", "demo", "painel-demo.html")
texto = open(origem, encoding="utf-8").read()
texto = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>\n', "", texto, count=1)
descricao = ('<meta name="claude:search" content="Demonstração do painel Vendas em Dia, em homologação, '
             'com dados fictícios. Mostra o dia da vendedora, a caixa de entrada, a agenda, os clientes, '
             'o funil, as reuniões e o placar, como um aplicativo de vendas para pequenas empresas.">')
if "claude:search" not in texto:
    texto = re.sub(r"(<title>[^<]*</title>)", r"\1\n" + descricao, texto, count=1)
os.makedirs("/tmp/vendas-demo", exist_ok=True)
open("/tmp/vendas-demo/index.html", "w", encoding="utf-8").write(texto)
print("/tmp/vendas-demo/index.html")
