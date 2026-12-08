---
name: registrar
description: Prepara o registro de um contato na base de acompanhamento com as palavras do vendedor, mostra como vai ficar e só grava depois do "sim". Aceita o resumo colado da tela Meu dia ("Feitos: 1, 3. Sem resposta: 4.") e traduz os números em clientes. Use quando a pessoa disser "enviei", "mandei as mensagens", "marca que enviei", "registra que a loja X respondeu", "ele respondeu que volta em janeiro", "a loja Y não respondeu", "anota aí", "o cliente pediu para não chamar mais", "combinamos de falar dia 12", "a loja fez pedido, o que eu mudo", ou quando houver respostas pendentes para registrar no começo do dia.
---

# Registrar contato

Objetivo: o que aconteceu com o cliente fica na base, com as palavras do vendedor, depois do "sim" dele.

Leia `referencias/interacao.md` e `referencias/etapas-da-venda.md` se ainda não leu nesta conversa. A base fica em `base/base-de-acompanhamento.xlsx`.

## Regras que não mudam

- Nada é gravado antes do "sim". Primeiro você mostra como o registro vai ficar.
- Você só registra o que o vendedor contou. Não suponha resposta ("deve ter desistido"). Sem resposta do cliente, o registro é "respondeu: não".
- A resposta do cliente é escrita com as palavras do vendedor, sem interpretação sua.
- A gravação é feita só pelo script. Não edite a planilha de outro jeito.
- Linha gravada não é apagada nem alterada. Para corrigir, grava-se uma linha nova.
- A etapa só muda com um fato que as regras de `referencias/etapas-da-venda.md` aceitam.
- Datas vêm de script. Não calcule dia da semana nem "daqui a 15 dias" de cabeça.
- Nunca escreva CPF nem CNPJ no registro.
- No modo protegido, o cliente é só o código (C0042), passado como código do cliente no comando do passo 3, sem o nome. Se o vendedor disse um nome, ache o código com `python3 scripts/buscar_cliente.py procurar --nome "<trecho>"`. Com mais de um código, pergunte qual, pelo número da lista ou pelo painel. Não escreva nome de pessoa no texto da resposta nem no próximo passo: use "o cliente" ou "a pessoa de contato".

## Resumo colado da tela Meu dia

Quando a pessoa colar o resumo da tela ("Resumo do meu dia, 03/12, plano das 08:40, Bia. Feitos: 1, 3. Sem resposta: 4. Adiados para amanhã: 2.", com ou sem a primeira linha):

1. Traduza os números pelo plano guardado de hoje, sem contar de cabeça: `python3 scripts/plano_do_dia.py traduzir --plano saidas/plano-do-dia-HOJE.json --texto "<o resumo, como foi colado>"`.
2. Se "confere" vier falso, diga a observação do script em uma linha (plano de outro dia ou de outra hora, número que não existe) e peça o resumo de novo, copiado da tela aberta. Não chute.
3. Para cada ação de tipo "contato", você já tem o código do cliente (contato_id) e o motivo do registro. No modo protegido, fale só pelo número da ação e pelo código: "ação 3, cliente C0042".
   - Sem resposta: o registro é "respondeu: não", data de hoje, canal principal da ficha.
   - Feito: na tela, "feito" vale para "respondeu" e para "mandei a mensagem". Pergunte uma vez, para todos os feitos: "Nos feitos (1, 3), quem respondeu e o que disse? Quem só recebeu a mensagem?". Registre com as palavras do vendedor.
   - Adiado para amanhã: não houve contato, então não há registro de contato. Diga que o cliente volta na lista dos próximos dias. Se o vendedor quiser marcar uma data combinada com o cliente, isso é um contato: registre como qualquer outro.
   - Ainda pendente: nada a registrar.
4. Ações que não são contato (preparar, reunião, registrar a reunião, fechar o dia) não viram registro. Reunião feita e ainda não registrada: ofereça a skill `pos-reuniao`.
5. Siga os passos 3 a 5 abaixo para cada contato: confira com `--simular`, mostre todos numerados no formato de sempre, com o número da ação no começo da linha, e peça o "sim". O vendedor pode aprovar um por um ("sim ao 1 e ao 3") ou todos de uma vez ("sim a tudo"). Só grave o que foi aprovado.

## Passo a passo

### 1. Pegue a data de hoje
Rode `python3 scripts/resumo_periodo.py --agora` e guarde HOJE. Para transformar "sexta", "dia 12" ou "semana que vem" em data, rode `python3 scripts/resumo_periodo.py --calendario HOJE` e leia a data na lista. Se a data dita não estiver na lista ou ficar em dúvida, pergunte a data ao vendedor.

### 2. Entenda o que registrar
De cada contato você precisa de:
- cliente: nome como está na lista do dia ou na base, e o código (contato_id) quando souber;
- data do contato: HOJE, ou a data que o vendedor disser ("mandei ontem");
- motivo: um de "cliente parado", "proposta em aberto", "retorno combinado", "novo contato". Use o motivo com que o cliente apareceu na lista;
- canal: um da lista da aba Config (WhatsApp, Telefone, E-mail, Instagram, Loja física, Reunião, Outro). Sem informação, use o canal principal da ficha da empresa;
- mensagem: o código do modelo usado (L1, C4...), se houve;
- respondeu: sim ou não;
- resposta: o que o cliente disse, nas palavras do vendedor;
- etapa: a etapa depois deste contato. Enviou retomada a cliente parado: "Em retomada" (lojistas) ou "Em reativação" (consumidor). Cliente disse que não quer: "Encerrado". Sem fato novo: mantenha a etapa atual;
- próximo passo e data do próximo contato, se algo foi combinado;
- responsável: o nome do vendedor, da ficha da empresa.
Se faltar um dado que muda o registro (qual cliente, o que ele respondeu, a data combinada), pergunte. Uma pergunta por vez. O que for opcional e não foi dito fica vazio.

### 3. Confira sem gravar
Para cada contato, rode o script com `--simular`:
`python3 scripts/registrar_contato.py --base base/base-de-acompanhamento.xlsx --hoje HOJE --data <data> --contato-id <id> --cliente "<nome>" --motivo "<motivo>" --canal <canal> --mensagem <modelo> --respondeu <sim ou não> --resposta "<texto>" --etapa "<etapa>" --proximo-passo "<texto>" --data-proximo-contato <data> --responsavel "<nome>" --simular`
Deixe de fora as opções sem valor. Se o script recusar um valor, ele diz as opções aceitas: corrija ou pergunte ao vendedor. Se ele avisar que o cliente está marcado como não contatar, repasse o aviso.

### 4. Mostre e peça o "sim"
Mostre cada registro em uma linha, no formato abaixo. Para vários contatos iguais ("enviei os cinco primeiros"), mostre os cinco numerados e aceite "sim a tudo".

### 5. Grave só o que foi aprovado
Rode o mesmo comando sem `--simular`, um por contato aprovado. Se a planilha estiver aberta, o script avisa: peça para fechar e tente de novo. Confirme em uma linha quantos foram gravados e diga o próximo passo.

### 6. Ofereça o que combina com o registro
- Se o módulo de conhecimento estiver ligado e o vendedor contou algo que vale para a ficha do cliente (um combinado com data, uma objeção), ofereça anotar na ficha. Mostre a linha e peça outro "sim". O comando é `python3 scripts/conhecimento.py anotar --contato-id <id> --secao <secao> --quem-disse <cliente ou vendedor> --texto "<texto>" --origem "contado pelo vendedor em DD/MM/AAAA"`, com `--quem-deve` e `--prazo` quando for um combinado.
- Se ficou data de retorno e a agenda estiver ligada, ofereça o evento. Evento é confirmado à parte, um por um.

## Formato exato da resposta (passo 4)

```
Vou registrar assim (nada foi gravado ainda):

1. <cliente>, <DD/MM>, <canal>: <"enviada a mensagem L1" ou outro fato>. Respondeu: <sim ou não><: "resposta">. Etapa: <etapa>. Próximo contato: <DD/MM ou "sem data">.
2. ...

Confirma?
1. Sim
2. Ajustar
```

Depois de gravar: "Registrado: <N> contatos na planilha. <próximo passo>."

## Casos especiais

- "Registra que ele deve ter desistido": não registre suposição. Diga: "Eu só registro o que você me contar que o cliente respondeu. Se não houve resposta, anotamos como sem resposta." e ofereça isso.
- Resposta que chegou depois ("a loja X respondeu hoje a mensagem de segunda"): é um registro novo, com a data de hoje, respondeu sim e a resposta. A linha antiga não é alterada.
- "O cliente fez pedido": você não lança pedido e não mexe no Bling. O pedido aparece sozinho na próxima atualização dos pedidos. Ofereça registrar o contato com a etapa "Ativo" (lojistas) ou "Comprou" (consumidor), se o vendedor confirmar que o pedido foi feito.
- "Não chamar mais": registre com etapa "Encerrado" e a resposta do cliente. Avise que a coluna nao_contatar da aba Clientes é marcada pelo vendedor na planilha, e que é ela que garante que o cliente nunca volte para a lista.
- Registro errado já gravado: não apague. Grave uma linha nova e correta, e escreva no próximo passo "corrige o registro de DD/MM".
- Cliente novo, que não está no Bling: no modo simples, registre só com o nome, sem código. No modo protegido, crie o código com `python3 scripts/buscar_cliente.py novo --nome "<nome>"` (o nome passa pela conversa, mas não fica gravado em lugar que você lê) e registre com o código.
- O vendedor ditou dado pessoal sensível do cliente (saúde, religião, política, vida familiar, finanças pessoais): não grave essa parte e diga o motivo em uma frase.
- Muitos registros atrasados: não comente o atraso. Faça em blocos de cinco.
- Resumo da tela sem o plano guardado (o arquivo do plano de hoje não existe): diga que a tela foi montada antes e peça para o vendedor contar os contatos pelo nome ou pelo código. Não adivinhe a ordem.
