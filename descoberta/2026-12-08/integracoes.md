# Integrações: o que as conexões permitem, impedem e custam

Agente integracoes, descoberta de 08/12/2026, turno 1. Sem código, sem conta real. Base: `painel/docs/conexoes.md` (pesquisa de 07/12) e 6 páginas oficiais reabertas hoje. Contas feitas em Python.

## Onde estamos

- Em `painel/conectores/`, os cinco adaptadores reais (`bling_api`, `gmail`, `google_agenda`, `whatsapp_app`, `hubspot`) ainda só avisam "ainda não está conectado". Tudo que o painel mostra hoje vem dos simulados.
- O Bling real já existe no `agente-de-vendas/scripts/fontes/bling_api.py`, fora do painel.
- A tarefa 3 (Google em conta de teste) está travada à espera do Vini: qual conta Google usar e se a empresa usa Google Workspace.

## Achado principal

O relógio de resposta (ideia 1), o "Aguardando você" (ideia 2) e o tempo de resposta do placar do vendedor precisam saber quando o cliente escreveu. Com a decisão atual (WhatsApp só por link), o painel **não lê nenhuma mensagem do WhatsApp**. Hoje essas três ideias só funcionam com e-mail (Gmail) ou com registro manual feito pela vendedora. Esse é o principal ponto que o Vini precisa decidir.

## Conexão por conexão

**WhatsApp, aplicativo (link wa.me)**
- Permite: abrir a conversa certa com o texto pronto; a vendedora envia ([WhatsApp, clique para conversar](https://faq.whatsapp.com/5913398998672934/)).
- Impede: ler mensagens recebidas, saber se a mensagem foi enviada e quanto tempo o cliente esperou. O painel só sabe o que a vendedora responder em "Enviou?".
- Custo: zero. Mensagens enviadas pelo aplicativo são gratuitas ([Meta, coexistência](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-business-app-users)).
- Ideias que dependem dele: 7 (registro em um toque), 14 (retomada), 16 e 17 (o vendedor escreve), 5 (cadência).

**WhatsApp, plataforma com coexistência (mesmo número no aplicativo e na API)**
- Permite: receber as mensagens do cliente e também as que a vendedora mandou pelo aplicativo, pelos avisos automáticos da Meta (webhook `smb_message_echoes`); trazer até 180 dias de histórico uma única vez, em até 24 horas (mesma página, lida hoje).
- Impede: a entrada só é feita por Parceiro de Soluções ou Provedor de Tecnologia da Meta; sem grupos; aparelhos vinculados são desconectados. Os avisos chegam num servidor na internet, não no computador: isso bate de frente com o "painel local" (seção 5) e tira mensagens do computador.
- Custo: o que a vendedora envia pelo aplicativo continua grátis; o que sair pela API é cobrado por mensagem ([Meta, preços](https://developers.facebook.com/docs/whatsapp/pricing)). Desde 01/10/2026 a Meta cobra também as de atendimento, com 1.000 grátis por mês por número, segundo o `conexoes.md` de 07/12 e parceiros ([Trengo](https://help.trengo.com/article/whatsapp-pricing-changes-from-1-october-2026), [Zoho](https://help.zoho.com/portal/en/community/topic/whatsapp-business-platform-message-pricing-guide)). A cópia da página oficial lida hoje estava desatualizada e não mostrava essa mudança: **a confirmar**. Mensalidade do parceiro: **a confirmar**.
- Ideias que dependem dele: 1, 2, tempo de resposta no placar, 11 (detrator respondendo).

**Gmail**
- Permite: enviar o que a vendedora aprovou (`gmail.send`, escopo sensível). Com leitura de cabeçalhos (`gmail.metadata`), saber quem escreveu e quando, sem o texto ([Google, escopos do Gmail](https://developers.google.com/workspace/gmail/api/auth/scopes), lida hoje).
- Impede: toda leitura, até só de cabeçalhos, é escopo restrito; app para muitas empresas exige verificação e avaliação de segurança. Busca por remetente com `gmail.metadata`: **a confirmar**.
- Custo: API sem cobrança; cota de 6.000 unidades por minuto por usuário ([Google, cotas](https://developers.google.com/workspace/gmail/api/reference/quota)). Limite diário de envio da conta: **a confirmar**.
- Ideias que dependem dele: 1 e 2 para clientes que falam por e-mail, 4 (última conversa), 10 (NPS por e-mail), 19.

**Google Agenda**
- Permite: ler as reuniões e criar o retorno só por clique, com `calendar.events.owned` ([Google, escopos da Agenda](https://developers.google.com/workspace/calendar/api/auth)).
- Impede: conta Gmail comum em modo de teste perde a autorização a cada 7 dias ([Google, público do app](https://support.google.com/cloud/answer/15549945)); com Workspace (app interno) isso não acontece.
- Custo: API sem cobrança; cotas **a confirmar** no console.
- Ideias que dependem dela: 8 (combinado vira lembrete na agenda), 15 e 17 (saber qual reunião aconteceu), 21 e 22 (dia que cabe: precisa ver as reuniões), 24.

**Bling (só leitura)**
- Permite: listar pedidos por data, com contato e valor. Itens só pedido a pedido ([guia do Bling](../../agente-de-vendas/implantacao/guia-do-bling.md)).
- Impede: no máximo 365 dias por consulta; sem itens nem vendedor na listagem; limite de 3 consultas por segundo e 120.000 por dia, com resposta 429 ao passar ([Bling, limites](https://developer.bling.com.br/limites), lida hoje). Aviso de pedido novo por webhook: **a confirmar**.
- Custo: a página não fala de cobrança pela API (**a confirmar** se algum plano do Bling bloqueia a API).
- Conta (Python): achar o primeiro pedido em 3 anos leva cerca de 12 segundos para 1.200 pedidos por ano e 60 segundos para 6.000. Os itens de 12 meses levam cerca de 7 e 33 minutos, 1% e 5% da cota do dia. Dá para fazer uma vez e guardar.
- Ideias que dependem dele: 3 (ritmo de compra), 9 (positivação), 16 (aniversário de parceria = primeiro pedido), 4 e 18 (últimos itens e giro, precisam dos itens), 6 (coerência de preço; tabela de preços pela API **a confirmar**), 10 (data de entrega para o NPS: **a confirmar** se a listagem traz).

**HubSpot**
- Permite: espelhar contatos, negócios e atividades, por clique, com chave de serviço ([HubSpot, chaves de serviço](https://developers.hubspot.com/docs/apps/developer-platform/build-apps/authentication/account-service-keys)).
- Impede: o gratuito tem 2 usuários e 1.000 contatos, e 1.000 registros nos outros objetos; tira dados do computador ([HubSpot, preços](https://www.hubspot.com/pricing/crm), lida hoje). Chave de serviço no gratuito: **a confirmar**.
- Custo: gratuito com esses limites; Starter US$ 20 por usuário por mês (mesma página).
- Ideias que dependem dele: nenhuma. Todas funcionam com o registro próprio. Fica por último, como já decidido.

## Resumo para o debate

| Ideia | Funciona hoje com | Falta |
|---|---|---|
| 1, 2 e tempo de resposta | Gmail ou registro manual | Ler WhatsApp (plataforma) |
| 3, 9, 16 | Bling já pronto no agente | Levar o Bling para o painel |
| 4, 18 | Bling, item a item | Guardar itens localmente |
| 8, 21, 22 | Google Agenda | Tarefa 3 destravada |
| 15, 17, 19, 20, 23, 24 | Registro próprio | Nenhuma conexão nova |

## Propostas

1. **Levar o Bling real para o painel.** Problema: ritmo de compra, positivação e aniversário de parceria rodam só sobre dados simulados. Evidência: `bling_api.py` do painel só avisa "não conectado", e o do agente já lê pedidos. Esforço: médio (adaptar o que existe e testar contra servidor falso).
2. **"Cliente escreveu" em um toque no painel.** Problema: sem ler o WhatsApp, o relógio de resposta e o "Aguardando você" não têm de onde vir. Evidência: o link wa.me não devolve nada; a coexistência exige parceiro e servidor na internet. Esforço: pequeno (botão e hora gravada no registro próprio; medida aproximada, dita assim na tela).
3. **Gmail em duas etapas: enviar primeiro, ler cabeçalhos depois.** Problema: clientes por e-mail também esperam resposta. Evidência: `gmail.send` é sensível, `gmail.metadata` é restrito. Esforço: médio, depende da tarefa 3 destravada.
4. **Guardar o histórico de itens uma vez, na implantação.** Problema: ficha com últimos itens e quantidade pelo giro precisam de itens, que o Bling só dá pedido a pedido. Evidência: guia do Bling; conta acima (7 a 33 minutos, até 5% da cota). Esforço: pequeno depois da proposta 1.
5. **Estudo de custo da coexistência do WhatsApp, sem construir.** Problema: o Vini precisa decidir se vale ler o WhatsApp. Evidência: mudança de preço de 01/10/2026 ainda a reconferir na página oficial; mensalidade de parceiro a confirmar; conflito com o painel local. Esforço: pequeno (pesquisa e uma página para decidir).

## Resposta aos colegas

**Concordo.** Com a designer (proposta 2), o construtor (2 e 5) e o revisor (4 e 5): sem hora de chegada, expediente e "Respondeu? Sim / Não / Depois", não há relógio. Com o construtor (1): o Bling deve entrar no painel por uma peça só, junto com a união painel e agente, e não como terceira cópia.
**Discordo em parte.** A Bia e a designer pedem "incluindo o WhatsApp" e "mensagens seguidas viram um item só". Com a decisão atual (só link), o painel não vê as 4 mensagens do Rafael: só sabe o que a Bia marcar. A tela precisa dizer "espera marcada por você", nunca fingir que leu a conversa.
**Ponto a enfrentar: quem está me esperando, no WhatsApp.** Três opções para o Vini decidir:
- **A. Registro manual em um toque.** Botão "Cliente escreveu" na ficha e na busca, com hora; promessa vira combinado com prazo. Custo: zero em dinheiro, esforço pequeno, tudo fica no computador. Preço: depende de a Bia lembrar de tocar; se esquecer, a Cecília some de novo. Medida aproximada.
- **B. Só e-mail (Gmail, cabeçalhos).** Relógio automático, sem cobrança da API ([Google, cotas](https://developers.google.com/workspace/gmail/api/reference/quota)). Custo: leitura é escopo restrito, com verificação do Google para vender a muitas empresas ([escopos](https://developers.google.com/workspace/gmail/api/auth/scopes)); depende da tarefa 3 travada. Preço: Rafael, Cecília e a pergunta da Marta, todos no WhatsApp, continuam invisíveis.
- **C. WhatsApp oficial com coexistência.** Lê tudo, inclusive o que a Bia manda pelo aplicativo ([Meta, coexistência](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-business-app-users)). Custo: Parceiro da Meta com mensalidade **a confirmar**; mensagens pela API cobradas, com 1.000 de atendimento grátis por mês desde 01/10/2026 (**a confirmar** na página oficial); um servidor na internet, o que muda a decisão "painel local" da seção 5; aparelhos vinculados desconectados. Risco que o revisor levantou: a quimioterapia da mãe do Rafael sairia do computador.
- Minha recomendação: A agora, com B quando a tarefa 3 destravar; C só depois do estudo de custo (proposta 5) e de uma decisão explícita do Vini sobre sair do painel local.
**O que muda nas minhas 5 propostas.**
1. Bling no painel: passa a ser feito junto com a união painel e agente (proposta 1 do construtor).
2. "Cliente escreveu" em um toque: sobe para a primeira; ganha "Respondeu? Sim / Não / Depois", promessa vaga vira combinado com prazo e conta só horas de expediente.
3. Gmail: desce de prioridade; os cenários de hoje são todos de WhatsApp.
4. Histórico de itens: sem mudança; agora atende também o giro pedido pela Bia e pela Marta (1.500 caixas).
5. Estudo da coexistência: só se o Vini quiser avaliar a opção C; inclui o impacto em dados sensíveis.
