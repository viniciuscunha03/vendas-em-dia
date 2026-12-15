# Diário dos agentes

- Um arquivo por dia: `AAAA-MM-DD.md`, com uma seção por rodada e, na rodada da noite, o "Boletim do dia".
- `registro.jsonl`: uma linha por agente por sessão, lida pela Sala de comando. Desde 11/12 (fábrica nova), `agente` é `sessao`, `revisor`, `usuario-de-teste` ou `auditor`, e `rodada` é a hora de início da sessão ("04h", "10h").

Formato de cada linha do `registro.jsonl`:

```json
{"data": "2026-12-09", "rodada": "13h", "agente": "construtor", "tarefa": 14, "etapas_concluidas": 3, "etapas_total": 8, "hora": "13:24", "agora": "Montando o módulo Agenda com a semana em colunas", "testes": "passando", "entregou": false, "inicio": "13:02", "fim": null, "minutos": 22, "travado": null}
```

Campos obrigatórios desde 09/12 (pedido do Vini): `hora` (HH:MM em que a linha foi gravada) e `agora` (até 12 palavras, em português simples, dizendo o que o agente está fazendo ou acabou de fazer, sem jargão: "Testando a busca de clientes no celular", não "refatorando o seletor"). A Sala de comando mostra o `agora` no cartão de cada agente e a lista do dia ao abrir o agente.

Minutos (regra de 14/12, sugestão do revisor): cada linha do revisor e do usuário de teste é uma chamada, de quando recebeu o pedido até a resposta dele; a espera pela correção da sessão não entra. Uma correção revisada de novo ganha outra linha. A resposta entra em `conversas.jsonl` na hora em que chega (regra de 15/12): anotada depois, a Sala confunde com espera.

Campo opcional `tela` (desde 10/12): o nome da tela do painel em que o agente trabalhou no trecho, igual ao nome da tela na tarefa 14 (por exemplo `"tela": "Agenda"`). A Sala de comando soma os minutos por tela na Gestão, parte Custo em minutos. Linha sem `tela` não entra nessa soma; sem nenhuma, a Sala diz "Sem dado ainda". Não invente a tela: se o trecho não foi numa tela só, deixe o campo de fora.

## Conversas entre agentes (`conversas.jsonl`, pedido do Vini em 10/12)

Toda vez que o orquestrador passa um pedido a um agente, ou recebe a resposta, ou um agente devolve, discorda ou decide algo, grava uma linha curta (no máximo 2 linhas de texto, português simples, sem jargão). A Sala de comando mostra isso na tela Bastidores. Só resumos: nunca a conversa inteira.

```json
{"data": "2026-12-10", "rodada": "14h", "hora": "14:12", "de": "revisor", "para": "designer", "tipo": "devolucao", "tarefa": 16, "texto": "Devolvi: a ficha mostra o aniversário duas vezes."}
```

`tipo`: pedido, resposta, devolucao, discordancia, decisao ou aviso.

O consumo por agente é estimado pelos minutos de trabalho de cada um. O total real de uso do plano aparece nas configurações da sua conta Claude.
