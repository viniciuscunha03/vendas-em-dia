# Estado da fábrica: Vendas em Dia

Última atualização: 22/12/2026, no fechamento da sessão das 04h (às 06h57). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 04h de 22/12 (tudo aprovado pelo revisor):
  - Tarefa 18: quem ainda não é cliente é cadastrado na Nova proposta e já recebe a proposta (sua decisão de 21/12); Propostas diz qual das duas propostas do mesmo cliente Tarefas cobra; a cobrança feita vai para Feito dizendo qual foi; na demonstração, falha inesperada oferece Recomeçar (seu recado do Pedido inválido).
  - Tarefa 12: depois do Resolvido, a tarefa da mesma entrega entra na pergunta (Cumpri os três ou Cumpri sem a tarefa); Copiar com o mesmo nome em Tarefas e na ficha; Anotar a conversa depois do Respondeu em Tarefas (usuária de teste: notas 4 e 5).
  - Tarefa 4, etapa 23: a Sala marca a conferir a tela cujo arquivo mudou num commit da semana (sua resposta "A sim" de 21/12).
  - Tarefa 19, nova, de privacidade (achado do revisor): o que ela escreve sobre o cliente perde a parte pessoal antes de ser guardado, e ela é avisada; passo e tarefa com dado sensível são recusados.
- Já aprovado por você e fora do main (main parado): tarefas 11, 12, 18 e 4 até 21/12, e 1 (etapas 1, 2, 7 e parte da 5). Tarefa 1 (etapas 4 e 8) ainda espera você.
- Fábrica nova no main: você disse sim em 15/12, mas NÃO foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Tarefa 19: etapa 4 em parte (pedido da nota feito e aprovado; o e-mail ainda é guardado sem o filtro e volta inteiro do Gmail a cada sincronização, decidir com o revisor); 5 a 8 a fazer.
- Tarefa 1: etapa 5 travada no settings.json; etapa 6 a fazer. Tarefas 12 e 18: falta a etapa 8 (Bling real). Tarefa 4: 25, 27 a 30 a fazer.
- Sala atualizada às 06h00 (1797930055-7428, com get_commit declarado). Demonstração às 06h22 (1797931350-2e49).

## Sobras abertas (idade em sessões)

- Usuária de teste (0): o aviso do Respondeu é apertado e não oferece marcar a data que ela anotou; o problema segue resolvido depois do Desfazer do Cumpri e a tela não diz; Propostas: a antiga do mesmo cliente fica em cima.
- Revisor (0): uma palavra em comum basta para a tarefa ir junto na pergunta; o pedido da nota conta como cobrança; o aviso guardado pode aparecer na tela seguinte por 7 segundos; Sala: semana sem commit diz "não consegui ler"; o aviso da parte pessoal é longo para o tempo do aviso; o filtro tira "clientes diabéticos" (tarefa 19, etapa 7).
- Teste instável (0): navegador_reunioes_lista.py falha às vezes no navegador_todos com a máquina ocupada (dica da primeira vez em 960 px); achar a causa.
- A confirmar no navegador do Vini: o conector GitHub dele tem get_commit (sem ele, a Sala diz "só pelo registro").

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Tarefa 19, etapas 4 a 7 (privacidade pesa mais).
3. Sobras de idade 0 acima, com teste que falha sem a mudança.

## Perguntas ao Vini

1. A tarefa 19 (privacidade) fica antes da tarefa 1? Opções: A sim ou B depois. Recomendamos: A, porque guarda dado sensível hoje.

Na fila: o teto de desconto do dono na proposta (até lá, sem desconto). Sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: painel em `agente-de-vendas/painel-do-vendedor/`; enviar ao GitHub só o commit aprovado (git push origin COMMIT:homologacao); commit só com testes passando; sem hora futura no registro (veja a hora antes de gravar); uma linha no registro a cada troca de tarefa, com etapas; navegador_todos numa cópia à parte (git worktree), sem rodar outros testes pesados ao mesmo tempo; gerar_demo.py no mesmo commit; web/app.js vem de web/js/; mexeu na lista, rode o teste da Sala; a usuária de teste roda pelo agente general-purpose com `.claude/agents/usuario-de-teste.md`; fechamento com commit que começa com "Fechamento"; o envio leva os commits anteriores junto: commit devolvido só sobe junto com a correção já aprovada, e isso se escreve no diário.
