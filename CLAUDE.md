# Vendas em Dia: regras do repositório

Protótipo do Vendas em Dia, produto da Lumina, construído pela **fábrica de sistemas da Lumina**. O dono do produto é o Vini. Ele não é programador: tudo o que for para ele é curto, em português simples, sem jargão.

## A fábrica (vale para qualquer sistema da Lumina)

Fica em `.claude/` e não fala de vendas: é o molde para os próximos sistemas.

- **Quem constrói:** uma sessão longa, que programa, desenha as telas e faz as integrações com o contexto inteiro. Método em `.claude/skills/sessao-de-construcao/SKILL.md`.
- **Skills (o como fazer):** `desenvolvimento`, `seguranca`, `design-usabilidade`, `regras-lumina`, `cenarios-de-teste` e `gerente`.
- **Agentes (o olhar de fora, em `.claude/agents/`):** `revisor` (cada entrega: código, segurança, usabilidade), `usuario-de-teste` (cada tela que mudou, vestindo a persona do produto) e `auditor` (uma vez por dia).

## O produto (só deste sistema)

- `documento-do-produto.md`: para quem é, o que resolve, princípios. Leia antes de construir.
- `produto/persona.md`: a Bia, usuária de teste. `produto/clientes-ficticios.md`: a Marta e o Rafael.
- `ESTADO.md`: onde a fábrica parou, em uma página. É a passagem de bastão entre sessões.
- `lista-de-melhorias.md`: as tarefas, na ordem do Vini.
- `agente-de-vendas/painel-do-vendedor/`, `agente-de-vendas/`, `cenarios/`, `sala-de-comando/`.
- `GERENTE.md`: o caderno do gerente.
- `arquivo/`: o que saiu de uso (agentes e skills antigos, lista completa até 11/12). Não use como regra.

## Regras que valem sempre

1. Só o ramo `homologacao`. O `main` está parado (decisão do Vini em 09/12 às 10h36): ninguém envia nada ao `main`, ninguém faz merge, ninguém abre pedido de aprovação. O Vini aprova ou devolve pela Sala de comando, e a aprovação só muda o estado da tarefa.
2. Só dados fictícios e conectores simulados. Nenhuma senha, chave, token ou credencial em arquivo nenhum.
3. Antes de entregar, rode os testes da pasta mexida:
   - `agente-de-vendas/painel-do-vendedor/`: `python3 -m unittest discover -s testes -t .` e, com navegador, `python3 testes/navegador.py`
   - `agente-de-vendas/`: `python3 -m unittest discover`
   - `sala-de-comando/`: `python3 sala-de-comando/testes/teste_sala.py`
   Teste falhando não vai para o revisor.
4. Nunca altere testes de regras fixas (`agente-de-vendas/testes/test_painel_regras.py`, `test_painel_mutacao.py`, `test_meu_dia_regras.py`, `test_meu_dia_mutacao.py`, `test_privacidade.py`) nem `.claude/settings.json` de nenhuma pasta. Se precisar, pare e pergunte ao Vini.
5. Padrão visual: o bloco DESIGN SYSTEM de `agente-de-vendas/painel-do-vendedor/web/estilo.css`, explicado em `agente-de-vendas/painel-do-vendedor/web/css/LEIA-ME-design.md`.
6. Português do Brasil, sem travessões (— ou –) e sem emoji. Contas sempre em Python.
7. Não invente fatos sobre APIs externas: documentação oficial com link, ou "a confirmar".
8. Decisões e perguntas ao Vini: skill `regras-lumina` (só decisão crítica, no máximo 3 por vez, uma linha cada, com recomendação).
9. Conectores (decisão do Vini em 08/12): só GitHub, tarefas agendadas (Claude Code Remote) e pesquisa e leitura na web. Os outros conectores da conta do Vini têm dados reais e estão proibidos no `.claude/settings.json`. Bling e Google de verdade só por contas de teste, com o sim do Vini.

## Onde registrar

- `ESTADO.md`: reescrito no fim de cada sessão.
- `lista-de-melhorias.md`: estado atual da tarefa em uma ou duas frases, sem acumular histórico.
- `diario/AAAA-MM-DD.md`: uma seção por sessão (objetivo, o que fez, testes, revisor, usuário de teste, respostas aos recados, minutos).
- `diario/registro.jsonl` e `diario/conversas.jsonl`: para a Sala de comando. Formato em `diario/LEIA-ME.md`.
