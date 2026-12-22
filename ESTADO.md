# Estado da fábrica: Vendas em Dia

Última atualização: 22/12/2026, no fechamento da sessão das 10h (às 11h25). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 10h de 22/12 (tudo aprovado pelo revisor), tarefa 19 (privacidade):
  - Etapa 4: no e-mail, a cópia que o painel guarda (Caixa e ficha) perde a parte pessoal; o e-mail sai e fica inteiro no Gmail; o pedido de orçamento é visto no e-mail inteiro; a Caixa diz que o inteiro está no Gmail.
  - Etapa 5: na Agenda, evento com parte pessoal no título ou no local é recusado, com o aviso junto do campo; evento da Agenda dela fica inteiro lá e aparece sem a parte pessoal ("Compromisso pessoal" quando era todo pessoal); convite não sai com parte pessoal.
  - Etapa 8: telefone do cliente novo que forma um CPF é recusado; com o DDD entre parênteses passa.
- Da sessão das 04h de 22/12: tarefa 18 (cliente novo na proposta, Recomeçar na demonstração), tarefa 12 (Cumpri os três, Copiar, Anotar a conversa), tarefa 4, etapa 23, e tarefa 19, etapas 1 a 3 e pedido da nota.
- Já aprovado por você e fora do main (main parado): tarefas 11, 12, 18 e 4 até 21/12, e 1 (etapas 1, 2, 7 e parte da 5). Tarefa 1 (etapas 4 e 8) ainda espera você.
- Fábrica nova no main: você disse sim em 15/12, mas NÃO foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Tarefa 19: etapas 6 (combinados e eventos criados de reunião), 7 (calibrar o filtro) e 9 (CPF e CNPJ em texto livre, nova) a fazer.
- Tarefa 1: etapa 5 travada no settings.json; etapa 6 a fazer. Tarefas 12 e 18: falta a etapa 8 (Bling real). Tarefa 4: 25, 27 a 33 a fazer.
- Demonstração atualizada às 11h23 (1797949433-874c). Sala sem mudança nesta sessão.

## Sobras abertas (idade em sessões)

- Usuária de teste (0): no cliente novo, o aviso do CPF fica longe do campo do telefone (dá para usar o aviso junto do campo, de 9916c20) e o nome buscado cai no campo Loja; a marca "[trecho pessoal descartado]" soa como se a frase não tivesse saído (etapa 7); ela quer guardar "voltou da cirurgia" para tratar o cliente como gente (é o que o filtro impede: só muda com decisão do Vini).
- Usuária de teste (1): o aviso do Respondeu não oferece marcar a data anotada; o problema segue resolvido depois do Desfazer do Cumpri; Propostas: a antiga do mesmo cliente fica em cima.
- Revisor (1): uma palavra em comum basta para a tarefa ir junto na pergunta; o pedido da nota conta como cobrança; Sala: semana sem commit diz "não consegui ler"; o filtro tira "clientes diabéticos" (etapa 7). Revisor (0): o registro na ficha de antes de 22/12 segue inteiro (e-mail); a linha nova da Caixa não tem caso na demonstração.
- A confirmar: de onde vêm as tentativas de conexão com accounts.google.com nos testes; o conector GitHub do Vini tem get_commit.

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Sobras de idade 1 acima (não passam de duas sessões).
3. Tarefa 19, etapas 9 e 6; a 7 afrouxa o filtro em parte ("clientes diabéticos"): o que afrouxa vai ao Vini antes.

## Perguntas ao Vini

1. A tarefa 19 (privacidade) fica antes da tarefa 1? Opções: A sim ou B depois. Recomendamos: A, porque guarda dado sensível hoje.

Na fila: o teto de desconto do dono na proposta (até lá, sem desconto). Sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: painel em `agente-de-vendas/painel-do-vendedor/`; enviar ao GitHub só o commit aprovado (git push origin COMMIT:homologacao); commit só com testes passando; sem hora futura no registro (veja a hora antes de gravar); uma linha no registro a cada troca de tarefa, com etapas; navegador_todos numa cópia à parte (git worktree), sem rodar outros testes pesados ao mesmo tempo; gerar_demo.py no mesmo commit; web/app.js vem de web/js/ (ferramentas/montar_web.py); mexeu na lista, rode o teste da Sala; a usuária de teste roda pelo agente general-purpose com `.claude/agents/usuario-de-teste.md`; número para teste, calcule em Python antes de passar; fechamento com commit que começa com "Fechamento"; o envio leva os commits anteriores junto: commit devolvido só sobe junto com a correção já aprovada, e isso se escreve no diário.
