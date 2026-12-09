# Diário dos agentes

- Um arquivo por dia: `AAAA-MM-DD.md`, com uma seção por rodada e, na rodada da noite, o "Boletim do dia".
- `registro.jsonl`: uma linha por agente por rodada, lida pela Sala de comando.

Formato de cada linha do `registro.jsonl`:

```json
{"data": "2026-12-09", "rodada": "13h", "agente": "construtor", "tarefa": 14, "etapas_concluidas": 3, "etapas_total": 8, "hora": "13:24", "agora": "Montando o módulo Agenda com a semana em colunas", "testes": "passando", "entregou": false, "inicio": "13:02", "fim": null, "minutos": 22, "travado": null}
```

Campos obrigatórios desde 09/12 (pedido do Vini): `hora` (HH:MM em que a linha foi gravada) e `agora` (até 12 palavras, em português simples, dizendo o que o agente está fazendo ou acabou de fazer, sem jargão: "Testando a busca de clientes no celular", não "refatorando o seletor"). A Sala de comando mostra o `agora` no cartão de cada agente e a lista do dia ao abrir o agente.

O consumo por agente é estimado pelos minutos de trabalho de cada um. O total real de uso do plano aparece nas configurações da sua conta Claude.
