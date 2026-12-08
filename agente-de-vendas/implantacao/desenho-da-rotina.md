# Desenho da rotina do vendedor

Para a Lumina. Explica como as peças do Vendas em Dia se encaixam no dia de quem vende.

O agente passa a organizar o dia de quem vende: abre o dia, prepara e registra reuniões, guarda o que a empresa aprende e fecha o dia. Os limites do produto continuam os mesmos: o agente redige e o vendedor envia, o agente só funciona quando alguém abre e pede, e nada é gravado sem o "sim". As três fontes abaixo são premissas a confirmar (ver `pendencias.md`).

## De onde vem cada informação

| Informação | Fonte | Situação |
|---|---|---|
| Compromissos | Conector de agenda (Google Agenda como padrão). Plano B: arquivo exportado em `agenda/agenda.ics`, lido por `agenda_ics.py` | Premissa a confirmar |
| Reuniões | Transcrição salva pelo vendedor em `reunioes/entrada/` (txt, md, vtt, srt, docx) ou arquivo do Drive, lida por `transcricao.py`. Depois vai para `reunioes/processadas/` | Premissa a confirmar |
| Conhecimento | Arquivos de texto em `conhecimento/`: uma ficha por cliente e quatro arquivos da empresa, gravados só por `conhecimento.py`, com data e origem em toda linha | Premissa a confirmar |

Pedidos: Bling pelo conector, só leitura, guardados em `dados/pedidos/` por `pedidos_bling.py`. Contatos e etapas: base de acompanhamento. Regras em número: aba Config da base. Tom e condições: ficha da empresa.

## Um dia típico

1. Começo do dia (cerca de 3 minutos). O vendedor diz "bom dia". O agente lê a agenda, a lista de quem contatar, os retornos e os combinados que vencem, e entrega uma tela: agenda, blocos do dia, até três prioridades com o porquê e um "para saber hoje".
2. Rotina de contatos (os 30 minutos do produto). Lista, mensagens em duas variações, envio pelo vendedor e registro das respostas. Nada muda aqui.
3. Antes de cada reunião (cerca de 2 minutos). "Me prepara para a das 10." O agente junta ficha, pedidos, últimos contatos e pendências, e sugere objetivo, três perguntas e pontos de atenção.
4. Depois de cada reunião (cerca de 5 minutos). O vendedor salva a transcrição e diz "pós-reunião". O agente devolve resumo em cinco linhas, combinados com data e próximo passo, e propõe cinco coisas: registro na base, ficha, aprendizados, mensagem de acompanhamento e evento de retorno. Grava só o que for aprovado.
5. Fim do dia (cerca de 5 minutos). "Fechar o dia." O agente mostra o que foi feito, o que passa para amanhã e o que falta registrar, e pergunta: "O que você aprendeu hoje que vale guardar?".

Os tempos são estimativa de desenho e ainda não foram medidos com cliente.

## A semana

- Segunda: depois do bom-dia, a revisão olha para frente. Agenda da semana, combinados que vencem, clientes sem próximo passo.
- Sexta: depois do fechamento, a revisão olha para trás. Contatos registrados na semana, atrasos, e o placar do último mês fechado.
- Uma vez por mês, o placar segue a rotina mensal que já existe.

## Pedido, ação, fonte e confirmação

| Pedido do vendedor | O que o agente faz | Fonte | O que precisa de confirmação |
|---|---|---|---|
| "Bom dia" | Plano do dia em uma tela, com até três prioridades e um "para saber hoje" | Agenda, base, Bling, fichas, conhecimento, perfil | Nada. Só leitura. Anota sozinho apenas qual item mostrou, para não repetir |
| "Quem eu contato hoje?" | Confere se os pedidos estão atualizados e mostra a lista com o motivo de cada nome | Base e Bling, por `pedidos_bling.py` e `lista_diaria.py` | Nada |
| "Escreve a mensagem do terceiro" | Duas variações curtas, no tom da empresa | Lista do dia, modelos de mensagem, ficha da empresa | Nada. Quem envia é o vendedor |
| "Mostra o placar" | Os três números do último mês fechado, com definição e comparação com a partida | Base e Bling, por `placar.py` | Nada |
| "Atualiza os pedidos" | Lê o Bling página por página e confere cada página | Bling, por `pedidos_bling.py` | Nada. No Bling, só leitura |
| "Me prepara para a reunião das 10" | Resumo do cliente, objetivo, três perguntas, pontos de atenção | Agenda, ficha, base, Bling, perfil | Qual é o cliente, se houver dúvida |
| "Acabei a reunião" | Síntese e cinco propostas | Transcrição em `reunioes/entrada/` | Consentimento da gravação, se não aparecer nela. Cada proposta precisa de "sim". Evento na agenda é confirmado à parte |
| "Registra que a loja X respondeu..." | Mostra o registro e grava | Palavra do vendedor | Sim, antes de gravar |
| "O que ficou combinado com a loja X?" | Lista os combinados abertos, com atraso calculado | Ficha do cliente | Nada |
| "Marca o retorno na agenda" | Mostra título, dia, hora e duração e cria | Agenda | Sim, evento por evento |
| "Fechar o dia" | Feito, pendente, registros que faltam e uma pergunta | Base, agenda, fichas, pasta de reuniões | O aprendizado, antes de guardar |
| "Revisão da semana" | Agenda, números, vencidos, sem próximo passo, até três decisões | Agenda, base, Bling, fichas | Qualquer registro ou evento que sair dali |
| "Ajuda" | O que pode pedir, com exemplos | Texto fixo | Nada |

## Como o conhecimento volta para o vendedor

No bom-dia, pelo "para saber hoje" (primeiro o que tem a ver com a agenda do dia, depois o mais recente, sem repetir o da véspera). Na preparação de reunião, pelas pendências e objeções do cliente. E em qualquer pergunta, por busca nos arquivos.

## Peças

Onze skills: bom-dia, lista-do-dia, mensagem, registrar, atualizar-pedidos, placar, preparar-reuniao, pos-reuniao, fechar-o-dia, semana e ajuda. Dois subagentes, que poupam o uso do plano de IA: leitor-de-reunioes e analista-de-carteira. Nove scripts, de onde sai toda conta: `pedidos_bling.py`, `lista_diaria.py`, `registrar_contato.py`, `placar.py`, `criar_base.py`, `transcricao.py`, `agenda_ics.py`, `conhecimento.py` e `resumo_periodo.py`, mais o módulo comum `vendas_core.py`. Seis arquivos em `referencias/`. Os módulos de agenda, reuniões e conhecimento podem ser desligados na ficha da empresa (seção 11).

## O que fica de fora

- Enviar mensagem, disparar em massa ou responder cliente.
- Rodar sozinho, mandar lembrete ou avisar em horário marcado. O evento de retorno é da agenda do vendedor e só existe se ele confirmar.
- Criar, mover ou apagar evento sem confirmação, item por item.
- Gravar reunião, ouvir áudio ou entrar em chamada. O agente só lê texto de transcrição.
- Usar transcrição sem o consentimento dos participantes.
- Guardar dado pessoal sensível de cliente, CPF ou CNPJ no conhecimento.
- Registrar opinião do agente como fato, avaliar o vendedor ou dar nota.
- Prever vendas ou prometer resultado.
