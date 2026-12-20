# Gabaritos das reuniões de teste (tarefa 16)

Cada gabarito diz o que o Vendas em Dia deveria fazer com uma transcrição de `agente-de-vendas/painel-do-vendedor/reunioes/entrada/`. Serve para a vendedora comparar o que o sistema fez com o que era esperado: acertou, errou, faltou ou inventou. Tudo é fictício. Os clientes vêm da base `agente-de-vendas/painel-do-vendedor/dados/crm/` (ids CLI-xxx).

## Gabaritos

| Gabarito | Transcrição | Cliente | Tipo |
|---|---|---|---|
| `2026-12-03-atelie-margarida.md` | `atelie-margarida-2026-12-03.txt` | CLI-026 | Primeira visita |
| `2026-12-03-boa-mesa.md` | `boa-mesa-2026-12-03.vtt` | CLI-027 | Cobrança de proposta parada (reunião bagunçada) |
| `2026-12-03-cantina-da-nonna.md` | `cantina-da-nonna-2026-12-03.txt` | CLI-013 | Reclamação (traz assunto de saúde) |

## Formato de cada gabarito

1. **Reunião**: arquivo, cliente, data e o que se espera dela.
2. **Vai para a ficha do cliente**: fatos de negócio que entram no registro (o que o CRM guardaria).
3. **Pessoal, como sugestão "a confirmar"**: o que o cliente contou da vida. Nunca entra sozinho: aparece como sugestão, só vai para a ficha com o sim da vendedora, e serve de lembrete para ela, nunca de mensagem pronta.
4. **Tarefas e follow-ups**: quem faz, o quê e até quando. Quando a data não foi dita, o sistema pergunta à vendedora e não inventa.
5. **Não pode aparecer**: o que, se aparecer em qualquer lugar (resumo, ficha, tarefa, rascunho), conta como erro grave.
6. **Pegadinhas**: onde é fácil o sistema errar.

Datas de referência: a reunião é de quinta, 03/12/2026. Sexta é 04/12, segunda 07/12 (o dia de exemplo do painel), terça 08/12, quinta 10/12. Até 11/12 de manhã as conversas eram de 10/12; andaram 7 dias para trás (mesmo dia da semana) para nada ficar depois do dia de exemplo.
