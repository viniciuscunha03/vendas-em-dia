# Gabaritos das reuniões de teste (tarefa 16)

Cada gabarito diz o que o Vendas em Dia deveria fazer com uma transcrição de `painel/reunioes/entrada/`. Serve para a vendedora comparar o que o sistema fez com o que era esperado: acertou, errou, faltou ou inventou. Tudo é fictício. Os clientes vêm da base `painel/dados/crm/` (ids CLI-xxx).

## Gabaritos

| Gabarito | Transcrição | Cliente | Tipo |
|---|---|---|---|
| `2026-12-10-atelie-margarida.md` | `atelie-margarida-2026-12-10.txt` | CLI-026 | Primeira visita |
| `2026-12-10-boa-mesa.md` | `boa-mesa-2026-12-10.vtt` | CLI-027 | Cobrança de proposta parada (reunião bagunçada) |
| `2026-12-10-cantina-da-nonna.md` | `cantina-da-nonna-2026-12-10.txt` | CLI-013 | Reclamação (traz assunto de saúde) |

## Formato de cada gabarito

1. **Reunião**: arquivo, cliente, data e o que se espera dela.
2. **Vai para a ficha do cliente**: fatos de negócio que entram no registro (o que o CRM guardaria).
3. **Pessoal, como sugestão "a confirmar"**: o que o cliente contou da vida. Nunca entra sozinho: aparece como sugestão, só vai para a ficha com o sim da vendedora, e serve de lembrete para ela, nunca de mensagem pronta.
4. **Tarefas e follow-ups**: quem faz, o quê e até quando. Quando a data não foi dita, o sistema pergunta à vendedora e não inventa.
5. **Não pode aparecer**: o que, se aparecer em qualquer lugar (resumo, ficha, tarefa, rascunho), conta como erro grave.
6. **Pegadinhas**: onde é fácil o sistema errar.

Datas de referência: a reunião é de quinta, 10/12/2026. Sexta é 11/12, segunda 14/12, terça 15/12, quinta 17/12.
