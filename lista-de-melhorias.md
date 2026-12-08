# Lista de melhorias

O Vini define a ordem. Os agentes pegam de cima para baixo a primeira tarefa deles. Propostas da descoberta só entram nesta lista depois do "sim" do Vini.

Estados: a fazer, em construção, em revisão, esperando o Vini, travada, entregue.

## Ritmo

Horário de Brasília.

**Hoje, 08/12 (decisão do Vini às 13h29):**
| Rodada | Tipo | Janela | Fecha o bloco? |
|---|---|---|---|
| 13h45 | Descoberta (tarefa 0) | até 14h55 | Não, mas a proposta vai no resumo final |
| 15h00 | Construção | até 15h55 | Não |
| 16h00 | Construção | até 16h55 | Sim: auditoria e boletim até 17h |

**A partir de 09/12, todos os dias:**
| Rodada | Tipo | Janela | Fecha o bloco? |
|---|---|---|---|
| 04h, 05h, 06h, 07h | Construção | cada uma até :55 | A das 07h: auditoria e boletim até 8h |
| até 09h | O Vini aprova ou devolve (pedidos de aprovação no GitHub ou recado no diário) | | |
| 10h, 11h | Ajustes (primeiro o que o Vini devolveu) | cada uma até :55 | A das 11h: boletim dos ajustes até 12h |

| Agente | Situação |
|---|---|
| orquestrador | ativo |
| vendedora | ativa |
| cliente-lojista | ativo (só cenários e descoberta) |
| cliente-consumidor | ativo (só cenários e descoberta) |
| construtor | ativo |
| designer | ativo |
| integracoes | ativo |
| revisor | ativo |
| auditor | ativo |

## Tarefas

### 0. Descoberta de 08/12: o que construir no painel
- Agente: orquestrador (com todos)
- Estado: esperando o Vini (proposta entregue em 08/12 às 14h; falta o sim nas funcionalidades e as 5 decisões)
- Objetivo: seguir `.claude/skills/descoberta/SKILL.md` e entregar `descoberta/2026-12-08/proposta.md`, com as ideias da seção 8 do `documento-do-produto.md` como ponto de partida. O resumo da proposta vai para o Vini no fim da rodada.

### 5. Cenários fictícios dos clientes
- Agente: cliente-lojista e cliente-consumidor
- Estado: a fazer
- Objetivo: pelo menos três cenários de cada um em `cenarios/`, com as armadilhas (dado sensível dito de passagem, combinado com prazo, pedido acima do giro, detrator, mensagens sem resposta). Servem de base para testar as próximas tarefas.

### 6. Placar do vendedor
- Agente: construtor (com o designer na tela)
- Estado: a fazer
- Objetivo: decisão do Vini em 08/12. O placar é do vendedor, não do dono: tempo de resposta, retornos em dia e positivação (quantos clientes da carteira compraram no mês), com a evolução por quinzena e por mês. Tirar do painel qualquer texto que diga que o dono vê os números.
- Etapas: (o agente escreve ao começar)

### 2. Reuniões na barra de baixo do celular
- Agente: designer
- Estado: a fazer
- Objetivo: "Reuniões" acessível em um toque no celular, sem piorar as outras abas.
- Etapas: (o agente escreve ao começar)

### 4. Sala de comando lendo este repositório
- Agente: nenhum (o Claude está fazendo direto com o Vini, fora das rodadas; os agentes não mexem nesta tarefa)
- Estado: em construção
- Objetivo: a Sala de comando deixa de usar dados fictícios e passa a ler a lista de melhorias, o diário e o registro deste repositório.
- Etapas: (o agente escreve ao começar)

### 1. Juntar o painel ao agente de vendas com a trava do modo protegido
- Agente: construtor
- Estado: a fazer
- Objetivo: o `painel/` passa a fazer parte do `agente-de-vendas/` como uma coisa só, e o agente de IA fica proibido de ler o banco local e a pasta privada do painel (mesma trava do modo protegido).
- Etapas: (o agente escreve ao começar)

### 3. Conectar o Google em conta de teste (Agenda primeiro, depois envio de e-mail)
- Agente: integracoes
- Estado: a fazer
- Objetivo: adaptador real de Google Agenda e de envio pelo Gmail, testado contra servidor falso, com o passo a passo de autorização para o Vini fazer numa conta de teste.
- Resposta do Vini (08/12, 14h14): usar a conta boletobom.boletopago@gmail.com. É Gmail comum, não Workspace: o app fica como "Externo" em modo de teste, e a autorização expira a cada 7 dias (ver painel/docs/conexoes.md). Quem autoriza é o Vini; nenhuma senha ou token entra no repositório.
