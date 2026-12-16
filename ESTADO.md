# Estado da fábrica: Vendas em Dia

Última atualização: 16/12/2026, 11h38, no fechamento da sessão das 10h (ajustes). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Tarefa 11: quem pediu para não ser chamado não é mais cobrado no Hoje; problema aberto e nota baixa vencem em 2 dias úteis (a ficha mostra o dia); e-mail da ficha não se perde nem sai repetido, e um toque dá baixa no que foi enviado; Fechar o dia lista os e-mails sem resposta de quem ela contatou; resposta da Caixa inteira no celular. Telas: Tarefas, Clientes, Caixa de entrada e Reuniões.
- Tarefa 4, etapas 14 e 15: na Sala, cada tela com a sua data e pergunta com três opções com três botões.
- Descoberta do Envio de Proposta, 8 itens: `descoberta/2026-12-16/proposta.md`. Nada entra na lista sem o sim dele.
- Fábrica nova no main: ele disse sim em 15/12 às 16h01, mas NÃO foi feito. A tarefa agendada e o CLAUDE.md proíbem enviar ao main. Combinar numa conversa com ele; nenhuma sessão agendada faz isso sozinha.

## Em andamento e onde parou

- Tarefa 11: só as sobras abaixo.
- Tarefa 12: falta só a etapa 8 (Bling real, depende da tarefa 1 e da conta de teste).
- Demonstração e Sala: publicadas às 11h37 com tudo o que está acima (versões 1797431827-af5c e 1797431816-b004).

## Sobras abertas (idade em sessões)

- Tirar contato registrado por engano depois que o Desfazer some (usuária, 0, nota 3). Foi construído e retirado em 16/12: com dois contatos no dia, perdia o passo certo ou escondia uma nota baixa. Caminho seguro sugerido pelo revisor: só deixar tirar quando nada mudou no cliente depois daquele registro. O código retirado está nos commits 70f8cde e 5c9284c.
- Cliente devolvido à lista depois de ela escrever um passo novo: Tarefas ainda cita o retorno antigo (revisor, 0).
- Depois de Confirmar tudo, "Falta levar para a ficha" não aceita "não quero levar"; a frase em cima dos botões é comprida (usuária, 0).
- A resposta pronta não leva em conta a ligação registrada no mesmo dia; Fechar o dia não diz quem ficou sem próximo passo (usuária, 0).
- Aurora: o problema venceu em 01/12 e o texto fala de 02/12 (dado fictício, usuária, 0).
- Defeitos 6 e 8 de `descoberta/2026-12-16/defeitos-de-hoje.md` (1): confirmar a reunião da Aurora troca o passo das 50 caixas e sugere Proposta enviada.
- Placar: tempo de resposta sem histórico na demonstração; contatos da base não contam (5, decidir que ficam ou fazer).
- Só anotar conta como retorno em dia no placar, e a ficha diz que segue esperando (revisor, 2; muda a conta).
- Resolvido e Cumpri são dois toques para a mesma entrega (2). Passo sugerido e tirado à mão volta no dia seguinte (2). Topo de Tarefas conta a tentativa como feito e não conta quem ela contatou fora da lista (2).
- Números: "retornos em dia pior (0% contra 100%)" ela leu duas vezes; prefere "Nenhum dos 3 foi feito no prazo" (2).
- Teste do Último combinado com dois combinados abertos (2). Registrar contato em 320 x 568: a frase "fica feito" abre atrás do Salvar (2).
- Antes do Gmail real: normalizar hora e endereço e conferir o remetente, para a trava de quem pediu para não ser chamado (2; tarefa 3).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Sobras com 2 sessões ou mais e os defeitos 6 e 8; depois, tirar contato registrado por engano, pelo caminho seguro.
3. Se ele aprovar o Envio de Proposta: pôr na lista e perguntar em que lugar da ordem entra. Senão, tarefa 1 (juntar o painel ao agente de vendas). Ler antes agente-de-vendas/.claude/settings.json, que não pode mudar sem o Vini.

## Perguntas ao Vini

1. Entram na lista os 8 itens do Envio de Proposta? Opções: A todos ou B só os itens 1 a 6. Recomendamos: A, porque o 7 evita vergonha e o 8 fica por último.
2. Onde a Bia monta a proposta? Opções: A no painel ou B no Bling. Recomendamos: A, porque o painel junta giro, história e acompanhamento.
3. A Bia pode dar desconto na proposta? Opções: A até um teto do dono ou B nunca. Recomendamos: A, porque acima do teto o dono decide.

Pendente dele, sem pressa: autorizar a conta Google de teste (`painel/docs/conectar-google-teste.md`).

Regras que seguem: enviar ao GitHub só depois da resposta do revisor; nada de hora que ainda não chegou; antes de entregar tela, rodar testes/navegador_todos.py (4 minutos) numa cópia à parte (git worktree); mexeu na lista, rodar de novo o teste da Sala. Publicar exige copiar o arquivo para a pasta de rascunho da sessão.
