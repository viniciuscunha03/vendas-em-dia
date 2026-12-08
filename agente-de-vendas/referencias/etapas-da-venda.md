# Etapas da venda

Etapas do roteiro lojistas: Novo contato; Em conversa; Proposta enviada; Ativo; Parado; Em retomada; Encerrado
Etapas do roteiro consumidor: Novo contato; Em atendimento; Oferta enviada; Comprou; Parado; Em reativação; Encerrado

Esses nomes são os valores aceitos na coluna de etapa da base de acompanhamento. Escreva sempre igual, com a mesma grafia. Cada cliente fica em uma etapa só por vez. O roteiro usado está no perfil da empresa.

## Roteiro lojistas (carteira que compra de novo)

| Etapa | Entra quando | Sai quando |
|---|---|---|
| Novo contato | O lojista pediu informação ou foi indicado e ainda não recebeu resposta da empresa. | A empresa envia a primeira resposta. Vai para Em conversa. |
| Em conversa | A primeira resposta foi enviada e ainda não há tabela ou proposta com valores. | A tabela ou a proposta é enviada (Proposta enviada), ou o lojista diz que não tem interesse (Encerrado). |
| Proposta enviada | A tabela ou a proposta com valores foi enviada e não há pedido registrado. | Um pedido é registrado (Ativo), o lojista recusa ou acaba o limite de tentativas sem resposta (Encerrado). |
| Ativo | Há pedido registrado dentro do prazo da regra de cliente parado (padrão: últimos 60 dias). | O último pedido fica mais antigo que o prazo da regra. Vai para Parado. |
| Parado | O último pedido é mais antigo que o prazo da regra e nenhuma mensagem de retomada foi enviada desde então. | A mensagem de retomada é enviada e registrada. Vai para Em retomada. |
| Em retomada | A mensagem de retomada foi enviada e registrada na base. | Um novo pedido é registrado (Ativo), o lojista diz que não vai comprar ou acaba o limite de tentativas sem resposta (Encerrado). |
| Encerrado | O lojista disse que não quer comprar ou não quer ser chamado, ou o limite de tentativas sem resposta acabou. | O lojista procura a empresa de novo, ou o responsável decide reabrir. Volta para Em conversa. |

## Roteiro consumidor (contatos que chegam pelo WhatsApp, pela loja e pelas redes)

| Etapa | Entra quando | Sai quando |
|---|---|---|
| Novo contato | A pessoa mandou mensagem ou pediu informação e ainda não recebeu resposta. | A empresa envia a primeira resposta. Vai para Em atendimento. |
| Em atendimento | A primeira resposta foi enviada e a conversa segue sem oferta com preço e condição. | A oferta é enviada (Oferta enviada), ou a pessoa diz que não quer (Encerrado). |
| Oferta enviada | A oferta com preço e condição foi enviada e não há compra registrada. | A compra é registrada (Comprou), a pessoa recusa ou acaba o limite de tentativas sem resposta (Encerrado). |
| Comprou | Há compra registrada dentro do prazo da regra de cliente parado. | A última compra fica mais antiga que o prazo da regra. Vai para Parado. |
| Parado | A última compra é mais antiga que o prazo da regra e nenhuma mensagem de reativação foi enviada desde então. | A mensagem de reativação é enviada e registrada. Vai para Em reativação. |
| Em reativação | A mensagem de reativação foi enviada e registrada na base. | Uma nova compra é registrada (Comprou), a pessoa diz que não quer ou acaba o limite de tentativas sem resposta (Encerrado). |
| Encerrado | A pessoa disse que não quer comprar ou não quer receber mensagem, ou o limite de tentativas sem resposta acabou. | A pessoa procura a empresa de novo, ou o responsável decide reabrir. Volta para Em atendimento. |

## Como ler as etapas

O critério é sempre um fato que dá para conferir: uma mensagem enviada, um pedido registrado, uma resposta anotada, uma data. Opinião não muda etapa. "Acho que ele vai comprar" não tira ninguém de Proposta enviada.

Quem muda a etapa é a pessoa, na base de acompanhamento. O agente lê a base, aponta quem parece estar na etapa errada e sugere a correção, sempre dizendo o motivo. Exemplo: "A loja tem pedido de 20 dias atrás e está como Parado. O certo seria Ativo. Você confirma?".

Os prazos e limites vêm da aba Config da base de acompanhamento, que é a única fonte: dias para considerar cliente parado (dias_parado, valor de fábrica 60), intervalo mínimo entre contatos (15 dias), limite de tentativas sem resposta (3) e prazo para cobrar proposta em aberto (dias_proposta_aberta). Ativo e parado usam a mesma régua: quem tem pedido válido dentro do prazo é ativo, quem não tem é parado. O placar conta clientes ativos com esse mesmo número de dias.

O limite de tentativas sem resposta não encerra ninguém sozinho. Quando um cliente chega ao limite, a lista do dia avisa, e quem decide encerrar é a pessoa.

No projeto de entrada, com a rotina de retomar clientes parados, o dia a dia usa quatro etapas: Ativo, Parado, Em retomada e Encerrado (no roteiro consumidor: Comprou, Parado, Em reativação e Encerrado). As outras já ficam escritas para o projeto de 30 dias, que cobre também os novos contatos e as propostas em aberto.

Pós-venda não é etapa. No roteiro consumidor, é uma mensagem enviada a quem está em Comprou. O mesmo vale para tabela, lançamento e pedido mínimo no roteiro lojistas: são mensagens para clientes em Ativo ou Em conversa, e não mudam a etapa sozinhas.

Um cliente em Encerrado não entra na lista diária. Se ele pediu para não ser chamado, isso fica anotado na base e é respeitado mesmo que o responsável mude.

Resposta do cliente sem pedido não muda a etapa, mas muda a data do próximo contato. Exemplo ilustrativo: a loja responde que só volta a comprar em janeiro. Ela continua Em retomada, e a pessoa anota a resposta e a data combinada para o agente não sugerir o contato antes disso.
