# Lista de melhorias

O Vini define a ordem. Os agentes pegam de cima para baixo a primeira tarefa deles.

Estados: a fazer, em construção, em revisão, esperando o Vini, travada, entregue.

## Ritmo

**PAUSA GERAL (08/12, 12h56): o Vini pediu para alinhar o plano antes de qualquer trabalho. Nenhum agente trabalha até esta linha ser removida. A rodada só registra no diário que está em pausa.**

Rodadas às 13h e às 19h (horário de Brasília). Boletim diário no celular depois da rodada das 19h.

| Agente | Situação |
|---|---|
| construtor | pausado |
| designer | pausado |
| integracoes | pausado |
| revisor | pausado |

## Tarefas

### 1. Juntar o painel ao agente de vendas com a trava do modo protegido
- Agente: construtor
- Estado: a fazer
- Objetivo: o `painel/` passa a fazer parte do `agente-de-vendas/` como uma coisa só, e o agente de IA fica proibido de ler o banco local e a pasta privada do painel (mesma trava do modo protegido).
- Etapas: (o agente escreve ao começar)

### 2. Reuniões na barra de baixo do celular
- Agente: designer
- Estado: a fazer
- Objetivo: "Reuniões" acessível em um toque no celular, sem piorar as outras abas.
- Etapas: (o agente escreve ao começar)

### 3. Conectar o Google em conta de teste (Agenda primeiro, depois envio de e-mail)
- Agente: integracoes
- Estado: a fazer
- Objetivo: adaptador real de Google Agenda e de envio pelo Gmail, testado contra servidor falso, com o passo a passo de autorização para o Vini fazer numa conta de teste.
- Pergunta ao Vini: qual conta Google usar no teste, e se o e-mail da empresa roda no Google Workspace.
- Etapas: (o agente escreve ao começar)

### 4. Sala de comando lendo este repositório
- Agente: designer
- Estado: a fazer
- Objetivo: a Sala de comando deixa de usar dados fictícios e passa a ler a lista de melhorias, o diário e o registro deste repositório.
- Etapas: (o agente escreve ao começar)
