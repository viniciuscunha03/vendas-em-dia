# Estado da fábrica: Vendas em Dia

Última atualização: 16/12/2026, 04h40, no fechamento da sessão das 04h (descoberta; fecha o dia). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Descoberta do Envio de Proposta, 8 itens: `descoberta/2026-12-16/proposta.md`. Nada entra na lista sem o sim dele.
- Nenhuma tarefa nem tela esperando: ele aprovou as tarefas 4, 6, 10, 11 e 16 em 15/12 às 16h02, já aplicadas na lista.
- Fábrica nova no main: ele disse sim em 15/12 às 16h01, mas NÃO foi feito. A tarefa agendada e o CLAUDE.md proíbem enviar ao main. Combinar numa conversa com ele; nenhuma sessão agendada faz isso sozinha.

## Em andamento e onde parou

- Tarefa 11: falta a etapa 7 (prazo do problema aberto e da nota baixa em 2 dias úteis, no lugar de 48 horas de expediente; decisão do Vini).
- Tarefa 12: falta só a etapa 8 (Bling real, depende da tarefa 1 e da conta de teste).
- Demonstração e Sala: nada mudou, seguem publicadas as de 15/12 às 11h31.

## Sobras abertas (idade em sessões)

- Defeitos achados hoje, em `descoberta/2026-12-16/defeitos-de-hoje.md` (0). O primeiro é de proteção: quem pediu para não ser chamado ainda pode aparecer no Hoje como proposta parada.
- Sala, tarefa 4, etapas 14 e 15: data de cada tela e pergunta com três opções (0).
- Placar: tempo de resposta sem histórico na demonstração; contatos da base não contam (4, decidir que ficam ou fazer).
- Teste do Ver ficha à vista em 390 quando falta levar algo (revisor, 3, fazer logo).
- Contato registrado pela ficha e devolvido à lista fica pendente citando um retorno que a ficha já não tem (revisor, 2).
- E-mail esperando de quem ela acabou de ligar (Quitanda do Ipê): o Fechar o dia não avisa (2).
- Caixa da resposta da Caixa corta a última linha à vista (2). Barra de abas apertada em 320 px (2).
- Só anotar conta como retorno em dia no placar, e a ficha diz que segue esperando (revisor, 1; muda a conta).
- Resolvido e Cumpri são dois toques para a mesma entrega (1). Passo sugerido e tirado à mão volta no dia seguinte (1). Topo de Tarefas conta a tentativa como feito (1).
- Números: "retornos em dia pior (0% contra 100%)" ela leu duas vezes; prefere "Nenhum dos 3 foi feito no prazo" (1).
- Teste do Último combinado com dois combinados abertos (1). Registrar contato em 320 x 568: a frase "fica feito" abre atrás do Salvar (1).
- Antes do Gmail real: normalizar hora e endereço e conferir o remetente, para a trava de quem pediu para não ser chamado (1; tarefa 3).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. O defeito 1 da descoberta (proteção de quem pediu para não ser chamado) e, depois, a tarefa 11, etapa 7 (2 dias úteis).
3. Sobras com 2 sessões ou mais e os outros defeitos de hoje.
4. Se ele aprovar o Envio de Proposta: pôr na lista e perguntar em que lugar da ordem entra. Senão, tarefa 1 (juntar o painel ao agente de vendas). Ler antes agente-de-vendas/.claude/settings.json, que não pode mudar sem o Vini.

## Perguntas ao Vini

1. Entram na lista os 8 itens do Envio de Proposta? Opções: A todos ou B só os itens 1 a 6. Recomendamos: A, porque o 7 evita vergonha e o 8 fica por último.
2. Onde a Bia monta a proposta? Opções: A no painel ou B no Bling. Recomendamos: A, porque o painel junta giro, história e acompanhamento.
3. A Bia pode dar desconto na proposta? Opções: A até um teto do dono ou B nunca. Recomendamos: A, porque acima do teto o dono decide.

Pendente dele, sem pressa: autorizar a conta Google de teste (`painel/docs/conectar-google-teste.md`).

Regras que seguem: enviar ao GitHub só depois da resposta do revisor; nada de hora que ainda não chegou; antes de entregar tela, rodar testes/navegador_todos.py (4 minutos) numa cópia à parte (git worktree); mexeu na lista, rodar de novo o teste da Sala. Publicar exige copiar o arquivo para a pasta de rascunho da sessão.
