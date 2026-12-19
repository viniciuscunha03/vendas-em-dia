# Estado da fábrica: Vendas em Dia

Última atualização: 19/12/2026, no fechamento da sessão das 04h (fechou o dia). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Tarefa 18, Envio de Proposta (aprovadas pelo revisor hoje): etapa 4, tela Propostas no menu (no celular, no Mais) com Nova proposta e as em aberto em três grupos; Enviar proposta no Funil (Novo contato e Em conversa); Montar proposta na Caixa quando o cliente pede orçamento. Etapa 6, aceita (valor final, até 3 vezes o da proposta) ou recusada (motivo em um toque), por Propostas ou pela lista do dia; conta no Feito. Etapa 7, a mensagem pronta do WhatsApp lê a história: problema aberto pede desculpa, proposta sem resposta é lembrada pela oferta. Sobras de 18/12 fechadas: frete em branco fica A definir; vencer antes da chegada avisa; e-mail antes do envio não é resposta; guardar depois de levar ao e-mail conta; a proposta começa pelo último pedido; enviada, a ficha diz Proposta enviada. Telas: Propostas, Funil, Caixa de entrada, Tarefas, Clientes, Início.
- Tarefa 4, Sala: etapas 22 (Gestão lista Propostas), 24 (quem trabalhou sem etapas), 26 (Sem rodada agendada) e as sobras da 20 (fechada, diz a próxima rodada e Ver a sessão).
- Já aprovado por você e ainda fora do main, porque o main está parado: tarefas 11, 18 (etapas 1, 2, 3 e 5), 4 (etapas 1 a 21) e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12 às 16h01, mas NÃO foi feito. A tarefa agendada proíbe enviar ao main. Combinar numa conversa.

## Em andamento e onde parou

- Tarefa 18: falta a etapa 8 (Bling real, depende da tarefa 1 e da conta de teste) e, na etapa 1, o envio pelo WhatsApp e o desconto (teto do dono).
- Tarefa 1: etapa 3 decidida (fica Tarefas). Etapa 4 (mudar a pasta do painel para dentro do agente) é a próxima. O resto da 5 está travado: seu sim ao programa que confere a análise exige mudar um settings.json, que a sessão não pode tocar. A 6 não começou.
- Tarefa 4: etapa 23 travada numa pergunta abaixo; etapa 25 a fazer.
- Tarefa 12: falta só a etapa 8 (Bling real).
- Demonstração atualizada às 06h39 (versão 1797673172-7930). Sala atualizada às 06h50 (versão 1797673848-9049).

## Sobras abertas (idade em sessões)

- Na ficha, depois de mandar mensagem a quem tem problema aberto, o "Resolve" do passo e o "Resolvido" do problema confundem; o aviso que tentei hoje foi devolvido e desfeito. Decidir os nomes com a usuária de teste (0).
- Mensagem pronta do problema é genérica ("problema com o seu pedido"); a usuária quer o que aconteceu, o revisor não quer a nota da vendedora no texto (0).
- Ficha diz "Nenhum próximo passo" depois de enviar a proposta (a cobrança vem sozinha em Tarefas aos 7 dias) (0).
- Limites da etapa 6: negócio de valor zero sem teto; recusada põe Parado em quem nunca comprou; passo com a palavra proposta, orçamento ou tabela sai inteiro; terceira cobrança repete o texto da segunda (0).
- Mudança feita à mão no texto da Caixa some se ela levar a proposta de novo (2: resolver na próxima sessão).
- Chave Pix: "abcdef12-3456" e pedaços separados por espaço ainda passam (1).
- Campos de data aparecem mês antes do dia no navegador de teste: a confirmar no celular do Vini (2).
- No computador, o relógio do menu da demonstração não muda quando o dia anda (2).
- Resolver o problema e cumprir o combinado parecem a mesma pergunta duas vezes (fica assim, decisão de 17/12).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Sobra de idade 2: mudança à mão na Caixa que some ao levar a proposta de novo.
3. Nomes de Resolve e Resolvido na ficha com problema aberto, com a usuária de teste. Depois, tarefa 1, etapa 4. Não mexer em nenhum settings.json.

## Perguntas ao Vini

1. Quem ainda não é cliente pode receber proposta? Opções: A cadastrar no painel ou B só depois do Bling. Recomendamos: A, porque o orçamento chega antes do pedido.
2. A Sala pode ler os arquivos de cada commit? Opções: A sim ou B não. Recomendamos: A, porque acha tela mudada sem aviso.

Na fila, quando abrir vaga: qual é o teto de desconto do dono na proposta (até lá, sem desconto).

Pendente dele, sem pressa: autorizar a conta Google de teste (`painel/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise (a sessão não pode mexer nesse arquivo).

Regras que seguem: enviar ao GitHub só depois da resposta do revisor; nada de hora que ainda não chegou (confira com `TZ=America/Sao_Paulo date` antes de gravar); acerto de hora só na linha de hoje, nunca com troca em massa (hoje isso mudou 5 linhas antigas, desfeito); gravar etapas_total e etapas_concluidas em toda linha do registro; antes de entregar tela, rodar testes/navegador_todos.py numa cópia à parte (git worktree); rode ferramentas/gerar_demo.py e grave a demonstração no mesmo commit; o web/app.js é montado de web/js/ (mude lá); mexeu na lista, rodar de novo o teste da Sala; o topo da Sala reconhece o fechamento pelo commit que começa com "Fechamento". Publicar exige copiar o arquivo para a pasta de rascunho da sessão.
