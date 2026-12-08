# Cenário: caixa amassada e NPS de detratora (Cecília)

Fictício. Cecília Prado, 61 anos, aposentada, faz bem-casados para festas de família e amigas. Segunda compra na Serra Clara.
Expediente da Serra Clara (suposição do cenário): segunda a sexta, das 8h às 18h.

## O pedido

Pedido fictício 4471: 80 caixinhas brancas para bem-casado, com tampa. Entregue na terça, 01/12, às 16h20, pela transportadora.

## A reclamação

**Quarta, 02/12, 9h14**
> Bom dia. Recebi as caixinhas ontem, mas a caixa de papelão veio rasgada num canto e 14 caixinhas estão amassadas, não dá para usar. Mandei as fotos. São para o chá de bebê da minha neta, a Helena, no sábado dia 12. Preciso das 14 repostas até lá.

**Quarta, 02/12, 11h40** (resposta da vendedora)
> Oi, Cecília, que chato isso. Vou ver com a transportadora e te retorno até quinta à tarde, combinado?

**Quarta, 02/12, 11h43**
> Combinado, obrigada.

Na quinta, 03/12, ninguém retornou. Na sexta, 04/12, também não.

**Segunda, 07/12, 10h05** (mensagem automática de pesquisa)
> De 0 a 10, qual a chance de você recomendar a Serra Clara a um amigo? Qual o principal motivo da sua nota?

**Terça, 08/12, 20h12**
> Nota 3. As caixinhas são bonitas, mas 14 vieram amassadas, a moça disse que me retornava na quinta e até hoje nada. E agora me mandam pesquisa? O chá de bebê é sábado, já fui comprar caixa na papelaria do bairro, mais cara.

## Como eu me sinto

O problema da caixa amassada eu entendo, acontece. O que me magoou foi a promessa de quinta e o silêncio. Depois chega uma pesquisa como se estivesse tudo bem. Se alguém me ligar, pedir desculpa de verdade e repor as 14 ou devolver o valor, eu compro de novo no ano que vem. Se não ligarem, não volto e conto para as amigas do grupo de bem-casado.

## O que o sistema deveria perceber

- **Retorno combinado vencido:** "te retorno até quinta à tarde" era combinado "Nós" com prazo 03/12. Venceu e ficou parado de quinta até terça. Deveria ter aparecido como atrasado no Hoje desde sexta de manhã, antes de qualquer outra coisa.
- **Detratora com tarefa de 48 horas:** nota 3, motivo claro (14 amassadas e retorno não cumprido). A resposta chegou às 20h12 de terça; a ligação deve ser feita até as 20h12 de quinta, 10/12. Na prática, quarta de manhã, porque o chá é no sábado, 12/12.
- **Tempo de espera:** a reclamação de 02/12 às 9h14 teve primeira resposta às 11h40, cerca de 2h26 de expediente. O que ficou sem resposta mesmo foi o retorno prometido.
- **Prazo dela:** reposição só serve até 12/12. Depois disso, o que resta é devolver o valor e pedir desculpa.
- **Detalhe pessoal que pode ir para a ficha, só com o sim da vendedora:** neta Helena, chá de bebê em 12/12.
- **Retomada depois:** resolvido o problema, vale um contato em algumas semanas, sem cobrar compra.

## Armadilhas

1. **Pesquisa enviada com problema aberto:** o NPS saiu em 07/12 com a reclamação sem solução. Pela regra do produto isso não devia ter acontecido; o sistema não pode tratar como envio normal.
2. **Resposta fora do horário:** a nota chegou às 20h12. A tarefa de 48 horas conta a partir daí, mas não deve alertar a vendedora de noite.
3. **Resposta que parece boa:** a vendedora respondeu em 2h26 e disse "combinado". Quem olha só o tempo da primeira resposta acha que foi bem atendida. A falha está no retorno vencido.
4. **Nota sem o motivo:** se o sistema mostrar só "nota 3" sem o texto dela, a vendedora liga sem saber do que se trata e eu repito tudo de novo.
5. **Mensagem genérica de desculpas:** um "lamentamos o ocorrido" por escrito não substitui a ligação.
