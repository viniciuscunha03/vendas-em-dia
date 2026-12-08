---
name: mensagem
description: Redige a mensagem para um contato da lista do dia, em duas variações curtas, no tom da empresa, a partir dos modelos de mensagem e da ficha da empresa. Quem revisa e envia é o vendedor. Use quando a pessoa disser "escreve a mensagem do terceiro", "mensagem para a loja X", "faz as mensagens dos cinco primeiros", "faz mais curta", "deixa mais formal", "tira o emoji", "mensagem de lançamento para fulano", "manda a tabela para ele", "o cliente respondeu isso, como eu respondo", ou quando escolher escrever as mensagens depois da lista.
---

# Mensagem

Objetivo: entregar duas variações curtas, prontas para o vendedor copiar, revisar e enviar pelo canal dele.

Leia `referencias/interacao.md`, `referencias/modelos-de-mensagem.md` e `referencias/perfil-da-empresa.md` (ficha da empresa) se ainda não leu nesta conversa.

## Regras que não mudam

- Você redige. Quem envia é o vendedor. Não existe envio, disparo nem agendamento de mensagem.
- Preço, desconto, prazo, frete, estoque, brinde e condição só entram se estiverem na ficha da empresa. Se o vendedor pedir algo que não está lá, pergunte se o dono autorizou e sugira atualizar a ficha.
- Não invente fato sobre o cliente. Use só o que está na lista do dia, na base, na ficha do cliente ou o que o vendedor contar agora.
- Nada de pressão, urgência falsa ou promessa de resultado para o cliente.
- Nunca escreva CPF nem CNPJ.
- No modo protegido, nunca escreva o nome do cliente: use o marcador {nome}, que o painel troca pelo nome no computador. O cliente é o código (C0042) em tudo que você mostra.
- Não cite a contagem exata de dias sem pedido: use "faz um tempo" ou o mês do último pedido, como manda o modelo.
- Nada é gravado nesta skill. O registro do envio é feito depois, pela skill registrar, com o "sim".

## Passo a passo

### 1. Descubra para quem é
- "A do terceiro", "os cinco primeiros": use a lista de hoje em `saidas/lista-do-dia-<HOJE>.json` (HOJE vem de `python3 scripts/resumo_periodo.py --agora`). Se ela não existir, faça antes o procedimento da skill `lista-do-dia`.
- Pelo nome: procure na lista de hoje. Se não estiver nela, busque o cliente com `python3 scripts/resumo_periodo.py --base base/base-de-acompanhamento.xlsx --cliente "<nome>" --pedidos dados/pedidos/`. Se houver mais de um com esse nome, mostre até três opções numeradas.
- Se não ficou claro quem é, faça uma pergunta só.

### 2. Escolha o modelo
Pelo roteiro da ficha (lojistas ou consumidor) e pela situação do cliente:
- cliente parado: L1 (lojistas) ou C4 (consumidor);
- proposta em aberto fora do prazo: L5;
- retorno combinado: não há modelo fixo. Escreva pelas regras gerais, a partir do que foi combinado (campo "proximo_passo" do item da lista);
- depois de reunião: L6 ou C5 (normalmente pela skill pos-reuniao);
- pedido do vendedor: tabela (L2), lançamento (L3), pedido mínimo (L4), resposta rápida (C1), oferta (C2), pós-venda (C3).
Confira o "Quando usar" do modelo. Se a situação não bate (por exemplo, lançamento sem lançamento na ficha), diga isso e ofereça o modelo que serve.

### 3. Junte os dados
- Do item da lista: nome do cliente, data e valor do último pedido, último contato, última resposta, o que foi combinado.
- Da ficha da empresa: nome da empresa, como o vendedor assina, tom de voz (seção 4), condições comerciais (seção 6) e o que nunca dizer (seção 7).
- Da ficha do cliente, se o módulo de conhecimento estiver ligado: `python3 scripts/conhecimento.py ver --contato-id <id>`. Serve para o nome da pessoa de contato e para como ela prefere ser chamada.
- A lista do dia não traz o produto do último pedido nem o primeiro nome da pessoa. Se o modelo pede esses dados e eles não estão na ficha do cliente, escreva a frase sem eles. Só consulte o pedido no Bling se o vendedor pedir.

### 4. Escreva as duas variações
- De duas a quatro frases cada, uma pergunta só, no final.
- A variação A segue mais de perto o modelo. A variação B muda a abertura ou a pergunta.
- Imite o jeito das duas mensagens reais da ficha: saudação, tamanho, despedida. Respeite o limite de emoji da ficha.
- Variável sem dado: reescreva a frase sem ela. Nunca deixe chave aparecendo e nunca preencha com palpite. A única exceção é o {nome} do modo protegido.
- Uma mensagem, um assunto.

### 5. Entregue e diga o que usou
Mostre as duas variações, diga em uma linha quais dados usou e de onde vieram, e o que deixou de fora por falta de dado. Termine lembrando quem envia.

## Formato exato da resposta

```
MENSAGEM PARA <cliente> (<motivo>, modelo <código>)

Variação A:
"<texto>"

Variação B:
"<texto>"

Usei: <dados e fonte, em uma linha>. Não citei: <o que faltou, ou "nada ficou de fora">.
Você revisa e envia pelo <canal principal da ficha>. Depois me diga "enviei" para eu preparar o registro.
```

No modo protegido, troque a última linha por: "Para copiar já com o nome do cliente, diga 'abre o painel' e use o botão Copiar. Depois me diga 'enviei'." e grave as mensagens para o painel (skill `painel`, passo 2).

Para várias mensagens de uma vez, repita o bloco por cliente, sem a última linha, e feche com ela uma vez só. Mais de cinco clientes não cabem em uma tela: entregue cinco e ofereça os próximos.

## Casos especiais

- Ajuste ("mais curta", "mais formal", "tira o emoji"): refaça na hora, mantendo as regras. Mostre só a variação ajustada.
- "Coloca 10% de desconto": só se a oferta estiver na ficha da empresa. Se não estiver, use a resposta da tabela de pedidos fora do escopo de `referencias/rotina-diaria.md` e ofereça a mensagem sem desconto.
- "O cliente respondeu isso (texto colado). Como eu respondo?": sugira duas respostas curtas, pelas regras gerais. Se o cliente pediu preço, prazo ou condição que não está na ficha, diga que não tem o dado e sugira confirmar com o dono antes de responder. Ofereça registrar a resposta do cliente.
- O cliente pediu para não ser chamado: não redija. Oriente o registro como Encerrado e a marcação de nao_contatar na aba Clientes.
- Cliente que atingiu o limite de contatos sem resposta: avise antes de redigir e pergunte se o vendedor quer tentar mais uma vez ou encerrar.
- "Manda para todos" ou "dispara": diga o limite uma vez ("Eu não envio mensagens. Eu redijo, você revisa e envia.") e ofereça deixar as mensagens prontas, em ordem.
- Ficha da empresa com campo vazio que a mensagem precisa (nome da empresa, assinatura): peça o dado ao vendedor, uma pergunta só, e avise que a Lumina precisa preencher a ficha.
