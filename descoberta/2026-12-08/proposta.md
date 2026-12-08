# Proposta da descoberta de 08/12/2026

Orquestrador, turno 3. Base: análises em `descoberta/2026-12-08/` (vendedora, designer, construtor, integracoes, revisor, clientes) e cenários de 08/12 em `cenarios/`. Nada aqui entra na lista de melhorias sem o seu sim. Números de proposta citados são os da lista final de cada agente (depois do turno 2).

## O que a descoberta achou

Os três clientes mais urgentes do dia (Rafael, Cecília e a pergunta da Marta) estavam fora do painel, na demonstração a reunião da Marta voltou com o resumo de outra conversa (limite da demonstração: o painel de verdade manda a conversa colada ao assistente, mas a tela não avisa nem confere), e a fala de saúde dos clientes hoje é guardada e enviada à IA sem filtro.

## O que construir, em ordem

| # | Funcionalidade | Problema que resolve | Evidência | Esforço | Quem constrói |
|---|---|---|---|---|---|
| 1 | Reunião certa: a demonstração avisa quando a análise é de exemplo; a tela mostra data, falantes e trechos colados; se não bater, "Confirmar tudo" fica desligado | A Bia colou a reunião de 08/12 e recebeu geleias e tampa dourada; com pressa, gravaria fato errado na ficha da Marta | vendedora.md (proposta 2, "continua no topo"); construtor.md confirmou: `painel/demo/painel-demo.html` linhas 921 a 930 devolvem análise de exemplo só na demonstração; o servidor real já envia a conversa colada (`reunioes.py` linhas 401 a 406); designer.md (nova proposta 1); Marta em clientes.md; ideia 15 | Pequeno | Construtor e designer |
| 2 | Filtro de dado sensível no código, antes de gravar e antes da IA, com lista de palavras ampliada e testes com as frases dos cenários (em arquivo de teste novo) | "Exames do coração", "remédio para pressão" e "quimioterapia" passam; o descarte hoje é só um pedido escrito à IA, o que contraria a seção 6 | revisor.md (propostas 1 e 2, conferido em Python); construtor.md (proposta 1 revista, `reunioes.py` linhas 287 a 291 e 401 a 406); Rafael e Marta em clientes.md | Médio | Construtor, conferido pelo revisor |
| 3 | "Cliente escreveu" e "Respondeu? Sim / Não / Depois" em um toque, com a marca "registrado à mão"; promessa vaga ("te retorno", "vou verificar") vira combinado com prazo; "estamos verificando" não conta como resposta | A Cecília e a Marta se perderam por uma frase no WhatsApp sem data; o painel não vê WhatsApp | vendedora.md (propostas 1 e 3); integracoes.md (proposta 2, sobe para a primeira); designer.md (3); revisor.md (5); construtor.md (4); Marta e Cecília em clientes.md; ideias 2, 7 e 8 | Pequeno | Construtor e designer |
| 4 | Quem está esperando vem primeiro, com relógio em horas de expediente: Caixa e Agora ordenados por espera, "esperando há 3 h" escrito, mensagens seguidas num item só, número só para a vendedora | Loja Ninho (desde 04/12) aparece por último; Quitanda escondida às 11h; Rafael com 4 mensagens e o dia 15 perdido | designer.md (lista final do turno 2, proposta 2); vendedora.md (1); revisor.md (4: expediente antes de qualquer relógio); construtor.md (lista final, 5); Rafael em clientes.md; ideias 1 e 2; princípio 3 | Médio | Construtor e designer |
| 5 | Problema aberto e nota baixa viram item no Hoje, com o motivo escrito pelo cliente; a pesquisa de nota fica travada no código enquanto houver problema aberto e nunca sai sem o sim da vendedora | Nos dois cenários a pesquisa saiu no meio da reclamação ("Olá, cliente!") e ninguém ligou para quem deu 3 e 4 | revisor.md (3 e riscos 10 e 11); designer.md (4); vendedora.md (3); Marta e Cecília em clientes.md; ideias 10, 11 e 19 | Grande (hoje não existe nada de pesquisa de nota) | Construtor e designer |
| 6 | Placar da vendedora (tarefa 6) com uma regra só de "cliente ativo" e a lista clicável de quem não comprou; registro "à mão" fora da conta do tempo medido | "Ativo" conta até 60 dias com `<=` no painel e com `<` no `placar.py`; sem isso a Marta pode ser ativa numa tela e parada em outra | construtor.md (proposta 3 revista); designer.md (Números do mês); revisor.md (10 e 14); vendedora.md (Números sem tempo de resposta); ideia 9 | Médio | Construtor e designer |
| 7 | Ficha "antes de ligar": último pedido e giro, último combinado e problema aberto, e o que a pessoa contou (só depois do item 2, só com o sim, com Desfazer, só como lembrete) | Marta não quer repetir tudo; 1.500 caixas sem o giro ao lado; formatura da Laura e "não me liga dia 18" sem lugar | designer.md (5); vendedora.md (4); revisor.md (riscos 15 a 18); integracoes.md (Bling e itens, propostas 1 e 4); ideias 4, 15 a 18; princípio 10 | Médio (o giro depende de trazer os itens do Bling) | Construtor, designer e integracoes |
| 8 | Fechamento do dia mostrando o que foi resolvido, e um começo com uma primeira coisa só | A Bia fechou o dia olhando "18 faltam"; de manhã viu três "primeira coisa" diferentes | vendedora.md (5); designer.md (três números no topo); ideias 21 e 22; princípio 12 | Pequeno | Designer e construtor |

Como isso se liga à lista atual (sem alterá-la):
- Tarefa 6 (placar): é o item 6. Fica depois dos itens 3 e 4, porque o tempo de resposta precisa da hora de chegada de cada conversa, que hoje o painel não guarda (construtor.md).
- Tarefa 1 (juntar painel e agente): ver divergência (b). O Bling no painel (integracoes.md, proposta 1) seria feito junto com ela.
- Tarefa 2 (Reuniões na barra do celular): combina com o item 1; a Bia contou 8 toques para registrar a reunião no celular.
- Tarefa 3 (Google, travada): o Gmail lendo cabeçalhos daria relógio automático para quem escreve por e-mail (opção B abaixo). Segue esperando sua resposta sobre a conta.

## Decidido pela equipe

Pela regra 11 do CLAUDE.md (pedido do Vini em 08/12, às 14h). Você pode mudar qualquer uma destas decisões.

- **WhatsApp agora:** registro à mão em um toque, marcado "à mão", e o Gmail quando a tarefa 3 for liberada. Motivo: não custa nada e os dados ficam no computador. Integracoes e vendedora concordam.
- **Juntar painel e agente antes do placar:** não. Por enquanto só "cliente ativo" passa a ter uma regra só. Motivo: o problema que o revisor apontou (dois números para a mesma coisa) se resolve assim, com menos esforço, e a Bia não sente a junção. O construtor e o designer concordam. O revisor aceita, desde que a regra seja única.
- **Espera marcada à mão:** aparece na tela da Bia com a palavra "aproximado" e fica fora da conta do placar. Motivo: segurança dos números (revisor). Atende também ao designer.
- **Toques para registrar reunião:** a meta passa a ser no máximo 6 no celular, colando o texto. Motivo: a voz da vendedora, que contou 8 e acha muito.
- **Alerta de atraso:** só aparece depois que o horário de trabalho for configurado. Motivo: sem esse horário, a noite do Rafael viraria um alerta falso de 11 horas (revisor). A Bia também pediu isso.

## Para o Vini (só o que é crítico)

1. **Aprovar a lista acima**, para os itens entrarem na lista de melhorias. Você também pode escolher só alguns.
2. **WhatsApp oficial no futuro:** a equipe pode estudar o custo dele? Ele tem mensalidade de um parceiro da Meta (valor a confirmar), cobra por mensagem e tira as conversas do computador. Não é preciso decidir agora. Hoje a equipe recomenda não fazer.

## O que a equipe recomenda NÃO fazer

- Mensagem pronta de parabéns ou pessoal automática: Marta e Rafael perceberiam que foi máquina, e ela pediu sossego no dia 18. O painel lembra, a Bia escreve (seção 6).
- Alerta, item ou ligação fora do expediente: Rafael não quer a Bia cobrada pela noite; Cecília quer ligação em horário de trabalho (revisor, clientes).
- Memória pessoal antes do filtro no código: hoje a saúde da Marta e a doença da mãe do Rafael seriam gravadas (revisor, construtor, designer, vendedora).
- Pesquisa de nota automática, genérica ou sem revisão, e desculpa pronta por escrito para quem deu nota baixa (revisor, Marta, Cecília).
- Mudar sozinho a quantidade do pedido: o "pensa aí" das 1.500 caixas não é pedido; o painel só mostra o histórico (revisor, Marta).
- Fingir que leu o WhatsApp: a tela diz "espera marcada por você" (integracoes).
- Mostrar tempo, horas ou números da vendedora ao dono (revisor; princípios 9 e 12).
- HubSpot agora: nenhuma ideia depende dele (integracoes).

Ficou de fora das oito, sem divergência: perceber quando o cliente sai do ritmo dele (Marta pulou duas segundas; vendedora e Marta pedem; ideia 3, esforço médio).
