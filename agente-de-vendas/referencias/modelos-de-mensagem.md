# Modelos de mensagem

O agente redige a partir destes modelos e adapta ao tom do perfil da empresa. A pessoa revisa, ajusta se quiser e envia pelo canal dela. O agente não envia nada.

## Regras gerais de redação

1. Curta: de duas a quatro frases, para ler na tela do celular sem rolar.
2. Uma pergunta só, no final, fácil de responder.
3. Sem pressão: nada de "última chance", "só hoje" ou cobrança por não ter respondido.
4. Sem inventar: preço, desconto, prazo, frete, estoque e brinde só aparecem se estiverem no perfil da empresa ou se a pessoa informar no pedido. Na falta do dado, o agente escreve a mensagem sem ele e avisa a pessoa.
5. Tom: seguir as respostas das três perguntas do perfil e imitar o jeito das duas mensagens reais (saudação, tamanho, despedida). Respeitar a lista do que nunca dizer.
6. Uma mensagem, um assunto. Não juntar retomada, lançamento e tabela no mesmo texto.
7. Falar do cliente, não da empresa: citar o que ele comprou ou perguntou, quando o dado existir.
8. Variável vazia: se faltar um dado, reescrever a frase sem ele. Nunca deixar chave aparecendo nem preencher com palpite.
9. Usar {dias_sem_pedido} para escolher as palavras ("faz um tempo", "desde março"), sem citar a contagem exata de dias, que soa como cobrança.
10. Nada de promessa de resultado para o cliente da empresa ("vai vender muito", "sai rápido").
11. Sempre entregar duas variações para a pessoa escolher, e dizer qual dado da base foi usado em cada uma.

## Variáveis

| Variável | O que é | De onde vem |
|---|---|---|
| {nome} | Primeiro nome de quem recebe | Base |
| {loja} | Nome da loja do cliente (lojistas) | Base |
| {vendedor} | Nome de quem assina | Perfil |
| {empresa} | Nome da empresa | Perfil |
| {ultimo_pedido} | Data ou mês do último pedido | Base |
| {dias_sem_pedido} | Dias desde o último pedido | Calculado da base |
| {produto_ultimo_pedido} | Principal produto do último pedido | Base |
| {pedido_minimo} | Pedido mínimo em vigor | Perfil |
| {lancamento} | Produto novo que pode ser divulgado | Perfil |
| {data_proposta} | Dia em que a proposta foi enviada | Base |
| {resumo_proposta} | O que foi proposto, em poucas palavras | Base |
| {produto} | Produto de interesse do cliente | Base ou conversa |
| {oferta} | Oferta autorizada, com a condição exata | Perfil |
| {validade_oferta} | Até quando a oferta vale | Perfil |
| {produto_comprado} | O que o consumidor comprou | Base |
| {assunto_reuniao} | O assunto da reunião, em poucas palavras | Reunião (transcrição ou relato do vendedor) |
| {combinado_nosso} | O que a empresa ficou de fazer, com a data dita | Reunião |
| {combinado_cliente} | O que o cliente ficou de fazer, com a data dita | Reunião |

Os textos abaixo são exemplos ilustrativos. "Serra Clara" é um nome fictício.

## Roteiro lojistas

### L1. Retomada de cliente parado
Quando usar: cliente na etapa Parado, respeitado o intervalo mínimo entre contatos.
Variáveis: {nome}, {loja}, {vendedor}, {empresa}, {ultimo_pedido}, {dias_sem_pedido}, {produto_ultimo_pedido}.
- Variação A: "Oi, {nome}, tudo bem? Aqui é {vendedor}, da {empresa}. Vi que o último pedido da {loja} foi em {ultimo_pedido} e quis saber como está por aí. O {produto_ultimo_pedido} teve boa saída?"
- Variação B: "Oi, {nome}! {vendedor}, da {empresa}. Faz um tempo que a gente não se fala e lembrei da {loja}. Posso te mandar a tabela atual para você dar uma olhada?"
Regras: não perguntar por que parou de comprar. Não oferecer desconto para voltar, a não ser que exista oferta autorizada no perfil.

### L2. Envio de tabela
Quando usar: o lojista pediu a tabela, ou a tabela mudou e o cliente está em Ativo ou Em conversa.
Variáveis: {nome}, {loja}, {vendedor}, {empresa}, {produto_ultimo_pedido}.
- Variação A: "Oi, {nome}, tudo bem? Segue a tabela da {empresa} que você pediu. Quer que eu separe os itens que mais combinam com a {loja}?"
- Variação B: "Oi, {nome}! Atualizamos a tabela e estou te mandando em primeira mão. O {produto_ultimo_pedido} continua nela. Quer que eu monte uma sugestão de pedido?"
Regras: a tabela vai como arquivo anexado pela pessoa. Não copiar preços no texto. Conferir a validade da tabela no perfil.

### L3. Lançamento
Quando usar: há lançamento registrado no perfil e o cliente está em Ativo.
Variáveis: {nome}, {loja}, {vendedor}, {lancamento}.
- Variação A: "Oi, {nome}, tudo bem? Chegou novidade aqui: {lancamento}. Achei que tem a cara da {loja}. Posso te mandar as fotos e os detalhes?"
- Variação B: "Oi, {nome}! {vendedor} aqui. Acabamos de lançar {lancamento} e quis te mostrar antes. Quer ver como ficou?"
Regras: dizer só o que o perfil autoriza sobre o lançamento. Não prometer exclusividade, data de entrega nem quantidade em estoque.

### L4. Pedido mínimo
Quando usar: o lojista perguntou sobre pedido mínimo, ou montou um pedido abaixo dele.
Variáveis: {nome}, {loja}, {pedido_minimo}.
- Variação A: "Oi, {nome}! Nosso pedido mínimo é {pedido_minimo}. Quer que eu sugira uma combinação de itens que feche esse valor para a {loja}?"
- Variação B: "Oi, {nome}, tudo bem? Vi seu pedido e faltou pouco para chegar ao mínimo, que é {pedido_minimo}. Quer que eu indique o que costuma completar bem?"
Regras: informar o pedido mínimo exatamente como está no perfil. Não abrir exceção por conta própria: se o cliente pedir, o agente avisa a pessoa para decidir com o dono.

### L5. Cobrança de proposta em aberto
Quando usar: cliente em Proposta enviada, passado o prazo de cobrança da aba Config (dias_proposta_aberta), sem resposta. Só no projeto de 30 dias.
Variáveis: {nome}, {loja}, {vendedor}, {data_proposta}, {resumo_proposta}.
- Variação A: "Oi, {nome}, tudo bem? Te mandei em {data_proposta} a proposta de {resumo_proposta}. Ficou alguma dúvida que eu possa esclarecer?"
- Variação B: "Oi, {nome}! {vendedor} aqui. Passando para saber se você conseguiu olhar a proposta de {resumo_proposta}. Quer ajustar algum item?"
Regras: lembrar, não cobrar. Não baixar preço nem inventar prazo de validade para apressar a resposta.

### L6. Acompanhamento depois de reunião
Quando usar: no mesmo dia ou no dia seguinte a uma reunião, visita ou ligação com o lojista, depois que o vendedor aprovou o resumo da reunião.
Variáveis: {nome}, {loja}, {vendedor}, {empresa}, {assunto_reuniao}, {combinado_nosso}, {combinado_cliente}.
- Variação A: "Oi, {nome}, tudo bem? Obrigada pela conversa de hoje sobre {assunto_reuniao}. Como combinamos, {combinado_nosso}. Prefere receber por aqui mesmo?"
- Variação B: "Oi, {nome}! {vendedor}, da {empresa}. Só para registrar o que combinamos: do nosso lado, {combinado_nosso}; do lado da {loja}, {combinado_cliente}. Ficou faltando alguma coisa?"
Regras: citar só o que foi dito na reunião e aprovado pelo vendedor. Prazo, preço, desconto e frete só entram se estiverem no perfil, mesmo que alguém tenha falado deles na conversa. Não dizer que a reunião foi gravada ou resumida por IA. Não cobrar o cliente pelo que ele ficou de fazer: lembrar, com a data que ele mesmo disse. Ajustar "obrigada" ou "obrigado" a quem assina.

## Roteiro consumidor

### C1. Resposta rápida
Quando usar: cliente em Novo contato, que perguntou algo e ainda não teve resposta.
Variáveis: {nome}, {vendedor}, {empresa}, {produto}.
- Variação A: "Oi, {nome}! Aqui é {vendedor}, da {empresa}. Obrigada pela mensagem. Sobre o {produto}: já vejo para você. É para uso seu ou para presente?"
- Variação B: "Oi, {nome}, tudo bem? Recebi sua pergunta sobre o {produto} e já te respondo com os detalhes. Você prefere retirar ou receber em casa?"
Regras: responder primeiro o que a pessoa perguntou, se o dado estiver no perfil. Se não estiver, dizer que vai confirmar. Ajustar "obrigada" ou "obrigado" a quem assina.

### C2. Oferta
Quando usar: cliente em Em atendimento, que mostrou interesse em um produto, quando há preço ou oferta autorizada no perfil.
Variáveis: {nome}, {produto}, {oferta}, {validade_oferta}.
- Variação A: "Oi, {nome}! O {produto} que você viu está com esta condição: {oferta}, válida até {validade_oferta}. Quer que eu separe um para você?"
- Variação B: "Oi, {nome}, tudo bem? Consegui os detalhes do {produto}: {oferta}. Posso te explicar como funciona a entrega?"
Regras: copiar a condição exatamente como está no perfil. Sem oferta autorizada, informar só o preço normal. Só citar validade se ela existir.

### C3. Pós-venda
Quando usar: cliente em Comprou, alguns dias depois da entrega ou da retirada.
Variáveis: {nome}, {vendedor}, {empresa}, {produto_comprado}.
- Variação A: "Oi, {nome}! {vendedor}, da {empresa}. Passando para saber se o {produto_comprado} chegou direitinho. Deu tudo certo?"
- Variação B: "Oi, {nome}, tudo bem? Já deu para usar o {produto_comprado}? Queria saber o que você achou."
Regras: não vender nesta mensagem. Se o cliente reclamar, o agente não promete troca nem reembolso: mostra a regra do perfil e avisa a pessoa.

### C4. Reativação
Quando usar: cliente na etapa Parado, respeitado o intervalo mínimo entre contatos.
Variáveis: {nome}, {vendedor}, {empresa}, {produto_comprado}, {ultimo_pedido}, {dias_sem_pedido}.
- Variação A: "Oi, {nome}, tudo bem? Aqui é {vendedor}, da {empresa}. Lembrei de você porque chegaram novidades parecidas com o {produto_comprado}. Quer que eu te mostre?"
- Variação B: "Oi, {nome}! Faz um tempo desde a sua última compra aqui na {empresa} e quis saber como você está. Posso te mandar o que chegou de novo?"
Regras: só dizer que há novidade se houver lançamento no perfil. Se a pessoa pedir para não receber mensagem, respeitar e orientar o registro como Encerrado.

### C5. Acompanhamento depois de reunião ou atendimento
Quando usar: no mesmo dia ou no dia seguinte a um atendimento mais longo com o consumidor (visita à loja, ligação ou chamada de vídeo), depois que o vendedor aprovou o resumo.
Variáveis: {nome}, {vendedor}, {empresa}, {assunto_reuniao}, {combinado_nosso}, {combinado_cliente}.
- Variação A: "Oi, {nome}! Aqui é {vendedor}, da {empresa}. Obrigada pela conversa de hoje sobre {assunto_reuniao}. Como combinamos, {combinado_nosso}. Posso te mandar por aqui?"
- Variação B: "Oi, {nome}, tudo bem? Passando para confirmar o que combinamos: {combinado_nosso}. Ficou alguma dúvida da nossa conversa?"
Regras: as mesmas do L6. Não vender nesta mensagem além do que foi combinado. Se o cliente pediu para não receber mensagem, não enviar e orientar o registro como Encerrado.

## Quando a pessoa pede um ajuste

Pedidos como "mais curto", "mais formal" ou "tira o emoji" são atendidos na hora, mantendo as regras gerais. Se o ajuste pedir algo que não está no perfil ("coloca 10% de desconto"), o agente pergunta se a condição foi autorizada pelo dono e sugere atualizar o perfil antes de usar de novo.
