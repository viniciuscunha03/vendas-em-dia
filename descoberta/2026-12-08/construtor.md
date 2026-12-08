# Construtor: o que é sólido, o que é frágil

Descoberta de 08/12/2026, turno 1. Nenhum código alterado. Ramo homologacao.

## O que é sólido

- Registro com Desfazer (`painel/servidor/registro.py`): toda gravação entra num grupo e volta inteira, inclusive o que foi mandado a outro sistema. Base boa para "registrar custa um toque".
- Hoje já ordena pelo princípio 3 (`painel/servidor/nucleo.py`, `plano_hoje`): reunião, tarefas vencidas, cobranças, e-mails, retornos atrasados, retornos de hoje, propostas paradas, clientes parados, fechar o dia. Cada item já traz um motivo em uma linha.
- Combinados com quem, prazo e tipo, marcados em um lugar e valendo em todos (`painel/servidor/reunioes.py`); cobrança do cliente aparece no Hoje com dias de atraso.
- Consentimento obrigatório antes da transcrição; CPF e CNPJ omitidos na leitura (`painel/servidor/transcricao.py`).
- Segurança local: senha, sessão, CSRF, servidor só em 127.0.0.1, teste de que nada sai para a rede (`painel/servidor/seguranca.py`, `painel/testes/test_sem_rede.py`).
- WhatsApp sem disparo: o painel só monta o link com texto e o "Mandei" grava o contato com Desfazer (`whatsapp_mandei`). Cliente "não chamar" é bloqueado.
- Limite de 8 clientes parados por dia, com aviso do que ficou para outro dia: já é um começo do "dia que não cabe".
- `agente-de-vendas/scripts/placar.py` já calcula tempo de resposta (mediana) e positivação, com definição escrita e "não medido" quando falta dado.

## O que é frágil

- Regra escrita duas vezes: toda regra do painel existe em Python (`painel/servidor/nucleo.py`, 1106 linhas) e em JavaScript (`painel/web/demo/backend-demo.js`). O teste de paridade segura, mas toda funcionalidade nova custa quase o dobro.
- Dois produtos paralelos: `painel/` e `agente-de-vendas/` têm cada um seu plano do dia (`nucleo.py` x `scripts/plano_do_dia.py` e `meu_dia.py`), seu placar (`numeros` x `placar.py`) e sua leitura de transcrição (`servidor/transcricao.py` x `scripts/transcricao.py`). Placar novo sem juntar (tarefa 1) cria uma terceira versão.
- Definições que já divergem: "cliente ativo" no painel conta até 60 dias inclusive (`nucleo.py`, `ativos_em`, `<=`); o `placar.py` usa "menos de N dias". O mesmo cliente pode ser ativo num e não no outro.
- Caixa de entrada só conhece e-mail (`_sincronizar_conversa`); mensagem de WhatsApp recebida não existe no registro. Sem isso não há relógio de resposta nem "aguardando você" para o roteiro consumidor.
- O painel não guarda a hora da primeira resposta por conversa; só o estado ("precisa", "aguardando"). Tempo de resposta não é calculável hoje no painel.
- Regras fixas no código: valores padrão em `nucleo.py` (linha 35); `dias_sem_movimento` só alimenta um contador e um selo no Funil, não existe a revisão de sexta.
- Testes do painel deixam conexões SQLite abertas (vários ResourceWarning). Não quebra hoje, mas pode travar o arquivo do banco no Windows.
- Análise de reunião não tem filtro de dado sensível (saúde, religião, política): nada em `reunioes.py` descarta isso antes de virar sugestão.

## As 24 ideias: o que existe e o esforço para completar

1. Relógio de resposta: não existe hora de chegada por conversa nem cor; WhatsApp recebido fora do registro. Grande.
2. "Aguardando você" no topo: e-mails "precisa" já entram no Hoje, mas depois de tarefas e cobranças e sem WhatsApp. Médio.
3. Intervalo fora do normal por cliente: só a regra fixa de 60 dias; pedidos e datas já estão no registro. Médio.
4. Ficha que lembra em três linhas: ficha tem linha do tempo, pedidos e combinados, mas sem o resumo de três linhas. Pequeno.
5. Cadência com limite: existe "intervalo_contatos" de 15 dias para parados; sem teto nem motivo diferente por toque. Médio.
6. Checagem de coerência na mensagem: não há tabela de preço, prazo ou pedido mínimo nos dados fictícios. Grande.
7. Registro em um toque: "Mandei" no WhatsApp já grava; falta "Respondeu? Sim / Não / Depois". Pequeno.
8. Combinado vira lembrete: existe; falta medir retornos em dia. Pequeno.
9. Placar de positivação: "Compraram no mês" existe em Números; falta a lista de quem não comprou, clicável. Pequeno.
10. NPS com regras de sossego: não existe nada. Grande.
11. Detrator vira tarefa em 48 horas: depende da 10; o Hoje já sabe criar tarefa com motivo. Pequeno depois da 10.
12. Revisão de sexta: regra de 10 dias e contador existem; falta a tela "seguir, adiar ou encerrar". Médio.
13. Medidor de tempo da rotina: o plano guarda estados por item, sem horário de início e fim. Médio.
14. Retomada com motivo concreto: rascunho vem do assistente simulado; sem catálogo de novidades. Médio.
15. Memória humana das reuniões: a análise tem quer, objeções e combinados; não tem itens pessoais nem filtro de sensível. Grande.
16. Datas que importam: não há campo de aniversário; data do primeiro pedido é calculável. Médio.
17. Retomar o assunto pessoal: depende da 15. Pequeno depois da 15.
18. Quantidade pelo giro: pedidos não têm itens nem quantidades no registro do painel. Grande.
19. Reconciliação depois do atrito: não há marcação de reclamação; vira tarefa futura simples. Médio.
20. Combinados dos dois lados: Nós e Cliente já aparecem na ficha; falta o histórico de cumprimento. Pequeno.
21. Dia com começo e fim: jornada e "Fechar o dia" existem; falta parar de sugerir depois do horário e o resumo em três linhas. Pequeno.
22. Dia que não cabe: cada item tem duração e o almoço já é bloco; falta somar e propor o que adiar. Médio.
23. Dica curta por dia: só existem dicas de uso do painel (`01-base.js`), desligáveis. Pequeno.
24. Lembrete de conversa com gente: não existe; é um item quinzenal no Hoje. Pequeno.

## Resultado dos testes (08/12/2026, sem alterar nada)

- `painel/`: `python3 -m unittest discover -s testes -t .`: 70 testes, OK (com avisos de conexão SQLite não fechada).
- `agente-de-vendas/`: `python3 -m unittest discover`: 384 testes, OK, 1 pulado.
- Roteiro no navegador (`testes/navegador.py`) não rodado nesta descoberta.

## Propostas

1. **Juntar painel e agente antes do placar (tarefa 1 primeiro).** Problema: placar, plano do dia e transcrição existem em dois lugares. Evidência: `painel/servidor/nucleo.py` x `agente-de-vendas/scripts/placar.py` e `plano_do_dia.py`; "cliente ativo" já diverge (`<=` x `<`). Esforço: grande.
2. **Hora de chegada e de resposta por conversa, incluindo WhatsApp registrado.** Problema: sem isso não há relógio (ideia 1), "aguardando você" (2) nem tempo de resposta do placar. Evidência: `_sincronizar_conversa` guarda só estado; caixa só de e-mail. Esforço: médio.
3. **Placar do vendedor com a lista de quem não comprou.** Problema: decisão do Vini (tarefa 6). Evidência: "Compraram no mês" já existe em `numeros`; falta quinzena, retornos em dia e a lista clicável. Esforço: médio.
4. **Filtro de dado sensível antes da memória humana.** Problema: a ideia 15 sem filtro grava saúde ou religião se o cliente comentar. Evidência: nenhum descarte em `reunioes.py`; o documento põe isso fora do escopo. Esforço: médio, e deve vir antes da ideia 15.
5. **"Respondeu? Sim / Não / Depois" depois do Mandei.** Problema: registro morre se der trabalho. Evidência: `whatsapp_mandei` já grava o envio; falta o resultado em um toque. Esforço: pequeno.

## Resposta aos colegas

**(a) Resumo de outra reunião na demonstração.** Conferi: na demonstração a análise é uma resposta pronta de exemplo, escolhida pela reunião, não pelo texto colado. `painel/demo/painel-demo.html` linha 921 guarda as análises de exemplo por reunião; linhas 929 e 930 devolvem essa análise pronta (a de novembro, com geleias e potes, linha 719) sempre que a reunião escolhida é a de exemplo, seja qual for a transcrição. Para outra reunião, devolve "No simulado, só as reuniões de exemplo têm análise" (linha 930). Ou seja: é limite conhecido da demonstração, mas vira defeito porque a tela não avisa. A Bia não tinha como saber e quase gravou coisa errada na ficha. O "0 falantes" vem da leitura do texto colado (linhas 1626 a 1635 e 1686): só conta falante quando a linha vem no formato que o painel reconhece; por que a conversa da Marta não foi reconhecida fica "a confirmar" com o texto exato que ela colou. A data "segunda às 9h" é a da reunião de exemplo onde ela colou, não a de hoje.

**(b) Fala de saúde guardada e enviada à IA.** Confirmo o revisor. `painel/servidor/reunioes.py` linhas 287 a 291 gravam todas as falas da transcrição, sem filtro; linhas 401 a 406 montam o texto com todas as falas e mandam ao assistente. O único cuidado é a instrução escrita ao modelo (`painel/sugestoes/LEIA-ME.md` linha 83). Não há descarte no código.

**(c) Juntar painel e agente antes do placar.** Revejo. A Bia não sente essa dor e nenhum cliente a citou; ela sente a reunião errada e o medo de gravar saúde. Mantenho só o pedaço que afeta o que ela vê: quando o placar for construído, "cliente ativo" passa a ter uma regra só (hoje `<=` num lugar e `<` no outro). A junção completa sai das cinco.

**Concordo** com a vendedora e o designer: a reunião registrada tem que ser a que aconteceu, e o placar com a lista clicável de quem não comprou é o mais pedido. **Concordo** com integrações: sem ler WhatsApp, relógio e "aguardando você" só valem para e-mail e registro manual; a minha proposta 2 depende dessa decisão do Vini. **Discordo** em parte do designer: a ficha em três linhas pode vir antes da memória pessoal, mas os itens pessoais só depois do filtro de saúde.

**Minhas 5 propostas, revistas:**
1. Filtro de dado sensível no código, antes de gravar e antes da IA (sobe de 4 para 1, junto com o revisor). Médio.
2. Demonstração honesta: avisar "esta análise é de exemplo" e mostrar data e falantes da conversa colada (nova, pela Bia). Pequeno.
3. Placar do vendedor com a lista de quem não comprou, já com uma regra só de cliente ativo. Médio.
4. "Respondeu? Sim / Não / Depois" depois do Mandei. Pequeno.
5. Hora de chegada e de resposta por conversa, condicionada à decisão do Vini sobre WhatsApp. Médio.
Sai: juntar painel e agente como tarefa própria.
