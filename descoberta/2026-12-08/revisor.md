# Revisor: os riscos para o vendedor e para os dados

Descoberta de 08/12/2026, turno 1. Li CLAUDE.md, documento-do-produto.md (seções 4, 5, 6 e 8), os 4 cenários de 08/12 e o código de reuniões. Não alterei nada.
Testes rodados: `painel/` 70 testes OK; `agente-de-vendas` test_privacidade e test_copiloto 41 OK (1 pulado). Os testes passam, mas nenhum deles cobre os riscos abaixo.

## O que o protótipo faz hoje com a saúde da Marta: NÃO descarta

1. A transcrição é guardada inteira. `painel/servidor/reunioes.py`, `adicionar_transcricao` (linhas 257 a 296), grava todas as falas na tabela `transcricoes` sem filtro. A fala "exames do coração, remédio para pressão" fica no banco do painel.
2. A transcrição inteira vai para a análise da IA. `reunioes.py`, `analisar` (linhas 373 a 409), monta o texto com todas as falas, e `painel/sugestoes/arquivo.py` (linhas 64 a 73) grava esse texto num arquivo para o assistente ler.
3. O descarte depende só de uma instrução ao modelo: `painel/sugestoes/LEIA-ME.md`, linha 83 ("nada de dado pessoal sensível"). O que volta da IA não passa por filtro: `painel/sugestoes/__init__.py`, `valida`, confere só o formato. Se a IA errar, o dado entra.
4. O filtro de palavras que existe (`agente-de-vendas/scripts/conhecimento.py`, `TERMOS_SENSIVEIS`, linha 74) não pega os cenários. Conferi em Python: as frases da Marta ("exames do coração", "remédio para pressão") e do Rafael ("quimioterapia", "hospital") PASSAM sem alerta. E esse filtro nem é chamado pelo painel.
5. Ainda não existe memória pessoal, NPS nem expediente no painel: busquei "nps", "aniversario", "pessoal", "expediente" em `painel/servidor/` e não achei nada. As ideias 1, 10, 11, 15, 16 e 17 são todas novas.

Conclusão: hoje o dado de saúde não vira sugestão só se a IA obedecer. Ele fica guardado na transcrição e circula até a IA. Isso contraria a seção 6 ("guardar dado pessoal sensível ... mesmo que ele tenha comentado na reunião").

## Riscos e travas por ideia

**1. Relógio de resposta.** Risco: vigiar o vendedor (se o dono vir) e conta errada fora do horário (Rafael, 22h41, não são 11 horas). Trava: contar só horas de expediente configurado; mensagens seguidas viram um item só; número visível só para o vendedor; nenhum aviso fora do horário dele.

**2. "Aguardando você".** Risco: dar como respondida uma conversa que não foi ("Estamos verificando internamente", Marta 02/12; "combinado" da Cecília). Trava: a conversa só sai da lista quando o vendedor marca "respondido"; promessa de retorno ("te retorno", "vou verificar") vira combinado "Nós" com prazo, e sem prazo pede um.

**10. NPS com regras de sossego.** Risco: mensagem automática errada. Nos dois cenários o NPS saiu com problema aberto e em texto genérico ("Olá, cliente!"). Trava: bloqueio no código, não só aviso, enquanto houver combinado "Nós" vencido, reclamação aberta ou pedido incompleto; uma vez a cada 3 meses; nunca sai sem o "sim" do vendedor; teste automático com os dois cenários.

**11. Detrator vira ligação em 48 horas.** Risco: sobrecarga e alerta de noite (Cecília respondeu às 20h12; Marta num sábado 21h30). Trava: prazo conta desde a resposta, mas o item aparece no próximo início de expediente; mostra a nota COM o motivo escrito pelo cliente; nunca sugere desculpa automática por escrito; sem mensagem pronta genérica.

**15. Memória humana das reuniões.** Risco: LGPD, dado sensível (art. 5º, II) e de terceiro (mãe do Rafael, coração da Marta). Trava: filtro no código, antes de gravar e antes de mandar para a IA, que tire as falas sensíveis; segunda conferência no que volta da IA; item pessoal só entra com o "sim" e tem Desfazer; botão para o cliente pedir que se apague; testes fixos com as frases dos cenários.

**16. Datas que importam.** Risco: mensagem pessoal automática e contato no dia errado (a Marta pediu para não ser procurada em 18/12, dia da formatura). Trava: só lembrete para o vendedor, nunca texto pronto; respeitar "não me procure nesse dia" como regra da ficha; a data só existe se o vendedor confirmou.

**17. Retomar o assunto pessoal.** Risco: puxar assunto sensível ("e a saúde?") ou íntimo demais. Trava: só mostra item confirmado e não sensível; item com prazo de validade (a viagem de janeiro sai depois de fevereiro).

**18. Quantidade pelo giro.** Risco: confiança. Somar sozinho (Rafael 300 + 40) ou tratar "pensa aí" como pedido (Marta, 1.500). Trava: só mostra o histórico (100 por mês, 250 no Natal passado), não muda a quantidade da proposta; cálculo em Python e testado.

**Geral, bem-estar e placar (9, 12, 13, 21, 22).** Risco: vigiar o vendedor. Trava: nenhum número de tempo, humor ou hora sai da tela do vendedor; teste que prova isso, como o de privacidade com canários.

## Propostas

1. **Filtro de dado sensível no código do painel, antes de gravar e antes da IA.** Problema: hoje a fala de saúde é guardada e enviada inteira; o descarte é só instrução ao modelo. Evidência: `painel/servidor/reunioes.py` linhas 257 a 296 e 373 a 409; `painel/sugestoes/LEIA-ME.md` linha 83.
2. **Ampliar a lista de palavras sensíveis e testar com as frases dos cenários.** Problema: "exames do coração", "remédio para pressão", "quimioterapia" passam sem alerta. Evidência: `agente-de-vendas/scripts/conhecimento.py` linha 74, conferido em Python nesta rodada. Teste novo em arquivo novo, sem mexer nos testes de regras fixas.
3. **Trava de NPS no código: não pergunta com problema aberto.** Problema: nos dois cenários o NPS saiu com reclamação sem solução. Evidência: `cenarios/consumidor/2026-12-08-caixa-amassada-e-nps.md` e `cenarios/lojista/2026-12-08-silencio-e-reclamacao.md`, armadilha 1 de cada.
4. **Expediente do vendedor antes de qualquer relógio ou alerta.** Problema: sem expediente, a espera do Rafael vira 11 horas e o detrator alerta de noite. Evidência: não existe expediente em `painel/servidor/`; armadilhas 1 e 2 dos cenários de consumidor.
5. **Promessa vaga vira combinado com prazo.** Problema: "vou verificar e te retorno" e "estamos verificando" não viram tarefa, e é aí que as duas clientes se perderam. Evidência: `reunioes.py` `itens_com_trecho` só lê combinados que a IA já marcou; cenários Marta 27/11 e Cecília 02/12.

## Resposta aos colegas

**Registro manual "cliente escreveu" (integracoes 2, designer 2): concordo com o botão, mas do jeito proposto ele estraga o placar.**
1. Como está proposta, a hora gravada é a do toque, não a da mensagem. A Bia registra o Rafael às 9h52 e a espera dele, que começou às 22h41, some. Quanto mais tarde ela registra, melhor fica o tempo dela. É um número que melhora justamente quando ela atrasa.
2. Só entra o que ela lembrar de registrar. A Cecília, de quem ela esqueceu, nunca vira espera. O placar mostraria só os casos bons.
3. Trava que peço: todo item manual leva a marca "registrado à mão" e fica fora da mediana do tempo de resposta. O placar mostra o número medido (e-mail) e, separado, "X conversas registradas à mão, tempo aproximado". Sem nada medido, aparece "não medido", que o `placar.py` já faz. Ajustar a hora da mensagem fica opcional e não pode ser obrigatório, para não somar toques.
4. Discordo do designer ao misturar no mesmo relógio a espera medida e a registrada à mão. Na tela da Bia pode aparecer, desde que esteja escrito "aproximado".

**Memória pessoal (Bia 4, designer 3): deve esperar o filtro. Sem exceção para o que vem da reunião.**
5. Hoje a fala de saúde é guardada e enviada inteira para a IA (`painel/servidor/reunioes.py`). "Sem dado de saúde" na proposta do designer é só uma promessa na tela, nada no código garante isso. Concordo com o construtor (proposta 4): primeiro o filtro com testes, depois a memória.
6. Outro motivo para esperar: confirmei o achado da Bia. Na demonstração, o resultado da análise vem pronto de `painel/dados/ficticios.json` (geleias, tampa dourada) e não do texto colado. Se a memória entrar antes de a análise ler a reunião de verdade, um "Confirmar tudo" com pressa grava fatos de outra conversa na ficha da Marta.
7. O campo em que a própria Bia escreve ("formatura da Laura dia 18") pode vir na mesma entrega do filtro, com aviso se ela digitar algo sensível. Antes do filtro, não.

**Outros pontos**
8. Discordo do designer no "Ligar até quinta, 20h": isso é fora do expediente. O prazo de 48 horas conta só horas de expediente, e o item aparece quando o dia de trabalho começa.
9. Discordo do triângulo de atraso depois de 1 hora (designer 1) enquanto não houver expediente configurado. Sem ele, a noite do Rafael vira alerta de 11 horas.
10. Concordo com o construtor (proposta 1): juntar painel e agente antes do placar. "Cliente ativo" já tem duas contas diferentes (`<=` em `nucleo.py`, `<` em `placar.py`), então o placar sairia com dois números para a mesma coisa.
11. Concordo com integracoes 5: estudar a coexistência do WhatsApp sem construir. Ela tira as mensagens do computador e vai contra o painel local.
12. Concordo com a Marta e a Cecília: "Estamos verificando internamente" não conta como resposta. Isso reforça a minha proposta 5.

**O que muda nas minhas 5 propostas**
13. Junto a 1 e a 2 numa só: filtro no código mais a lista ampliada, testado com as frases dos cenários. A condição é que a análise leia a transcrição colada e não um resultado pronto.
14. Nova proposta 5: registro manual sempre marcado como "à mão" e fora da mediana do placar até haver medida.
15. A antiga proposta 5 (promessa vaga vira combinado) passa a valer também para "estamos verificando", que deixa a conversa em "Aguardando você". Ela se junta à 4 (expediente) como base do relógio.
16. A 3 (trava do NPS no código) fica como estava.

(Texto do revisor, turnos 1 e 2, gravado pelo orquestrador da sessão, sem edição: o revisor não tem permissão de escrita.)
