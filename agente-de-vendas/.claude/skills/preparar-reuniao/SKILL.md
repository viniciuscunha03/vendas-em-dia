---
name: preparar-reuniao
description: Prepara o vendedor para uma reunião, visita ou ligação com um cliente. Junta a ficha do cliente, o histórico de pedidos, os últimos contatos e as pendências prometidas, e sugere o objetivo da conversa, três perguntas e os pontos de atenção. Use quando a pessoa disser "me prepara para a reunião com a loja X", "tenho reunião às 10", "o que eu preciso saber antes de falar com fulano", "vou visitar a loja Y", "vou ligar para o cliente Z", "resumo do cliente antes da conversa", "o que ficou combinado com ele".
---

# Preparar reunião

Objetivo: em uma tela, o vendedor entra na conversa sabendo quem é o cliente, o que foi combinado e o que quer sair dela.

Leia `referencias/interacao.md` e `referencias/conhecimento.md` se ainda não leu nesta conversa.

## Regras que não mudam

- Só fatos com fonte: ficha, base, Bling, agenda ou transcrição. O que não achar, diga "não sei" ou "não encontrei".
- Valores, datas e contagens vêm dos scripts ou do Bling. Não faça conta de cabeça.
- Nada de previsão ("ele vai fechar") nem de avaliação da pessoa ("cliente difícil").
- Preço, desconto, prazo e frete só se estiverem no perfil da empresa.
- Não grave nada nesta skill.
- No modo protegido, ache o código do cliente com `python3 scripts/buscar_cliente.py procurar --nome "<trecho>"` e use o código nas leituras. Na resposta, o cliente aparece pelo código; o nome está no painel.

## Passo a passo

### 1. Descubra qual é a reunião
- Se a pessoa disse o cliente, use esse.
- Se disse só o horário ("a das 10"), leia a agenda de hoje como na skill bom-dia (conector primeiro, depois `python3 scripts/agenda_ics.py agenda/agenda.ics --hoje`) e ache o evento.
- Se não disse nada, pegue a próxima reunião de hoje na agenda e confirme: "É a das 10:00 com a Empório Aurora?".
- Se o cliente não ficou claro, ofereça até três opções numeradas com os nomes mais parecidos da base. Uma pergunta só.

### 2. Junte o que existe sobre o cliente
Faça estas leituras. Se uma falhar, siga com as outras e avise no fim.
1. Ficha: `python3 scripts/conhecimento.py ver --contato-id <id>` (ou `--cliente "<nome>"`).
2. Pendências: `python3 scripts/conhecimento.py pendencias --contato-id <id> --json`. Os dias de atraso vêm daqui.
3. Últimos contatos e pedidos: chame o subagente `analista-de-carteira` com o pedido "Resumo do cliente <id ou nome>". Ele devolve os três últimos contatos da base, a etapa atual, o último pedido, os dias sem pedido e as compras na janela, com a definição de cada número. Sem subagente, rode `python3 scripts/resumo_periodo.py --base <base> --cliente <id ou nome> --pedidos <pedidos>`. Se o script devolver mais de um cliente com esse nome, mostre as opções numeradas e pergunte.
4. Detalhe do último pedido (opcional, só se a pessoa pedir ou se a reunião for sobre um pedido): no modo simples, consulte o pedido no Bling pelo conector para ver os itens, sem ler nem repetir CPF ou CNPJ. No modo protegido não há consulta pedido a pedido: diga que os itens estão no Bling.
5. Evento na agenda: título, horário, local e a descrição, se houver.
6. Perfil da empresa (`referencias/perfil-da-empresa.md`): lançamentos do período, ofertas autorizadas, pedido mínimo e o que nunca dizer.
7. Conhecimento da empresa: `python3 scripts/conhecimento.py buscar "<termo>"` para as objeções que este cliente já fez, e veja se existe resposta que funcionou.

### 3. Sugira o objetivo
Uma frase, que dependa do que o vendedor pode fazer na conversa. Escolha pelo fato mais forte:
- Há combinado nosso em aberto: "Cumprir o combinado X e marcar o próximo passo."
- Cliente parado: "Entender como está a saída do produto e combinar a data do próximo contato."
- Proposta em aberto: "Tirar a dúvida que travou a proposta e combinar a data da resposta."
- Cliente ativo, sem pendência: "Apresentar o lançamento do perfil e confirmar quando ele costuma repor."
Se não houver base para sugerir, pergunte: "Qual é o seu objetivo nesta conversa?" e monte o resto a partir da resposta.

### 4. Sugira três perguntas
Perguntas abertas, curtas, ligadas a um fato do cliente. Uma de cada tipo:
1. Sobre o que ele comprou ou disse da última vez.
2. Sobre o que trava ou atrasa a compra (uma objeção já ouvida, se houver).
3. Sobre o próximo passo e a data.
Não pergunte por que ele parou de comprar (regra do modelo L1). Não sugira pergunta sobre a vida pessoal.

### 5. Liste os pontos de atenção
No máximo quatro. Entram aqui:
- pendência nossa em aberto ou vencida, com a data;
- objeção já ouvida e a resposta que funcionou, se houver;
- o que não pode ser prometido porque não está no perfil (prazo de entrega, desconto, exclusividade);
- pedido do cliente para não ser chamado em certo canal ou horário;
- dado que falta ("Não sei o prazo de entrega: não está no perfil.").
- lembrete de gravação, se a reunião for por vídeo: "Se for gravar, avise e peça o ok de todos no começo."

## Formato exato da resposta

```
REUNIÃO: <cliente> (<pessoa, se souber>), <dia DD/MM> às <HH:MM>

QUEM É
<uma ou duas linhas da ficha, com a fonte>

PEDIDOS
Último pedido: <DD/MM/AAAA>, <valor> (Bling). Sem pedido há <N> dias.
Na janela de <12 meses>: <N> compras, <valor>.

ÚLTIMOS CONTATOS
<DD/MM> <motivo>: <resposta ou "sem resposta registrada"> (base)
<até três linhas>

COMBINADOS EM ABERTO
Nós: <o quê>, prazo <DD/MM> (<situação: no prazo, vence hoje ou N dias de atraso>)
Cliente: <o quê>, prazo <DD/MM>
(ou: Nenhum combinado em aberto na ficha.)

OBJETIVO SUGERIDO
<uma frase>

3 PERGUNTAS
1. ...
2. ...
3. ...

PONTOS DE ATENÇÃO
- ...

O que eu não sei: <o que faltou, ou "nada relevante ficou de fora">.
Próximo passo: depois da reunião, salve a transcrição em reunioes/entrada e me diga "pós-reunião". Sem gravação, me conte em três linhas o que ficou combinado.
```

Se passar de uma tela, corte primeiro "QUEM É" para uma linha e "ÚLTIMOS CONTATOS" para o mais recente.

## Casos especiais

- Cliente sem ficha e sem histórico: diga isso em uma linha e entregue só objetivo, perguntas e pontos de atenção gerais do perfil. Ofereça criar a ficha depois da reunião.
- Reunião que não é com cliente (fornecedor, equipe): diga que não tem ficha para esse tipo de reunião e ofereça só o resumo do evento da agenda.
- A pessoa pede "o que eu falo para fechar?": não prometa resultado. Ofereça as três perguntas e, se quiser, um rascunho de mensagem pelos modelos de `referencias/modelos-de-mensagem.md`.
