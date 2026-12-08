# Primeiro uso no modo protegido

Passo a passo para quem não é da área de tecnologia, do zero até o primeiro "bom dia" com os pedidos de verdade. Leva cerca de uma hora. Faça com a Lumina por perto na primeira vez.

No modo protegido, o computador da empresa lê o Bling sozinho e guarda os nomes dos clientes só nele. O agente de IA vê só um código para cada cliente (por exemplo C0042), e os nomes aparecem no painel, que abre com uma senha que só você sabe.

Três regras que valem do começo ao fim:

1. As chaves do Bling e a senha do painel são digitadas só por você, no terminal. Não mande para ninguém: nem para a Lumina, nem para o agente na conversa. O agente nunca vai pedir.
2. Quando o terminal pedir algo "com a digitação escondida", nada aparece na tela enquanto você digita. É normal. Digite e aperte Enter.
3. O que está marcado como "a confirmar" ainda não foi visto numa conta real do Bling. Se a tela for diferente, anote e avise a Lumina.

## 1. Antes de começar

| | Mac | Windows |
|---|---|---|
| Criptografia do disco ligada | Ajustes do Sistema, Privacidade e Segurança, FileVault: tem de estar "Ativado" | Configurações, Privacidade e segurança, Criptografia do dispositivo (ou BitLocker): tem de estar "Ativado" |
| Abrir o terminal | Aplicativo Terminal (procure "Terminal" no Spotlight) | Aplicativo PowerShell (procure "PowerShell" no menu Iniciar) |

Sem a criptografia do disco ligada, pare aqui e chame a Lumina: ela é o que protege os dados se o computador for perdido ou roubado.

## 2. Instalar o Claude Code

| Mac (no Terminal) | Windows (no PowerShell) |
|---|---|
| `curl -fsSL https://claude.ai/install.sh \| bash` | `irm https://claude.ai/install.ps1 \| iex` |

Copie a linha inteira, cole no terminal e aperte Enter. Quando terminar, feche e abra o terminal de novo.

## 3. Instalar o Python 3 e as duas bibliotecas

| Mac | Windows |
|---|---|
| No Terminal, digite `python3 --version`. Se aparecer um número (3.10 ou maior), já tem. Se não, instale pelo site python.org | Instale pelo site python.org. Na primeira tela do instalador, marque "Add python.exe to PATH". Depois, no PowerShell, digite `py --version` |
| `python3 -m pip install openpyxl cryptography` | `py -m pip install openpyxl cryptography` |

A biblioteca openpyxl lê a planilha. A cryptography faz a criptografia do painel. Sem ela, o painel não é gerado.

## 4. Colocar a pasta do projeto no computador

1. Descompacte o arquivo que a Lumina entregou. Vai aparecer a pasta `vendas-em-dia`.
2. Coloque essa pasta fora de pasta sincronizada com a nuvem (OneDrive, iCloud, Google Drive, Dropbox):

| Mac | Windows |
|---|---|
| Na sua pasta pessoal: `/Users/<seu usuário>/vendas-em-dia` | Direto no disco: `C:\VendasEmDia\vendas-em-dia` (a pasta Documentos do Windows costuma estar no OneDrive) |

3. No terminal, entre na pasta:

| Mac | Windows |
|---|---|
| `cd ~/vendas-em-dia` | `cd C:\VendasEmDia\vendas-em-dia` |

## 5. Criar o aplicativo no Bling

Faça no navegador, entrando no Bling com o usuário da empresa. O caminho abaixo segue a documentação do Bling ([Bling Developers, Aplicativos](https://developer.bling.com.br/aplicativos)).

1. Abra a Central de Extensões (a confirmar: um ícone de grade no alto da tela, perto do sino de avisos) e clique em Área do Integrador.
2. Clique em Criar aplicativo.
3. Escolha o tipo de aplicativo de API e o uso privado, só para a sua conta (a confirmar: os nomes exatos das opções), e clique em Próximo.
4. Preencha os campos. Os que importam:
   - Nome: Vendas em Dia
   - Link de redirecionamento: `http://localhost:8765/bling` (exatamente assim; a confirmar se o Bling aceita esse endereço)
   - Lista de escopos: clique em Adicionar e marque só pedidos de venda e contatos (a confirmar os nomes exatos)
   - Os outros campos (descrição, links, nome do desenvolvedor, e-mail, celular) podem ser os da empresa.
5. Clique em Salvar.
6. Abra a aba Informações do app. Ali estão o Client Id e o Client Secret (clique no olho para ver o segredo). Deixe essa tela aberta: você vai copiar os dois no próximo passo.

## 6. Ligar o computador ao Bling

No terminal, dentro da pasta do projeto:

| Mac | Windows |
|---|---|
| `python3 scripts/conectar_bling.py` | `py scripts/conectar_bling.py` |

1. O terminal pede o Client Id: copie do Bling, cole e aperte Enter (a digitação fica escondida).
2. Pede o Client Secret: faça o mesmo.
3. O navegador abre na página do Bling. Entre, se pedir, e clique em autorizar.
4. A página mostra "Pronto". Volte ao terminal: ele diz "Bling conectado".
5. Para conferir: `python3 scripts/conectar_bling.py --testar` (Windows: `py scripts/conectar_bling.py --testar`). A resposta certa começa com "Funcionou".

Se o navegador não voltar sozinho (aparece uma página de erro depois de autorizar), rode de novo com `--colar` no fim e, depois de autorizar, cole no terminal o endereço que ficou na barra do navegador. Faça rápido: o Bling dá 30 segundos.

## 7. Definir a senha do painel

| Mac | Windows |
|---|---|
| `python3 scripts/painel_senha.py` | `py scripts/painel_senha.py` |

Escolha uma senha com pelo menos 10 caracteres. Uma frase curta é fácil de lembrar. Digite duas vezes. Guarde num lugar seguro: ela não pode ser recuperada. Se esquecer, rode o mesmo comando e defina outra.

## 8. Abrir o agente e o primeiro "bom dia"

1. No terminal, dentro da pasta do projeto, digite `claude` e aperte Enter.
2. Na primeira vez, entre com a conta de IA da empresa e confirme que confia nesta pasta.
3. Escreva: **atualiza os pedidos**. Na primeira vez ele lê 12 meses do Bling e pode levar alguns minutos. A resposta traz só números: quantos pedidos e quantos clientes.
4. Escreva: **bom dia**. A lista vem com códigos (C0042) no lugar dos nomes. É assim mesmo. No fim da resposta, o agente diz que o seu dia está pronto na tela.
5. Abra o Meu dia: abra a pasta do projeto, entre em `saidas` e dê dois cliques em `meu-dia.html` (o caminho inteiro é `saidas/meu-dia.html`). O navegador abre a tela de senha. Digite a sua senha do painel: aparecem o seu dia em horários, a próxima ação em cima, os nomes, os telefones e as mensagens prontas para copiar. Se não abriu, peça ao agente: **abre meu dia**.
6. Marque na tela o que fez. No fim do dia, toque em **Fechar o dia**, cole o resumo na conversa e confira os registros que o agente preparar. O placar e os números do mês ficam no painel do mês: peça **abre o painel do mês** e abra `painel.html`, na mesma pasta.

Na conversa, o agente fala assim: "cliente C0042 (número 3 da lista, veja o nome no painel)". Para achar um cliente pelo nome, diga o nome normalmente: ele procura e responde com o código. Lembre que o que você escreve na conversa passa pelo modelo de IA.

## Se algo der errado

| O que aparece | O que fazer |
|---|---|
| "command not found" ou "não é reconhecido" para `claude` | Feche e abra o terminal. Se continuar, refaça o passo 2 |
| "python3 não encontrado" no Windows | Use `py` no lugar de `python3`. Se o agente reclamar do python3, chame a Lumina |
| "Falta a biblioteca cryptography" | Refaça o passo 3 |
| O Bling não aceita o link de redirecionamento | Anote a mensagem e chame a Lumina. Há o caminho com `--colar` |
| "O Bling não aceitou renovar o acesso" | Passaram mais de 30 dias sem atualizar, ou o aplicativo foi revogado. Refaça o passo 6 |
| "O certificado de segurança do servidor não foi aceito" | A rede está interceptando a conexão (Wi-Fi público, antivírus, proxy). Tente em outra rede. Se continuar, chame a Lumina |
| A senha do painel não abre | Confira o Caps Lock. Se esqueceu, refaça o passo 7 e peça "abre meu dia" de novo |
| A tela Meu dia diz "Este navegador não guarda o dia" | O navegador está em janela anônima ou bloqueia o armazenamento. Abra numa janela comum. Antes de fechar, copie o resumo do dia |
