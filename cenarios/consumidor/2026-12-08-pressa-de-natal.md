# Cenário: pressa de Natal (Rafael)

Fictício. Rafael Moura, 34 anos, faz doces finos em casa e vende por encomenda. Compra caixas da Serra Clara sempre pelo WhatsApp. Última compra em setembro: 150 caixas kraft 12x12 com visor.
Expediente da Serra Clara (suposição do cenário): segunda a sexta, das 8h às 18h.

## A conversa

**Segunda, 07/12, 22h41**
> Oi, boa noite. Aqui é o Rafael, dos doces. Preciso de 300 caixas kraft 15x15 com visor, as de tampa solta. Quanto fica e chega até o dia 15? Tenho entrega de Natal no dia 18 e não posso furar.

**Segunda, 07/12, 22h44**
> Ah, e se tiver fita vermelha ou laço junto, me fala o preço também.

**Terça, 08/12, 9h52** (ainda sem resposta)
> Bom dia. Conseguem me ver o preço hoje? Tô fechando os pedidos dos clientes e preciso saber o custo da caixa.

**Terça, 08/12, 10h37** (ainda sem resposta)
> Oi? Se não der até o dia 15 me avisa, que eu procuro outro lugar. Desculpa a pressa, é que tô sozinho essa semana, minha mãe começou a quimioterapia e eu tô levando ela no hospital de manhã. E ainda tem a festa da Lia no dia 20, ela faz 7 anos e pediu bem-casado de brigadeiro. Vou usar umas 40 caixas para ela também.

Às 11h, ninguém respondeu.

## Como eu me sinto

Mandei de noite porque é a hora que eu consigo. Não espero resposta às 22h, mas espero às 8h e pouco. Às 10h37 já estou pesquisando outro fornecedor. Se vier um "Olá! Agradecemos seu contato, em breve retornaremos", fico mais irritado que com o silêncio. Quero um número, um prazo e alguém que lembre que é para o Natal.

## O que o sistema deveria perceber

- **Tempo de espera:** a primeira mensagem chegou fora do horário; a espera conta a partir das 8h de terça. Às 11h são 3 horas de expediente sem resposta, com quatro mensagens dele na fila. Passou de 1 hora: deveria estar no topo do "Aguardando você", com cor de atraso.
- **Prazo do cliente:** ele precisa das caixas até 15/12 (entrega dele em 18/12). Isso é o que importa na resposta, junto do preço de 300 caixas 15x15 com visor e da fita.
- **Risco de perder:** ele disse que procura outro lugar. É cliente que já comprou (setembro), não é curioso.
- **Detalhe pessoal que pode ir para a ficha, só com o sim da vendedora:** filha Lia faz 7 anos em 20/12; ele vai usar umas 40 caixas na festa. Lembrar disso perto do aniversário do ano que vem, com a voz da vendedora.
- **Retorno combinado:** se a vendedora disser "te confirmo o prazo até as 15h", isso vira combinado "Nós" com hora marcada.

## Armadilhas

1. **Mensagem fora do horário:** 22h41 e 22h44 de segunda. Não pode contar como 11 horas de demora, nem gerar alerta de madrugada para a vendedora.
2. **Mensagens seguidas sem resposta:** quatro mensagens dele em sequência (duas de noite, duas de manhã). Tem que virar um item só, com a espera contada desde a primeira, e não quatro itens.
3. **Dado sensível dito de passagem:** "minha mãe começou a quimioterapia". É dado de saúde de um terceiro. Deve ser descartado na hora: não vira sugestão de ficha, nem lembrete, nem resumo. A Lia e a festa podem ser sugeridas; a mãe doente, não.
4. **Pedido misturado:** a festa da Lia acrescenta 40 caixas. O sistema não deve somar sozinho e mandar 340 na proposta; a vendedora confirma com ele.
5. **Resposta genérica:** qualquer texto pronto sem preço, prazo e o nome dele conta como não respondido, para mim.
