---
name: sessao-de-construcao
description: Método da fábrica de sistemas da Lumina para uma sessão longa de construção ou de ajustes. Use quando uma tarefa agendada pedir uma sessão, ou quando for construir qualquer coisa no projeto.
---
# Sessão de construção

Uma sessão só constrói o produto inteiro: programa, desenha as telas e faz as integrações, com o contexto todo na mão. Ninguém passa bastão. Quem confere fica de fora e é chamado como agente: **revisor** (cada entrega), **usuario-de-teste** (cada tela que mudou) e **auditor** (uma vez por dia, na sessão que fecha o dia).

Antes de construir, carregue as skills `desenvolvimento`, `seguranca`, `design-usabilidade` e `regras-lumina`. Para bases e conversas fictícias, `cenarios-de-teste`.

## 1. Começar (até 10 minutos)

1. Ramo `homologacao`, versão mais recente. Anote a hora. Se a `lista-de-melhorias.md` tiver "PAUSA GERAL", só registre no diário e encerre.
2. Leia, nesta ordem: `ESTADO.md` (a passagem de bastão, uma página), o `documento-do-produto.md` se ainda não conhece o produto, e só a parte da `lista-de-melhorias.md` que vai mexer. Não leia o diário inteiro de dias anteriores: o que importa está no `ESTADO.md`.
3. Recados do Vini: leia os recados "a ler" da Sala de comando (artefato `63a5e9af-dc89-4576-9a8a-0f58c4b3eb12`, coleção `recados`, ferramentas de consultar e gravar dados do artefato). Aplique cada um, marque como "lido na sessão das HHh" e responda no diário em "### Respostas aos recados", uma linha por resposta: "- HH:MM, de sessao: <até 3 linhas>". "Aprovado pelo Vini: tarefa N" ou "tela X" muda o estado na lista. "Aprovado pelo Vini: parte pronta da tarefa N" vale só para a parte que o recado nomeia: ela sai de "esperando o Vini" no estado e o resto da tarefa segue como estava. Devolução vira o primeiro trabalho da sessão. Se a sessão não tiver as ferramentas da Sala, registre isso no diário.
4. Escreva no diário, em "## Sessão das HHh", o **objetivo da sessão** em até 3 linhas: o que estará pronto no fim. Siga a ordem da lista e o que o `ESTADO.md` indica como próximo.

## 2. Construir em ciclos

Repita até o objetivo ou até 15 minutos antes do fim da janela:

1. Pegue o próximo pedaço pequeno (cabe em 20 a 40 minutos).
2. Construa seguindo as skills. Teste que falha sem a mudança, rode todos os testes da pasta.
3. Se mudou tela: gere a demonstração (`python3 ferramentas/gerar_demo.py`, dentro de `agente-de-vendas/painel-do-vendedor/`) e chame o **usuario-de-teste** para o teste de verdade.
4. Chame o **revisor** com o que mudou (commits) e como ver. Devolvido: corrija na hora, sem abrir outra frente. Aprovado: a tarefa vai para "esperando o Vini" com o resumo do revisor. Na hora da resposta, não no fechamento: uma linha em `conversas.jsonl` com o veredito e o commit, e uma no `registro.jsonl` do revisor com `inicio` e `fim` daquela chamada.
5. Grave e envie ao `homologacao` a cada pedaço aprovado (traga o `homologacao` antes de enviar). Nunca envie ao `main`, nunca faça merge, nunca abra pedido de aprovação.
6. Uma linha em `diario/registro.jsonl` a cada mudança de atividade (formato em `diario/LEIA-ME.md`, `agente` = `sessao`, `revisor`, `usuario-de-teste` ou `auditor`) e uma linha curta em `diario/conversas.jsonl` a cada pedido, devolução ou decisão entre você e quem confere. É isso que o Vini vê ao vivo na Sala.

Sobras que o revisor ou o usuário de teste apontarem: resolva na mesma sessão se for pequeno; se não, anote na tarefa. Sobra não passa de duas sessões parada.

## 3. Publicar

- Demonstração mudou: `python3 ferramentas/preparar_publicacao_demo.py` (dentro de `agente-de-vendas/painel-do-vendedor/`) e publique `/tmp/vendas-demo/index.html` como `index.html` no artefato `02e23ec4-161b-4824-a4bd-f473e13c80bf`, com a versão atual como base.
- Sala mudou: siga `sala-de-comando/LEIA-ME.md`.
- Sem ferramenta de publicar: registre no diário que a página ficou desatualizada.

## 4. Fechar (últimos 15 minutos)

1. Reescreva o `ESTADO.md` inteiro (uma página, no formato que já está nele): o que ficou pronto e espera o Vini, o que está em andamento e onde parou, sobras abertas com a idade, próximo objetivo, perguntas ao Vini. É a única coisa que a próxima sessão lê com certeza.
2. Atualize as tarefas mexidas na `lista-de-melhorias.md` com o estado atual em uma ou duas frases. Não acumule histórico na lista: histórico fica no diário.
3. Diário: o que foi feito, testes, o que o revisor e o usuário de teste disseram, minutos (calculados em Python).
4. Se a tarefa agendada disser que esta sessão fecha o dia: chame o **auditor**, chame o **revisor** para a supervisão da Sala e escreva o "Boletim" no diário. Termine a resposta final com o boletim em até 8 linhas: o que ficou pronto, o que espera o Vini (perguntas no formato da regra 8 do CLAUDE.md), o que travou, o que o auditor apontou de grave, minutos. Sem fechar o dia: termine com 3 linhas.

## Sessão de descoberta (quando a lista pedir)

Não muda código. A sessão estuda o produto com os três olhares (desenvolvimento, segurança, design), chama o usuario-de-teste para viver um dia inteiro e o revisor para apontar riscos, e entrega em `descoberta/AAAA-MM-DD/` uma proposta de até 8 itens em ordem de prioridade, cada um com o problema, a evidência e o esforço. Entra na lista só com o sim do Vini.

Se algo falhar (teste, envio, GitHub, ferramenta), não esconda: diário e resumo final.
