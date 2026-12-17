# Estado da fábrica: Vendas em Dia

Última atualização: 17/12/2026, 07h33, no fechamento da sessão das 04h (construção). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Tarefa 11: o que está pronto desde 16/12 (não cobrar quem pediu para não ser chamado, prazo de 2 dias úteis, e-mail da ficha) e o de 17/12: só conta como contato o que foi contato; Fechar o dia diz quem ficou sem próximo passo e quais itens ficam; a reunião não apaga nem dá baixa no próximo passo; Tirar, foi engano; próximo passo sem data avisa; a tela pergunta se a resposta resolveu o próximo passo. Telas: Início, Tarefas, Clientes, Caixa de entrada, Reuniões e Números do mês.
- Tarefa 1, etapas 1, 2 e 7: registro e transcrições em `painel/privado/`; nome, telefone e e-mail que o painel reconhece saem antes da análise; uma régua só de cliente ativo.
- Tarefa 4, etapas 14 e 15 (Sala).
- Descoberta do Envio de Proposta, 8 itens: `descoberta/2026-12-16/proposta.md`. Nada entra na lista sem o sim dele.
- Fábrica nova no main: ele disse sim em 15/12 às 16h01, mas NÃO foi feito. A tarefa agendada e o CLAUDE.md proíbem enviar ao main. Combinar numa conversa com ele.

## Em andamento e onde parou

- Tarefa 1: a etapa 3 é uma pergunta ao Vini (abaixo, na fila); a 4 depende dela. A trava do agente só cobre a pasta privada do painel depois da etapa 4, e não alcança programa em Python.
- Tarefa 12: falta só a etapa 8 (Bling real, depende da tarefa 1 e da conta de teste).
- Gravar o registro na hora de cada resposta: hoje 19 linhas foram de uma vez, e a Sala ficou atrasada.
- Demonstração atualizada às 07h15 com tudo acima (versão 1797502556-08cb). A Sala não mudou de código.

## Sobras abertas (idade em sessões)

- Resolver o problema e cumprir o combinado ainda parecem a mesma pergunta duas vezes (3; decisão da sessão: o painel pergunta, não adivinha).
- Manhã seguinte: a linha que junta retorno atrasado e rascunho não diz que o e-mail é dela por mandar (0).
- O aviso "amanhã aparece como atrasado" só está dentro do Ver quais, que repete os urgentes e fica comprido no celular (0).
- "Enviar tabela" e "Montar a tabela" saem da mesma reunião como duas tarefas parecidas (0). Confirmar campo a campo conta só as tarefas do último toque (0).
- Retorno que não coube na lista de hoje pode demorar um dia a mais para aparecer (Bela Casa, 08/12); o fechamento avisa (0).
- Nome curto escrito em minúsculas e telefone escrito como milhar ou falado em dezenas ainda passam antes da análise (0). Transcrição antiga repetida na pasta nova fica fora da privada, sem aviso (auditor, 0).
- Sala, etapas 16 a 18 da tarefa 4 (sugestões do revisor, 0).
- Só anotar gravado antes de 17/12 segue contando como contato: não dá para separar (fica assim).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Sobras acima, começando pela manhã seguinte e pelo Ver quais.
3. Se ele aprovar o Envio de Proposta: pôr na lista e perguntar em que lugar entra. Senão, tarefa 1, etapa 5 ou 6, que não dependem da mudança de pasta. Não mexer em nenhum settings.json.

## Perguntas ao Vini

1. Entram na lista os 8 itens do Envio de Proposta? Opções: A todos ou B só os itens 1 a 6. Recomendamos: A, porque o 7 evita vergonha e o 8 fica por último.
2. Onde a Bia monta a proposta? Opções: A no painel ou B no Bling. Recomendamos: A, porque o painel junta giro, história e acompanhamento.
3. A Bia pode dar desconto na proposta? Opções: A até um teto do dono ou B nunca. Recomendamos: A, porque acima do teto o dono decide.

Na fila, quando abrir vaga (tarefa 1, etapa 3): qual tela do dia fica, Tarefas do painel ou a Meu dia do agente. Vamos recomendar a do painel, que já junta e-mail, agenda e ficha.

Pendente dele, sem pressa: autorizar a conta Google de teste (`painel/docs/conectar-google-teste.md`).

Regras que seguem: enviar ao GitHub só depois da resposta do revisor; nada de hora que ainda não chegou; antes de entregar tela, rodar testes/navegador_todos.py (4 minutos) numa cópia à parte (git worktree); mexeu na lista, rodar de novo o teste da Sala. Publicar exige copiar o arquivo para a pasta de rascunho da sessão.
