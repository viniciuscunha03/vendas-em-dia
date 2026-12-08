# Vendas em Dia: como usar

> Este sistema é um protótipo (versão 0.2), em teste com acompanhamento da Lumina. Se algo não funcionar ou parecer estranho, anote e avise a Lumina: é assim que ele melhora.

Este é o seu agente de vendas. Ele organiza o seu dia de vendas: diz quem contatar e por quê, escreve as mensagens para você revisar, prepara e resume reuniões e mostra o placar do mês. Quem envia as mensagens e fala com o cliente é sempre você.

## Como abrir

1. Abra o Claude no computador da empresa (o aplicativo que a Lumina instalou).
2. Abra a pasta do projeto, chamada `vendas-em-dia`.
3. Escreva "bom dia" e aperte Enter.

Não precisa decorar comando. Escreva do seu jeito, como se falasse com um colega.

## O que pedir

| Quando | O que escrever | O que você recebe |
|---|---|---|
| Começo do dia | "Bom dia" | Sua agenda, a lista de contatos, até três prioridades e um item para saber hoje |
| Rotina de contatos | "Quem eu contato hoje?" | A lista numerada, com o porquê de cada nome |
| | "Escreve a mensagem do terceiro" | Duas opções de mensagem, curtas, para você escolher, ajustar e enviar |
| | "Enviei" ou "A loja X respondeu que volta em janeiro" | O registro pronto para você conferir. Só grava depois do seu "sim" |
| Antes de uma reunião | "Me prepara para a reunião das 10" | Quem é o cliente, o que foi combinado, três perguntas e os pontos de atenção |
| Depois de uma reunião | "Acabei a reunião" | Resumo, combinados com data e a mensagem de acompanhamento |
| Fim do dia | "Fechar o dia" | O que foi feito, o que fica para amanhã e o que falta registrar |
| Segunda ou sexta | "Revisão da semana" | Agenda, atrasos, clientes sem próximo passo e números da semana |
| Uma vez por mês | "Mostra o placar" | Os três números do mês, comparados com o começo do projeto |
| Começo do dia e a qualquer hora | "Abre meu dia" ou "O que eu faço agora?" | A tela Meu dia: o seu dia em horários, com a próxima ação em cima, os contatos e as mensagens prontas para copiar. Abra o arquivo `saidas/meu-dia.html` com dois cliques (no modo protegido, com a sua senha). Você marca o que fez e reorganiza os horários ali mesmo; a tela guarda isso só no seu navegador e não grava na planilha |
| Fim do dia | Na tela, "Fechar o dia", e cole o resumo na conversa | O agente traduz os números em clientes e prepara os registros. Só grava depois do seu "sim" |
| Qualquer hora | "Abre o painel do mês" | Uma página com o placar e os números do mês, a lista e as mensagens. É só para leitura: fica no arquivo `saidas/painel.html` e abre no navegador, sem internet |
| | "Tira o telefone do painel", "letra maior", "muda a cor", "quero um bloco novo" | Você pode pedir para mudar o painel. O agente mostra como fica antes de valer, e "volta como era" desfaz |
| | "Ajuda" | A lista do que você pode pedir |

A rotina de contatos leva cerca de 30 minutos por dia. Se o dia apertar, diga "hoje só tenho 10 minutos" e o agente mostra só o essencial.

## Seus dados e o painel com senha (modo protegido)

O Vendas em Dia vem no modo protegido. Nele, o computador da empresa lê os pedidos do Bling e guarda os nomes, telefones, e-mails e cidades dos clientes só nele, na pasta `privado`. O agente vê só um código para cada cliente, por exemplo C0042.

- Na conversa, o agente fala assim: "cliente C0042 (número 3 da lista, veja o nome no painel)".
- Para ver os nomes, abra o Meu dia (arquivo `meu-dia.html`, na pasta `saidas`) ou o painel do mês (`painel.html`). Os dois pedem a sua senha do painel.
- O que você escreve na conversa passa pelo modelo de IA. Se puder, fale do cliente pelo número da lista ou pelo código.
- Três coisas só você faz, no terminal do computador, com o passo a passo de `implantacao/primeiro-uso-modo-protegido.md`: conectar o Bling, definir ou trocar a senha do painel e apagar os dados de um cliente que pediu. O agente nunca pede senha nem chave. Se ele pedir, não passe e avise a Lumina.
- Não mexa na pasta `privado`, não copie para outro lugar e não coloque a pasta do projeto no OneDrive, no iCloud nem em outra pasta que vai para a nuvem.

## O que o agente não faz

- Não envia mensagem. Ele escreve, você revisa e envia.
- Não funciona sozinho e não manda lembrete. Só trabalha quando você abre e pede.
- Não grava nada sem o seu "sim".
- Não mexe no Bling. Ele só lê os pedidos.
- Não inventa desconto, prazo nem informação. Quando não sabe, ele diz.
- Não promete aumento de vendas. Ele mostra os números medidos.

## Três cuidados

1. Feche a planilha `base-de-acompanhamento.xlsx` antes de pedir um registro. Com ela aberta no Excel, o agente não consegue gravar.
2. Registre as respostas todo dia. Sem registro, o agente não sabe que você já falou com o cliente e pode sugerir o mesmo nome amanhã.
3. Só grave reunião se todos souberem e concordarem. Salve o texto da transcrição na pasta `reunioes/entrada`.

## Onde ficam as suas coisas

- Planilha de acompanhamento: pasta `base`.
- Transcrições de reunião: pasta `reunioes/entrada`.
- Agenda exportada, se você não usa a agenda conectada: pasta `agenda`, com o nome `agenda.ics`.

Não apague nem renomeie as outras pastas. Elas guardam as regras e a memória do agente.

## Se algo der errado

Diga ao agente o que aconteceu, com as suas palavras. Se ele não resolver, anote o que você pediu e o que ele respondeu e fale com a Lumina. Mudança de regra, de modelo de mensagem ou de funcionamento também é com a Lumina.
