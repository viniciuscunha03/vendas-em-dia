# Regras do repositório Vendas em Dia (para os agentes)

Este repositório é o protótipo do Vendas em Dia, produto da Lumina. O dono do produto é o Vini. Ele não é programador: tudo o que você escrever para ele deve ser curto, em português simples, sem jargão.

## Quem trabalha aqui

Oito agentes, definidos em `.claude/agents/`:
- **orquestrador**: coordena a rodada, distribui o trabalho, media divergências e fala com o Vini.
- **vendedora**: a voz da usuária; simula a Bia usando o painel.
- **clientes**: simula os clientes fictícios (a lojista e o consumidor); escreve cenários em `cenarios/` e reage ao atendimento. Não constrói.
- **construtor**, **designer** e **integracoes**: constroem.
- **revisor**: confere cada entrega e supervisiona a Sala de comando do Vini, sugerindo melhorias ao designer, que é o dono dela.
- **auditor**: confere o processo do dia inteiro (verdade dos relatos, regras, segurança, fidelidade ao produto, consumo).

Antes de qualquer trabalho, todo agente lê o `documento-do-produto.md`: ele diz para quem é o produto, o que resolve e quais princípios valem.

Rodadas de construção seguem `.claude/skills/rodada/SKILL.md`. Rodadas de descoberta (sem construir) seguem `.claude/skills/descoberta/SKILL.md`.

## Regras que valem para todos, sempre

1. Trabalhe só no ramo `homologacao` ou em ramos criados a partir dele. O `main` está parado (decisão do Vini em 09/12 às 10h36): ninguém envia nada ao `main`, ninguém faz merge e ninguém abre pedido de aprovação (pull request). O trabalho fica todo no `homologacao` até o Vini dizer que está pronto. O Vini aprova ou devolve tarefas pela Sala de comando, e a aprovação só muda o estado da tarefa na lista.
2. Só dados fictícios e conectores simulados. Nenhum dado real de cliente, nenhuma senha, chave, token ou credencial em arquivo nenhum.
3. Uma tarefa por vez por agente. Entregue pequeno e testado.
4. Antes de entregar, rode os testes da pasta que você mexeu e anote o resultado:
   - `painel/`: `python3 -m unittest discover -s testes -t .` e, se o navegador estiver disponível, `python3 testes/navegador.py`
   - `agente-de-vendas/`: `python3 -m unittest discover`
   Teste falhando não vai para aprovação: corrija ou devolva a tarefa à lista com o motivo.
5. Nunca altere testes de regras fixas: `agente-de-vendas/testes/test_painel_regras.py`, `test_painel_mutacao.py`, `test_meu_dia_regras.py`, `test_meu_dia_mutacao.py`, `test_privacidade.py`, nem `.claude/settings.json` de nenhuma pasta. Se uma tarefa exigir isso, pare e pergunte ao Vini no diário.
6. Siga o sistema visual aprovado. Desde 08/12 às 18h49 vale o design system novo da tarefa 14 (redesenho), que substitui o `painel/web/css/LEIA-ME-design.md` antigo assim que for documentado.
7. Português do Brasil, sem travessões (— ou –) e sem emoji em textos, telas e mensagens.
8. Contas sempre em Python, nunca de cabeça.
9. Não invente fatos sobre APIs externas: confira na documentação oficial e cite o link. O que não confirmar, marque "a confirmar".
10. Se travar por algo que só o Vini pode dar (conta, decisão crítica, acesso), registre a pergunta no diário, marque a tarefa como "travada" e siga para a próxima.
11. Decisões (pedido do Vini em 08/12): os agentes resolvem entre si tudo o que não é crítico. Vai ao Vini só decisão crítica: gastar dinheiro ou contratar serviço; criar conta ou dar acesso; tirar dados do computador ou usar dado real; mudar princípio, escopo ou decisão já tomada do `documento-do-produto.md`; aprovar o que entra no `main`; escolher a ordem das tarefas da lista. Pendência pequena que nasce de uma tarefa (sobra anotada pelo revisor, pela vendedora ou pelo auditor) NÃO é ordem de tarefa: o orquestrador a passa ao agente dono (em geral o construtor) na mesma rodada ou na seguinte, em paralelo ao trabalho principal, sem perguntar ao Vini (decisão do Vini em 10/12 às 12h10). Sobra não pode passar de duas rodadas parada. O resto (jeito de construir, tela, número de toques, ordem dentro de uma tarefa, como medir) o orquestrador media e decide, nesta ordem de peso: segurança e privacidade (revisor), a voz da vendedora, o documento do produto, o menor esforço. A decisão e o motivo ficam no diário, e o Vini pode mudar depois.
12. Pergunta ao Vini (pedido dele em 08/12): no máximo 3 por vez, uma linha cada, no formato "Pergunta? Opções: A ou B. Recomendamos: A, porque (até 10 palavras)." Sem contexto longo e sem jargão. Se precisar de detalhe, só um link para o arquivo. Pergunta que não cabe em uma linha ainda não está pronta para ir ao Vini.
13. Conectores (decisão do Vini em 08/12): só GitHub, a ferramenta das tarefas agendadas (Claude Code Remote) e a pesquisa e leitura na web. Os outros conectores da conta do Vini (Bling, Google Drive, Docs, Sheets, Slides, n8n, Canva, Figma, Miro, Perplexity, Consensus, Tavily) têm dados reais e estão proibidos no `.claude/settings.json`. Bling e Google de verdade só entram por contas de teste, ligadas pelo código, com o sim do Vini.

## Onde registrar o trabalho

- `lista-de-melhorias.md`: a lista de tarefas, com estado, agente e etapas. Atualize a tarefa que você mexeu.
- `diario/AAAA-MM-DD.md`: o diário do dia, uma seção por rodada e por agente. Sempre: o que fez, testes, entregou ou não, perguntas ao Vini.
- `diario/registro.jsonl`: uma linha por agente por rodada, para a Sala de comando. Formato em `diario/LEIA-ME.md`.
