# Estado da fábrica: Vendas em Dia

Última atualização: 17/12/2026, 11h31, no fechamento da sessão das 10h (ajustes). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Tarefa 11: o que está pronto desde 16/12 (não cobrar quem pediu para não ser chamado, prazo de 2 dias úteis, e-mail da ficha) e o de 17/12: só conta como contato o que foi contato; a reunião não apaga o próximo passo; Tirar, foi engano; próximo passo sem data avisa. Da sessão das 10h: o painel diz quando falta a Bia mandar o e-mail e abre o rascunho no cliente certo; Fechar o dia avisa do que volta atrasado; a reunião confirmada aos poucos mostra tudo o que criou. Telas: Início, Tarefas, Clientes, Caixa de entrada, Reuniões e Números do mês.
- Tarefa 1, etapas 1, 2 e 7: registro e transcrições em `painel/privado/`; nome, telefone e e-mail que o painel reconhece saem antes da análise (agora também telefone falado ou com pontos e nome curto); uma régua só de cliente ativo.
- Tarefa 4, etapas 14 a 18 (Sala).
- Descoberta do Envio de Proposta, 8 itens: `descoberta/2026-12-16/proposta.md`. Nada entra na lista sem o sim dele.
- Fábrica nova no main: ele disse sim em 15/12 às 16h01, mas NÃO foi feito. A tarefa agendada e o CLAUDE.md proíbem enviar ao main. Combinar numa conversa com ele.

## Em andamento e onde parou

- Tarefa 1: a etapa 3 é uma pergunta ao Vini (abaixo, na fila); a 4 depende dela. A 5 só foi estudada, nada construído: a ideia é um programa em `agente-de-vendas/scripts/` que entrega o pedido do painel ao agente e confere a resposta (marcas, datas, trechos) antes de gravar em `sugestoes/entrada/`. O formato está em `painel/sugestoes/LEIA-ME.md`.
- Tarefa 12: falta só a etapa 8 (Bling real, depende da tarefa 1 e da conta de teste).
- Demonstração atualizada às 11h29 (versão 1797517744-b4e0) e Sala às 11h02 (versão 1797516157-78e1), as duas com tudo acima.

## Sobras abertas (idade em sessões)

- Resolver o problema e cumprir o combinado ainda parecem a mesma pergunta duas vezes (4; decisão da sessão: o painel pergunta, não adivinha; fica assim).
- Retorno que não coube na lista de hoje pode demorar um dia a mais para aparecer (Bela Casa, 08/12); o fechamento avisa (1).
- O aviso do rascunho não diz o dia da reunião ("a reunião foi ontem") (0).
- Depois de gravar um campo, o botão diz Confirmar o resto e a frase acima ainda diz Confirmar tudo; desfazer só o último campo esquece o que o primeiro criou (0).
- O Empório Aurora aparece em até quatro linhas no Fechar o dia (0).
- Proteção antes da análise: "caixas de dez, vinte, trinta e quarenta" vira marca de telefone (o valor volta na resposta); "11 98888,7777" e apelido ainda passam (0).
- Só anotar gravado antes de 17/12 segue contando como contato: não dá para separar (fica assim).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Se ele aprovar o Envio de Proposta: pôr na lista e perguntar em que lugar entra.
3. Senão, tarefa 1, etapa 5, pela ideia acima; antes, as sobras curtas da reunião. Não mexer em nenhum settings.json.

## Perguntas ao Vini

1. Em que lugar da lista entra o Envio de Proposta (tarefa 18)? Opções: A antes da tarefa 1 ou B depois dela. Recomendamos: A, porque a Bia usa todo dia.
2. Qual tela do dia fica? Opções: A Tarefas do painel ou B Meu dia do agente. Recomendamos: A, porque já junta e-mail, agenda e ficha.
3. O assistente pode usar o programa que confere a análise da reunião? Opções: A sim ou B ainda não. Recomendamos: A, porque nada errado chega ao painel.

Pendente dele, sem pressa: autorizar a conta Google de teste (`painel/docs/conectar-google-teste.md`).

Regras que seguem: enviar ao GitHub só depois da resposta do revisor; nada de hora que ainda não chegou; gravar o registro na hora de cada resposta; antes de entregar tela, rodar testes/navegador_todos.py (4 a 8 minutos) numa cópia à parte (git worktree); teste de navegador não gera a demonstração sozinho, rode ferramentas/gerar_demo.py antes; mexeu na lista, rodar de novo o teste da Sala. Publicar exige copiar o arquivo para a pasta de rascunho da sessão.
