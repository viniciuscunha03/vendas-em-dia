# Estado da fábrica: Vendas em Dia

Última atualização: 19/12/2026, no fechamento da sessão das 10h (às 11h20). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Tarefa 18, sobra fechada hoje às 10h (aprovada pelo revisor): o texto da proposta mudado à mão na Caixa fica guardado; ao levar de novo, a frase inteira que ela escreveu aparece sozinha com "Pôr de volta no texto". Tela: Caixa de entrada.
- Tarefa 12, hoje às 10h (aprovada pelo revisor): a pergunta do passo diz "Passo feito" no lugar de "Resolve" (ficha, Caixa, Tarefas); com problema aberto, lembra do Resolvido e tem "Ver o problema", que leva até ele no celular. Telas: Clientes, Caixa de entrada, Tarefas.
- Tarefa 18, sobra da chave Pix (aprovada pelo revisor às 11h19): "abcdef12-3456" e a chave em pedaços separados por espaço travam no pagamento; prazos como "30dd 60dd 90dd" e "1a parcela" passam. Sem tela nova.
- Da sessão das 04h: tarefa 18, etapas 4, 6 e 7 (Propostas no menu, aceita ou recusada, mensagem que lê a história); tarefa 4, etapas 22, 24, 26 e sobras da 20.
- Já aprovado por você e ainda fora do main, porque o main está parado: tarefas 11, 18 (etapas 1, 2, 3 e 5), 4 (etapas 1 a 21) e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12 às 16h01, mas NÃO foi feito. A tarefa agendada proíbe enviar ao main. Combinar numa conversa.

## Em andamento e onde parou

- Ficha depois de enviar a proposta: dizer "Esperando a resposta da proposta" no lugar de "Nenhum próximo passo". Devolvido pelo revisor às 11h03 e tirado do homologacao; o código está no ramo `proposta-esperando-ficha` (72f173b). Corrigir: a ficha decide pelo mesmo critério de Tarefas (negócio em Proposta enviada e sem resposta, como em propostas_em_aberto), no servidor e igual na demonstração; não prometer cobrança a quem respondeu; a lista de clientes não pode dizer "Sem próximo passo" ao lado; a usuária quer o dia da cobrança.
- Tarefa 18: falta a etapa 8 (Bling real) e, na etapa 1, o envio pelo WhatsApp e o desconto (teto do dono).
- Tarefa 1: etapa 4 (mudar a pasta do painel para dentro do agente) é a próxima. O resto da 5 está travado (precisa mudar um settings.json, que a sessão não pode tocar). A 6 não começou.
- Tarefa 4: etapa 23 travada numa pergunta abaixo; etapa 25 a fazer. Tarefa 12: falta a etapa 8 (Bling real).
- Demonstração atualizada às 11h20 (versão 1797689997-ab8f). Sala sem mudança (versão 1797673848-9049).

## Sobras abertas (idade em sessões)

- Ficha com problema aberto: tocar em Resolvido antes do Passo feito some com a pergunta do passo, e ficam três perguntas sobre o mesmo assunto (passo, combinado, problema). A usuária quer uma pergunta só (0).
- Ficha depois da proposta (acima, devolvido) (0).
- Mensagem pronta do problema é genérica; a usuária quer o que aconteceu, o revisor não quer a nota da vendedora no texto (1).
- Limites da etapa 6: negócio de valor zero sem teto; recusada põe Parado em quem nunca comprou; passo com proposta, orçamento ou tabela sai inteiro; terceira cobrança repete o texto da segunda (1).
- Conversas de proposta de antes de hoje não guardam o texto de origem: nelas, a mudança à mão ainda some ao levar de novo (0, pequeno). Em 320 px, "Rascunho da proposta..." corta com reticências (0).
- Chave Pix: grupo só de letras ("abcd") no meio da chave quebra a contagem; raro (0).
- Campos de data mês antes do dia no navegador de teste: a confirmar no celular do Vini (3). Relógio do menu da demonstração no computador não muda quando o dia anda (3).
- Resolver o problema e cumprir o combinado parecem a mesma pergunta duas vezes (fica assim, decisão de 17/12; ver a primeira sobra).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Corrigir a ficha depois da proposta (ramo proposta-esperando-ficha). Depois, a pergunta única na ficha com problema aberto, com a usuária de teste. Depois, tarefa 1, etapa 4. Não mexer em nenhum settings.json.

## Perguntas ao Vini

1. Quem ainda não é cliente pode receber proposta? Opções: A cadastrar no painel ou B só depois do Bling. Recomendamos: A, porque o orçamento chega antes do pedido.
2. A Sala pode ler os arquivos de cada commit? Opções: A sim ou B não. Recomendamos: A, porque acha tela mudada sem aviso.

Na fila, quando abrir vaga: qual é o teto de desconto do dono na proposta (até lá, sem desconto).

Pendente dele, sem pressa: autorizar a conta Google de teste (`painel/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise (a sessão não pode mexer nesse arquivo).

Regras que seguem: enviar ao GitHub só depois da resposta do revisor (pedaço devolvido sai do homologacao para um ramo à parte); nada de hora que ainda não chegou (confira com `TZ=America/Sao_Paulo date` antes de gravar); gravar etapas_total e etapas_concluidas em toda linha do registro; antes de entregar tela, rodar testes/navegador_todos.py numa cópia à parte (git worktree), porque teste de outra tela quebra com texto mudado; rode ferramentas/gerar_demo.py e grave a demonstração no mesmo commit; o web/app.js é montado de web/js/ (mude lá); na demonstração, confira se o nome de função novo já existe (guardarRascunho existia e foi sobrescrito hoje, pego pelos testes); mexeu na lista, rodar de novo o teste da Sala; o topo da Sala reconhece o fechamento pelo commit que começa com "Fechamento". Publicar exige copiar o arquivo para a pasta de rascunho da sessão.
