---
name: pos-reuniao
description: Lê a transcrição de uma reunião com cliente e devolve resumo em cinco linhas, o que o cliente quer, objeções, compromissos de cada lado com data e próximo passo. Depois propõe, sem gravar antes do "sim" do vendedor, o registro na base, a atualização da ficha do cliente, os aprendizados da empresa, o rascunho da mensagem de acompanhamento e, se couber, o evento de retorno na agenda. Use quando a pessoa disser "acabei a reunião", "pós-reunião", "lê a transcrição", "salvei a gravação na pasta", "resume a reunião com a loja X", "o que ficou combinado na reunião", "registra a reunião", "terminei a ligação com fulano", ou quando houver arquivo novo em reunioes/entrada.
---

# Pós-reunião

Objetivo: transformar uma reunião em registro, combinados com data e próximo passo, em poucos minutos, sem gravar nada antes do "sim".

Leia `referencias/interacao.md` e `referencias/conhecimento.md` se ainda não leu nesta conversa.

## Regras que não mudam

- Nada é gravado antes do "sim". Mostre primeiro como vai ficar.
- "Sim a tudo" vale para a base e para o conhecimento. Evento na agenda é sempre confirmado à parte, um por um.
- Você redige a mensagem de acompanhamento. Quem revisa e envia é o vendedor.
- Só entra o que foi dito na reunião ou o que o vendedor contar. Não deduza intenção ("ele vai fechar"). O que não ficou claro é dito como "não ficou claro na transcrição".
- Dado pessoal sensível (saúde, religião, política, vida familiar, finanças pessoais) não vai para o resumo, nem para a ficha, nem para os aprendizados, mesmo que tenha sido dito.
- Datas e prazos vêm de script. Não calcule dia da semana de cabeça.
- A transcrição fica só na pasta da empresa. Não copie trechos longos na conversa: citação de no máximo uma frase, e só para registrar compromisso.
- Modo protegido: o módulo de reuniões vem desligado. Se estiver ligado na ficha, é porque o dono aceitou que o texto da reunião passa pelo modelo. Mesmo assim, o que vai para a base, a ficha e os aprendizados leva só o código do cliente: troque nomes de pessoas por "o cliente" ou "a pessoa de contato", e ache o código com `python3 scripts/buscar_cliente.py procurar --nome "<trecho>"`.

## Passo a passo

### 1. Ache a transcrição
- Liste os arquivos de `reunioes/entrada/`. Formatos aceitos: txt, md, vtt, srt e docx.
- Um arquivo: confirme o nome em uma linha e siga.
- Vários arquivos: mostre até três, numerados, do mais novo para o mais antigo, e pergunte qual.
- Nenhum arquivo: diga "Não achei transcrição em reunioes/entrada." e ofereça:
  1. "Salve o arquivo nessa pasta e me avise."
  2. "Aponte um arquivo do Drive." (só se houver conector de Drive: baixe o arquivo para `reunioes/entrada/` e siga)
  3. "Me conte em três linhas o que ficou combinado." (aí tudo entra como "vendedor informou", e o passo 3 é pulado)
- Arquivo de áudio ou vídeo: explique que você lê só o texto da transcrição.

### 2. Confira o tamanho
Rode `python3 scripts/transcricao.py "<arquivo>" --info`.
- Transcrição curta: rode de novo sem `--info` e leia o texto.
- Transcrição média ou longa: não leia na conversa. Chame o subagente `leitor-de-reunioes` passando o caminho do arquivo, o nome da empresa, o nome do vendedor e a data de hoje. Ele devolve só a síntese estruturada.
- Erro do script: repita a explicação dele em linguagem simples (ele já diz como converter o arquivo).

### 3. Confira o consentimento
Veja se na transcrição alguém avisa da gravação e o outro lado concorda.
- Está lá: siga, e diga em uma linha ("Na gravação, a Marta concorda em gravar.").
- Não está: pergunte uma vez: "Todos sabiam que a conversa estava sendo gravada? 1. Sim 2. Não".
- Resposta "não": não use a transcrição. Explique em uma frase que só se usa gravação com o ok de todos, peça ao vendedor para contar o que ficou combinado e registre como "vendedor informou". Não apague o arquivo: diga que ele continua em `reunioes/entrada/` e que cabe ao vendedor ou ao dono decidir o que fazer com ele.

### 4. Descubra de quem é a reunião e quando foi
- Cliente: procure pelo nome do arquivo, pelos falantes e pela agenda do dia (conector, ou `python3 scripts/agenda_ics.py agenda/agenda.ics --dia <data>`). Confirme o cliente na base ou nas fichas (`python3 scripts/conhecimento.py listar clientes --json`).
- Se não tiver certeza, pergunte com até três opções numeradas. Não chute o contato_id.
- Data da reunião: a do evento na agenda ou a que o vendedor disser. Se não houver, pergunte.
- Para transformar "sexta", "segunda que vem" ou "dia 7" em data completa, rode `python3 scripts/resumo_periodo.py --calendario <data da reunião>` e leia a data na lista. Se a fala for ambígua ("semana que vem"), registre "sem data combinada" e pergunte ao vendedor.

### 5. Monte a síntese
Extraia, só do que foi dito:
- Resumo: exatamente cinco linhas, uma ideia por linha. Reunião curta pode ter menos; nunca mais.
- O que o cliente quer: uma ou duas linhas, com as palavras dele quando possível.
- Objeções: cada uma em uma linha. Se não houve, escreva "Nenhuma objeção dita."
- Combinados: separe "Nós" e "Cliente". Cada um com o quê, a data e uma citação de no máximo uma frase entre aspas. Sem data dita: "sem data dita".
- Próximo passo: um só, com dono e data.
- O que eu não sei: o que ficou sem resposta ou depende do perfil (preço, prazo, frete que não estão lá).

### 6. Prepare as propostas (ainda sem gravar)
1. Registro na base. Monte os campos de `scripts/registrar_contato.py`: data do contato (a da reunião), cliente, motivo (um dos quatro aceitos: "retorno combinado" se a reunião estava combinada, "proposta em aberto" se foi sobre proposta, "novo contato" se foi a primeira conversa, "cliente parado" se foi retomada), canal "Reunião", respondeu sim, resposta (uma frase com o que o cliente disse), etapa (só mude se houver um fato que as regras de `referencias/etapas-da-venda.md` aceitam; se não, mantenha a atual), próximo passo e data do próximo contato. Rode com `--simular` e com `--hoje` (a data de `python3 scripts/resumo_periodo.py --agora`) para conferir sem gravar.
2. Ficha do cliente. Liste as linhas que entrariam, por seção: quem, compra, combinados (com quem deve e prazo), objecoes, reunioes (uma linha com a data e o resumo em uma frase), contato. Se o cliente não tem ficha, a proposta inclui criar.
3. Aprendizados da empresa. Só o que serve para outros clientes: objeção (com "resposta que funcionou" apenas se o vendedor disser que funcionou), pergunta sobre produto, concorrente citado. No máximo três. Se não houver, diga "Nenhum aprendizado novo para a empresa."
4. Mensagem de acompanhamento. Duas variações, pelo modelo de acompanhamento depois de reunião de `referencias/modelos-de-mensagem.md` (L6 no roteiro lojistas, C5 no roteiro consumidor) e pelas regras gerais do mesmo arquivo: de duas a quatro frases, uma pergunta no final, tom do perfil, sem prometer o que não está no perfil, dizendo quais dados usou.
5. Evento de retorno na agenda. Só se houver data combinada. Título "Retorno <cliente>", data, hora e duração de 15 minutos. Se a hora não foi dita, pergunte ao vendedor na confirmação.

### 7. Mostre tudo em uma tela e peça o "sim"
Use o formato abaixo. Se não couber em uma tela, encurte os itens das propostas para uma linha cada e ofereça o detalhe ("Quer ver as linhas da ficha antes?").

### 8. Depois do "sim", grave só o que foi aprovado
- Base: rode `python3 scripts/registrar_contato.py --base base/base-de-acompanhamento.xlsx --hoje <hoje> --canal Reunião ...` sem `--simular` e sem `--mensagem`: a mensagem de acompanhamento ainda não foi enviada, e o envio é registrado depois, quando o vendedor disser "enviei" (aí sim com o modelo L6 ou C5). Se a planilha estiver aberta, o script avisa: peça para fechar e tente de novo.
- Ficha: se não existir, `python3 scripts/conhecimento.py criar-ficha --contato-id <id> --nome "<cliente>"`. Depois, um comando `anotar` por linha, com `--quem-disse cliente` para o que o cliente falou e `--quem-disse vendedor` para o que o vendedor falou ou prometeu, e `--origem "reunião de DD/MM/AAAA, arquivo <nome>"`.
- Aprendizados: um comando `aprender` por linha, com `--contato-id` do cliente e a mesma origem.
- Se o script barrar um texto por dado sensível, não insista: reescreva sem a parte pessoal. Só use `--nao-e-dado-sensivel` se o vendedor confirmar que o assunto é do negócio.
- Evento: mostre de novo o evento e pergunte "Crio na sua agenda? 1. Sim 2. Não". Com conector, e se a ficha da empresa (seção 10) permitir criar evento, crie só esse evento, depois do "sim". Sem conector, entregue o texto para o vendedor criar: título, data, hora e duração.
- Transcrição: quando os registros aprovados estiverem gravados, rode `python3 scripts/transcricao.py "<arquivo>" --info --arquivar reunioes/processadas` e avise que ela foi movida.
- Diga em uma linha o que foi gravado e o que não foi.

### 9. Entregue a mensagem e feche
Mostre as duas variações. Termine com: "Escolha a variação e envie. Depois me diga 'enviei' para eu marcar na base."

## Formato exato da resposta (passo 7)

```
REUNIÃO: <cliente> (<pessoa>), <DD/MM>

RESUMO
1. ...
2. ...
3. ...
4. ...
5. ...

O QUE O CLIENTE QUER: ...
OBJEÇÕES: ...

COMBINADOS
Nós: <o quê>, até <dia, DD/MM>. ("<citação de uma frase>")
Cliente: <o quê>, até <dia, DD/MM>. ("<citação de uma frase>")

PRÓXIMO PASSO: <quem faz o quê até quando>

O que eu não sei: ...

PROPOSTAS (nada foi gravado ainda)
1. Registrar o contato na base: <resumo dos campos em uma linha>
2. Atualizar a ficha de <cliente>: <N> combinados, <N> objeções, <N> informações
3. Guardar <N> aprendizados da empresa: <quais, em poucas palavras>
4. Rascunho da mensagem de acompanhamento, em duas variações
5. Evento na agenda: "Retorno <cliente>", <dia, DD/MM>, <HH:MM>, 15 minutos

Responda "sim a tudo" (vale para 1 a 4), ou os números que aprova, ou "ajustar" e o número.
```

## Casos especiais

- Reunião sem cliente da base (fornecedor, equipe, candidato): faça só o resumo e os combinados. Não proponha registro na base nem ficha.
- Duas reuniões no mesmo arquivo, ou arquivo errado: pare e pergunte.
- O vendedor corrige a síntese ("não foi isso que ela disse"): vale a palavra do vendedor. Ajuste e registre como "vendedor informou".
- O cliente pediu para não ser mais chamado: proponha etapa Encerrado e avise que a aba Clientes tem a coluna nao_contatar, que o vendedor marca na planilha.
- O cliente reclamou de produto ou entrega: não prometa troca nem reembolso na mensagem. Mostre a regra do perfil e sugira levar ao dono.
- Transcrição ruim (sem falantes, frases cortadas): diga que a leitura pode ter falhas e peça ao vendedor para conferir os combinados um a um.
