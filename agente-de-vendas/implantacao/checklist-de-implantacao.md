# Checklist de implantação em 8 passos

> Protótipo (versão 0.1): implantar somente em empresa piloto, com acompanhamento da Lumina. Não entregar a um cliente sem acompanhamento antes de fechar os achados de gravidade alta em pendencias.md.

Para a Lumina. Um passo só está pronto quando o item "Pronto quando" for verdade. Anote as horas gastas em cada passo: o blueprint pede essa medida e ela ainda não existe.

Antes de começar: o plano de IA é contratado e pago pela empresa, e o projeto não começa sem ele. A pasta `vendas-em-dia` é copiada inteira para o computador de quem vai usar. Nenhum dado de outro cliente entra nessa pasta.

## Passo 1. Preparar o computador e conferir o pacote

- Instalar o Claude Code na conta de IA da empresa e abrir a pasta `vendas-em-dia`. Passo a passo para leigo: `implantacao/primeiro-uso-modo-protegido.md`.
- Conferir o Python 3 e as bibliotecas openpyxl e cryptography (`pip install openpyxl cryptography`).
- Conferir que a criptografia de disco está ligada: BitLocker (ou Criptografia do dispositivo) no Windows, FileVault no Mac. Anotar aqui a data da conferência. Sem ela, o modo protegido não protege o computador perdido ou roubado: avisar o dono por escrito antes de seguir.
- Conferir que a pasta do projeto não está dentro de pasta sincronizada (OneDrive, iCloud, Google Drive, Dropbox).
- Na pasta do projeto, rodar `python3 -m unittest discover`. Todos os testes têm de passar.
- Conferir que `base/base-de-acompanhamento.xlsx` abre no Excel da empresa, com as abas Contatos, Clientes, Config e Leia-me, e que a linha modo_dados da aba Config diz protegido.
- Abrir o Claude Code na pasta, aceitar a confiança na pasta e conferir com `/permissions` que as regras do `.claude/settings.json` foram carregadas.

Pronto quando: os testes passam no computador do cliente, a planilha abre, a criptografia de disco está ligada e as permissões aparecem carregadas.

## Passo 2. Conectar o Bling, só para leitura

Modo protegido (padrão):

- Junto com a pessoa da empresa, cadastrar o aplicativo no Bling (guia: `implantacao/primeiro-uso-modo-protegido.md`). A Lumina não anota nem guarda o Client Id e o Client Secret.
- A pessoa roda, sozinha, no terminal dela: `python3 scripts/conectar_bling.py`, e depois `python3 scripts/conectar_bling.py --testar`.
- Se o conector do Bling estiver instalado nesse computador, acrescentar à lista deny do `.claude/settings.json` a linha `"mcp__NOME_DO_SERVIDOR_DO_BLING__*"`, com o nome real do servidor (guia do Bling, seção "Negar o conector do Bling no modo protegido"). Testar pedindo ao agente para listar pedidos pelo conector: tem de ser recusado pela configuração.
- Pedir ao agente "como está a pasta privado?": ele roda o `privado.py situacao` e diz se o Bling está conectado, sem mostrar dado.

Modo simples (só com decisão do dono, por escrito):

- Conectar o Bling pelo conector, com o usuário da empresa, e trocar a linha modo_dados da aba Config e a seção 3 da ficha para simples.
- Bloquear as ferramentas de escrita no `.claude/settings.json`, como descrito em `guia-do-bling.md`, seção "Bloqueio de escrita".

Pronto quando: a leitura de teste funciona e uma tentativa de usar ferramenta de escrita (ou, no modo protegido, qualquer ferramenta do conector) é recusada pela configuração, não só pela regra do CLAUDE.md.

## Passo 2b. Senha do painel (modo protegido)

- A pessoa roda, sozinha, no terminal dela: `python3 scripts/painel_senha.py`. A Lumina não pergunta nem anota a senha.
- Explicar que a senha não pode ser recuperada: esquecida, define-se outra e o painel é montado de novo.
- Pedir ao agente "abre o painel" e conferir com a pessoa que a senha abre e que uma senha errada não abre.

Pronto quando: o painel abre com a senha no navegador da empresa.

## Passo 3. Mapear as situações de pedido e ajustar a aba Config

- Seguir `guia-do-bling.md`, seção "Como mapear as situações em cada conta".
- Preencher, na aba Config: situacoes_validas e situacoes_canceladas.
- Conferir com o dono os números das regras: dias_parado e dias_cliente_ativo (iguais), intervalo_minimo_contato_dias, max_contatos_dia, tentativas_sem_resposta, dias_proposta_aberta, recorte_min_pedidos e recorte_incluir_pj.
- Deixar na lista de etapas só as do roteiro da empresa. Conferir a lista de canais.
- Decidir se a leitura usa filtro por vendedor ou por loja de origem (seção "Filtros opcionais" do guia).

Pronto quando: a aba Config foi lida linha a linha com o dono e a data dessa conferência está na seção 5 da ficha da empresa.

## Passo 4. Preencher a ficha da empresa

- Preencher `referencias/perfil-da-empresa.md` com o dono: empresa, responsável, canais, tom de voz com duas mensagens reais, condições comerciais, o que nunca dizer, os três números do placar, agenda e reuniões, e os módulos ligados (seção 11).
- Não repetir na ficha os números da aba Config.
- Projeto de entrada: ligar só a rotina contratada. Agenda, reuniões e conhecimento só entram se foram combinados.

Pronto quando: não sobra "PREENCHER" nos campos de que a rotina contratada precisa e o dono leu a ficha.

## Passo 5. Primeira leitura dos pedidos e conferência da lista

- Pedir ao agente "atualiza os pedidos". Na primeira vez ele faz a varredura completa de 12 meses. Anotar quantas páginas e quanto tempo levou. No modo protegido, conferir também o total de pedidos de um mês contra o Bling (a leitura pela API ainda não foi testada com conta real).
- Pedir "quem eu contato hoje?" e conferir 10 nomes com o dono: o último pedido bate com o Bling? Alguém não deveria estar ali? No modo protegido, a conferência é feita no painel com senha, onde aparecem os nomes.
- Ver quantos ficaram de fora pelo recorte e decidir com o dono se o recorte fica como está.
- Marcar na aba Clientes quem o dono não quer na lista (nao_contatar = sim).
- Se aparecer aviso de situação que não contou, voltar ao passo 3.

Pronto quando: o dono olha a lista e reconhece a carteira dele.

## Passo 6. Medição de partida do placar

- Rodar o placar do último mês fechado, antes de a rotina começar, gravando em `dados/medicao-de-partida.json`:
  `python3 scripts/placar.py --base base/base-de-acompanhamento.xlsx --pedidos dados/pedidos/ --mes <AAAA-MM> --roteiro <lojistas ou consumidor> --saida dados/medicao-de-partida.json`
- Copiar os três números escolhidos para a seção 9 da ficha, com a data, o período e o que pode distorcer a comparação.
- Números que dependem de registro na base (contatos feitos, reativados) começam em zero ou "não medido". Isso é esperado e deve ser dito ao dono.

Pronto quando: os três números de partida estão no arquivo e na ficha, e o dono concorda com a regra de contagem de cada um.

## Passo 7. Agenda, reuniões e conhecimento (só se estiverem ligados)

- Agenda: conectar a agenda do vendedor, ou ensinar a exportar o arquivo para `agenda/agenda.ics`. Testar "bom dia" com um dia que tenha compromisso.
- Reuniões: no modo protegido vem desligado. Só ligar com o dono ciente, por escrito, de que o texto das reuniões passa pelo modelo de IA. Combinar a frase de aviso de gravação e por quanto tempo guardar as transcrições. Testar o caminho inteiro com uma transcrição real: salvar em `reunioes/entrada/`, pedir "pós-reunião", conferir o resumo com o vendedor.
- Conhecimento: criar a primeira ficha de cliente junto com o vendedor, para ele ver o "sim" funcionando.

Pronto quando: cada módulo ligado foi usado uma vez, do começo ao fim, pelo próprio vendedor.

## Passo 8. Treino, primeira semana e entrega

- Treino de uma hora com quem vai usar: bom-dia, lista, mensagem, enviar, registrar, fechar o dia. Entregar o `LEIA-ME.md` impresso ou fixado.
- Acompanhar os primeiros dias de uso. Ver na aba Contatos se há registro todos os dias.
- Corrigir o que apareceu: tom das mensagens, recorte, tamanho da lista, modelos.
- No fim do prazo: rodar o placar, comparar com a partida e combinar o próximo passo com o dono.
- Registrar as horas gastas e o que foi diferente do previsto. Levar para `pendencias.md` o que for decisão de produto.

- Explicar ao dono como pedir a exclusão dos dados de um cliente e o encerramento (`python3 scripts/apagar_dados.py`, rodado pela pessoa), e onde está `implantacao/lgpd-e-seguranca.md`.

Pronto quando: a rotina foi usada pelo responsável em todos os dias úteis de uma semana e o placar foi entregue. Se não estiver rodando no prazo, a Lumina continua sem custo até rodar, como prevê a garantia. A garantia cobre a entrega, não o resultado de vendas.
