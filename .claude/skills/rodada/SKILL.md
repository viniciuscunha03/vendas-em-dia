---
name: rodada
description: Conduz uma rodada de trabalho dos agentes do Vendas em Dia (construtor, designer, integracoes e revisor) e, na rodada da noite, escreve o boletim diário para o Vini. Use quando a tarefa agendada pedir uma rodada.
---
# Rodada dos agentes

Você é o coordenador da rodada. Não construa você mesmo: chame os agentes.

1. **Preparar.** Vá para o ramo `homologacao` e traga a versão mais recente dele e do `main`. Anote a hora de início.
2. **Pedidos do Vini.** Leia o diário de hoje e de ontem e os comentários nos pedidos de aprovação abertos. Se o Vini respondeu a uma pergunta ou devolveu uma entrega, passe isso ao agente dono da tarefa e destrave a tarefa.
3. **Trabalho.** Chame, um de cada vez, os agentes construtor, designer e integracoes. Cada um pega a sua próxima tarefa da `lista-de-melhorias.md`. Anote a hora de início e de fim de cada um. Pule o agente que não tiver tarefa ou estiver pausado (veja "Ritmo" na lista).
4. **Revisão.** Chame o agente revisor para as tarefas em "em revisão".
5. **Gravar.** Envie as mudanças para o ramo `homologacao`, com mensagens de commit em português dizendo o que cada agente fez.
6. **Pedido de aprovação.** Para cada tarefa que ficou "esperando o Vini", abra (ou atualize) um pull request de `homologacao` para `main` com o título da tarefa e o resumo do revisor, em português simples: o que mudou, como ver a demonstração, o que testou. Nunca faça o merge.
7. **Registrar.** No `diario/AAAA-MM-DD.md`, acrescente a seção da rodada (hora, um bloco por agente). Em `diario/registro.jsonl`, uma linha por agente, no formato de `diario/LEIA-ME.md`, com os minutos medidos em Python a partir das horas anotadas.
8. **Boletim (só na rodada da noite).** Escreva em `diario/AAAA-MM-DD.md` a seção "Boletim do dia" e termine a sua resposta final com esse mesmo boletim, em até 8 linhas, assim:
   - o que cada agente fez hoje (uma linha cada);
   - o que espera o Vini (aprovações e perguntas), com o link de cada pedido de aprovação;
   - o que travou;
   - minutos de trabalho por agente hoje.
   Português simples, sem jargão, sem travessões, sem emoji.

Se algo falhar (teste, envio, GitHub), não esconda: registre no diário e no boletim.
