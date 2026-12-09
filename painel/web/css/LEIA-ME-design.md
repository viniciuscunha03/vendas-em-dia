# Design system do Vendas em Dia

Versão 2 (tarefa 14, redesenho, 08/12/2026). Substitui o sistema visual anterior, por decisão do Vini.

## Onde mora

Tudo o que define a cara do produto está num lugar só: o bloco **DESIGN SYSTEM** no topo de `web/estilo.css`. As telas usam apenas essas variáveis. Para mudar cor, fonte, forma ou estado, mude só esse bloco; nenhuma tela precisa ser refeita.

O bloco tem 5 partes, nesta ordem:

1. **Tipografia**
2. **Espaço**
3. **Forma e movimento**
4. **Cor** (tema claro; o tema escuro repete os mesmos nomes logo abaixo, duas vezes: automático e escolhido à mão)
5. **Componentes** (cartão e botão, derivados das partes acima)
6. **Barra lateral** (escura)

## 1. Tipografia

- Uma família: a fonte do sistema (`--fonte`). Nada é baixado da internet. Para trocar de fonte, mude só `--fonte`.
- Cinco tamanhos: `--t-meta` 13 (rótulo, hora), `--t-corpo` 16 (texto e campos; 16 evita zoom no celular), `--t-item` 18 (título de seção), `--t-tela` 22 (título da tela e números dos cartões), `--t-heroi` 28 (o cartão Agora).
- Três pesos: `--p-normal` 400, `--p-medio` 600, `--p-forte` 700.
- `--entrelinha` 1.45 para texto corrido. Rótulo em caixa alta usa `--rotulo-caixa` de espaçamento.

## 2. Espaço

Escala de 4: `--e1` 4, `--e2` 8, `--e3` 12, `--e4` 16, `--e5` 24, `--e6` 32. Alvo de toque mínimo `--alvo` 44.

## 3. Forma e movimento

- `--raio` 8 (botão, campo, item de lista) e `--raio-g` 12 (cartão).
- `--rapido` 160 ms e `--medio` 220 ms. Tudo some com "reduzir movimento" do aparelho.

## 4. Cor

Cada variável é um **papel**, não um nome de cor. Mudar o tom da marca é trocar o valor de `--acao` e `--destaque`.

| Papel | Uso |
|---|---|
| `--fundo` | fundo da página |
| `--papel` | superfície de conteúdo (cartões, listas) |
| `--elevado` + `--sombra` | a única superfície que flutua: cartão Agora, folhas, avisos |
| `--faixa` | área rebaixada: colunas do funil, filtros, controle segmentado |
| `--tinta` / `--suave` | texto principal / texto de apoio |
| `--traco` | linha entre itens e borda do cartão |
| `--campo` | borda de campo de formulário (3:1 contra o papel) |
| `--acao` / `--sobre-acao` | botão principal, um por tela ou cartão |
| `--destaque` / `--destaque-fundo` | link, item ativo, foco, ícone de cartão |
| `--urgente` / `--urgente-fundo` | atrasado, urgente (sempre com o triângulo ou texto) |
| `--feito` / `--feito-fundo` | concluído, tudo em dia (sempre com o visto ou texto) |
| `--aviso` / `--aviso-fundo` | atenção sem urgência (novo nesta versão) |
| `--fixo` | compromisso marcado na agenda |

Contraste medido em Python (08/12, 19h): todo texto fica em 5,0:1 ou mais sobre qualquer fundo, nos dois temas; borda de campo 3,1:1.

## 5. Componentes

**Botões** (`.bt`): altura `--bt-altura` 48, raio `--bt-raio`, peso `--bt-peso`.
- `.bt.cheio`: ação principal (só um por tela ou cartão).
- `.bt` simples: ação secundária, fundo `--toque`.
- `.bt.quieto`: ação terciária, só texto em `--destaque`.
- `.bt.contorno`: ação secundária que precisa parecer botão fora de um cartão (Fechar o dia no topo de Tarefas). Fundo `--papel`, contorno e texto em `--destaque`.
- `.bt.perigo`: apagar ou desfazer algo sério.
- `.bt.pequeno`: dentro de listas e cabeçalhos de seção (ainda 44 de altura).

**Cartões.**
- `.cartao-area`: cartão do dashboard. Ícone e nome da área, um número grande, uma frase que deixa decidir sem abrir. O cartão inteiro é clicável e abre o módulo. Usa `--cartao-fundo`, `--cartao-borda`, `--cartao-raio`, `--cartao-sombra` (ao passar o mouse, `--cartao-sombra-foco`).
- `.agora`: o cartão da próxima ação. Única superfície elevada da tela inicial.
- `.papel`, `.bloco-f`, `.card` (funil): superfícies de conteúdo.

**Estados** (nunca só cor: sempre com texto ou ícone).
- No cartão de área: `.urgente` (borda e número em `--urgente`) quando há algo atrasado; `.zerado` (número em `--feito`) quando não há nada pendente.
- Selos (`.selo`): `.urgente`, `.ok`, `.sim`, `.aviso`, `.se_der_tempo`.
- Tela: carregando (barra fina no alto depois de 200 ms), vazio (`.vazio`, título curto e uma frase), erro (mesmo formato com "Tentar de novo"), sucesso (aviso no rodapé com Desfazer).

## Tela inicial: Início (dashboard)

Decisão do Vini (08/12, 19h22): a tela inicial é só o painel de resumo; cara de sistema de gestão; acabamento no nível de Linear ou Notion (sem copiar).

- Cabeçalho: saudação com o nome, dia e hora, e o sino de avisos (número em vermelho só quando há aviso).
- Primeira linha: cartão Agora (próxima ação, com Feito e Depois) e o widget "Seu dia" (progresso e quanto falta).
- Depois um widget por área, na ordem da vendedora: Tarefas, E-mail, Retomar (clientes para retomar), Agenda de hoje, Funil. No computador, Agenda sobe para a segunda linha e Clientes e Funil ficam lado a lado na terceira. Entre 900 e 1199 px, duas colunas (Funil na linha inteira) e, no celular, os quatro números do "Seu dia" numa linha só.
- Widget (`.wid`): cabeçalho com ícone, nome, número (`.wn`, vermelho se urgente) e "Abrir"; até 3 linhas (`.wl`); cada linha abre o item direto (tarefa ou ficha), "Abrir" leva ao módulo completo.
- Funil mostra o valor em aberto e uma barra por etapa (`.etapas-w`).
- Sem faixas que rolam de lado: os widgets quebram em linhas.

## Barra lateral

Escura nos dois temas (`--lateral-*`), item ativo com fundo `--lateral-ativo` e filete `--lateral-destaque`. No celular, barra de baixo com 7 abas: Início, Tarefas, Caixa, Agenda, Reuniões, Clientes, Funil (rótulo de 12 px abaixo de 430 px). Bem-estar, Números e Conexões ficam no botão Mais do topo; a Bem-estar também tem atalho no Início do celular, na última linha do cartão "Seu dia" (só abaixo de 900 px).

## Módulos (próximas rodadas)

Cada módulo segue o jeito que aquele tipo de ferramenta costuma funcionar (agenda com cara de agenda, e-mail com cara de e-mail), sempre com estas variáveis e componentes. Não copiar a cara de Gmail, RD Station ou HubSpot.

## Caixa de entrada (com cara de e-mail)

- Linha da conversa: quem escreveu (pessoa), a loja e o assunto, a prévia em uma linha, a hora e os selos (espera, rascunho, sem cliente). Conversa que espera resposta tem bolinha, nome e assunto em negrito e o texto "Espera resposta" para leitor de tela.
- Computador (900 px ou mais): lista e conversa na mesma superfície (`.caixa-email`), lista à esquerda, conversa aberta à direita.
- Celular: a lista primeiro; ao tocar, a conversa em tela cheia, com Voltar para a Caixa no alto.
- Conversa: assunto grande, e-mail de quem escreveu, cada mensagem como e-mail inteiro (iniciais, nome, hora, texto), a sua com fundo `--toque`; a resposta embaixo com Enviar, Criar tarefa e a ficha do cliente (ou Ligar ao cliente).

## Regras que continuam

- Sem recurso externo (fonte, imagem ou script de fora).
- Ícones: um só estilo, traço de 2 px, cantos redondos, grade de 24, em `ICONES` de `web/js/01-base.js`.
- Português do Brasil, sem travessões e sem emoji em telas e textos.
