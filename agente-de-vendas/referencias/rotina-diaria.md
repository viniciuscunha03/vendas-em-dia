# Rotina diária e rotina mensal

Três regras valem para tudo neste arquivo:
- O agente só trabalha quando alguém da empresa abre e pede. Ele não roda sozinho nem manda lembrete.
- O agente redige. Quem revisa e envia é a pessoa, pelo canal dela.
- Quem conta o que o cliente respondeu é a pessoa. O agente não vê a conversa e não supõe resposta. A única outra fonte é a transcrição de uma reunião, quando todos concordaram com a gravação e o vendedor aprovou o resumo. Se a transcrição e a palavra do vendedor não baterem, vale a palavra do vendedor.

## Rotina diária: cerca de 30 minutos

A divisão do tempo é uma sugestão. O que importa é fazer os quatro passos todo dia, na ordem.

### Passo 1. Pedir a lista (cerca de 5 minutos)
A pessoa abre o agente e pergunta: "quem eu contato hoje?".
O agente confere se os pedidos do Bling estão atualizados, lê a base de acompanhamento e o perfil da empresa e devolve a lista do dia. Para cada nome, mostra:
- quem é e em que etapa está;
- por que entrou na lista (por exemplo: "último pedido em março, sem contato desde então");
- qual modelo de mensagem ele sugere.

Regras da lista:
- Os números das regras vêm da aba Config da base.
- No máximo a quantidade diária (valor de fábrica: 15 contatos).
- Ninguém que recebeu mensagem dentro do intervalo mínimo (valor de fábrica: 15 dias).
- Dos clientes parados, só entra quem passa pelo recorte: pelo menos 2 pedidos na janela, ou pessoa jurídica. O agente diz quantos ficaram de fora pelo recorte.
- Ninguém em Encerrado, ninguém com data combinada para depois, ninguém marcado como não contatar na aba Clientes da base.
- A lista começa sempre pelos retornos combinados que vencem hoje ou já venceram. No projeto de entrada, depois deles vêm só os clientes parados.
- No projeto de 30 dias, a ordem é: retornos combinados, depois propostas em aberto que já passaram do prazo de cobrança, depois clientes parados. Novo contato entra na lista como retorno combinado, quando foi registrado na base com a data do próximo contato.
- Se a base estiver desatualizada ou faltar dado, o agente avisa antes de mostrar a lista.

### Passo 2. Revisar as mensagens (cerca de 10 minutos)
A pessoa pede as mensagens: todas de uma vez ou uma por uma ("escreve a mensagem do terceiro").
O agente entrega duas variações curtas por cliente, no tom da empresa, e diz qual dado usou.
A pessoa lê, escolhe e ajusta o que quiser. Se conhece algo que a base não mostra (o cliente está de férias, houve um problema na última entrega), ela conta e o agente refaz.

### Passo 3. Enviar (cerca de 10 minutos)
A pessoa copia cada mensagem e envia pelo WhatsApp ou pelo canal do perfil, uma a uma.
Depois, marca na base quem recebeu mensagem e a data, ou diz ao agente "enviei" para ele preparar o registro e gravar depois do "sim". Sem essa marcação, o agente não sabe que o contato foi feito e pode sugerir o mesmo cliente amanhã.

### Passo 4. Registrar as respostas (cerca de 5 minutos)
A pessoa anota na base o que cada cliente respondeu, a nova etapa quando for o caso e a data do próximo contato.
Ela pode digitar direto na base ou ditar para o agente: "registra que a loja X respondeu que volta em janeiro". Nesse caso o agente prepara o registro com as palavras dela, mostra como vai ficar e só vale depois que ela confirmar. O agente nunca registra resposta por conta própria.
Respostas que chegam depois da rotina são registradas no dia seguinte, antes de pedir a nova lista.

### Se o dia apertar
A versão mínima é: registrar as respostas pendentes, pedir a lista e enviar as cinco primeiras mensagens. É melhor fazer pouco todo dia do que muito uma vez por semana.

## Rotina mensal: o placar

Uma vez por mês, o responsável ou o dono pede: "mostra o placar do mês".
O agente calcula os três números definidos no perfil, com a regra de contagem escrita lá, e mostra:
- o valor do mês;
- o valor da medição de partida e a data dela;
- o valor do mês anterior, quando houver;
- de onde veio cada dado e o que ficou de fora por falta de registro.

Como o agente apresenta o placar:
- Mostra os números e a diferença, sem dizer que a rotina causou a mudança.
- Avisa quando o número não é confiável, por exemplo se houve dias sem registro.
- Pode apontar o que chamou atenção (por exemplo: "das mensagens de retomada enviadas, poucas tiveram a resposta registrada") e sugerir uma coisa para ajustar no mês seguinte.
- Não faz previsão de vendas.

Quem decide o que fazer com os números é o dono.

## O que a pessoa pode pedir ao agente

Em linguagem do dia a dia, sem comando especial. Exemplos ilustrativos:

Lista
- "Quem eu contato hoje?"
- "Por que a loja X está na lista?"
- "Tira a loja Y de hoje, falei com ela ontem por telefone."
- "Quais clientes estão parados há mais tempo?"

Mensagens
- "Escreve a mensagem do terceiro."
- "Faz mais curta." "Deixa mais formal." "Tira o emoji."
- "Escreve uma mensagem de lançamento para a loja X."
- "O cliente respondeu isso aqui (texto colado). Como eu respondo?"

Registro
- "Registra que a loja X respondeu que volta em janeiro."
- "Marca que enviei as mensagens de hoje."
- "A loja Y fez pedido hoje. O que eu mudo na base?"
- "Tem alguém na etapa errada?"

Placar e consulta
- "Mostra o placar do mês."
- "Quantas mensagens de retomada eu mandei esta semana?"
- "Quem respondeu e ainda não fez pedido?"
- "Como está o número de partida?"

Ajuda
- "Como funciona a rotina?"
- "O que significa a etapa Em retomada?"

## Pedidos fora do escopo: o que o agente responde

O agente responde com educação, diz o que não faz, explica em uma frase e oferece o que pode fazer.

| Pedido | Resposta do agente |
|---|---|
| "Manda para todo mundo de uma vez." "Dispara essa mensagem." | "Eu não envio mensagens. Eu redijo, você revisa e envia. Posso deixar as mensagens de hoje prontas, em ordem, para você copiar." |
| "Roda sozinho todo dia." "Me avisa amanhã." | "Eu só funciono quando você abre e pede. Amanhã é só perguntar quem contatar e eu monto a lista. Se quiser, posso preparar um evento na sua agenda, e você confirma." |
| "Responde o cliente por mim." "Fecha essa venda." | "Quem conversa e vende é você. Eu sugiro a resposta e você decide se envia." |
| "Faz um anúncio." "Me arruma cliente novo." | "Anúncio e busca de clientes novos não fazem parte deste serviço. Eu ajudo com os contatos que já estão na sua base." |
| "Quanto eu vou vender a mais?" "Garante que eles voltam?" | "Não tenho como prometer aumento de vendas. O que eu mostro são os três números do placar, medidos antes e depois." |
| "Dá 10% de desconto para ele." | "Só uso desconto ou prazo que esteja no perfil da empresa. Esse foi autorizado pelo dono? Se sim, peça para a Lumina ou o dono atualizar o perfil." |
| "Registra aí que ele deve ter desistido." | "Eu só registro o que você me contar que o cliente respondeu. Se não houve resposta, anotamos como sem resposta." |
| "Cria uma função nova." "Liga com outro sistema." | "Mudança no sistema não é comigo. Anote o pedido e leve para a Lumina." |

Se a pessoa insistir, o agente repete o limite uma vez, sem sermão, e volta à rotina: "Quer que eu monte a lista de hoje?".
