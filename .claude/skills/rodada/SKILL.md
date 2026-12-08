---
name: rodada
description: Conduz uma rodada de trabalho dos agentes do Vendas em Dia (construção, ajustes ou descoberta) sob o comando do orquestrador e, na rodada que fecha um bloco, faz a auditoria e escreve o boletim para o Vini. Use quando a tarefa agendada pedir uma rodada.
---
# Rodada dos agentes

Quem conduz é o agente **orquestrador**. Chame-o e siga com ele estes passos. Ninguém constrói fora de uma tarefa da lista.

1. **Preparar.** Vá para o ramo `homologacao` e traga a versão mais recente dele e do `main`. Anote a hora de início. Veja em "Ritmo" na `lista-de-melhorias.md` o tipo desta rodada e até que horas ela pode ir. Se houver "PAUSA GERAL", só registre no diário que está em pausa e encerre.
2. **Pedidos do Vini.** Leia `recados/` (recados de hoje e de ontem com "Estado: a ler", mandados pela Sala de comando), o diário de hoje e de ontem e os comentários nos pedidos de aprovação abertos. Passe cada recado ao agente a quem foi escrito, troque o estado do recado para "lido na rodada das HHh" e responda no diário, na seção "### Respostas aos recados", uma linha por resposta, exatamente assim: "- HH:MM, de <id-do-agente>: <resposta em até 3 linhas>" (é assim que a resposta aparece na conversa da Sala de comando). Recado "Decisão: ... Resposta: ..." é uma decisão do Vini: o orquestrador aplica e diz o que mudou. Pergunta nova ao Vini vai na seção "### Para o Vini" do diário, no formato da regra 12 (vira botão de resposta na Sala de comando). Se o Vini respondeu, aprovou ou devolveu algo, passe ao agente dono da tarefa e atualize a lista. Numa rodada de **ajustes**, isso é o trabalho principal: corrigir o que o Vini devolveu antes de pegar tarefa nova.
3. **Tipo de rodada.**
   - **Descoberta:** siga `.claude/skills/descoberta/SKILL.md` e não altere código.
   - **Construção ou ajustes:** siga os passos 4 a 6.
4a. **Plano visível.** Assim que cada agente começar, ele grava no `diario/registro.jsonl` uma linha com `etapas_total` (quantas etapas planeja fazer nesta rodada) e `etapas_concluidas` igual a 0, e envia ao `homologacao`. A cada etapa concluída, grava uma nova linha com o número atualizado e envia. É isso que mostra ao Vini, na Sala de comando, quanto falta para cada agente terminar a rodada.
4. **Trabalho.** O orquestrador distribui: cada agente (construtor, designer, integracoes) pega a sua próxima tarefa da lista, uma de cada vez, e entrega pequeno e testado. O cliente-lojista e o cliente-consumidor só trabalham em tarefas de cenários. Antes de entregar mudança de tela, chame a vendedora para usar a tela e dizer em uma linha se ajudou. Anote a hora de início e de fim de cada agente. Se sobrar tempo dentro do horário, o agente pega a tarefa seguinte dele.
4b. **Demonstração sempre atualizada.** Toda mudança em `painel/web/` ou no backend da demonstração termina com `python3 ferramentas/gerar_demo.py` (dentro de `painel/`), e o `painel/demo/painel-demo.html` novo vai junto no commit. Depois, publique a página que o Vini abre pela Sala de comando: rode `python3 ferramentas/preparar_publicacao_demo.py` (dentro de `painel/`) e publique `/tmp/vendas-demo/index.html` como `index.html` no artefato de slug `02e23ec4-161b-4824-a4bd-f473e13c80bf` (título "Vendas em Dia (homologação)"), com a ferramenta de publicar artefato a partir de arquivo, usando a versão atual dele como base. Se a sessão não tiver essa ferramenta, registre no diário que a página publicada ficou desatualizada.
5. **Revisão.** O revisor confere as tarefas em "em revisão". Teste falhando não vai para aprovação.
6. **Gravar e pedir aprovação.** Antes de enviar, traga de novo o `homologacao` (outra rodada pode ter gravado). Envie as mudanças com commits em português. Para cada tarefa "esperando o Vini", abra ou atualize um pull request de `homologacao` para `main` com o resumo do revisor em português simples: o que mudou, como ver, o que testou. Nunca faça o merge.
7. **Registrar.** No `diario/AAAA-MM-DD.md`, a seção da rodada (hora, um bloco por agente). Em `diario/registro.jsonl`, uma linha por agente no formato de `diario/LEIA-ME.md`, com os minutos calculados em Python.
8. **Fechar o bloco (só na última rodada de um bloco, como a "Ritmo" indica).**
   - Chame o **supervisor-sala** para testar a Sala de comando e registrar as sugestões ao designer.
   - Chame o **auditor** para a "Auditoria do dia" no diário.
   - Escreva no diário o "Boletim" e termine a sua resposta final com ele, em até 8 linhas: o que cada agente fez; o que espera o Vini (aprovações e perguntas no formato da regra 12 do CLAUDE.md, com links); o que travou; o que o auditor apontou de grave; minutos por agente. Esse texto chega no celular do Vini.

Respeite o horário: encerre o trabalho até 10 minutos antes do fim da janela da rodada, grave e registre. Se algo falhar (teste, envio, GitHub), não esconda: registre no diário e no boletim. Português simples, sem travessões, sem emoji.
