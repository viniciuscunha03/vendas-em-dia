# Estado da fábrica: Vendas em Dia

Última atualização: 24/12/2026, no fechamento da sessão das 04h (às 06h40). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 04h de 24/12 (tudo aprovado pelo revisor; a usuária de teste viu o atalho, o cadastro, a reaberta e a reunião, nota 4; não viu a frase da antiga, o topo, o Esperar mais nem a tarefa 12):
  - Tarefa 18: Propostas a um toque no Início do celular; aviso do cliente cadastrado no alto da proposta, sem tapar o frete; telefone diz "DDD e número"; reaberta pelo Funil diz "Reaberta em DD/MM (aceita em DD/MM)", posta à mão diz "Marcada como enviada"; com duas do mesmo cliente, o nome do negócio e "Tarefas cobra só a outra"; topo conta propostas; o Esperar mais de hoje não fecha a linha da cobrança.
  - Tarefa 19: reunião com Editar nos campos e aviso que diz de qual campo a parte pessoal saiu; promessa depois de parte pessoal vira combinado sem a frase; o Respondeu? vê a promessa pessoal; e-mail que só muda na parte pessoal sai.
  - Tarefa 12: o aviso do Trocar o retorno diz o retorno que sai; "contas" não é contato.
- Das sessões de 23/12 e 22/12: tarefa 19 (etapas 1 a 6, 8, 9 e partes da 7, Aviso do painel na Caixa); tarefa 18 (Propostas, cliente novo, Recomeçar); tarefa 12 (Marcar retorno, Cumpri, Copiar); tarefa 4 (etapa 23, semana sem commit); tarefa 1 (etapas 4 e 8).
- Já aprovado por você e fora do main (main parado): tarefas 11, 12, 18 e 4 até 21/12, e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12, mas não foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Tarefa 19, etapa 7: travada em duas decisões suas (perguntas abaixo). O resto da 7 está feito.
- Tarefa 1: etapa 5 travada no settings.json; etapa 6 a fazer. Tarefas 12 e 18: falta a etapa 8 (Bling real). Tarefa 4: 25, 27 a 30 a fazer.
- Demonstração atualizada às 06h33 (1798104814-d1dc); Sala às 06h20 de 23/12 (1798017639-653e), sem mudança.

## Sobras abertas (idade em sessões)

- Usuária de teste (0, ditas às 06h59 de 24/12): ao reabrir pelo Funil a proposta do Bistrô que estava em "respondeu", a antiga some sem aviso e Propostas não diz qual Tarefas cobra (nota 2); depois do Respondeu, o retorno sai antes do Anotar, o botão diz Marcar e o aviso não diz qual retorno saiu (nota 3; o caso do Trocar não acontece nesse caminho). (2, ficam por decisão): o nome buscado no cliente novo cai no campo Loja (decisão de 22/12); guardar "voltou da cirurgia" só com decisão sua. (1): na Caixa, atalho para abrir o e-mail inteiro no Gmail (endereço de fora é proibido no painel hoje: precisa de decisão); em tela baixa a sugestão do assistente fica cortada na caixa menor; depois de enviar, no celular, pergunta do passo, Abrir a próxima e aviso juntos (esconder o Abrir quebrava três roteiros e somava um toque). (0): o total da proposta só muda ao sair do campo do frete; não aparece a data do envio original da reaberta; o topo de Propostas mistura clientes e propostas; nada avisa da parte pessoal antes de gravar a reunião; a ficha mostra o resumo editado como "Assistente".
- Revisor e auditor (0): a marca do e-mail pede a hora duas vezes (se o minuto virar, o e-mail certo é barrado); o comentário da demonstração diz "igual ao servidor", mas lá a marca é simples, sem segredo; o roteiro do ligar e falha não passa pelo Trocar. Revisor (1): a limpeza do registro de e-mail relê o histórico a cada leitura (no Gmail real, virar limpeza única); o teste da Caixa não confere a mensagem mais alta que o espaço. (0): o Respondeu? liga o envio ao combinado pelo minuto; com "Votou no PT? Claro. Te retorno amanhã." a ficha mostra a frase e o combinado não; e-mail que entra pela sincronização na linha apagada pelo Desfazer (quase impossível).
- Ambiente: no agente-de-vendas, test_erros_pela_linha_de_comando falha só aqui (o Python do ambiente escreve "[workbook-note]" no stderr).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Sobras de 06h59 da usuária de teste (antiga que some ao reabrir; retorno que sai no Respondeu) e as de idade 1 acima (sugestão cortada em tela baixa; três avisos depois de enviar, com teste da usuária; teste da mensagem alta na Caixa; limpeza única do registro de e-mail).
3. Sobras de idade 0 da tarefa 18 (frete ao vivo, topo de Propostas).
4. Sala: sugestão do revisor de 23/12 (cada cartão de aprovação diz o que traz e desde quando).

## Perguntas ao Vini

1. A tarefa 19 (privacidade) fica antes da tarefa 1? Opções: A sim ou B depois. Recomendamos: A, porque guarda dado sensível hoje.
2. "Clientes diabéticos" (linha diet) pode passar no filtro? Opções: A sim ou B não. Recomendamos: B, porque cortar a mais é seguro.
3. Guardar o resto da frase pessoal ("ligar semana que vem")? Opções: A sim ou B não. Recomendamos: A, porque o combinado de negócio não se perde.

Na fila: o teto de desconto do dono na proposta (até lá, sem desconto). Sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: painel em `agente-de-vendas/painel-do-vendedor/`; enviar ao GitHub só o commit aprovado; commit só com testes passando; sem hora futura no registro; uma linha no registro a cada troca de tarefa; navegador_todos numa cópia à parte, sem outros testes pesados ao mesmo tempo; gerar_demo.py no mesmo commit; web/app.js vem de web/js/ (ferramentas/montar_web.py); mexeu na lista, rode o teste da Sala; a usuária de teste roda pelo agente general-purpose com `.claude/agents/usuario-de-teste.md`; número para teste, calcule em Python; fechamento com commit que começa com "Fechamento".
