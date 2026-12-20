# Vendas em Dia

Protótipo da Lumina. Tudo aqui usa dados fictícios. Nenhum dado de cliente real entra neste repositório.

## O que tem em cada pasta

| Pasta | O que é | Como ver |
|---|---|---|
| `agente-de-vendas/painel-do-vendedor/` | O painel do vendedor (Hoje, Caixa de entrada, Agenda, Reuniões, Clientes, Funil, Números, Conexões) | Abra `agente-de-vendas/painel-do-vendedor/demo/painel-demo.html` no navegador, ou rode `python3 app.py` dentro da pasta |
| `agente-de-vendas/` | O agente do Claude Code com a rotina do vendedor, o modo protegido e a ligação com o Bling | Guia em `agente-de-vendas/implantacao/primeiro-uso-modo-protegido.md` |
| `sala-de-comando/` | A Sala de comando, onde a Lumina acompanha os agentes que desenvolvem o produto | Abra `sala-de-comando/maquete.html` no navegador (maquete, dados fictícios) |

## Ramos

- `main`: o que foi aprovado pelo Vini. Só muda com aprovação dele.
- `homologacao`: onde os agentes trabalham. Cada entrega vira um pedido de aprovação (pull request) para o `main`.

## Regras da homologação

1. Só dados fictícios e conectores simulados.
2. Nenhuma senha, chave ou credencial real neste repositório.
3. Nada entra no `main` sem aprovação.
4. Os testes de regras fixas não podem ser alterados pelos agentes.
