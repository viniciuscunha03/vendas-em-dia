# Estado da fábrica: Vendas em Dia

Última atualização: 18/12/2026, no fechamento da sessão de ajustes das 10h. A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Tarefa 18, Envio de Proposta: etapas 1, 2, 3 e 5. Novo hoje às 10h: a proposta sem resposta é cobrada no máximo 3 vezes (uma por dia, com 7 dias entre elas), a segunda e a terceira pedindo uma novidade; depois a linha pergunta "Encerrar a proposta?" (Encerrar ou Esperar mais); vencida, só Rever ou Encerrar. A caixa de toda linha de proposta abre as saídas, nunca marca sozinha. A ficha diz quando a proposta foi encerrada. O pagamento recusa chave Pix aleatória. Telas: Tarefas, Clientes.
- Tarefa 4, Sala, etapas 19 a 21 (novo hoje): o andamento da tarefa vem das etapas marcadas na lista (a 18 aparece 3 de 8, não 2); depois do fechamento, o topo diz "Rodada fechada às HH:MM"; a pergunta respondida que seguia aberta não se repete com os recados reais (a confirmar no seu navegador). Sala atualizada às 10h56.
- Tarefa 11: sobras de 17/12 (rascunho diz quando foi a reunião; Confirmar o resto; Fechar o dia com cada cliente numa linha; Caixa mostra o rascunho por mandar).
- Tarefa 1: reforço da etapa 2 e a primeira parte da etapa 5.
- Já aprovado por você em 17/12 e ainda fora do main, porque o main está parado: tarefas 11, 4 (etapas 14 a 18) e 1 (etapas 1, 2 e 7).
- Fábrica nova no main: você disse sim em 15/12 às 16h01, mas NÃO foi feito. A tarefa agendada proíbe enviar ao main. Combinar numa conversa.

## Em andamento e onde parou

- Tarefa 18: falta na etapa 1 o WhatsApp e o desconto (teto do dono); etapas 4, 6, 7 e 8 não começaram. A 6 (aceita ou recusada com motivo) é a continuação natural do Encerrar de hoje.
- Tarefa 1: etapas 3 e 4 e o resto da 5 dependem de perguntas abaixo; a 6 não começou.
- Tarefa 12: falta só a etapa 8 (Bling real).
- Demonstração atualizada às 11h20 (versão 1797603628-c31a), com tudo acima.

## Sobras abertas (idade em sessões)

- Proposta: encerrar não conta no Feito do dia; a mensagem pronta do WhatsApp não fala da proposta (etapa 7); a ficha diz Parado e "Nenhum próximo passo" com proposta aberta (0).
- Proposta: a linha da vencida diz "reveja antes de cobrar" e parece obrigar a rever; "uma semana" na tela segue o prazo padrão de 7 dias (0).
- Chave Pix: "abcdef12-3456" e pedaços separados por espaço ainda passam (limite conhecido, revisor) (0).
- Sala: com a rodada fechada, a linha de baixo segue "Começou às" e os cartões podem seguir Trabalhando até a tarefa agendada parar (0).
- Proposta: o texto não lembra a entrega atrasada da Aurora; validade antes da chegada não avisa; frete zero não diz se é grátis (1).
- Proposta: rascunho guardado depois de levar ao e-mail e antes de enviar abre como proposta, mas a ficha diz Montar outra; mudança feita à mão na Caixa some se ela levar de novo (1).
- Proposta sem resposta: e-mail do cliente no mesmo dia, antes do envio, conta como resposta; test_proposta_cobrar depende dos números 12 e 13 dos dados (1).
- Campos de data aparecem mês antes do dia no navegador de teste: a confirmar no celular do Vini (1).
- No computador, o relógio do menu da demonstração não muda quando o dia anda (1).
- Resolver o problema e cumprir o combinado ainda parecem a mesma pergunta duas vezes (fica assim, decisão de 17/12).
- Só anotar gravado antes de 17/12 segue contando como contato (fica assim).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Sobras de idade 1 da proposta (não podem passar de duas sessões): rascunho depois de levar ao e-mail; resposta no mesmo dia antes do envio; validade antes da chegada e frete zero.
3. Tarefa 18, etapa 6: aceita ou recusada, com motivo em um toque; aproveitar para o encerrar contar no Feito. Não mexer em nenhum settings.json.

## Perguntas ao Vini

1. Em que lugar da lista entra o Envio de Proposta (tarefa 18)? Opções: A antes da tarefa 1 ou B depois dela. Recomendamos: A, porque a Bia usa todo dia.
2. Qual tela do dia fica? Opções: A Tarefas do painel ou B Meu dia do agente. Recomendamos: A, porque já junta e-mail, agenda e ficha.
3. O assistente pode usar o programa que confere a análise da reunião? Opções: A sim ou B ainda não. Recomendamos: A, porque nada errado chega ao painel.

Na fila, quando abrir vaga: qual é o teto de desconto do dono na proposta (até lá, sem desconto).

Pendente dele, sem pressa: autorizar a conta Google de teste (`painel/docs/conectar-google-teste.md`).

Regras que seguem: enviar ao GitHub só depois da resposta do revisor; nada de hora que ainda não chegou (confira com `TZ=America/Sao_Paulo date` antes de gravar a hora; nesta sessão foi preciso acertar quatro linhas); gravar o registro na hora de cada resposta; antes de entregar tela, rodar testes/navegador_todos.py numa cópia à parte (git worktree); rode ferramentas/gerar_demo.py antes do navegador; o web/app.js é montado de web/js/ (mude lá); mexeu na lista, rodar de novo o teste da Sala; o topo da Sala reconhece o fechamento pelo commit que começa com "Fechamento". Publicar exige copiar o arquivo para a pasta de rascunho da sessão.
