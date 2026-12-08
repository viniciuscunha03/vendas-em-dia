# Diário dos agentes

- Um arquivo por dia: `AAAA-MM-DD.md`, com uma seção por rodada e, na rodada da noite, o "Boletim do dia".
- `registro.jsonl`: uma linha por agente por rodada, lida pela Sala de comando.

Formato de cada linha do `registro.jsonl`:

```json
{"data": "2026-12-08", "rodada": "13h", "agente": "construtor", "tarefa": 1, "etapas_concluidas": 3, "etapas_total": 8, "testes": "passando", "entregou": false, "inicio": "13:02", "fim": "13:31", "minutos": 29, "travado": null}
```

O consumo por agente é estimado pelos minutos de trabalho de cada um. O total real de uso do plano aparece nas configurações da sua conta Claude.
