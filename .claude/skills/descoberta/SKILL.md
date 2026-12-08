---
name: descoberta
description: Conduz uma rodada de descoberta, sem construir nada, em que os agentes do Vendas em Dia estudam o painel, debatem por escrito e entregam ao Vini uma proposta de funcionalidades em ordem de prioridade. Use quando a lista de melhorias pedir uma descoberta.
---
# Rodada de descoberta

O orquestrador conduz. Ninguém altera código nesta rodada. Tudo fica em `descoberta/AAAA-MM-DD/`.

**Preparação.** Todos leem o `documento-do-produto.md` e usam o painel pela demonstração.

**Turno 0: cenários.** O cliente-lojista e o cliente-consumidor escrevem, cada um, dois cenários fictícios em `cenarios/` (com as armadilhas de propósito descritas nos arquivos deles). A vendedora usa esses cenários no turno 1.

**Turno 1: análise (um arquivo por agente).**
- `vendedora.md`: o dia da Bia usando o painel, onde travou, o que faltou.
- `designer.md`: o uso, tela a tela.
- `construtor.md`: o que é sólido, o que é frágil, o esforço de cada mudança.
- `integracoes.md`: o que as conexões permitem, impedem e custam.
- `revisor.md`: os riscos para o vendedor e para os dados.
- `clientes.md`: o cliente-lojista e o cliente-consumidor dizem, cada um em primeira pessoa, como se sentiriam atendidos pelo que o painel permite hoje.
Cada análise termina com até 5 propostas, cada uma com o problema que resolve e a evidência.

**Turno 2: debate.** Cada agente lê os outros e acrescenta, no fim do próprio arquivo, a seção "Resposta aos colegas": com o que concorda, do que discorda e por quê, e o que muda nas suas propostas. A vendedora responde se as propostas dos outros resolvem o que ela sentiu.

**Turno 3: proposta.** O orquestrador escreve `proposta.md`:
- uma tabela com as funcionalidades em ordem de prioridade: problema que resolve, evidência (da pesquisa, da vendedora ou de um agente), esforço (pequeno, médio, grande), quem constrói;
- "Decidido pela equipe": as divergências não críticas, com o que ficou decidido e o motivo (regra 11 do CLAUDE.md);
- "Para o Vini": só as decisões críticas (regra 11), no formato curto da regra 12;
- o que a equipe recomenda NÃO fazer, e por quê.
Máximo de 2 páginas, português simples.

**Fechamento.** O auditor confere se a proposta é fiel aos arquivos dos turnos e ao documento do produto. O boletim leva ao Vini o resumo da proposta e o link. Nada entra na lista de melhorias sem a aprovação dele.
