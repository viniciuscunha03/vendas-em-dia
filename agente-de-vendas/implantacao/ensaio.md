# Ensaio de ponta a ponta

Feito em 03/12/2026 com dados sintéticos (120 clientes de mentira, semente fixa). Nenhum dado de empresa real foi usado. O ensaio roda em uma cópia temporária do projeto, com os mesmos comandos e caminhos padrão que as skills usam, e não altera a pasta do projeto.

Para repetir: na pasta do projeto, rode `python3 testes/ensaio.py`. Para os testes: `python3 -m unittest discover` (384 testes, todos passando).

O que o ensaio não cobre: a conversa do agente com o vendedor, o agente mudando o código do painel a pedido de um vendedor (o passo 10 só ensaia os comandos do trilho), o vendedor abrindo e usando o painel no computador ou no celular dele, a chamada real ao conector do Bling (as páginas são entregues por um simulador, de 100 em 100, da mais nova para a mais antiga), a chamada real à API do Bling (no passo 11 o Bling é um servidor falso local, com HTTPS), a pessoa digitando as chaves e a senha no terminal (simulada pelas funções dos scripts) e o conector de agenda. Isso só se testa em um cliente (ver `pendencias.md`, parte B).

## Resultado: tudo rodou

| Passo | Comando | Resultado |
|---|---|---|
| 1. Criar a base | `criar_base.py --saida base/base-de-acompanhamento.xlsx` | Base criada com as abas Contatos, Clientes, Config e Leia-me. Depois foi trocada pela base sintética, que já tem 31 contatos |
| 2a. Pedidos, antes | `pedidos_bling.py status` | "Os pedidos ainda não foram lidos do Bling neste computador." |
| 2b. Plano | `pedidos_bling.py plano` | Varredura completa, de 03/12/2025 a 03/12/2026, campos id, data, total, contato e situacao, limite 100 |
| 2c. Páginas | `pedidos_bling.py conferir`, 10 vezes | 9 páginas com 100 registros (continuar) e a página 10 com 12 (parar) |
| 2d. Fechar | `pedidos_bling.py fechar` | 912 pedidos guardados: 842 válidos, 50 cancelados, 0 repetidos. Pedido mais novo: 02/12/2026. Aviso esperado: 20 pedidos na situação 21, que não está na Config |
| 2e. Pedidos, depois | `pedidos_bling.py status` | "Pedidos atualizados hoje, 03/12/2026." O arquivo `dados/estado.json` foi criado nesse primeiro uso |
| 3. Lista do dia | `lista_diaria.py` | 15 contatos: 2 retornos combinados e 13 clientes parados. 6 ficaram de fora pelo limite de 15 por dia. Não entraram: 3 marcados como não contatar, 1 em etapa encerrada, 3 contatados há pouco tempo, 1 com retorno para outra data. 2 ficaram de fora pelo recorte |
| 4. Registrar | `registrar_contato.py --simular --hoje 2026-12-03` | "SIMULAÇÃO, nada foi gravado. O contato iria para a linha 33 da aba Contatos", com os 12 campos conferidos |
| 5. Placar | `placar.py --hoje 2026-12-03 --roteiro lojistas --partida ...` | Novembro de 2026, escolhido sozinho como último mês fechado. Clientes ativos: 80 (partida 70, diferença +10). Compraram no mês: 65 (partida 38, diferença +27). Pedidos por cliente ativo em 12 meses: 8,68 (partida 6,1, diferença +2,58). Reativados: 6. Contatos no mês: 17. Taxa de resposta: 76,5% |
| 6. Transcrição | `transcricao.py reunioes/entrada/reuniao-emporio-aurora.vtt --info` | 117 palavras, falantes Bia Ramos e Marta Lopes, transcrição curta, "cabe ler direto na conversa" |
| 7. Agenda | `agenda_ics.py agenda/agenda.ics --dia 2026-12-03` | 2 eventos: 10:00 a 11:00, Reunião Empório Aurora (Marta); 14:30 a 15:00, Ligação Bela Casa (Renata) |
| 8a. Ficha | `conhecimento.py criar-ficha` | Ficha criada na pasta `conhecimento/clientes/`, com o nome 1501-emporio-aurora.md |
| 8b. Uma linha | `conhecimento.py anotar` | Linha c01 gravada, com data, quem disse, quem deve, prazo e origem |
| 8c. Listar | `conhecimento.py listar` | 1 ficha de cliente, com 1 linha. Nenhum aprendizado da empresa ainda |
| 8d. Pendências | `conhecimento.py pendencias` | 1 combinado em aberto, no prazo (04/12/2026) |
| 9. Painel | `painel.py`, com a lista, o placar, a agenda e o resumo do dia gerados nos passos anteriores | Arquivo `saidas/painel.html` de 23 KB, só para leitura: 15 cartões de contato na ordem do script, os três números do placar iguais aos do passo 5, avisos dos scripts em bloco visível. Nenhum recurso externo, nenhum CPF ou CNPJ. Sem mensagens e sem "para saber hoje", os dois blocos mostraram o que pedir ao agente. A aparência foi conferida em navegador sem interface, a 390 e a 1280 pontos de largura, tema claro e escuro, e na impressão em uma folha |
| 10a. Ajustar o painel | `painel_config.py mudar cor azul` e o `painel.py` de novo | "Mudei a opção cor: de petroleo para azul." O painel saiu com a cor azul |
| 10b. Desfazer | `painel_config.py desfazer` e o `painel.py` de novo | A configuração voltou a ser a de antes. O painel ficou idêntico, byte a byte, ao do passo 9 |
| 10c. Guardar versão | `painel_versoes.py guardar --descricao ...` | Cópia do `painel.py` em `painel/versoes/`, com data, hora e descrição. Mudança aberta |
| 10d. Conferir | `painel_versoes.py conferir` | "APROVADO. O painel passou nos 74 testes: as regras fixas e os testes do painel." |
| 10e. Prévia | `painel_versoes.py previa`, com as mesmas opções do passo 9 | Arquivo `saidas/painel-previa.html`, gravado à parte. Como o código não mudou, saiu igual ao painel |
| 10f. Promover sem mudança | `painel_versoes.py promover` | Recusado: "O painel.py está igual à versão guardada: não há mudança para promover." |
| 10g. Restaurar | `painel_versoes.py restaurar` | O `painel.py` voltou igual, byte a byte. Nenhuma mudança em andamento, 1 versão guardada |

| 11a. Base nova | `criar_base.py --saida base/base-de-acompanhamento.xlsx --forcar` | Base criada com "Modo de dados: protegido" |
| 11b. Pasta privado | `privado.py situacao` (depois de a pessoa conectar o Bling e definir a senha, simulado) | "Bling: conectado." e "Senha do painel: definida.", sem nenhum nome |
| 11c. Pedidos pela API | `atualizar_pedidos.py ler --base ... --hoje 2026-12-03 --contatos 200` | Varredura completa: 10 páginas, 912 registros. 912 pedidos guardados (842 válidos, 50 cancelados). 110 clientes guardados na pasta privado, com telefone e cidade. Só contagens na saída. O mesmo aviso da situação 21 |
| 11d. Status | `pedidos_bling.py status` | "Pedidos atualizados hoje, 03/12/2026." |
| 11e. Lista do dia | `lista_diaria.py` | 15 clientes parados, com código no lugar do nome (C0095, C0096...) |
| 11f. Busca | `buscar_cliente.py procurar --nome "Cliente 100"` | "1 cliente encontrado: C0092." |
| 11g. Registro | `registrar_contato.py --contato-id C0092 ... --simular` | Simulação com contato_id e cliente iguais ao código |
| 11h. Placar | `placar.py` | Os mesmos números do passo 5 que não dependem da base (clientes ativos 80, compraram no mês 65) |
| 11i. Painel protegido | `painel_protegido.py` | Arquivo cifrado, sem nenhum nome; decifrado com a senha, traz os nomes e a mensagem com o {nome} preenchido |
| 11j e 11k. Comparação | `lista_diaria.py` no modo simples, com base vazia e os mesmos pedidos | Lista igual, na mesma ordem, com os mesmos dias e valores, trocando só o nome pelo código |
| 12a e 12e. Plano do dia | `plano_do_dia.py montar`, com a lista, o resumo do dia, o placar e a jornada 08:00 às 18:00 (no simples, com a agenda; no protegido, sem agenda e com a mensagem com {nome}) | Simples: 21 ações em 11 blocos, retorno atrasado às 08:40, preparar a reunião às 09:30, reunião das 10:00 e ligação das 14:30 fixas, fechar o dia às 17:30, avisos dos scripts repassados. Protegido: 16 ações, só com códigos (C0095...), e o aviso "Sem acesso à agenda" |
| 12b e 12f. Tela Meu dia | `meu_dia.py --plano saidas/plano-do-dia-2026-12-03.json` | Simples: `saidas/meu-dia.html` sem senha, com o plano embutido e sem recurso externo. Protegido: arquivo cifrado, sem nenhum nome; decifrado com a senha, traz os nomes |
| 12c e 12g. Resumo da tela | `plano_do_dia.py traduzir`, com "Feitos: 1. Sem resposta: 2. Adiados para amanhã: 3." | Confere com o plano guardado e devolve o código do cliente e o motivo do registro de cada ação (no protegido, C0095, C0096 e C0102, cliente parado) |

Conferências do passo 11: nenhum nome, e-mail ou telefone em `dados/`, `saidas/` e `conhecimento/`; o painel cifrado não tem nome no arquivo e tem depois de decifrar; a lista é igual à do modo simples salvo o nome.

Conferências do passo 12: o resumo colado confere com o plano guardado nos dois modos; no protegido, o plano do dia só tem códigos e a tela Meu dia só tem nome depois de decifrada. A tela aberta no navegador, com o roteiro completo (baixa, sem resposta, depois, mensagem, arrastar, desfazer, reencaixar, recarregar, resumo), está nos testes de regras fixas da tela (`test_meu_dia_regras.py`) e no roteiro da integração.

O passo 10 ensaia os comandos, não uma mudança de código de verdade. A mudança boa promovida, a mudança que fere regra fixa reprovada e as 78 mutações estão nos testes (`test_painel_versoes.py` e `test_painel_mutacao.py`, na pasta de testes).

Primeiros nomes da lista do dia, como o script escreveu:

```
 1. [retorno combinado] Cliente 093 (código 9000093)
    retorno combinado para 01/12/2026, vencido há 2 dias, último contato em 10/11/2026, combinado: "Chamar no começo de dezembro"; sem pedido há 170 dias, último pedido em 16/06/2026 de R$ 2.061,85, comprou 5 vezes em 12 meses
 2. [retorno combinado] Cliente 094 (código 9000094)
    retorno combinado para hoje, último contato em 12/11/2026, combinado: "Mandar a tabela nova"; sem pedido há 90 dias, último pedido em 04/09/2026 de R$ 1.950,02, comprou 7 vezes em 12 meses
 3. [cliente parado] Cliente 100 (código 9000100)
    sem pedido há 91 dias, último pedido em 03/09/2026 de R$ 917,06, comprou 8 vezes em 12 meses
```

## O que o ensaio mostrou

1. CPF e CNPJ: os pedidos sintéticos trazem um número de documento de mentira. Depois da conferência, nenhum arquivo em `dados/pedidos/` e nenhuma saída tem o campo.
2. Parada por página menor que o limite: o simulador marca "há mais páginas" em todas, de propósito. O script ignorou e parou na página 10, que veio com 12 registros.
3. Limite da janela de 365 dias: o placar pede 12 meses a partir de 01/12/2025, e a varredura feita em 03/12/2026 começa em 03/12/2025. Com todos os pedidos sintéticos, a frequência de compra dá 8,75. Com a janela de 365 dias, deu 8,68. Os outros números foram iguais. É a pendência A17.
4. Situação fora do mapeamento: os 20 pedidos na situação 21 não contaram e viraram aviso. É o comportamento desejado para achar situação esquecida na implantação.
5. Recorte: 2 clientes parados ficaram de fora por terem menos de 2 pedidos em 12 meses e não serem pessoa jurídica. O resumo da lista diz esse número.

Os números desta página são dos dados sintéticos e servem só para conferir o funcionamento. Não são referência de resultado.
