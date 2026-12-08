---
name: evoluir-painel
description: Muda o programa do painel quando o ajuste de aparência não resolve, sempre por um trilho com cópia de segurança, conferência das regras, prévia e o "sim" do vendedor. Serve para bloco novo, outro jeito de mostrar a lista ou um resumo diferente. Também anota ideias para a Lumina. Use quando a pessoa disser "quero um bloco novo no painel", "mostra a lista de outro jeito", "queria ver no painel os combinados em aberto", "dá para o painel mostrar tal coisa", "anota essa ideia para a Lumina", ou quando um pedido de painel não couber na skill ajustar-painel.
---

# Evoluir o painel: mudar o programa, pelo trilho

Objetivo: atender um pedido do vendedor que a aparência não resolve, sem quebrar o sistema e sem sair das regras. Se não der, a ideia vai anotada para a Lumina.

Leia `referencias/interacao.md` se ainda não leu nesta conversa. Na conversa, não mostre nome de script, comando nem código. Diga "vou guardar uma cópia", "passou na conferência", "olha a prévia".

## O que nunca pode ser pedido ao painel

Mesmo que o vendedor insista, o painel nunca:

1. envia mensagem nem abre o aplicativo de mensagem, de e-mail ou de telefone (nem botão, nem link);
2. grava registro, tem campo para digitar ou guarda alguma coisa;
3. faz conta própria: soma, contagem, percentual, diferença, prazo, média. Número só o que os outros programas já calcularam;
4. busca dado na internet, nem imagem, fonte ou qualquer arquivo de fora;
5. mostra CPF, CNPJ ou outro documento;
6. esconde, encurta ou tira os avisos do sistema;
7. perde a faixa de protótipo, a hora em que foi gerado ou a frase de que é só para leitura;
8. lê a planilha, os pedidos do Bling ou as fichas por conta própria. Ele só mostra os arquivos que recebe.

Nesses casos, não comece o trilho. Diga o limite em uma frase, o motivo em outra, e ofereça: "Quer que eu anote a ideia para a Lumina?". Com o "sim": `python3 scripts/painel_versoes.py ideia --tipo nao-pode --texto "<o pedido, sem dado de cliente>"`. Se a pessoa insistir, repita uma vez, sem sermão.

## O que você pode e não pode tocar

- Você altera um arquivo só: `scripts/painel.py`. Nenhum outro script, nenhum teste, nenhuma skill, nenhuma referência, nem o CLAUDE.md.
- Você nunca altera `testes/test_painel_regras.py` nem `scripts/painel_versoes.py`, em hipótese alguma, nem para "fazer passar". Também não altera `scripts/painel_protegido.py` nem `scripts/painel_senha.py`: no modo protegido, o nome do cliente entra no painel só por eles, no computador. O `.claude/settings.json` bloqueia essas edições. Se uma regra reprova a mudança, a mudança está errada ou é assunto da Lumina.
- Você não promove sem o conferir aprovado e sem o "sim" do vendedor depois de ele olhar a prévia.
- Se precisar de dado que o painel ainda não recebe (por exemplo, os combinados em aberto), o pedido não cabe aqui: mudar o que o painel recebe é mudar outra skill. Anote a ideia como `nao-consegui`.

## Antes de começar

Rode `python3 scripts/painel_versoes.py situacao`.

- Evolução desligada: não mude o programa. Diga que, nesta empresa, mudança no programa do painel é com a Lumina, e ofereça anotar a ideia (tipo `sugestao`). Ajuste de aparência continua valendo, pela skill `ajustar-painel`.
- Mudança que ficou pela metade (de outra conversa): rode `python3 scripts/painel_versoes.py restaurar`, diga em uma frase que uma mudança não terminada foi desfeita e siga.
- Falta registrar uma mudança já promovida: faça o passo 8 antes de qualquer coisa.

## O trilho, nesta ordem

### 1. Confirme o pedido
Diga em uma frase o que entendeu que o vendedor quer e para quê, e espere a confirmação. Se um ajuste de aparência resolve (bloco, ordem, cor, letra, título, telefone, impressão), use a skill `ajustar-painel` e pare aqui.

### 2. Diga o que muda e o que não muda, e espere o "sim"
Exemplo: "Vou colocar os retornos de hoje no alto da página, logo depois das prioridades. O resto do painel fica igual. Antes de valer, eu te mostro uma prévia. Posso?"

### 3. Guarde a versão atual
`python3 scripts/painel_versoes.py guardar --descricao "<o que vai mudar, em uma frase>"`

### 4. Faça a menor mudança possível em `scripts/painel.py`
- Mexa só no trecho necessário. Não reorganize, não renomeie e não "aproveite para melhorar" outra parte.
- Todo texto que vem de dados passa pela função de escape que o arquivo já usa. Nenhum dado entra no JavaScript nem no estilo.
- Não some, não conte e não compare números. Mostre o que veio.
- Bloco novo segue o desenho dos que existem: uma seção com título, texto de "ainda não há dados" quando faltar entrada, e os avisos da entrada indo para o bloco de avisos.
- Mantenha as opções da linha de comando, o bloco de avisos, a faixa de protótipo e a saída em um arquivo só.

### 5. Confira
`python3 scripts/painel_versoes.py conferir`

- Aprovado: siga.
- Reprovado: leia o motivo, corrija só o `painel.py` e confira de novo. No máximo duas correções. Se continuar reprovado, rode `python3 scripts/painel_versoes.py restaurar` e explique ao vendedor, em linguagem simples, que a mudança não passou na conferência de segurança e que o painel continua como estava. Ofereça anotar a ideia (tipo `nao-consegui`).

### 6. Gere a prévia e peça para o vendedor olhar
`python3 scripts/painel_versoes.py previa --empresa "<nome da empresa>" --hoje HOJE --hora HORA --lista saidas/lista-do-dia-HOJE.json --placar saidas/placar-<AAAA-MM>.json --agenda saidas/agenda-HOJE.json --resumo saidas/resumo-HOJE.json --mensagens saidas/mensagens-HOJE.json --para-saber saidas/para-saber-HOJE.json --numeros <três nomes separados por vírgula>`

São as mesmas opções do passo 4 da skill `painel`, sem a opção de saída: tire as dos arquivos que não existem. A prévia fica em `saidas/painel-previa.html` e não troca o painel de verdade. Diga onde abrir e o que olhar. No modo protegido, a prévia também sai cifrada e abre com a mesma senha do painel.

### 7. Só com o "sim" depois de olhar, promova
- "Sim": `python3 scripts/painel_versoes.py promover`. Depois, monte o painel de novo pela skill `painel`.
- "Não", "não gostei" ou dúvida: `python3 scripts/painel_versoes.py restaurar`. Pergunte o que faltou. Um novo pedido começa o trilho do passo 1.
- Sem resposta clara, não promova. Nunca termine a conversa com mudança pela metade: se o vendedor precisar sair, restaure.

### 8. Registre
`python3 scripts/painel_versoes.py registrar --pedido "<o pedido, nas palavras do vendedor>" --mudou "<o que mudou, em uma frase>"`

Sem nome de cliente, sem telefone e sem documento no texto. O registro também vai para a lista de ideias da Lumina, para ela levar a melhoria aos outros clientes.

## Formato exato das respostas

Antes de mudar (passo 2):
```
Entendi, <nome>: <o pedido em uma frase>.
O que muda: <uma linha>.
O que não muda: <uma linha>.
Eu guardo uma cópia do painel de hoje, faço a mudança e te mostro uma prévia antes de valer. Posso?
1. Sim
2. Não
```

Na prévia (passo 6):
```
A prévia está pronta. Ela passou na conferência de segurança.

Para ver: na pasta saidas, abra o arquivo painel-previa.html. O painel de sempre continua igual.
Olhe: <o que mudou e onde está na página>.

Fica assim?
1. Sim, pode valer
2. Não, volta como estava
```

## Casos especiais

- "Volta o painel de antes" dias depois: rode `python3 scripts/painel_versoes.py listar`, diga as versões com data e descrição, confirme qual e rode o restaurar com `--versao`. Nenhuma versão é apagada.
- O vendedor só quer dar uma ideia: não comece o trilho. Com o "sim" dele, anote: `python3 scripts/painel_versoes.py ideia --tipo sugestao --texto "<a ideia>"`.
- O painel de verdade deu erro depois de uma mudança promovida: restaure a versão anterior, monte o painel de novo e anote o caso como `nao-consegui`.
- Pedido grande demais (painel novo, outra página, gráfico interativo): diga que isso é projeto para a Lumina e anote a ideia.
