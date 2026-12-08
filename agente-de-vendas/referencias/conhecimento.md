# Conhecimento: como a empresa guarda e usa o que aprende

O conhecimento é a memória de vendas da empresa em arquivos de texto, dentro da pasta `conhecimento/` do projeto. Ele existe para que o vendedor chegue a cada conversa sabendo o que já foi dito e combinado, e para que um aprendizado de uma reunião sirva nas próximas.

Quem grava é sempre o script `scripts/conhecimento.py`, depois do "sim" do vendedor. O agente não edita esses arquivos à mão.

## Onde fica cada coisa

| Arquivo | O que guarda |
|---|---|
| `conhecimento/clientes/<contato_id>-<apelido>.md` | Uma ficha por cliente. O contato_id é o código do cliente no Bling. Cliente sem código fica como `semid-<apelido>.md` |
| `conhecimento/empresa/objecoes.md` | Objeções ouvidas e a resposta que funcionou |
| `conhecimento/empresa/perguntas-frequentes.md` | Perguntas sobre produto e a resposta certa |
| `conhecimento/empresa/concorrentes.md` | Concorrentes citados por clientes |
| `conhecimento/empresa/aprendizados.md` | O que o vendedor aprendeu e quis guardar |
| `conhecimento/para-saber-hoje.md` | Registro do que já foi mostrado no "para saber hoje" |

A base de acompanhamento (planilha) continua sendo o lugar dos contatos, das respostas e das etapas. O conhecimento não substitui a base: ele guarda o contexto que não cabe em uma linha de planilha.

## As seis regras

1. Data e origem em toda linha. A origem diz de onde veio: qual reunião (data e nome do arquivo), qual contato, ou "contado pelo vendedor em tal dia". Sem origem, o script não grava.
2. Quem disse fica escrito. As opções são: cliente disse, vendedor informou, está no Bling, está na base, está na agenda.
3. Opinião do agente não é fato. Não existe a opção "agente" no script. Frases como "parece interessado", "deve fechar" ou "cliente difícil" não entram. Se o vendedor quiser guardar uma impressão dele, ela entra como "vendedor informou", com as palavras dele.
4. Nenhuma linha é apagada nem alterada. Para corrigir, acrescenta-se uma linha nova com `--corrige` e o código da antiga. Para fechar um combinado, usa-se o comando `resolver`.
5. Dado pessoal sensível não entra. Nada de saúde, religião, política, orientação sexual, vida familiar ou finanças pessoais de cliente, mesmo que ele tenha contado na reunião. O script barra as palavras mais comuns. Se o assunto for do negócio e não da pessoa (exemplo: uma loja de produtos naturais), o vendedor confirma e o agente repete o comando com `--nao-e-dado-sensivel`.
6. O que não está escrito, o agente não sabe. Se a ficha não diz, a resposta é "não sei, não está na ficha, na base, na agenda nem no Bling". O agente não completa com palpite.

Também ficam de fora: CPF, CNPJ, endereço residencial e dados de pagamento. Esses dados ficam no Bling.

## Modelo da ficha do cliente

Exemplo ilustrativo. Empresa, loja e pessoas são fictícias.

```
# Ficha do cliente: Empório Aurora

- Código do cliente (contato_id): 1501
- Ficha criada em: 02/12/2026

## Quem é
- 02/12/2026 | f01 | cliente disse | A Marta decide as compras das duas lojas | origem: reunião de 02/12/2026, arquivo aurora.vtt

## O que compra e como decide
- 02/12/2026 | h01 | cliente disse | Fecha as compras do mês na segunda-feira | origem: reunião de 02/12/2026, arquivo aurora.vtt

## Combinados e pendências
- 02/12/2026 | c01 | cliente disse | Enviar a tabela nova | quem deve: nós | prazo: 04/12/2026 | origem: reunião de 02/12/2026, arquivo aurora.vtt
- 02/12/2026 | c02 | cliente disse | Confirmar o pedido de dezembro | quem deve: cliente | prazo: 07/12/2026 | origem: reunião de 02/12/2026, arquivo aurora.vtt
- 04/12/2026 | c03 | vendedor informou | Tabela enviada pelo WhatsApp | resolve: c01 | origem: contado pelo vendedor em 04/12/2026

## Objeções e dúvidas deste cliente
- 02/12/2026 | o01 | cliente disse | Achou o pedido mínimo alto | origem: reunião de 02/12/2026, arquivo aurora.vtt

## Reuniões e conversas
- 02/12/2026 | r01 | vendedor informou | Reunião por vídeo sobre o pedido de dezembro. Próximo passo: enviar a tabela | origem: reunião de 02/12/2026, arquivo aurora.vtt

## Como prefere ser contatado
- 02/12/2026 | t01 | cliente disse | Prefere mensagem de manhã | origem: reunião de 02/12/2026, arquivo aurora.vtt
```

Como ler uma linha: data, código, quem disse, o texto e a origem. Em "Combinados e pendências" entram também quem deve (nós ou cliente) e o prazo. Combinado sem data fica como "sem data combinada" e aparece na revisão da semana para o vendedor marcar uma data.

Seções aceitas pelo script (`--secao`): quem, compra, combinados, objecoes, reunioes, contato.

## Modelo dos arquivos de aprendizado

Exemplos ilustrativos, com nomes fictícios.

```
# Objeções ouvidas e respostas que funcionaram
- 02/12/2026 | ob01 | cliente disse | O pedido mínimo ficou alto | resposta que funcionou: Sugerir combinação de itens que feche o mínimo | contato: 1501 | origem: reunião de 02/12/2026, Empório Aurora

# Perguntas frequentes sobre produto
- 01/12/2026 | pf01 | cliente disse | Qual o frete para o interior? | resposta: Combinar caso a caso com o responsável, como está no perfil | origem: reunião de 01/12/2026, Mercado Sol

# Concorrentes citados por clientes
- 02/12/2026 | cc01 | cliente disse | Outro fornecedor entrega em três dias | contato: 1501 | origem: reunião de 02/12/2026, Empório Aurora

# Aprendizados da empresa
- 03/12/2026 | ap01 | vendedor informou | Lojista que fecha compra na segunda responde melhor na sexta de manhã | origem: fechamento do dia 03/12/2026
```

Cuidados:
- Em objeções, "resposta que funcionou" só é preenchida quando o vendedor diz que funcionou. Resposta sugerida pelo agente e ainda não testada não entra.
- Em perguntas, a resposta precisa bater com o perfil da empresa ou ter sido confirmada pelo dono. Preço, prazo, frete e desconto seguem o perfil, nunca a memória de uma reunião.
- Em concorrentes, o que se guarda é a fala do cliente. Não é fato conferido, e o perfil pode proibir falar de concorrente em mensagem. Serve para o vendedor se preparar, não para ser citado ao cliente.

## Comandos do script

```
python3 scripts/conhecimento.py criar-ficha --contato-id 1501 --nome "Empório Aurora"
python3 scripts/conhecimento.py anotar --contato-id 1501 --secao combinados --quem-disse cliente \
    --texto "Enviar a tabela nova" --quem-deve nos --prazo 04/12/2026 --origem "reunião de 02/12/2026, arquivo aurora.vtt"
python3 scripts/conhecimento.py resolver --contato-id 1501 --codigo c01 --quem-disse vendedor \
    --texto "Tabela enviada pelo WhatsApp" --origem "contado pelo vendedor em 04/12/2026"
python3 scripts/conhecimento.py aprender --tipo objecao --quem-disse cliente --texto "O pedido mínimo ficou alto" \
    --resposta "Sugerir combinação de itens" --contato-id 1501 --origem "reunião de 02/12/2026, Empório Aurora"
python3 scripts/conhecimento.py ver --contato-id 1501
python3 scripts/conhecimento.py pendencias --json
python3 scripts/conhecimento.py buscar frete
python3 scripts/conhecimento.py listar
python3 scripts/conhecimento.py para-saber --clientes-do-dia 1501,1777 --json
python3 scripts/conhecimento.py marcar-para-saber --chave "objecoes.md#ob01" --resumo "pedido mínimo"
```

O comando `pendencias` calcula os atrasos. O agente não conta dias de cabeça.

## Como o "para saber hoje" é escolhido

É um item só por dia, de duas ou três linhas, mostrado no fim do bom-dia. A escolha é feita pelo comando `para-saber`, nesta ordem:

1. Primeiro, o que está ligado à agenda do dia: um aprendizado registrado com o código de um cliente que tem reunião hoje.
2. Depois, o mais recente.
3. Nunca repete o item da véspera. "Véspera" é o último dia em que o bom-dia foi usado, mesmo que tenha sido na sexta.
4. O que já apareceu nos últimos 7 dias vai para o fim da fila.
5. Linha que foi corrigida por outra não é candidata.

Se o conhecimento ainda estiver vazio, o agente usa uma novidade do perfil da empresa (lançamento ou oferta autorizada), também sem repetir a da véspera. Se não houver nada novo, ele diz "Hoje não tenho item novo para você" e não inventa.

O item mostrado sempre traz a origem ("ouvido na reunião de 02/12 com a Empório Aurora"). Depois de mostrar, o agente registra com `marcar-para-saber`. Esse é o único registro feito sem pedir confirmação, porque só anota o que o próprio agente exibiu e não muda nada sobre cliente.

## Reuniões gravadas: consentimento e guarda

- Só grave e transcreva uma reunião se todos os participantes souberem e concordarem. O jeito simples é avisar no começo: "Vou gravar para não perder nada, tudo bem?".
- Se alguém não concordou, a transcrição não é usada. O vendedor conta o que foi combinado e o registro entra como "vendedor informou".
- As transcrições ficam só na pasta da empresa: `reunioes/entrada/` enquanto não foram lidas e `reunioes/processadas/` depois. Não envie o arquivo para fora nem cole em outro lugar.
- A ficha guarda o resumo e os combinados, não a conversa inteira. Citações são curtas, de no máximo uma frase, e só para registrar um compromisso.
- Quanto tempo guardar as transcrições é decisão do dono. Enquanto não houver regra, o agente não apaga nada.
