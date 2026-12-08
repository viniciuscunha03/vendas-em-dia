# Perfil da empresa

Ficha preenchida pela Lumina com o dono, uma por cliente. O agente lê esta ficha antes de montar a lista, redigir mensagem ou gerar o placar.

Como o agente usa a ficha:
- Tudo que estiver entre colchetes com PREENCHER ainda não foi definido. Se o agente precisar de um campo vazio, ele avisa a pessoa e pede o dado. Nunca completa por conta própria.
- Preço, desconto, prazo, frete e condição de pagamento só entram em mensagem se estiverem escritos aqui.
- Os números das regras (dias, limites, recorte) não ficam nesta ficha. Ficam na aba Config da base de acompanhamento, que é a única fonte. Esta ficha só aponta para lá.
- A seção 11 diz quais módulos estão ligados nesta empresa. O agente não oferece o que está desligado.

## 1. A empresa

- Nome: [PREENCHER: nome como a empresa se apresenta ao cliente]
- O que vende: [PREENCHER: produtos principais, em uma ou duas frases, com as palavras que a empresa usa]
- Para quem vende: [PREENCHER: tipo de cliente, por exemplo lojas de presentes, mercados de bairro, consumidor final da região]
- Roteiro: [PREENCHER: "lojistas" ou "consumidor". Lojistas: indústria, marca própria, atacado e distribuição, com carteira que compra de novo. Consumidor: varejo e quem vende direto]
- Projeto contratado: [PREENCHER: "entrada" (uma rotina só) ou "30 dias" (rotina completa)]
- Rotina ativa: [PREENCHER: no projeto de entrada, a rotina escolhida, por exemplo "retomar clientes parados". No projeto de 30 dias: "novos contatos, propostas em aberto e clientes parados"]

## 2. Responsável pela rotina

- Nome e função: [PREENCHER: quem abre o agente todo dia. No plano simples de IA, é uma pessoa só]
- Como assina as mensagens: [PREENCHER: nome que aparece para o cliente, por exemplo "Bia, da Serra Clara" (exemplo fictício)]
- Melhor horário para a rotina: [PREENCHER: os 30 minutos reservados no dia, por exemplo 09:00]
- Horário de trabalho: [PREENCHER: dias e horas do expediente de quem vende, por exemplo segunda a sexta, das 08:30 às 17:30. O agente usa para montar os blocos do dia e sugerir o horário de fechar o dia]
- Quem vê o placar do mês: [PREENCHER: nome do dono ou de quem decide]

## 3. Canais e base

- Canal principal de contato: [PREENCHER: por exemplo WhatsApp da empresa]
- Outros canais: [PREENCHER: telefone, e-mail, loja física, redes sociais. Escrever "nenhum" se não houver]
- Horário em que a empresa envia mensagem: [PREENCHER: dias e horas em que é aceitável chamar o cliente]
- Onde fica a base de acompanhamento: `base/base-de-acompanhamento.xlsx` (padrão do projeto). [PREENCHER só se a empresa guardar em outro lugar]
- Modo de dados: protegido (padrão). [PREENCHER só se a empresa escolheu "simples", com o motivo e a data]
  - Protegido: o computador da empresa lê os pedidos (Bling pela API, ou CSV), e nome, telefone, e-mail e cidade dos clientes ficam só na pasta privado. O agente vê só o código do cliente (C0042) e o nome aparece só no painel com senha. O conector do Bling não é usado.
  - Simples: o agente lê o Bling pelo conector e vê nome e documento dos clientes a cada leitura. Só com decisão do dono, por escrito.
  - O mesmo valor fica na linha modo_dados da aba Config. Os dois lugares têm de dizer a mesma coisa.
- De onde vêm os pedidos: [PREENCHER: no modo protegido, "Bling pela API, lido pelo computador" (padrão) ou "CSV exportado, em privado/importar". No modo simples, "Bling pelo conector, só leitura"]
- Filtro por vendedor (opcional): [PREENCHER: "não usar" (padrão) ou o número do vendedor no Bling, quando a carteira é dividida por vendedor e cada um vê só a sua]
- Filtro por loja de origem (opcional): [PREENCHER: "não usar" (padrão) ou o número da loja no Bling, quando a rotina cobre só um canal, por exemplo só os pedidos lançados pelo time de vendas]

## 4. Tom de voz

Três perguntas para fazer ao dono:
1. Como a empresa trata o cliente? [PREENCHER: "você", "senhor e senhora", pelo primeiro nome, pelo nome da loja]
2. A mensagem é mais séria ou mais solta? [PREENCHER: usa ou não emoji, gíria, ponto de exclamação, abreviação. Dizer o limite, por exemplo "no máximo um emoji"]
3. Como começa e como termina uma mensagem? [PREENCHER: saudação e despedida de costume, por exemplo "Oi, fulano, tudo bem?" e "Abraço"]

Duas mensagens reais da empresa, copiadas como foram enviadas (trocar o nome do cliente por {nome}):

Mensagem real 1:
[PREENCHER: colar aqui]

Mensagem real 2:
[PREENCHER: colar aqui]

O agente imita o jeito dessas duas mensagens: tamanho das frases, saudação, despedida. Não copia o conteúdo.

## 5. Regras da lista diária

Os números destas regras ficam na aba Config da base de acompanhamento. A Lumina ajusta lá, com o dono, e o agente lê de lá. Esta ficha não repete os números, para não haver dois lugares dizendo coisas diferentes.

| Regra | Chave na aba Config | Valor de fábrica |
|---|---|---|
| Cliente parado: sem pedido válido há quantos dias | dias_parado | 60 |
| Cliente ativo no placar: pedido válido em quantos dias | dias_cliente_ativo | 60, igual ao de cliente parado |
| Intervalo mínimo entre contatos com o mesmo cliente | intervalo_minimo_contato_dias | 15 |
| Máximo de contatos por dia | max_contatos_dia | 15 |
| Contatos seguidos sem resposta até o agente avisar para avaliar encerrar | tentativas_sem_resposta | 3 |
| Prazo para cobrar proposta em aberto, em dias corridos (só no projeto de 30 dias) | dias_proposta_aberta | 7, a confirmar |
| Recorte de cliente parado: mínimo de pedidos na janela | recorte_min_pedidos | 2 |
| Recorte de cliente parado: pessoa jurídica entra mesmo com menos pedidos | recorte_incluir_pj | sim |
| Situações de pedido que contam e que são cancelamento | situacoes_validas e situacoes_canceladas | conferir em cada conta do Bling |

Como ler o recorte: entra na lista de parados quem tem pelo menos o mínimo de pedidos na janela, ou quem é pessoa jurídica. Ele existe para a lista não ser tomada por consumidor que comprou uma vez só. Para desligar, use recorte_min_pedidos igual a 1.

- Regras conferidas com o dono em: [PREENCHER: data em que os valores da aba Config foram lidos e aprovados]
- Clientes que não entram na lista: [PREENCHER: quem o dono atende pessoalmente, quem está com pagamento pendente, quem pediu para não ser chamado. Escrever "nenhum" se não houver]. O que tira o cliente da lista é a marcação nao_contatar = sim na aba Clientes da base. Cada nome escrito aqui precisa estar marcado lá.

## 6. Condições comerciais

- Pedido mínimo: [PREENCHER: valor ou quantidade. Escrever "não há" se não existir]
- Tabela de preços: [PREENCHER: nome do arquivo ou endereço da tabela em vigor e data de validade]
- Formas e prazos de pagamento: [PREENCHER: exatamente como a empresa oferece]
- Frete e prazo de entrega: [PREENCHER: regra por região, ou "combinar caso a caso com o responsável"]
- Ofertas autorizadas: [PREENCHER: desconto, brinde ou condição especial que o agente pode citar, com data de validade. Escrever "nenhuma" se não houver]
- Lançamentos do período: [PREENCHER: produto novo, data e o que pode ser dito. Escrever "nenhum" se não houver]
- Troca e devolução (roteiro consumidor): [PREENCHER: regra resumida, ou "não se aplica"]

## 7. O que nunca dizer

- [PREENCHER: palavras, promessas e assuntos proibidos. Exemplos: falar de concorrente, prometer data de entrega, citar preço antigo]
- [PREENCHER: jeitos de falar que o dono não gosta, por exemplo "promoção imperdível"]

Valem sempre, para qualquer empresa:
- Não inventar desconto, prazo, estoque ou condição que não esteja nesta ficha.
- Não pressionar nem criar urgência falsa.
- Não dizer que a mensagem foi escrita por IA nem fingir que foi escrita à mão. Quem assina e envia é a pessoa.

## 8. Placar: os três números

Três números por empresa, medidos antes e depois do projeto. Sugestão por roteiro, que vem do desenho do produto:
- Lojistas: clientes ativos, clientes que compraram no mês e frequência de compra.
- Consumidor: tempo de resposta, conversão e recompra.
- Outros possíveis: propostas enviadas, clientes reativados.

Número 1: [PREENCHER: nome]
- Como se conta: [PREENCHER: regra exata, por exemplo "clientes com pelo menos um pedido válido nos últimos dias_cliente_ativo dias da aba Config"]
- De onde vem o dado: [PREENCHER: base de acompanhamento ou sistema de gestão]

Número 2: [PREENCHER: nome]
- Como se conta: [PREENCHER: regra exata]
- De onde vem o dado: [PREENCHER]

Número 3: [PREENCHER: nome]
- Como se conta: [PREENCHER: regra exata]
- De onde vem o dado: [PREENCHER]

O placar mostra o que foi medido. Ele não prova que a rotina causou a mudança, e o agente não promete que os números vão subir.

## 9. Medição de partida

- Data da medição: [PREENCHER: dia, mês e ano]
- Período medido: [PREENCHER: por exemplo "os 30 dias anteriores à data da medição"]
- Número 1 na partida: [PREENCHER: valor]
- Número 2 na partida: [PREENCHER: valor]
- Número 3 na partida: [PREENCHER: valor]
- Quem mediu e como: [PREENCHER: nome e fonte do dado]
- Observações: [PREENCHER: o que pode distorcer a comparação, por exemplo época de festas, falta de produto. Escrever "nenhuma" se não houver]

## 10. Agenda e reuniões

- Agenda usada: [PREENCHER: "Google Agenda pelo conector", "arquivo exportado em agenda/agenda.ics" ou "não usa agenda"]
- O agente pode criar evento de retorno na agenda: [PREENCHER: "sim, com confirmação de cada evento" ou "não, só entrega o texto do evento"]
- Origem das transcrições: [PREENCHER: de onde vem o texto das reuniões, por exemplo Google Meet, Teams, Zoom, gravador do celular com transcrição, ou "não grava reuniões". O vendedor salva o arquivo em reunioes/entrada/]
- Aviso de gravação combinado: [PREENCHER: a frase que o vendedor diz no começo, por exemplo "Vou gravar para não perder nada, tudo bem?"]
- Por quanto tempo guardar as transcrições: [PREENCHER: decisão do dono. Enquanto estiver vazio, o agente não apaga nada]

Transcrição só é usada quando todos os participantes sabiam da gravação e concordaram.

## 11. Módulos ligados nesta empresa

Escreva "ligado" ou "desligado". O agente lê esta lista no começo de cada conversa e só oferece o que está ligado.

- Lista do dia, mensagens e registro: ligado (sempre)
- Placar do mês: ligado (sempre)
- Propostas em aberto: [PREENCHER: ligado só no projeto de 30 dias e se a empresa registra propostas]
- Agenda: [PREENCHER]
- Reuniões e transcrições: [PREENCHER. No modo protegido vem desligado. Ligar quer dizer que o texto inteiro de cada reunião (nomes, falas, o que o cliente contou) passa pelo modelo de IA, mesmo no modo protegido. Só ligue com o dono ciente disso, por escrito, e com o consentimento dos participantes]
- Conhecimento por cliente e aprendizados: [PREENCHER]

Painel:

- Evolução do painel pelo agente (`evolucao_do_painel_pelo_agente`): sim

Com "sim", o agente pode mudar o código do painel a pedido do vendedor, sempre pelo trilho da skill evoluir-painel (guardar, conferir, prévia, "sim" do vendedor). Com "não", ele só anota a ideia para a Lumina. De fábrica vem "sim", por ser protótipo. Ajustes de aparência (cor, letra, ordem, blocos) continuam valendo nos dois casos. Como desligar: `implantacao/evolucao-do-painel.md`.

## 12. Controle da ficha

- Preenchida por: [PREENCHER: nome de quem preencheu, pela Lumina]
- Conferida com: [PREENCHER: nome do dono ou responsável]
- Última atualização: [PREENCHER: data]
