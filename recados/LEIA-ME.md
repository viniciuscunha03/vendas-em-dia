# Recados do Vini

Gravados pela Sala de comando, um arquivo por dia (`AAAA-MM-DD.md`). O orquestrador lê no começo de cada rodada e responde no diário.

Formato de cada recado (a Sala de comando grava assim e só lê assim):

```
## HH:MM para <Nome do agente>

<texto do recado>

Estado: a ler
```

- Nome do agente como aparece na Sala: Orquestrador, Vendedora, Cliente lojista, Cliente consumidor, Construtor, Designer, Integrações, Revisor, Auditor.
- Decisão do Vini: o texto começa com "Decisão: <pergunta> Resposta: <opção>."
- Depois de ler, a rodada troca "Estado: a ler" por "Estado: lido na rodada das HHh".
- A resposta vai no diário do dia, seção "### Respostas aos recados", uma linha por resposta: "- HH:MM, de <id-do-agente>: <resposta>".
