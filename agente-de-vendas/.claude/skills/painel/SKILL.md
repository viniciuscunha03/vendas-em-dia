---
name: painel
description: Monta o painel do mês, uma página só para leitura que abre no navegador, com o placar e os números do mês, as prioridades, a lista de quem contatar, as mensagens prontas para copiar, os retornos, a agenda e o "para saber hoje". A tela principal do dia é o Meu dia (skill meu-dia). Use quando a pessoa disser "abre o painel do mês", "abre o painel", "mostra o painel", "atualiza o painel", "monta o painel", "quero ver o placar na tela", "quero ver os números numa página", "quero imprimir o painel".
---

# Painel do mês: placar e números em uma página, só para leitura

Objetivo: o vendedor abre um arquivo no navegador e vê, em uma página, o placar do mês e o que já foi montado na conversa. O painel não substitui a conversa: ele só mostra.

A tela principal do dia agora é o Meu dia (skill `meu-dia`, arquivo `saidas/meu-dia.html`). O painel do mês continua igual, com o mesmo arquivo, e os ajustes e a evolução dele continuam pelas skills `ajustar-painel` e `evoluir-painel`. Se a pessoa pedir "quero ver o meu dia" ou "o que eu faço agora", use a skill `meu-dia`.

Leia `referencias/interacao.md` se ainda não leu nesta conversa. Os caminhos padrão estão no CLAUDE.md.

## Regras que não mudam

- O painel é só leitura. Ele não grava na base, não envia mensagem e não tem formulário. O único botão é "Copiar". Registro continua sendo pela conversa, com o "sim".
- Nenhum número é calculado aqui. O painel mostra o que os scripts já calcularam. Não some, não conte e não corrija nada nos arquivos.
- O painel mostra a situação da hora em que foi gerado e não se atualiza sozinho. Diga isso ao vendedor.
- Nunca escreva CPF nem CNPJ nos arquivos de apoio. Dado pessoal sensível de cliente também não entra.
- Nos arquivos de apoio só entra o que já foi mostrado ao vendedor nesta conversa (agenda, prioridades, para saber hoje, mensagens). Não redija mensagem nova nem escolha prioridade nova só para encher o painel.
- Não mostre ao vendedor nome de script, comando nem conteúdo dos arquivos de apoio.
- Só entram os blocos dos módulos ligados na ficha da empresa (seção 11). Módulo desligado fica de fora do comando.

## Passo a passo

### 1. Descubra o dia e a hora
Rode `python3 scripts/resumo_periodo.py --agora`. Guarde a data como HOJE (formato AAAA-MM-DD) e a hora como HORA.

### 2. Junte o que já existe
Use o que estiver pronto. O que faltar fica de fora, e o painel mostra no bloco o que pedir.

- Lista do dia: o arquivo da lista de HOJE na pasta `saidas/` (lista-do-dia-HOJE.json). Se não existir, faça os passos 2 e 3 da skill `lista-do-dia` (arquivo `.claude/skills/lista-do-dia/SKILL.md`) e use o arquivo que sair.
- Placar: o arquivo de placar mais recente na pasta `saidas/` (o do último mês fechado). Se não existir, não calcule aqui: deixe de fora e ofereça o placar no fim.
- Retornos e pendências: rode `python3 scripts/resumo_periodo.py --base base/base-de-acompanhamento.xlsx --dia HOJE --hoje HOJE` e grave a saída do comando, sem mexer no conteúdo, em saidas/resumo-HOJE.json.
- Agenda, se o módulo estiver ligado:
  - com arquivo exportado: rode `python3 scripts/agenda_ics.py agenda/agenda.ics --dia HOJE` e grave a saída do comando, sem mexer no conteúdo, em saidas/agenda-HOJE.json;
  - com conector de agenda: grave em saidas/agenda-HOJE.json os eventos de HOJE que você leu, no formato de agenda que o `painel.py` descreve no `--help` (origem, eventos com hora_inicio, hora_fim, titulo e local);
  - sem acesso à agenda: deixe de fora.
- Prioridades e "para saber hoje": se o bom-dia foi feito nesta conversa, grave em saidas/para-saber-HOJE.json as prioridades e o item, com as mesmas palavras que você mostrou, no formato que o `painel.py` descreve no `--help`. Se o bom-dia não foi feito, deixe de fora.
- Mensagens redigidas: se você redigiu mensagens nesta conversa, grave em saidas/mensagens-HOJE.json o texto de cada uma como foi mostrado, com o contato_id e o nome do cliente da lista (no modo protegido, o código nos dois campos e o marcador {nome} no texto). Se o vendedor escolheu uma variação, grave só a escolhida. Se não escolheu, grave as duas, com a variação A e B. Sem mensagens, deixe de fora.

Esses arquivos de apoio são saída de trabalho, como a lista do dia: ficam na pasta `saidas/`, não são registro e não pedem "sim".

### 3. Pegue o nome da empresa e os três números
- Nome: seção 1 da ficha da empresa (`referencias/perfil-da-empresa.md`). Se estiver com "PREENCHER", tire a opção `--empresa` do comando.
- Três números do placar: seção 8 da ficha, ligados aos nomes do script como no passo 4 da skill `placar`. Se a seção 8 estiver vazia, tire a opção `--numeros` do comando: o painel mostra os três primeiros e avisa que a escolha não foi feita.

### 4. Monte o painel

No modo protegido, use `python3 scripts/painel_protegido.py` com as mesmas opções abaixo. Ele põe os nomes no lugar dos códigos e o {nome} das mensagens só na memória do computador, e grava o painel cifrado. Se ele disser que a senha não foi definida, diga à pessoa para rodar, no terminal dela, `python3 scripts/painel_senha.py` (no Windows, `py scripts/painel_senha.py`). Se faltar a biblioteca de criptografia, repita a explicação do script. Nunca troque pelo `painel.py` sem senha no modo protegido, e nunca peça nem digite a senha.

No modo simples:
`python3 scripts/painel.py --empresa "<nome da empresa>" --hoje HOJE --hora HORA --lista saidas/lista-do-dia-HOJE.json --placar saidas/placar-<AAAA-MM>.json --agenda saidas/agenda-HOJE.json --resumo saidas/resumo-HOJE.json --mensagens saidas/mensagens-HOJE.json --para-saber saidas/para-saber-HOJE.json --numeros <três nomes separados por vírgula>`

Tire do comando a opção de cada arquivo que não existe. O painel é gravado em `saidas/painel.html`, sempre no mesmo lugar, por cima do anterior.

O script aplica sozinho a aparência que o vendedor escolheu (cor, ordem, blocos, letra). Você não passa nada a mais no comando.

Leia o que o script respondeu: ele diz quais blocos ficaram sem dados, se algum dado foi omitido por parecer CPF ou CNPJ e se a configuração de aparência tem valor que não vale. Se o script der erro, diga o que aconteceu em linguagem simples e o que fazer.

### 5. Diga onde abrir
Diga o caminho do arquivo e como abrir. Se o aplicativo permitir abrir o arquivo para o vendedor, abra. Não diga que abriu se não abriu.

## Formato exato da resposta

```
Painel pronto, <nome>. Ele mostra a situação das <HH:MM> de hoje.

Para ver: abra a pasta do projeto, entre na pasta saidas e dê dois cliques no arquivo painel.html. Ele abre no navegador e funciona sem internet.
(No modo protegido, acrescente: "Ele pede a sua senha do painel. Só você sabe.")

No painel: <blocos que entraram, em uma linha>.
Ficou de fora: <blocos sem dados e o que pedir para cada um, em uma linha. Tire esta linha se entrou tudo>.
<Atenção: aviso, se houver, em uma linha>

O painel é só para ver e copiar. Para registrar um contato ou uma resposta, fale comigo aqui.

Próximo passo:
1. <o que falta para completar o painel, ou "Escrever as mensagens dos primeiros da lista">
2. Registrar respostas que chegaram
3. Voltar para a lista de hoje
```

## Casos especiais

- "Atualiza o painel": faça tudo de novo, do passo 1. Use isso depois de um registro, de mensagens novas ou de uma atualização dos pedidos. O arquivo é o mesmo: basta o vendedor recarregar a página no navegador.
- O vendedor quer registrar, editar ou enviar pelo painel: diga em uma frase que o painel é só para ver e copiar, e ofereça fazer o registro na conversa.
- O vendedor pede link de envio no painel (WhatsApp ou e-mail): o painel não tem. Quem envia é ele, do jeito dele: o botão "Copiar" deixa a mensagem pronta para colar.
- "Quero imprimir": diga para usar a opção de imprimir do navegador. A página foi feita para caber em uma folha, sem as mensagens.
- Painel de outro dia aberto no navegador: o cabeçalho mostra a data e a hora em que foi gerado. Se não for de hoje, ofereça atualizar.
- O vendedor não acha o arquivo: repita o caminho, pasta por pasta. Se continuar sem achar, sugira anotar para a Lumina.
- O aviso do script fala em dado omitido: diga que um número com formato de CPF ou CNPJ apareceu em algum campo e não foi mostrado, e sugira avisar a Lumina para achar de onde veio.
- O vendedor quer mudar o painel ("tira o telefone", "placar em cima", "letra maior", "muda a cor"): use a skill `ajustar-painel`. Se for algo que a aparência não resolve (bloco novo, outro jeito de mostrar), use a skill `evoluir-painel`.
- O painel deu erro ao montar: rode `python3 scripts/painel_versoes.py situacao`. Se houver mudança de programa pela metade, rode `python3 scripts/painel_versoes.py restaurar` e monte de novo. Se não houver, diga o que aconteceu e sugira avisar a Lumina.
- O script avisa que a configuração tem valor que não vale: o painel saiu com a aparência de fábrica naquele ponto e mostra o aviso. Ofereça refazer o ajuste pela skill `ajustar-painel`.
- Nada foi gerado ainda hoje: monte o painel com a lista e os retornos, que saem na hora, e diga que agenda, prioridades e "para saber hoje" entram depois do "bom dia".
